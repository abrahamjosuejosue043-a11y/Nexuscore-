from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlparse, urlunparse

import httpx

log = logging.getLogger(__name__)
URL_RE = re.compile(r"https?://[^\s<>\"']+", re.I)
PREFIXES = ("acabei de encontrar isso no aliexpress:", "just found this on aliexpress:")


def sanitize_input(value: str) -> tuple[str, str | None]:
    raw = (value or "").strip()
    match = URL_RE.search(raw)
    if not match:
        raise ValueError("Cole uma URL HTTPS do AliExpress ou o texto completo copiado em Compartilhar.")
    url = match.group(0).rstrip(".,);]}")
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not (host == "aliexpress.com" or host.endswith(".aliexpress.com")):
        raise ValueError("O primeiro link encontrado não pertence ao domínio HTTPS do AliExpress.")
    title = re.sub(r"\s+", " ", raw[:match.start()]).strip(" :-—|")
    for prefix in PREFIXES:
        if title.lower().startswith(prefix):
            title = title[len(prefix):].strip(" :-—|")
            break
    if not title:
        title = re.sub(r"\s+", " ", raw[match.end():]).strip(" :-—|")
    if len(title) < 4 or title.lower() in PREFIXES:
        title = None
    return url, title


class ProductParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.json_ld, self.scripts = {}, [], []
        self._script_type, self._parts = "", []
        self._title = self._h1 = False
        self.title_parts, self.h1_parts = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        tag = tag.lower()
        if tag == "meta":
            key = (attrs.get("property") or attrs.get("name") or "").lower()
            if key:
                self.meta[key] = attrs.get("content", "")
        elif tag == "script":
            self._script_type, self._parts = attrs.get("type", "").lower(), []
        elif tag == "title":
            self._title = True
        elif tag == "h1":
            self._h1 = True

    def handle_data(self, data):
        if self._script_type:
            self._parts.append(data)
        if self._title:
            self.title_parts.append(data)
        if self._h1:
            self.h1_parts.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "script" and self._script_type:
            raw = "".join(self._parts).strip()
            if raw:
                self.scripts.append(raw)
                if self._script_type == "application/ld+json":
                    try:
                        self.json_ld.append(json.loads(raw))
                    except json.JSONDecodeError:
                        log.debug("JSON-LD inválido ignorado")
            self._script_type, self._parts = "", []
        elif tag == "title":
            self._title = False
        elif tag == "h1":
            self._h1 = False


def _walk_product(node):
    if isinstance(node, list):
        for child in node:
            found = _walk_product(child)
            if found:
                return found
    elif isinstance(node, dict):
        typ = node.get("@type", [])
        if typ == "Product" or (isinstance(typ, list) and "Product" in typ):
            return node
        if node.get("@graph"):
            return _walk_product(node["@graph"])
    return None


def _price(value):
    try:
        return float(str(value).replace(",", "."))
    except (ValueError, TypeError):
        return None


def _clean_title(value):
    if not value:
        return None
    value = re.sub(r"\s+", " ", str(value)).strip()
    value = re.sub(r"\s*[|–-]\s*AliExpress.*$", "", value, flags=re.I).strip()
    return value or None


def _embedded_product(parser):
    for raw in parser.scripts:
        candidate = raw.strip()
        if candidate.startswith(("{", "[")):
            try:
                found = _walk_product(json.loads(candidate))
                if found:
                    return found
            except (json.JSONDecodeError, TypeError):
                pass
        match = re.search(r"(?:window\.)?runParams\s*=\s*(\{.*?\})\s*;?\s*(?:</script>|$)", raw, re.S)
        if match:
            try:
                data = json.loads(match.group(1))
                found = _walk_product(data)
                if found:
                    return found
                for key in ("title", "subject", "productTitle"):
                    if data.get(key):
                        return {"name": data[key], "image": data.get("imagePath") or data.get("image")}
            except (json.JSONDecodeError, AttributeError):
                pass
    return {}


def normalize_product(url: str, parser: ProductParser, fallback_title: str | None = None) -> dict:
    product = next((_walk_product(x) for x in parser.json_ld if _walk_product(x)), None) or _embedded_product(parser)
    product = product or {}
    offers = product.get("offers") or {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}
    images = product.get("image") or []
    if isinstance(images, str):
        images = [images]
    og_image = parser.meta.get("og:image") or parser.meta.get("twitter:image")
    if not images and og_image:
        images = [og_image]
    if not isinstance(images, list):
        images = []
    title = _clean_title(
        product.get("name") or parser.meta.get("og:title") or parser.meta.get("twitter:title")
        or " ".join(parser.h1_parts) or " ".join(parser.title_parts) or fallback_title
    )
    if not title:
        raise ValueError("Título não identificado. Cole o texto completo de Compartilhar ou informe o título manualmente na revisão.")
    raw_offers = product.get("offers") if isinstance(product.get("offers"), list) else [offers]
    variants = []
    for offer in raw_offers:
        if isinstance(offer, dict):
            variants.append({"sku": offer.get("sku"), "price": _price(offer.get("price")),
                             "currency": offer.get("priceCurrency"), "availability": offer.get("availability")})
    cost = _price(offers.get("price")) if isinstance(offers, dict) else None
    if cost is None:
        cost = _price(parser.meta.get("product:price:amount") or parser.meta.get("og:price:amount"))
    shipping_cost = shipping_currency = None
    shipping = offers.get("shippingDetails") if isinstance(offers, dict) else None
    if isinstance(shipping, list):
        shipping = shipping[0] if shipping else None
    if isinstance(shipping, dict):
        rate = shipping.get("shippingRate") or {}
        if isinstance(rate, dict):
            shipping_cost = _price(rate.get("value"))
            shipping_currency = rate.get("currency") or offers.get("priceCurrency")
    inventory = (offers.get("inventoryLevel") if isinstance(offers, dict) else None) or product.get("inventoryLevel")
    stock_quantity = _price(inventory.get("value")) if isinstance(inventory, dict) else None
    if stock_quantity is not None:
        stock_quantity = int(stock_quantity) if stock_quantity >= 0 else None
    availability = offers.get("availability") if isinstance(offers, dict) else None
    in_stock = True if isinstance(availability, str) and ("InStock" in availability or "LimitedAvailability" in availability) else False if isinstance(availability, str) and ("OutOfStock" in availability or "SoldOut" in availability) else None
    item_match = re.search(r"/(?:item/)?(\d+)(?:\.html)?", url)
    return {
        "source": "aliexpress", "source_url": url,
        "source_product_id": item_match.group(1) if item_match else None,
        "title": title,
        "title_source": "shared_text" if fallback_title and title == _clean_title(fallback_title) else "page",
        "cost_price": cost, "shipping_cost": shipping_cost, "shipping_currency": shipping_currency,
        "currency": (offers.get("priceCurrency") if isinstance(offers, dict) else None) or parser.meta.get("product:price:currency") or parser.meta.get("og:price:currency"),
        "images": list(dict.fromkeys(x for x in images if isinstance(x, str) and x.startswith(("https://", "http://")))),
        "variants": variants, "availability": availability, "in_stock": in_stock, "stock_quantity": stock_quantity,
        "description": product.get("description") or parser.meta.get("og:description") or parser.meta.get("description"),
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "completeness": {"has_price": cost is not None, "has_images": bool(images), "has_variants": bool(variants),
                         "has_availability": bool(availability), "has_shipping": shipping_cost is not None,
                         "has_stock_quantity": stock_quantity is not None,
                         "title_from_shared_text": bool(fallback_title and title == _clean_title(fallback_title))}
    }


def collect_product(reference: str) -> dict:
    """Read public product metadata; never bypass captcha or anti-bot controls."""
    url, fallback_title = sanitize_input(reference)
    headers = {
        "User-Agent": os.getenv("NUVEMSHOP_USER_AGENT", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.aliexpress.com/",
        "Upgrade-Insecure-Requests": "1"
    }
    try:
        with httpx.Client(timeout=httpx.Timeout(30.0, connect=12.0), follow_redirects=True, headers=headers) as client:
            response = client.get(url)
            if response.status_code in (401, 403, 429):
                if not fallback_title:
                    raise RuntimeError(f"AliExpress limitou a consulta (HTTP {response.status_code}). Cole o texto completo de Compartilhar.")
                parser = ProductParser()
                result = normalize_product(url, parser, fallback_title)
                result["collection_warning"] = f"AliExpress limitou a consulta (HTTP {response.status_code}); preço, imagem e estoque não foram confirmados."
                return result
            response.raise_for_status()
    except httpx.HTTPError as exc:
        if not fallback_title:
            raise RuntimeError("Não foi possível acessar o link. Tente colar o texto completo de Compartilhar.") from exc
        result = normalize_product(url, ProductParser(), fallback_title)
        result["collection_warning"] = "Página inacessível; título recuperado do texto compartilhado. Demais dados precisam de revisão."
        return result

    final = urlparse(str(response.url))
    host = (final.hostname or "").lower()
    if not (host == "aliexpress.com" or host.endswith(".aliexpress.com")):
        raise ValueError("O link curto redirecionou para um domínio externo não autorizado.")
    path = final.path
    item_match = re.search(r"/(?:item/)?(\d+)(?:\.html)?", path)
    if item_match:
        path = f"/item/{item_match.group(1)}.html"
    canonical = urlunparse(("https", final.netloc, path, "", "", ""))
    parser = ProductParser()
    parser.feed(response.text)
    result = normalize_product(canonical, parser, fallback_title)
    return result
