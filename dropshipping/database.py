from __future__ import annotations
import os, sqlite3, uuid
from contextlib import contextmanager
from datetime import datetime, timezone

DATABASE_URL = os.getenv("DROPSHIPPING_DATABASE_URL") or os.getenv("DATABASE_URL")

def _connect():
    if DATABASE_URL:
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(DATABASE_URL, row_factory=dict_row)
    path = os.getenv("DROPSHIPPING_SQLITE_PATH", "data/dropshipping.db")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn

@contextmanager
def connection():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def _sql(query: str) -> str:
    return query.replace("?", "%s") if DATABASE_URL else query

def init_db():
    ddl = """CREATE TABLE IF NOT EXISTS product_queue (
      id TEXT PRIMARY KEY, store_slug TEXT NOT NULL, source TEXT NOT NULL,
      source_ref TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
      attempts INTEGER NOT NULL DEFAULT 0, product_json TEXT, error TEXT,
      created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
      UNIQUE(store_slug, source, source_ref)
    )"""
    with connection() as conn:
        conn.execute(ddl)


def recover_stale_processing(max_age_minutes: int = 30) -> int:
    """Return abandoned jobs to pending after a worker crash/restart."""
    from datetime import timedelta
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=max(1, max_age_minutes))).isoformat()
    with connection() as conn:
        cur = conn.execute(_sql("UPDATE product_queue SET status='pending', error='Reenfileirado após interrupção do worker', updated_at=? WHERE status='processing' AND updated_at < ?"), (datetime.now(timezone.utc).isoformat(), cutoff))
        return cur.rowcount


def enqueue(store_slug: str, source_ref: str, source: str = "aliexpress") -> bool:
    now = datetime.now(timezone.utc).isoformat()
    item_id = str(uuid.uuid4())
    query = "INSERT INTO product_queue (id,store_slug,source,source_ref,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(store_slug,source,source_ref) DO NOTHING"
    with connection() as conn:
        cur = conn.execute(_sql(query), (item_id,store_slug,source,source_ref,"pending",now,now))
        return cur.rowcount == 1

def claim_next():
    now = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        if DATABASE_URL:
            row = conn.execute("SELECT * FROM product_queue WHERE status='pending' ORDER BY created_at LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
        else:
            row = conn.execute("SELECT * FROM product_queue WHERE status='pending' ORDER BY created_at LIMIT 1").fetchone()
        if not row:
            return None
        data = dict(row)
        conn.execute(_sql("UPDATE product_queue SET status='processing', attempts=attempts+1, updated_at=? WHERE id=?"), (now,data['id']))
        data['attempts'] += 1
        return data

def finish(item_id: str, status: str, product_json: str | None = None, error: str | None = None):
    now = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        conn.execute(_sql("UPDATE product_queue SET status=?, product_json=?, error=?, updated_at=? WHERE id=?"), (status,product_json,error,now,item_id))

def queue_stats():
    with connection() as conn:
        rows = conn.execute("SELECT status, COUNT(*) AS total FROM product_queue GROUP BY status").fetchall()
        return {row['status']: row['total'] for row in rows}
