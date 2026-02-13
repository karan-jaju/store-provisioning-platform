"""Background workers for provisioning and deletion.

Simple thread-based orchestration used in Round 1. For higher throughput
and HA, this can evolve into a queue + worker model or a controller.
"""

import threading
from .models import update_store, log_store_event
from .config import ACTOR_SYSTEM
from engines.factory import get_engine

def _provision(store_id, engine_name):
    """Provision a store using the selected engine, updating status/events."""
    try:
        update_store(store_id, "PROVISIONING")
        log_store_event(store_id, ACTOR_SYSTEM, "PROVISIONING", "Provisioning started.")

        engine = get_engine(engine_name)
        url = engine.provision(store_id)

        update_store(store_id, "READY", url=url)
        log_store_event(store_id, ACTOR_SYSTEM, "READY", "Store ready.")

    except Exception as e:
        update_store(store_id, "FAILED")
        log_store_event(store_id, ACTOR_SYSTEM, "FAILED", str(e))

def _delete(store_id, engine_name):
    """Delete a store's resources via engine, recording final status."""
    try:
        update_store(store_id, "DELETING")
        log_store_event(store_id, ACTOR_SYSTEM, "DELETING", "Deletion started.")

        engine = get_engine(engine_name)
        engine.delete(store_id)

        update_store(store_id, "DELETED")
        log_store_event(store_id, ACTOR_SYSTEM, "DELETED", "Store deleted.")

    except Exception as e:
        update_store(store_id, "DELETE_FAILED")
        log_store_event(store_id, ACTOR_SYSTEM, "DELETE_FAILED", str(e))

def start_provisioning(store_id, engine):
    """Spawn a daemon thread to provision a store."""
    threading.Thread(
        target=_provision,
        args=(store_id, engine),
        daemon=True
    ).start()

def start_deletion(store_id, engine):
    """Spawn a daemon thread to delete a store."""
    threading.Thread(
        target=_delete,
        args=(store_id, engine),
        daemon=True
    ).start()