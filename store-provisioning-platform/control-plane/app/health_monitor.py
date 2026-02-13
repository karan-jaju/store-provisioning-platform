"""Background thread to compute store health by checking pod readiness.

Runs inside the control-plane pod and talks to the Kubernetes API using
either in-cluster config or local kubeconfig for development.
"""

import threading
import time
from kubernetes import client, config
from .models import get_all_stores, update_health
from .config import CHECK_INTERVAL
from kubernetes.config.config_exception import ConfigException

core_v1 = None

def get_k8s_client():
    """Return a cached CoreV1Api client, loading config on first use."""
    global core_v1

    if core_v1 is not None:
        return core_v1
    try:
        config.load_incluster_config()
        print("Loaded in-cluster Kubernetes config")
    except ConfigException:
        config.load_kube_config()
        print("Loaded local kubeconfig")

    core_v1 = client.CoreV1Api()
    return core_v1

def is_store_healthy(namespace: str):
    """Determine if a store's WordPress pods are Ready in the namespace."""
    core_v1 = get_k8s_client()

    pods = core_v1.list_namespaced_pod(
        namespace=namespace,
        label_selector="app.kubernetes.io/name=wordpress"
    )

    if not pods.items:
        return False

    for pod in pods.items:
        conditions = pod.status.conditions or []
        ready = any(
            c.type == "Ready" and c.status == "True"
            for c in conditions
        )

        if ready:
            return True

    return False

def monitor():
    """Periodic monitor loop that updates `health_status` for READY stores."""
    print("Kubernetes health monitor started")
    while True:
        try:
            stores = get_all_stores()

            for store in stores:
                if store["status"] != "READY":
                    continue

                namespace = store["store_id"]
                healthy = is_store_healthy(namespace)
                update_health(
                    store["store_id"],
                    "HEALTHY" if healthy else "UNHEALTHY"
                )

        except Exception as e:
            print("HEALTH MONITOR ERROR:", e)

        time.sleep(CHECK_INTERVAL)

def start_health_monitor():
    """Start the health monitor as a daemon thread."""
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()