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
                        pass
            self._script_type, self._parts = "", []
        elif tag == "title":
            self._title = False
        elif tag == "h1":
            self._h1 = False


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _parse_script_json(raw: str):
    raw = raw.strip()
    candidates = [raw]
    for marker in ("window.runParams", "runParams", "data:"):
        pos = raw.find(marker)
        if pos >= 0:
            start = raw.find("{", pos)
            if start >= 0:
                depth, quoted, escaped = 0, False, False
                for i in range(start, len(raw)):
                    ch = raw[i]
                    if quoted:
                        if escaped:
                            escaped = False
                        elif ch == "\\":
                            escaped = True
                        elif ch == '"':
                            quoted = False
                    else:
                        if ch == '"':
                            quoted = True
                        elif ch == "{":
                            depth += 1
                        elif ch == "}":
                            depth -= 1
                            if depth == 0:
                                candidates.append(raw[start:i + 1])
                                break
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, (dict, list)):
                yield parsed
        except (json.JSONDecodeError, TypeError):
            continue


def _all_json(parser: ProductParser):
    for item in parser.json_ld:
        yield item
    for raw in parser.scripts:
        yield from _parse_script_json(raw)


def _first_value(nodes, keys):
    wanted = {key.lower() for key in keys}
    for node in nodes:
        for key, value in node.items():
            if key.lower() in wanted and value not in (None, "", [], {}):
                yield value


def _money(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    text = re.sub(r"(?i)^(R\$|US\$|USD|BRL|EUR|€|\$)\s*", "", text)
    text = re.sub(r"\s*(BRL|USD|EUR)$", "", text, flags=re.I)
    text = re.sub(r"[^\d,.\-]", "", text)
    if not text:
        return None
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        tail = text.rsplit(",", 1)[-1]
        text = text.replace(",", ".") if len(tail) in (1, 2) else text.replace(",", "")
    try:
        number = float(text)
        return number if number > 0 else None
    except ValueError:
        return None


def _currency(value, text=""):
    value = str(value or "").upper()
    if "BRL" in value or "R$" in value or "BRL" in text.upper() or "R$" in text.upper():
        return "BRL"
    if "USD" in value or "US$" in value or "US$" in text.upper():
        return "USD"
    if "EUR" in value or "€" in value or "EUR" in text.upper():
        return "EUR"
    if value in ("BR", "BRA"):
        return "BRL"
    return None


def _clean_title(value):
    if not value:
        return None
    value = re.sub(r"\s+", " ", str(value)).strip()
    value = re.sub(r"\s*[|–-]\s*AliExpress.*$", "", value, flags=re.I).strip()
    return value or None


def _clean_image(value):
    if not isinstance(value, str):
        return None
    value = value.strip().replace("\\/", "/")
    if value.startswith("//"):
        value = "https:" + value
    if not value.startswith("https://"):
        return None
    value = re.sub(r"_(\d+)x(\d+)(?:q\d+)?(?=\.(?:jpg|jpeg|png|webp)$)", "", value, flags=re.I)
    value = re.sub(r"\.(jpg|jpeg|png|webp)_\d+x\d+(?:q\d+)?$", r".\1", value, flags=re.I)
    value = re.sub(r"_(\d+)x(\d+)(?:q\d+)?(?=\.(?:jpg|jpeg|png|webp)_)", "", value, flags=re.I)
    return value


def _description_html(value):
    if not value:
        return ""
    value = str(value).strip()
    if re.search(r"<(p|div|ul|ol|li|br|h[1-6])\b", value, re.I):
        value = re.sub(r"<script\b[^>]*>.*?</script>", "", value, flags=re.I | re.S)
        value = re.sub(r"<style\b[^>]*>.*?</style>", "", value, flags=re.I | re.S)
        return value[:20000]
    escaped = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    paragraphs = [part.strip() for part in re.split(r"(?:\r?\n){1,}", escaped) if part.strip()]
    return "".join(f"<p>{part}</p>" for part in paragraphs)[:20000]


def normalize_product(url: str, parser: ProductParser, fallback_title: str | None = None) -> dict:
    roots = list(_all_json(parser))
    nodes = [node for root in roots for node in _walk(root)]
    product_nodes = [n for n in nodes if isinstance(n, dict)]
    product_jsonld = next((n for n in product_nodes if n.get("@type") == "Product" or "Product" in (n.get("@type") or [])), {})
    title_module = next((n.get("titleModule") for n in product_nodes if isinstance(n.get("titleModule"), dict)), {})
    price_module = next((n.get("priceModule") for n in product_nodes if isinstance(n.get("priceModule"), dict)), {})
    image_module = next((n.get("imageModule") for n in product_nodes if isinstance(n.get("imageModule"), dict)), {})
    description_module = next((n.get("descriptionModule") for n in product_nodes if isinstance(n.get("descriptionModule"), dict)), {})
    sku_module = next((n.get("skuModule") for n in product_nodes if isinstance(n.get("skuModule"), dict)), {})

    # Prefer actual product title fields; avoid category/SEO text from generic title tags.
    title_candidates = [
        title_module.get("subject"), title_module.get("title"),
        product_jsonld.get("name"), parser.meta.get("og:title"),
        parser.meta.get("twitter:title"), " ".join(parser.h1_parts),
        " ".join(parser.title_parts), fallback_title,
    ]
    title = next((_clean_title(v) for v in title_candidates if _clean_title(v)), None)
    if not title:
        raise ValueError("Título não identificado. Cole o texto completo copiado em Compartilhar no aplicativo AliExpress.")

    price_candidates = []
    for key in ("minActivityAmount", "minAmount", "activityAmount", "amount", "salePrice", "originalPrice"):
        value = price_module.get(key)
        if isinstance(value, dict):
            price_candidates.extend([value.get("value"), value.get("formatedAmount"), value.get("formattedAmount")])
        else:
            price_candidates.append(value)
    for key in ("minActivityAmount", "minAmount", "formatedActivityPrice", "formattedActivityPrice", "activityPrice"):
        price_candidates.extend(_first_value(product_nodes, [key]))
    offers = product_jsonld.get("offers") or {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}
    if isinstance(offers, dict):
        price_candidates.append(offers.get("price"))
    price_candidates.extend([parser.meta.get("product:price:amount"), parser.meta.get("og:price:amount")])
    cost = next((_money(v) for v in price_candidates if _money(v) is not None), None)

    currency_hints = [
        price_module.get("currencyCode"), price_module.get("currency"),
        offers.get("priceCurrency") if isinstance(offers, dict) else None,
        parser.meta.get("product:price:currency"), parser.meta.get("og:price:currency"),
    ]
    price_text = " ".join(str(v) for v in price_candidates if v is not None)
    currency = next((_currency(v, price_text) for v in currency_hints if _currency(v, price_text)), None)
    if currency is None and cost is not None:
        currency = _currency(None, price_text) or "BRL"  # Request is pinned to BRL region/currency cookie.

    image_values = []
    gallery = image_module.get("imagePathList") or []
    if isinstance(gallery, str):
        gallery = re.split(r"[,;]", gallery)
    image_values.extend(gallery if isinstance(gallery, list) else [])
    single_image = image_module.get("imagePath")
    if isinstance(single_image, list):
        image_values.extend(single_image)
    elif single_image:
        image_values.append(single_image)
    image_values.extend(product_jsonld.get("image") if isinstance(product_jsonld.get("image"), list) else [product_jsonld.get("image")])
    image_values.extend([parser.meta.get("og:image"), parser.meta.get("twitter:image")])
    for value in _first_value(product_nodes, ["imagePathList"]):
        if isinstance(value, list):
            image_values.extend(value)
    images = list(dict.fromkeys(x for x in (_clean_image(v) for v in image_values) if x))

    description = (
        description_module.get("description") or description_module.get("detail") or
        product_jsonld.get("description") or parser.meta.get("og:description") or
        parser.meta.get("description") or ""
    )
    if isinstance(description, dict):
        description = description.get("content") or description.get("description") or json.dumps(description, ensure_ascii=False)
    if isinstance(description, list):
        description = "\\n".join(str(x) for x in description)
    for match in re.findall(r"https?://[^\\s\\\"'<>]+\\.(?:jpg|jpeg|png|webp)(?:\\?[^\\s\\\"'<>]*)?", str(description), flags=re.I):
        image_values.append(match)
    if not description:
        for value in _first_value(product_nodes, ["description", "detail"]):
            if isinstance(value, str) and len(value) > 40:
                description = value
                break

    stock_values = list(_first_value(product_nodes, ["totalAvailQuantity", "availQuantity", "quantity", "stock"]))
    stock = next((_money(v) for v in stock_values if _money(v) is not None), None)
    availability = offers.get("availability") if isinstance(offers, dict) else None
    in_stock = None
    if isinstance(availability, str):
        if "InStock" in availability or "LimitedAvailability" in availability:
            in_stock = True
        elif "OutOfStock" in availability or "SoldOut" in availability:
            in_stock = False
    if stock is None and sku_module:
        sku_items = sku_module.get("skuPriceList") or sku_module.get("skuInfoList") or []
        quantities = [_money(x.get("skuVal", {}).get("availQuantity") if isinstance(x.get("skuVal"), dict) else x.get("availQuantity")) for x in sku_items if isinstance(x, dict)]
        quantities = [x for x in quantities if x is not None]
        if quantities:
            stock = sum(quantities)
    stock_quantity = int(stock) if stock is not None and stock >= 0 else None
    if stock_quantity is not None:
        in_stock = stock_quantity > 0

    item_match = re.search(r"/(?:item/)?(\d+)(?:\.html)?", url)
    return {
        "source": "aliexpress", "source_url": url,
        "source_product_id": item_match.group(1) if item_match else None,
        "title": title, "title_source": "shared_text" if fallback_title and title == _clean_title(fallback_title) else "page",
        "cost_price": cost, "currency": currency,
        "shipping_cost": None, "shipping_currency": currency,
        "images": images, "variants": [], "availability": availability,
        "in_stock": in_stock, "stock_quantity": stock_quantity,
        "description": _description_html(description or (title + "\\nProduto selecionado para o catálogo da Amara Lar. Confira as imagens e as informações do anúncio antes de publicar.")),
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "completeness": {"has_price": cost is not None, "has_images": bool(images),
                         "has_description": bool(description), "has_stock_quantity": stock_quantity is not None,
                         "has_currency": currency is not None,
                         "title_from_shared_text": bool(fallback_title and title == _clean_title(fallback_title))}
    }


def collect_product(reference: str) -> dict:
    """Read public AliExpress metadata; never bypass captcha or anti-bot controls."""
    url, fallback_title = sanitize_input(reference)
    headers = {
        "User-Agent": os.getenv("NUVEMSHOP_USER_AGENT", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.aliexpress.com/",
        "Upgrade-Insecure-Requests": "1",
    }
    cookies = {"aep_usuc_f": "site=bra&c_tp=BRL&region=BR&b_locale=pt_BR"}
    try:
        with httpx.Client(timeout=httpx.Timeout(35.0, connect=15.0), follow_redirects=True,
                          headers=headers, cookies=cookies) as client:
            response = client.get(url)
            if response.status_code in (401, 403, 429):
                if not fallback_title:
                    raise RuntimeError(f"AliExpress limitou a consulta (HTTP {response.status_code}). Cole o texto completo de Compartilhar.")
                result = normalize_product(url, ProductParser(), fallback_title)
                result["collection_warning"] = f"AliExpress limitou a consulta (HTTP {response.status_code}); preço, imagens e estoque precisam de revisão."
                return result
            response.raise_for_status()
    except httpx.HTTPError as exc:
        if not fallback_title:
            raise RuntimeError("Não foi possível acessar o link. Tente colar o texto completo de Compartilhar.") from exc
        result = normalize_product(url, ProductParser(), fallback_title)
        result["collection_warning"] = "Página inacessível; título recuperado do texto compartilhado. Preço, imagens e estoque precisam de revisão."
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
    return normalize_product(canonical, parser, fallback_title)
