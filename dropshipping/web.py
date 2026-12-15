from __future__ import annotations

import hmac
import json
import logging
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import database
from .collector import collect_product
from .ai_enrichment import enrich_product
from .nuvemshop import create_product
from .pricing import calculate_prices, convert_cost_to_brl
from .settings import get_store, load_stores

log = logging.getLogger(__name__)
app = FastAPI(title="NexusCore Dropshipping", version="1.2.0")

def _database_url() -> str | None:
    value = (os.getenv("DROPSHIPPING_DATABASE_URL") or os.getenv("DATABASE_URL") or "").strip()
    if value.startswith("postgres://"):
        value = "postgresql://" + value[len("postgres://"):]
    return value if value.startswith(("postgresql://", "postgresql+psycopg://")) else None

@app.on_event("startup")
def initialize_persistent_database():
    if not _database_url():
        log.warning("PostgreSQL não configurado: painel inicia em modo de análise, importação fica bloqueada.")
        return
    try:
        database.init_db()
        log.info("PostgreSQL dropshipping inicializado com sucesso.")
    except Exception:
        log.exception("Falha ao inicializar PostgreSQL dropshipping; importação permanecerá indisponível.")
UI = Path(__file__).with_name("ui.html")


class PreviewRequest(BaseModel):
    url: str = Field(min_length=8, max_length=4096)
    store: str = Field(default="amara-lar", min_length=2, max_length=80)


class RepriceRequest(BaseModel):
    store: str = Field(default="amara-lar", min_length=2, max_length=80)
    manual_cost_brl: float | None = Field(default=None, gt=0)
    manual_retail_price: float | None = Field(default=None, gt=0)


class ImportRequest(PreviewRequest):
    confirmed: bool = False
    manual_cost_brl: float | None = Field(default=None, gt=0)
    manual_retail_price: float | None = Field(default=None, gt=0)


def _authorize(token: str | None) -> None:
    expected = os.getenv("DROPSHIPPING_ADMIN_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Painel não configurado: falta DROPSHIPPING_ADMIN_TOKEN.")
    if not token or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Token administrativo inválido.")


def _price_from_manual(store: dict, manual_cost_brl: float | None, manual_retail_price: float | None):
    if manual_cost_brl is None and manual_retail_price is None:
        return None
    if manual_cost_brl is not None:
        calculated = calculate_prices(manual_cost_brl, store)
        cost_brl = float(manual_cost_brl)
        retail = float(manual_retail_price) if manual_retail_price is not None else calculated["retail_price"]
        discount = float(store.get("pix_discount_rate", 0.05))
        pix = round(retail * (1 - discount) + 1e-9, 2)
        if retail <= 0 or pix <= 0 or pix >= retail:
            raise ValueError("Preço de venda manual inválido para o desconto PIX configurado.")
        return {"cost_brl": cost_brl, "landed_cost_brl": cost_brl,
                "retail_price": retail, "pix_price": pix,
                "markup_rate": calculated["markup_rate"],
                "pix_discount_rate": discount, "manual": True}
    retail = float(manual_retail_price)
    discount = float(store.get("pix_discount_rate", 0.05))
    pix = round(retail * (1 - discount) + 1e-9, 2)
    if retail <= 0 or pix <= 0 or pix >= retail:
        raise ValueError("Preço de venda manual inválido para o desconto PIX configurado.")
    return {"cost_brl": None, "landed_cost_brl": None,
            "retail_price": retail, "pix_price": pix,
            "markup_rate": None, "pix_discount_rate": discount, "manual": True}


def _collect_and_price(url: str, store_slug: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
    store = get_store(store_slug)
    product = enrich_product(collect_product(url))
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
    return {"status": "ok", "service": "nexuscore-dropshipping", "version": "1.2.1"}


@app.get("/api/stores")
def stores():
    return [{"id": slug, "name": cfg.get("display_name", slug)} for slug, cfg in load_stores().items() if cfg.get("enabled", True)]


@app.get("/api/status")
def status():
    return {
        "database": "postgres_configured" if _database_url() else "missing",
        "admin_auth": bool(os.getenv("DROPSHIPPING_ADMIN_TOKEN")),
        "nuvemshop_store_id": bool(os.getenv("NUVEMSHOP_AMARA_LAR_STORE_ID")),
        "nuvemshop_token": bool(os.getenv("NUVEMSHOP_AMARA_LAR_TOKEN")),
        "nuvemshop_user_agent": bool(os.getenv("NUVEMSHOP_USER_AGENT")),
        "usd_exchange_rate": bool(os.getenv("ALIEXPRESS_AMARA_LAR_USD_BRL_RATE") or os.getenv("ALIEXPRESS_USD_BRL_RATE")),
        "shipping_fallback": bool(os.getenv("ALIEXPRESS_AMARA_LAR_SHIPPING_BRL") or os.getenv("ALIEXPRESS_SHIPPING_BRL")),
        "ai_provider": next((name for name, key in (("Groq", "GROQ_API_KEY"), ("OpenAI", "OPENAI_API_KEY"), ("Gemini", "GEMINI_API_KEY")) if os.getenv(key)), "fallback_local"),
        "import_ready": bool(_database_url() and os.getenv("NUVEMSHOP_AMARA_LAR_TOKEN") and os.getenv("NUVEMSHOP_USER_AGENT") and os.getenv("DROPSHIPPING_ADMIN_TOKEN")),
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
                "images": product.get("images", [])[:20],
                "source_product_id": product.get("source_product_id"),
                "currency": product.get("currency"),
                "cost_price": product.get("cost_price"),
                "shipping_cost": product.get("shipping_cost"),
                "availability": product.get("availability"),
                "in_stock": product.get("in_stock"),
                "stock_quantity": product.get("stock_quantity"),
                "completeness": product.get("completeness", {}),
            },
            "pricing": pricing,
            "notice": product.get("collection_warning") or product.get("pricing_warning"),
            "published": False,
        }
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)[:500]) from exc


@app.post("/api/reprice")
def reprice(body: RepriceRequest, x_admin_token: str | None = Header(default=None)):
    _authorize(x_admin_token)
    if body.manual_cost_brl is None and body.manual_retail_price is None:
        raise HTTPException(status_code=422, detail="Informe o custo em BRL ou o preço de venda.")
    try:
        return {"pricing": _price_from_manual(get_store(body.store), body.manual_cost_brl, body.manual_retail_price)}
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)[:400]) from exc


@app.post("/api/import")
def import_product(body: ImportRequest, x_admin_token: str | None = Header(default=None)):
    _authorize(x_admin_token)
    if not body.confirmed:
        raise HTTPException(status_code=400, detail="Confirme a criação como rascunho.")
    if not _database_url():
        raise HTTPException(status_code=503, detail="PostgreSQL persistente não configurado; importação bloqueada.")
    try:
        database.init_db()
        store = get_store(body.store)
        store_id = str(store.get("nuvemshop_store_id") or "")
        if not store_id or not store.get("nuvemshop_token"):
            raise HTTPException(status_code=503, detail="Credenciais Nuvemshop ausentes.")
        if not os.getenv("NUVEMSHOP_USER_AGENT"):
            raise HTTPException(status_code=503, detail="NUVEMSHOP_USER_AGENT não configurado.")

        product = enrich_product(collect_product(body.url))
        if body.manual_cost_brl is not None:
            product["cost_brl"] = float(body.manual_cost_brl)
            product["cost_price"] = float(body.manual_cost_brl)
            product["currency"] = "BRL"
            pricing = _price_from_manual(store, body.manual_cost_brl, body.manual_retail_price)
        else:
            try:
                landed = convert_cost_to_brl(
                    product.get("cost_price"), product.get("currency"), store,
                    product.get("shipping_cost"), product.get("shipping_currency")
                )
                product["cost_brl"] = float(landed)
                pricing = {"cost_brl": float(landed), **calculate_prices(landed, store)}
                if body.manual_retail_price is not None:
                    pricing = _price_from_manual(store, float(landed), body.manual_retail_price)
            except ValueError:
                if body.manual_retail_price is None:
                    raise ValueError("Custo não extraído. Informe o custo em BRL ou o preço de venda manualmente.")
                product["cost_brl"] = None
                pricing = _price_from_manual(store, None, body.manual_retail_price)

        # Never claim supplier stock that was not extracted. Unknown stock is zero.
        stock = max(0, int(product["stock_quantity"])) if product.get("stock_quantity") is not None else 0
        product["store_slug"] = body.store
        product["pricing"] = pricing
        created = create_product(store, product, pricing["retail_price"], stock, pricing.get("pix_price"))
        product_id = str(created["id"])
        database.record_completed_import(
            body.store, body.url, store_id, product_id,
            json.dumps(product, ensure_ascii=False),
            f'{pricing["cost_brl"]:.4f}' if pricing.get("cost_brl") is not None else None,
            f'{pricing["retail_price"]:.2f}',
            "BRL" if pricing.get("cost_brl") is not None else "MANUAL_RETAIL",
            stock,
        )
        admin_url = f"https://amaralar.lojavirtualnuvem.com.br/admin/v2/products/{product_id}"
        return {
            "status": "created",
            "product_id": product_id,
            "admin_url": admin_url,
            "message": "Rascunho criado na Nuvemshop. A publicação continua manual.",
            "published": False,
            "stock": stock,
            "pricing": pricing,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)[:500]) from exc
