from __future__ import annotations
import os, sqlite3, uuid
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta

def _database_url() -> str | None:
    value = (os.getenv("DROPSHIPPING_DATABASE_URL") or os.getenv("DATABASE_URL") or "").strip()
    if not value:
        return None
    if value.startswith("postgres://"):
        value = "postgresql://" + value[len("postgres://"):]
    if not value.startswith(("postgresql://", "postgresql+psycopg://")):
        raise RuntimeError("A URL do banco deve usar PostgreSQL (postgresql://).")
    return value

DATABASE_URL = _database_url()

def _connect():
    if _database_url():
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(_database_url(), row_factory=dict_row)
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
    return query.replace("?", "%s") if _database_url() else query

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
        # Additive migrations without leaving PostgreSQL transactions aborted on duplicate columns.
        columns = {
            "store_id": "TEXT",
            "nuvemshop_product_id": "TEXT",
            "last_cost_brl": "TEXT",
            "last_retail_price": "TEXT",
            "last_source_currency": "TEXT",
            "last_supplier_stock": "INTEGER",
            "last_audit_at": "TEXT",
        }
        if _database_url():
            for name, sql_type in columns.items():
                conn.execute(f"ALTER TABLE product_queue ADD COLUMN IF NOT EXISTS {name} {sql_type}")
        else:
            existing = {row[1] for row in conn.execute("PRAGMA table_info(product_queue)").fetchall()}
            for name, sql_type in columns.items():
                if name not in existing:
                    conn.execute(f"ALTER TABLE product_queue ADD COLUMN {name} {sql_type}")
        conn.execute("""CREATE TABLE IF NOT EXISTS price_audit_log (
            id TEXT PRIMARY KEY, queue_id TEXT NOT NULL, store_slug TEXT NOT NULL,
            store_id TEXT, nuvemshop_product_id TEXT, event_type TEXT NOT NULL,
            old_cost_brl TEXT, new_cost_brl TEXT, old_retail_price TEXT,
            new_retail_price TEXT, old_stock INTEGER, new_stock INTEGER,
            details TEXT, created_at TEXT NOT NULL
        )""")

def recover_stale_processing(max_age_minutes: int = 30) -> int:
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=max(1, max_age_minutes))).isoformat()
    with connection() as conn:
        cur = conn.execute(_sql("UPDATE product_queue SET status='pending', error='Reenfileirado após interrupção do worker', updated_at=? WHERE status='processing' AND updated_at < ?"), (datetime.now(timezone.utc).isoformat(), cutoff))
        return cur.rowcount

def enqueue(store_slug: str, source_ref: str, source: str = "aliexpress", store_id: str | None = None) -> bool:
    now = datetime.now(timezone.utc).isoformat()
    item_id = str(uuid.uuid4())
    query = """INSERT INTO product_queue
      (id,store_slug,source,source_ref,status,store_id,created_at,updated_at)
      VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(store_slug,source,source_ref) DO NOTHING"""
    with connection() as conn:
        cur = conn.execute(_sql(query), (item_id,store_slug,source,source_ref,"pending",store_id,now,now))
        return cur.rowcount == 1

def claim_next(store_slug: str | None = None):
    now = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        query = "SELECT * FROM product_queue WHERE status='pending'"
        params = ()
        if store_slug:
            query += " AND store_slug=?"
            params = (store_slug,)
        query += " ORDER BY created_at LIMIT 1"
        if _database_url():
            query += " FOR UPDATE SKIP LOCKED"
        row = conn.execute(_sql(query), params).fetchone()
        if not row:
            return None
        data = dict(row)
        conn.execute(_sql("UPDATE product_queue SET status='processing', attempts=attempts+1, updated_at=? WHERE id=?"), (now,data["id"]))
        data["attempts"] += 1
        return data

def finish(item_id: str, status: str, product_json: str | None = None, error: str | None = None):
    now = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        conn.execute(_sql("UPDATE product_queue SET status=?, product_json=?, error=?, updated_at=? WHERE id=?"), (status,product_json,error,now,item_id))

def link_nuvemshop_product(item_id: str, store_id: str, product_id: str, product_json: str, cost_brl: str, retail_price: str, source_currency: str, stock: int | None):
    now = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        conn.execute(_sql("""UPDATE product_queue SET status='completed', product_json=?, error=NULL,
          store_id=?, nuvemshop_product_id=?, last_cost_brl=?, last_retail_price=?, last_source_currency=?,
          last_supplier_stock=?, last_audit_at=?, updated_at=? WHERE id=?"""),
          (product_json,store_id,product_id,cost_brl,retail_price,source_currency,stock,now,now,item_id))

def list_linked_products(limit: int = 100):
    with connection() as conn:
        rows = conn.execute(_sql("""SELECT * FROM product_queue WHERE nuvemshop_product_id IS NOT NULL
          AND status='completed' ORDER BY COALESCE(last_audit_at, created_at) ASC LIMIT ?"""), (limit,)).fetchall()
        return [dict(row) for row in rows]

def update_audit_state(item_id: str, cost_brl: str | None, retail_price: str | None, source_currency: str | None, stock: int | None):
    now = datetime.now(timezone.utc).isoformat()
    with connection() as conn:
        conn.execute(_sql("""UPDATE product_queue SET last_cost_brl=COALESCE(?,last_cost_brl),
          last_retail_price=COALESCE(?,last_retail_price), last_source_currency=COALESCE(?,last_source_currency),
          last_supplier_stock=COALESCE(?,last_supplier_stock), last_audit_at=?, updated_at=? WHERE id=?"""),
          (cost_brl,retail_price,source_currency,stock,now,now,item_id))

def log_price_audit(queue_id: str, store_slug: str, store_id: str | None, product_id: str | None,
                    event_type: str, old_cost: str | None, new_cost: str | None,
                    old_price: str | None, new_price: str | None,
                    old_stock: int | None, new_stock: int | None, details: str | None = None):
    with connection() as conn:
        conn.execute(_sql("""INSERT INTO price_audit_log
          (id,queue_id,store_slug,store_id,nuvemshop_product_id,event_type,old_cost_brl,
           new_cost_brl,old_retail_price,new_retail_price,old_stock,new_stock,details,created_at)
          VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""),
          (str(uuid.uuid4()),queue_id,store_slug,store_id,product_id,event_type,old_cost,
           new_cost,old_price,new_price,old_stock,new_stock,details,datetime.now(timezone.utc).isoformat()))

def queue_stats():
    with connection() as conn:
        rows = conn.execute("SELECT status, COUNT(*) AS total FROM product_queue GROUP BY status").fetchall()
        return {row["status"]: row["total"] for row in rows}

def record_completed_import(store_slug: str, source_ref: str, store_id: str, product_id: str,
                           product_json: str, cost_brl: str | None, retail_price: str,
                           source_currency: str, stock: int):
    """Persist a product created synchronously through the admin panel."""
    now = datetime.now(timezone.utc).isoformat()
    item_id = str(uuid.uuid4())
    query = """INSERT INTO product_queue
      (id,store_slug,source,source_ref,status,store_id,nuvemshop_product_id,
       product_json,last_cost_brl,last_retail_price,last_source_currency,
       last_supplier_stock,last_audit_at,created_at,updated_at)
      VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(store_slug,source,source_ref) DO UPDATE SET
       status='completed',store_id=excluded.store_id,
       nuvemshop_product_id=excluded.nuvemshop_product_id,
       product_json=excluded.product_json,last_cost_brl=excluded.last_cost_brl,
       last_retail_price=excluded.last_retail_price,
       last_source_currency=excluded.last_source_currency,
       last_supplier_stock=excluded.last_supplier_stock,
       last_audit_at=excluded.last_audit_at,updated_at=excluded.updated_at"""
    with connection() as conn:
        conn.execute(_sql(query), (item_id,store_slug,"aliexpress",source_ref,"completed",
            store_id,product_id,product_json,cost_brl,retail_price,source_currency,
            stock,now,now,now))

