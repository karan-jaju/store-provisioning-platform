import subprocess
import time
from kubernetes import client, config
from kubernetes.client.rest import ApiException
from app.config import DELETE_TIMEOUT, CHECK_INTERVAL

def load_k8s():
    try:
        config.load_incluster_config()
    except config.ConfigException:
        config.load_kube_config()
    return client.CoreV1Api()

def namespace_exists(v1, namespace):
    try:
        v1.read_namespace(namespace)
        return True
    except ApiException as e:
        if e.status == 404:
            return False
        raise

def helm_uninstall(store_id, namespace):
    subprocess.run(
        ["helm", "uninstall", store_id, "-n", namespace],
        check=False,
    )

def delete_namespace(v1, namespace):
    try:
        v1.delete_namespace(namespace)
    except ApiException as e:
        if e.status != 404:
            raise

def wait_for_namespace_deletion(v1, namespace):
    start = time.time()

    while time.time() - start < DELETE_TIMEOUT:
        if not namespace_exists(v1, namespace):
            return

        time.sleep(CHECK_INTERVAL)

    raise TimeoutError("Namespace deletion timed out.")

def delete_store(store_id: str):
    v1 = load_k8s()
    namespace = store_id

    if not namespace_exists(v1, namespace):
        return

    helm_uninstall(store_id, namespace)
    delete_namespace(v1, namespace)
    wait_for_namespace_deletion(v1, namespace)