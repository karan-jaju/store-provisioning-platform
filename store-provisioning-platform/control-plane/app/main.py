"""FastAPI control plane exposing store lifecycle APIs.

Endpoints provide CRUD-style operations for stores, events lookup,
and platform metrics. Rate limiting and CORS are configured here.
Background threads (worker, health monitor) perform async work.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import uuid
from contextlib import asynccontextmanager
from .health_monitor import start_health_monitor
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi import _rate_limit_exceeded_handler
from app.models import (
    get_store_by_id,
    get_all_stores,
    create_store_record,
    get_store_events,
    log_store_event,
    purge_store,
)
from .schemas import Store, StoreEvent
from .worker import start_provisioning, start_deletion
from .config import ENGINES, ACTOR_USER, ACTOR_SYSTEM, DB_PATH, MAX_STORES, RATE_LIMIT_CREATE
import sqlite3

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

@asynccontextmanager
async def lifespan(app):
    print("Starting health monitor...")
    start_health_monitor()
    yield
    print("Shutting down...")

app = FastAPI(lifespan=lifespan)

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["60/minute"]
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/stores", response_model=List[Store])
def list_stores():
    """Return all stores ordered by creation timestamp (DESC)."""
    return get_all_stores()

@app.get("/stores/{store_id}", response_model=Store)
def get_store(store_id: str):
    """Return a single store by id or 404 if not found."""
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(404, "Store not found")
    return store

@app.get("/stores/{store_id}/events", response_model=List[StoreEvent])
def events(store_id: str):
    """Return lifecycle events for a given store id."""
    return get_store_events(store_id)

@app.post("/stores", response_model=Store)
@limiter.limit(RATE_LIMIT_CREATE)
def create_store(request: Request, engine: str):
    """Create a store for the requested engine and start provisioning.

    - Enforces a `MAX_STORES` cap and per-endpoint rate limit.
    - Persists a store record in REQUESTED state and logs an event.
    - Spawns a background provisioning thread; returns the store record.
    """
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) FROM stores WHERE status != 'DELETED'")

    active_stores = cursor.fetchone()[0]
    if active_stores >= MAX_STORES:
        raise HTTPException(
            status_code=400,
            detail=f"Store limit reached ({MAX_STORES}). Delete an existing store before creating a new one."
        )

    if engine not in ENGINES:
        raise HTTPException(400, "Unsupported engine")

    store_id = f"store-{uuid.uuid4().hex[:6]}"
    store = create_store_record(store_id, engine, "REQUESTED")

    log_store_event(
        store_id,
        ACTOR_USER,
        "REQUESTED",
        "User requested store creation."
    )

    start_provisioning(store_id, engine)

    return store

@app.delete("/stores/{store_id}")
def delete_store(store_id: str):
    """Start deletion workflow for a store namespace and resources.

    Safe to call when previous deletion failed (DELETE_FAILED -> retry).
    Returns immediately while background thread performs cleanup.
    """
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(404, "Store not found")

    status = store["status"]
    if status == "DELETED":
        raise HTTPException(409, "Store already deleted. Use purge.")
    if status == "DELETING":
        raise HTTPException(409, "Deletion already in progress")
    if status == "DELETE_FAILED":
        log_store_event(
            store_id,
            ACTOR_USER,
            "DELETE_RETRY",
            "User retried deletion."
        )
    else:
        log_store_event(
            store_id,
            ACTOR_USER,
            "DELETE_REQUESTED",
            "User requested deletion."
        )

    start_deletion(store_id, store["engine"])

    return {"detail": "Deletion started."}

@app.delete("/stores/{store_id}/purge")
def purge(store_id: str):
    """Purge metadata for a store that has already been DELETED."""
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(404, "Store not found")
    if store["status"] != "DELETED":
        raise HTTPException(
            409,
            "Store must be DELETED before metadata purge."
        )

    purge_store(store_id)

    log_store_event(
        store_id,
        ACTOR_SYSTEM,
        "PURGED",
        "Store metadata removed."
    )

    return {"detail": "Store metadata purged."}

@app.get("/metrics")
def get_metrics():
    """Return simple counts for stores by status for dashboard metrics."""
    with get_db() as db:
        cursor = db.cursor()

        cursor.execute("SELECT COUNT(*) FROM stores")
        total = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM stores WHERE status='READY'")
        ready = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM stores WHERE status='FAILED'")
        failed = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM stores WHERE status='PROVISIONING'")
        provisioning = cursor.fetchone()[0]

    return {
        "total_stores": total,
        "ready": ready,
        "failed": failed,
        "provisioning": provisioning
    }