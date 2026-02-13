from .database import get_db

def get_all_stores():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM stores ORDER BY created_at DESC")

    rows = cur.fetchall()
    conn.close()

    return [dict(row) for row in rows]

def get_store_by_id(store_id):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM stores WHERE store_id=?", (store_id,))
    row = cur.fetchone()

    conn.close()

    return dict(row) if row else None

def create_store_record(store_id, engine, status):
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
    conn = get_db()
    cur = conn.cursor()

    cur.execute("DELETE FROM store_events WHERE store_id=?", (store_id,))
    cur.execute("DELETE FROM stores WHERE store_id=?", (store_id,))

    conn.commit()
    conn.close()

def log_store_event(store_id, actor, event, message=None):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO store_events (store_id, actor, event, message)
        VALUES (?, ?, ?, ?)
    """, (store_id, actor, event, message))

    conn.commit()
    conn.close()

def get_store_events(store_id):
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