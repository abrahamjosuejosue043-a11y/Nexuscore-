from __future__ import annotations
import json, logging, os, time
from decimal import Decimal
from . import database
from .collector import collect_product
from .input_queue import ingest_inputs
from .settings import get_store
from .pricing import calculate_prices, convert_cost_to_brl
from .nuvemshop import create_product, update_product_prices_stock

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("dropshipping.worker")

def _cost_brl(product: dict, store: dict) -> Decimal:
    return convert_cost_to_brl(
        product.get("cost_price"), product.get("currency"),
        store, product.get("shipping_cost"), product.get("shipping_currency")
    )

def _supplier_stock(product: dict):
    if product.get("in_stock") is False:
        return 0
    qty = product.get("stock_quantity")
    if qty is not None:
        return max(0, int(qty))
    # Never invent supplier quantity. A newly created product stays at zero stock
    # and unpublished until a reliable quantity is available.
    return 0 if product.get("in_stock") is True else 0

def process_one(store_slug: str | None = None):
    item = database.claim_next(store_slug)
    if not item:
        return False
    try:
        store = get_store(item["store_slug"])
        store_id = str(store.get("nuvemshop_store_id") or "")
        if not store_id or not store.get("nuvemshop_token"):
            raise RuntimeError("Credenciais Nuvemshop não configuradas para a loja")
        product = collect_product(item["source_ref"])
        product["store_slug"] = item["store_slug"]
        landed_cost = _cost_brl(product, store)
        pricing = calculate_prices(landed_cost, store)
        product["cost_brl"] = float(landed_cost)
        product["pricing"] = pricing
        linked_id = item.get("nuvemshop_product_id")
        if linked_id:
            stock = 0 if product.get("in_stock") is False else (
                max(0, int(product["stock_quantity"])) if product.get("stock_quantity") is not None else None
            )
            update_product_prices_stock(store, str(linked_id), pricing["retail_price"], stock)
            product_id = str(linked_id)
            persisted_stock = stock if stock is not None else item.get("last_supplier_stock")
        else:
            stock = _supplier_stock(product)
            created = create_product(store, product, pricing["retail_price"], stock)
            product_id = str(created["id"])
            persisted_stock = stock
        database.link_nuvemshop_product(
            item["id"], store_id, product_id,
            json.dumps(product, ensure_ascii=False),
            f"{landed_cost:.4f}", f"{pricing['retail_price']:.2f}", str(product.get("currency") or ""),
            persisted_stock
        )
        database.log_price_audit(
            item["id"], item["store_slug"], store_id, product_id,
            "create" if not linked_id else "sync",
            None, f"{landed_cost:.4f}", None, f"{pricing['retail_price']:.2f}",
            None, persisted_stock,
            "Produto criado/atualizado pela execução controlada do worker; publicação desativada pela configuração da loja"
        )
        log.info("Produto sincronizado: loja=%s store_id=%s produto=%s custo_brl=%.2f preço=%.2f",
                 item["store_slug"], store_id, product_id, float(landed_cost), pricing["retail_price"])
    except Exception as exc:
        log.exception("Falha no item %s; preço não foi enviado se o custo não foi validado", item["id"])
        database.finish(item["id"], "failed", error=str(exc)[:1000])
    return True

def audit_linked_products(limit: int = 100):
    default_tolerance = os.getenv("PRICE_CHANGE_TOLERANCE", "0.02")
    audited = changed = failed = 0
    for item in database.list_linked_products(limit):
        try:
            store = get_store(item["store_slug"])
            if str(store.get("nuvemshop_store_id") or "") != str(item.get("store_id") or ""):
                raise RuntimeError("Vínculo de store_id diverge da configuração atual; auditoria bloqueada")
            tolerance = Decimal(str(store.get("price_change_tolerance", default_tolerance)))
            if tolerance < 0 or tolerance > 1:
                raise ValueError("Tolerância de preço deve estar entre 0 e 1")
            product = collect_product(item["source_ref"])
            old_stock = item.get("last_supplier_stock")
            # A clear out-of-stock signal is actionable even if supplier price/currency is missing.
            # It only sets inventory to zero; it never changes price.
            if product.get("in_stock") is False:
                update_product_prices_stock(store, str(item["nuvemshop_product_id"]), None, 0)
                database.log_price_audit(
                    item["id"], item["store_slug"], item.get("store_id"),
                    item.get("nuvemshop_product_id"), "stock",
                    item.get("last_cost_brl"), None,
                    item.get("last_retail_price"), None, old_stock, 0,
                    "Fornecedor sinalizou indisponibilidade; estoque Nuvemshop zerado"
                )
                database.update_audit_state(item["id"], None, None,
                                            str(product.get("currency") or ""), 0)
                audited += 1
                changed += 1
                continue
            landed = _cost_brl(product, store)
            pricing = calculate_prices(landed, store)
            new_stock = None
            if product.get("stock_quantity") is not None:
                new_stock = max(0, int(product["stock_quantity"]))
            old_cost = Decimal(str(item["last_cost_brl"])) if item.get("last_cost_brl") else None
            old_price = float(item["last_retail_price"]) if item.get("last_retail_price") else None
            price_changed = old_cost is None or old_price is None or abs(landed - old_cost) / old_cost > tolerance
            stock_changed = new_stock is not None and (old_stock is None or int(new_stock) != int(old_stock))
            # Out-of-stock is an immediate safety action, regardless of price tolerance.
            if price_changed or stock_changed:
                update_product_prices_stock(store, str(item["nuvemshop_product_id"]),
                                             pricing["retail_price"] if price_changed else None,
                                             new_stock if stock_changed else None)
                database.log_price_audit(
                    item["id"], item["store_slug"], item.get("store_id"),
                    item.get("nuvemshop_product_id"),
                    "price_and_stock" if price_changed and stock_changed else ("price" if price_changed else "stock"),
                    str(old_cost) if old_cost is not None else None, f"{landed:.4f}",
                    str(old_price) if old_price is not None else None,
                    str(pricing["retail_price"]) if price_changed else None,
                    old_stock, new_stock,
                    "Auditoria automática AliExpress → Nuvemshop"
                )
                changed += 1
            database.update_audit_state(item["id"], f"{landed:.4f}" if price_changed else None,
                                        f"{pricing['retail_price']:.2f}" if price_changed else None,
                                        str(product.get("currency") or ""),
                                        new_stock if new_stock is not None else None)
            audited += 1
        except Exception:
            failed += 1
            log.exception("Falha na auditoria do produto %s; nenhum preço inseguro será enviado", item.get("id"))
    log.info("Auditoria concluída: verificados=%s alterados=%s falhas=%s", audited, changed, failed)
    return {"audited": audited, "changed": changed, "failed": failed}

def run():
    database.init_db()
    recovered = database.recover_stale_processing()
    if recovered:
        log.warning("%s item(ns) abandonado(s) foram reenfileirados após reinício", recovered)
    interval = max(10, int(os.getenv("POLL_INTERVAL_SECONDS", "60")))
    batch = max(1, int(os.getenv("MAX_ITEMS_PER_CYCLE", "10")))
    audit_interval = max(300, int(os.getenv("AUDIT_INTERVAL_SECONDS", "21600")))
    last_audit = 0.0
    log.info("Worker multi-loja iniciado; intervalo=%ss lote=%s auditoria=%ss", interval, batch, audit_interval)
    while True:
        try:
            imported = ingest_inputs()
            if any(imported.values()):
                log.info("Entrada: %s", imported)
            for _ in range(batch):
                if not process_one():
                    break
            now = time.monotonic()
            if now - last_audit >= audit_interval:
                audit_linked_products(limit=max(batch, int(os.getenv("MAX_AUDIT_ITEMS_PER_CYCLE", "50"))))
                last_audit = now
        except Exception:
            log.exception("Erro no ciclo; worker continuará")
        time.sleep(interval)

if __name__ == "__main__":
    run()
