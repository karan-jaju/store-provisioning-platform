"""Provisioner utilities to delete a store's resources cleanly.

Performs Helm uninstall, namespace deletion, and waits for
finalization with a bounded timeout.
"""

import subprocess
import time
from kubernetes import client, config
from kubernetes.client.rest import ApiException
from app.config import DELETE_TIMEOUT, CHECK_INTERVAL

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

def helm_uninstall(store_id, namespace):
    """Best-effort uninstall of the per-store Helm release."""
    subprocess.run(
        ["helm", "uninstall", store_id, "-n", namespace],
        check=False,
    )

def delete_namespace(v1, namespace):
    """Delete the store namespace; ignore 404 as already deleted."""
    try:
        v1.delete_namespace(namespace)
    except ApiException as e:
        if e.status != 404:
            raise

def wait_for_namespace_deletion(v1, namespace):
    """Poll for namespace disappearance until timeout."""
    start = time.time()

    while time.time() - start < DELETE_TIMEOUT:
        if not namespace_exists(v1, namespace):
            return

        time.sleep(CHECK_INTERVAL)

    raise TimeoutError("Namespace deletion timed out.")

def delete_store(store_id: str):
    """End-to-end deletion; safe if namespace already absent."""
    v1 = load_k8s()
    namespace = store_id

    if not namespace_exists(v1, namespace):
        return

    helm_uninstall(store_id, namespace)
    delete_namespace(v1, namespace)
    wait_for_namespace_deletion(v1, namespace)