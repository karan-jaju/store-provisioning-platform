"""Provisioner utilities to create a store namespace and install WordPress.

Responsibilities:
- Connect to Kubernetes (in-cluster or local)
- Ensure namespace exists; apply ResourceQuota and LimitRange guardrails
- Install Bitnami WordPress chart using a golden image via Helm
- Wait for readiness with timeouts and perform safe cleanup on failure
"""

import subprocess
import time
from kubernetes import client, config
from kubernetes.client.rest import ApiException
from app.config import STORE_TIMEOUT, CHECK_INTERVAL
import tempfile
import yaml

def load_k8s():
    """Load Kubernetes config and return a CoreV1Api client."""
    try:
        config.load_incluster_config()
    except config.ConfigException:
        config.load_kube_config()
    return client.CoreV1Api()

def namespace_exists(v1, namespace):
    """Return True if the namespace exists; False if 404; re-raise others."""
    try:
        v1.read_namespace(namespace)
        return True
    except ApiException as e:
        if e.status == 404:
            return False
        raise

def create_namespace(v1, namespace):
    """Create the namespace if absent (idempotent)."""
    if namespace_exists(v1, namespace):
        return

    ns = client.V1Namespace(
        metadata=client.V1ObjectMeta(name=namespace)
    )
    v1.create_namespace(ns)

def apply_resource_policies(namespace):
    """Apply per-namespace ResourceQuota and LimitRange guardrails."""

    quota_yaml = f"""
apiVersion: v1
kind: ResourceQuota
metadata:
  name: store-quota
  namespace: {namespace}
spec:
  hard:
    requests.cpu: "2"
    requests.memory: 4Gi
    limits.cpu: "3"
    limits.memory: 6Gi
    persistentvolumeclaims: "2"
    pods: "10"
    services: "10"
---
apiVersion: v1
kind: LimitRange
metadata:
  name: store-limits
  namespace: {namespace}
spec:
  limits:
    - type: Container
      default:
        cpu: "500m"
        memory: "512Mi"
      defaultRequest:
        cpu: "200m"
        memory: "256Mi"
      max:
        cpu: "1"
        memory: "1Gi"
      min:
        cpu: "100m"
        memory: "128Mi"
"""

    subprocess.run(
        ["kubectl", "apply", "-f", "-"],
        input=quota_yaml.encode(),
        check=True,
    )

import subprocess


def helm_install(store_id: str, namespace: str):
    """
    Install a WooCommerce store using Bitnami WordPress chart
    with isolated DB + custom golden image.
    """

    release_name = store_id
    db_name = f"{store_id}_db"
    db_user = f"{store_id}_user"
    db_pass = f"{store_id}_pass123"

    cmd = [
        "helm",
        "install",
        release_name,
        "bitnami/wordpress",

        "-n", namespace,
        "--create-namespace",

        "--set", "global.security.allowInsecureImages=true",
        "--set", "image.registry=docker.io",
        "--set", "image.repository=karanj09/woo-store",
        "--set", "image.tag=15.0",
        "--set", "ingress.enabled=true",
        "--set", f"ingress.hostname={store_id}.localtest.me",
        "--set", "service.type=ClusterIP",
        "--set", "wordpressUsername=admin",
        "--set", "wordpressPassword=admin123",
        "--set", "wordpressEmail=admin@test.com",
        "--set", f"wordpressBlogName={store_id} Store",
        "--set", "mariadb.auth.database=" + db_name,
        "--set", "mariadb.auth.username=" + db_user,
        "--set", "mariadb.auth.password=" + db_pass,
        "--set", "mariadb.auth.rootPassword=root123",
        "--set", "persistence.size=5Gi",
        "--set", "mariadb.primary.persistence.size=5Gi",
    ]

    try:
        subprocess.run(cmd, check=True)
        print(f"✅ Store {store_id} installed successfully")

    except subprocess.CalledProcessError as e:
        raise Exception(f"Helm install failed: {str(e)}")


def pods_ready(v1, namespace):
    """Return True when all pods in the namespace are Ready/Running."""
    pods = v1.list_namespaced_pod(namespace)

    if not pods.items:
        return False

    for pod in pods.items:
        if pod.status.phase != "Running":
            return False

        conditions = pod.status.conditions or []
        ready = any(
            c.type == "Ready" and c.status == "True"
            for c in conditions
        )

        if not ready:
            return False

    return True

def wait_for_readiness(v1, namespace):
    """Poll pod readiness until timeout is reached."""
    start = time.time()

    while time.time() - start < STORE_TIMEOUT:
        if pods_ready(v1, namespace):
            return

        time.sleep(CHECK_INTERVAL)

    raise TimeoutError("Store provisioning timed out.")

def cleanup(store_id, namespace):
    """Best-effort cleanup: uninstall Helm release and delete namespace."""
    subprocess.run(
        ["helm", "uninstall", store_id, "-n", namespace],
        check=False,
    )

    subprocess.run(
        ["kubectl", "delete", "namespace", namespace],
        check=False,
    )

def provision_store(store_id: str):
    """End-to-end provisioning of a store; returns the accessible URL."""
    v1 = load_k8s()
    namespace = store_id

    try:
        create_namespace(v1, namespace)
        apply_resource_policies(namespace)
        helm_install(store_id, namespace)
        wait_for_readiness(v1, namespace)

        # The base domain is configured via Helm env for the control plane
        # and should match the ingress hosts used by the engine/chart.
        url = f"http://{store_id}.localtest.me:8080"
        return url

    except Exception as e:
        cleanup(store_id, namespace)
        raise e