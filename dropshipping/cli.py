from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import database
from .collector import collect_product
from .input_queue import ingest_inputs
from .pricing import calculate_prices, convert_cost_to_brl
from .settings import get_store
from .worker import process_one


def _read_fixture(path: str) -> dict:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Fixture deve conter um objeto JSON de produto")
    payload["collection_mode"] = "fixture"
    return payload


def dry_run(store_slug: str, reference: str | None, fixture: str | None) -> int:
    if bool(reference) == bool(fixture):
        raise ValueError("Informe exatamente um entre --url e --fixture")
    store = get_store(store_slug)
    product = _read_fixture(fixture) if fixture else collect_product(reference)
    product["collection_mode"] = "fixture" if fixture else "rede_real"
    cost = convert_cost_to_brl(product.get("cost_price"), product.get("currency"), store,
                               product.get("shipping_cost"), product.get("shipping_currency"))
    prices = calculate_prices(cost, store)
    stock = product.get("stock_quantity")
    if stock is None:
        stock = 0
    payload = {
        "name": {"pt": str(product.get("title") or "")[:250]},
        "description": {"pt": str(product.get("description") or "")},
        "published": False,
        "images": [{"src": url} for url in product.get("images", [])
                   if isinstance(url, str) and url.startswith("https://")][:10],
        "variants": [{
            "price": f"{prices['retail_price']:.2f}",
            "stock_management": True,
            "stock": max(0, int(stock)),
            "sku": f"ALI-{product.get('source_product_id') or 'ITEM'}"[:64],
        }],
    }
    print("MODO DE COLETA:", product["collection_mode"])
    print("DADOS COLETADOS:", json.dumps(product, ensure_ascii=False, indent=2))
    print("MEMORIAL DE CÁLCULO:")
    print(json.dumps({
        "custo_original": product.get("cost_price"),
        "moeda": product.get("currency"),
        "taxa_cambio_aplicada": str(store.get("exchange_rates", {}).get(str(product.get("currency") or "").upper(), "não encontrada")),
        "frete_original": product.get("shipping_cost"),
        "frete_moeda": product.get("shipping_currency"),
        "custo_total_brl": str(cost),
        **prices,
    }, ensure_ascii=False, indent=2))
    print("PAYLOAD NUVEMSHOP (nenhuma escrita executada):")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="CLI segura do NexusCore Dropshipping")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--run-once", action="store_true")
    parser.add_argument("--limit", type=int, default=1)
    parser.add_argument("--store", default="amara-lar")
    parser.add_argument("--url")
    parser.add_argument("--fixture")
    args = parser.parse_args()
    if args.dry_run:
        return dry_run(args.store, args.url, args.fixture)
    if args.limit != 1:
        parser.error("Nesta versão --run-once aceita somente --limit 1")
    database.init_db()
    imported = ingest_inputs()
    print("IMPORTAÇÃO DA FILA:", json.dumps(imported, ensure_ascii=False))
    processed = process_one(args.store)
    print("ITEM PROCESSADO:", "sim" if processed else "nenhum item pendente")
    return 0 if processed else 2


if __name__ == "__main__":
    raise SystemExit(main())
