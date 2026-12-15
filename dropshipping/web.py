from __future__ import annotations

import hmac
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import database
from .collector import collect_product
from .pricing import calculate_prices, convert_cost_to_brl
from .settings import get_store, load_stores
from .worker import process_one

app = FastAPI(title="NexusCore Dropshipping", version="1.0.0")
UI = Path(__file__).with_name("ui.html")


class PreviewRequest(BaseModel):
    url: str = Field(min_length=8, max_length=4096)
    store: str = Field(default="amara-lar", min_length=2, max_length=80)


class ImportRequest(PreviewRequest):
    confirmed: bool = False


def _authorize(token: str | None) -> None:
    expected = os.getenv("DROPSHIPPING_ADMIN_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Painel não configurado: falta DROPSHIPPING_ADMIN_TOKEN.")
    if not token or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Token administrativo inválido.")


def _collect_and_price(url: str, store_slug: str) -> tuple[dict[str, Any], dict[str, Any]]:
    store = get_store(store_slug)
    product = collect_product(url)
    try:
        landed = convert_cost_to_brl(
            product.get("cost_price"), product.get("currency"), store,
            product.get("shipping_cost"), product.get("shipping_currency")
        )
        pricing = {"cost_brl": float(landed), **calculate_prices(landed, store)}
    except ValueError as exc:
        pricing = None
        product["pricing_warning"] = str(exc)
    return product, pricing


@app.get("/", response_class=HTMLResponse)
def home():
    return UI.read_text(encoding="utf-8")


@app.get("/health")
def health():
    return {"status": "ok", "service": "nexuscore-dropshipping"}


@app.get("/api/stores")
def stores():
    return [{"id": slug, "name": cfg.get("display_name", slug)} for slug, cfg in load_stores().items() if cfg.get("enabled", True)]


@app.get("/api/status")
def status():
    return {
        "database": "postgres_configured" if os.getenv("DROPSHIPPING_DATABASE_URL") else "missing",
        "admin_auth": bool(os.getenv("DROPSHIPPING_ADMIN_TOKEN")),
        "nuvemshop_store_id": bool(os.getenv("NUVEMSHOP_AMARA_LAR_STORE_ID")),
        "nuvemshop_token": bool(os.getenv("NUVEMSHOP_AMARA_LAR_TOKEN")),
        "nuvemshop_user_agent": bool(os.getenv("NUVEMSHOP_USER_AGENT")),
        "usd_exchange_rate": bool(os.getenv("ALIEXPRESS_AMARA_LAR_USD_BRL_RATE")),
        "shipping_fallback": bool(os.getenv("ALIEXPRESS_AMARA_LAR_SHIPPING_BRL")),
    }


@app.post("/api/preview")
def preview(body: PreviewRequest, x_admin_token: str | None = Header(default=None)):
    _authorize(x_admin_token)
    try:
        product, pricing = _collect_and_price(body.url, body.store)
        return {
            "product": {
                "title": product.get("title"),
                "description": product.get("description"),
                "images": product.get("images", [])[:5],
                "source_product_id": product.get("source_product_id"),
                "currency": product.get("currency"),
                "cost_price": product.get("cost_price"),
                "shipping_cost": product.get("shipping_cost"),
                "availability": product.get("availability"),
                "completeness": product.get("completeness", {}),
            },
            "pricing": pricing,
            "notice": product.get("collection_warning") or product.get("pricing_warning"),
            "published": False,
        }
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)[:500]) from exc


@app.post("/api/import")
def import_product(body: ImportRequest, x_admin_token: str | None = Header(default=None)):
    _authorize(x_admin_token)
    if not body.confirmed:
        raise HTTPException(status_code=400, detail="Confirme a criação como rascunho.")
    if not os.getenv("DROPSHIPPING_DATABASE_URL"):
        raise HTTPException(status_code=503, detail="PostgreSQL persistente não configurado; importação bloqueada.")
    try:
        database.init_db()
        store = get_store(body.store)
        store_id = str(store.get("nuvemshop_store_id") or "")
        if not store_id or not store.get("nuvemshop_token"):
            raise HTTPException(status_code=503, detail="Credenciais Nuvemshop ausentes.")
        added = database.enqueue(body.store, body.url, "aliexpress", store_id)
        if not added:
            return {"status": "duplicate", "message": "Este link já está na fila ou já foi processado."}
        processed = process_one(body.store)
        return {
            "status": "created" if processed else "queued",
            "message": "Produto processado na Nuvemshop como rascunho." if processed else "Produto ficou na fila para processamento.",
            "queue": database.queue_stats(),
            "published": False,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)[:500]) from exc
