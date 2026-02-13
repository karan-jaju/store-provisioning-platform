import sqlite3
from .config import DB_PATH

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS stores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id TEXT UNIQUE,
            engine TEXT,
            status TEXT,
            health_status TEXT DEFAULT 'UNKNOWN',
            url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS store_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            store_id TEXT,
            actor TEXT,
            event TEXT,
            message TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    columns = [col[1] for col in cur.execute("PRAGMA table_info(stores)")]

    if "health_status" not in columns:
        cur.execute("ALTER TABLE stores ADD COLUMN health_status TEXT DEFAULT 'UNKNOWN'")

    conn.commit()
    conn.close()

init_db()