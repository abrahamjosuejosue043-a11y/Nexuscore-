from __future__ import annotations
import logging, os, re, time, html
from typing import Any
import httpx

log = logging.getLogger(__name__)

class NuvemshopError(RuntimeError):
    pass

def _client(store: dict) -> httpx.Client:
    store_id = str(store.get("nuvemshop_store_id") or "")
    token = store.get("nuvemshop_token")
    if not store_id or not token:
        raise NuvemshopError("Credenciais Nuvemshop ausentes para esta loja")
    base = os.getenv("NUVEMSHOP_API_BASE", "https://api.nuvemshop.com/v1").rstrip("/")
    user_agent = os.getenv("NUVEMSHOP_USER_AGENT")
    if not user_agent:
        raise NuvemshopError("Configure NUVEMSHOP_USER_AGENT com nome do app e contato")
    return httpx.Client(
        base_url=f"{base}/{store_id}/",
        timeout=30,
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": user_agent,
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        },
    )

def _request(client: httpx.Client, method: str, path: str, **kwargs):
    path = path.lstrip("/")
    for attempt in range(5):
        try:
            response = client.request(method, path, **kwargs)
        except httpx.TransportError:
            if attempt == 4:
                raise
            time.sleep(min(2 ** attempt, 12))
            continue
        if response.status_code == 429 or response.status_code >= 500:
            retry_after = response.headers.get("Retry-After")
            reset_ms = response.headers.get("x-rate-limit-reset")
            try:
                delay = float(retry_after) if retry_after else (float(reset_ms) / 1000 if reset_ms else min(2 ** attempt, 12))
            except (TypeError, ValueError):
                delay = min(2 ** attempt, 12)
            time.sleep(max(0.6, min(delay, 20)))
            continue
        if response.is_error:
            raise NuvemshopError(f"Nuvemshop HTTP {response.status_code}: {response.text[:800]}")
        time.sleep(0.55)  # Default API allowance is 2 req/s per store/app.
        if response.status_code == 204 or not response.content:
            return None
        return response.json()
    raise NuvemshopError("Nuvemshop permaneceu indisponível/limitando requisições após 5 tentativas")

def _clean_text(value: str | None) -> str:
    value = html.unescape(value or "")
    value = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", value, flags=re.I | re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def _validated_image_sources(images: list[str]) -> list[dict[str, str]]:
    valid: list[dict[str, str]] = []
    seen: set[str] = set()
    for raw in images[:30]:
        if not isinstance(raw, str) or not raw.startswith("https://") or raw in seen:
            continue
        seen.add(raw)
        try:
            with httpx.Client(timeout=httpx.Timeout(12.0, connect=5.0), follow_redirects=True,
                              headers={"User-Agent": "Mozilla/5.0 (compatible; AmaraLarCatalog/1.0)"}) as client:
                response = client.get(raw)
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").split(";")[0].lower()
                if not content_type.startswith("image/") or len(response.content) < 256 or len(response.content) > 12 * 1024 * 1024:
                    raise ValueError("resposta não é uma imagem válida ou excede 12 MB")
                try:
                    from PIL import Image
                    import io
                    with Image.open(io.BytesIO(response.content)) as image:
                        image.verify()
                except ImportError:
                    pass
                valid.append({"src": str(response.url)})
        except Exception as exc:
            log.warning("Imagem ignorada (%s): %s", raw[:180], str(exc)[:240])
    return valid

def create_product(store: dict, product: dict, retail_price: float, stock: int, promotional_price: float | None = None):
    title = _clean_text(product.get("title"))
    if not title:
        raise NuvemshopError("Criação bloqueada: título do produto ausente")
    description = product.get("description") or ""
    if not isinstance(description, str):
        description = str(description)
    cost_brl = product.get("cost_brl")
    variant = {
        "price": f"{float(retail_price):.2f}",
        "stock_management": True,
        "stock": max(0, int(stock)),
        "sku": f"ALI-{product.get('source_product_id') or 'ITEM'}"[:64],
    }
    if cost_brl is not None and float(cost_brl) > 0:
        variant["cost"] = f"{float(cost_brl):.2f}"
    if promotional_price is not None and 0 < float(promotional_price) < float(retail_price):
        variant["promotional_price"] = f"{float(promotional_price):.2f}"
    payload: dict[str, Any] = {
        "name": {"pt": title[:250]},
        "description": {"pt": description[:20000]},
        "published": False,
        "images": _validated_image_sources(product.get("images", [])),
        "variants": [variant],
    }
    with _client(store) as client:
        result = _request(client, "POST", "/products", json=payload)
    if not isinstance(result, dict) or not result.get("id"):
        raise NuvemshopError("Nuvemshop não retornou o ID do produto criado")
    return result

def get_product_variants(store: dict, product_id: str):
    with _client(store) as client:
        result = _request(client, "GET", f"/products/{product_id}/variants")
    return result if isinstance(result, list) else []

def update_product_prices_stock(store: dict, product_id: str, retail_price: float | None, stock: int | None):
    """Update only price and stock; never overwrite merchant-edited title/description."""
    variants = get_product_variants(store, product_id)
    if len(variants) > 1:
        raise NuvemshopError("Produto possui múltiplas variantes sem mapeamento individual de custo/SKU; atualização bloqueada para evitar aplicar preço incorreto")
    if variants:
        updated = []
        for variant in variants:
            variant_id = variant.get("id")
            if not variant_id:
                continue
            payload = {}
            if retail_price is not None:
                payload["price"] = f"{float(retail_price):.2f}"
            if stock is not None:
                payload["stock"] = max(0, int(stock))
            with _client(store) as client:
                _request(client, "PUT", f"/products/{product_id}/variants/{variant_id}", json=payload)
            updated.append(str(variant_id))
        if not updated:
            raise NuvemshopError("Produto vinculado sem variantes identificáveis; atualização bloqueada")
        return {"updated_variant_ids": updated}
    payload = {}
    if retail_price is not None:
        payload["price"] = round(float(retail_price), 2)
    if stock is not None:
        payload["stock"] = max(0, int(stock))
    with _client(store) as client:
        return _request(client, "PUT", f"/products/{product_id}", json=payload)
