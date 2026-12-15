from __future__ import annotations
import json, logging, os, time
from . import database
from .collector import collect_product
from .input_queue import ingest_inputs
from .settings import get_store
from .pricing import calculate_prices

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("dropshipping.worker")

def process_one():
    item = database.claim_next()
    if not item: return False
    try:
        store = get_store(item["store_slug"])
        product = collect_product(item["source_ref"])
        product["store_slug"] = item["store_slug"]
        if product.get("cost_price") is not None:
            product["pricing"] = calculate_prices(product["cost_price"], store) if product["currency"] in ("BRL", "R$") else None
        database.finish(item["id"], "completed", json.dumps(product, ensure_ascii=False))
        log.info("Produto coletado: loja=%s ref=%s", item["store_slug"], item["source_ref"])
    except Exception as exc:
        log.exception("Falha no item %s; lote continuará", item["id"])
        database.finish(item["id"], "failed", error=str(exc)[:1000])
    return True

def run():
    database.init_db()
    recovered = database.recover_stale_processing()
    if recovered: log.warning("%s item(ns) abandonado(s) foram reenfileirados após reinício", recovered)
    interval = max(10, int(os.getenv("POLL_INTERVAL_SECONDS", "60")))
    batch = max(1, int(os.getenv("MAX_ITEMS_PER_CYCLE", "10")))
    log.info("Worker multi-loja iniciado; intervalo=%ss lote=%s", interval, batch)
    while True:
        try:
            imported = ingest_inputs()
            if any(imported.values()): log.info("Entrada: %s", imported)
            for _ in range(batch):
                if not process_one(): break
        except Exception:
            log.exception("Erro no ciclo; worker continuará")
        time.sleep(interval)

if __name__ == "__main__": run()
