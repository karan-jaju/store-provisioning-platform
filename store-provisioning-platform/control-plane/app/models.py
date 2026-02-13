"""Data access helpers for stores and store events.

All functions open a short-lived SQLite connection and return
plain dictionaries suitable for JSON serialization by FastAPI.
"""

from .database import get_db

def get_all_stores():
    """Fetch all stores ordered by `created_at` descending."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM stores ORDER BY created_at DESC")

    rows = cur.fetchall()
    conn.close()

    return [dict(row) for row in rows]

def get_store_by_id(store_id):
    """Fetch a single store by its stable `store_id`."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM stores WHERE store_id=?", (store_id,))
    row = cur.fetchone()

    conn.close()

    return dict(row) if row else None

def create_store_record(store_id, engine, status):
    """Insert a new store record and return the persisted row."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO stores (store_id, engine, status)
        VALUES (?, ?, ?)
    """, (store_id, engine, status))

    conn.commit()
    conn.close()

    return get_store_by_id(store_id)

def update_store(store_id, status, url=None):
    """Update status (and optional URL) for a store."""
    conn = get_db()
    cur = conn.cursor()

    if url:
        cur.execute("""
            UPDATE stores
            SET status=?, url=?, health_status='UNKNOWN'
            WHERE store_id=?
        """, (status, url, store_id))
    else:
        cur.execute("""
            UPDATE stores
            SET status=?
            WHERE store_id=?
        """, (status, store_id))

    conn.commit()
    conn.close()

def update_health(store_id, health):
    """Update computed health status for a READY store."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        UPDATE stores
        SET health_status=?
        WHERE store_id=?
    """, (health, store_id))

    conn.commit()
    conn.close()

def purge_store(store_id):
    """Delete store events and the store record (metadata purge)."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("DELETE FROM store_events WHERE store_id=?", (store_id,))
    cur.execute("DELETE FROM stores WHERE store_id=?", (store_id,))

    conn.commit()
    conn.close()

def log_store_event(store_id, actor, event, message=None):
    """Append a store lifecycle event for auditing and UX."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO store_events (store_id, actor, event, message)
        VALUES (?, ?, ?, ?)
    """, (store_id, actor, event, message))

    conn.commit()
    conn.close()

def get_store_events(store_id):
    """Fetch all events for a store ordered by newest first."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT * FROM store_events
        WHERE store_id=?
        ORDER BY timestamp DESC
    """, (store_id,))

    rows = cur.fetchall()
    conn.close()

    return [dict(row) for row in rows]