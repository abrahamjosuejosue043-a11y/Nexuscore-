from __future__ import annotations
import json, logging, re
from html.parser import HTMLParser
from urllib.parse import urlparse
import httpx

log = logging.getLogger(__name__)

class ProductParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.meta = {}; self.json_ld = []; self._jsonld = False; self._parts = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag.lower() == "meta" and attrs.get("property") or (tag.lower() == "meta" and attrs.get("name")):
            key = attrs.get("property") or attrs.get("name")
            self.meta[key.lower()] = attrs.get("content", "")
        if tag.lower() == "script" and attrs.get("type", "").lower() == "application/ld+json":
            self._jsonld = True; self._parts = []
    def handle_data(self, data):
        if self._jsonld: self._parts.append(data)
    def handle_endtag(self, tag):
        if tag.lower() == "script" and self._jsonld:
            raw = "".join(self._parts).strip(); self._jsonld = False
            if raw:
                try: self.json_ld.append(json.loads(raw))
                except json.JSONDecodeError: log.warning("JSON-LD inválido ignorado")

def _walk_product(nodes):
    if isinstance(nodes, list):
        for node in nodes:
            found = _walk_product(node)
            if found: return found
    elif isinstance(nodes, dict):
        typ = nodes.get("@type", [])
        if typ == "Product" or (isinstance(typ, list) and "Product" in typ): return nodes
        graph = nodes.get("@graph")
        if graph: return _walk_product(graph)
    return None

def _price(value):
    try: return float(str(value).replace(",", "."))
    except (ValueError, TypeError): return None

def normalize_product(url: str, parser: ProductParser) -> dict:
    product = next((_walk_product(x) for x in parser.json_ld if _walk_product(x)), {})
    offers = product.get("offers") or {}
    if isinstance(offers, list): offers = offers[0] if offers else {}
    images = product.get("image") or []
    if isinstance(images, str): images = [images]
    variants = []
    for offer in (product.get("offers") if isinstance(product.get("offers"), list) else [offers]):
        if isinstance(offer, dict):
            variants.append({"sku": offer.get("sku"), "price": _price(offer.get("price")), "currency": offer.get("priceCurrency"), "availability": offer.get("availability")})
    title = product.get("name") or parser.meta.get("og:title") or parser.meta.get("twitter:title")
    if not title: raise ValueError("Título do produto não encontrado na página")
    cost = _price(offers.get("price")) if isinstance(offers, dict) else None
    if cost is None: cost = _price(parser.meta.get("product:price:amount") or parser.meta.get("og:price:amount"))
    shipping_cost = None
    shipping_currency = None
    shipping = offers.get("shippingDetails") if isinstance(offers, dict) else None
    if isinstance(shipping, list): shipping = shipping[0] if shipping else None
    if isinstance(shipping, dict):
        rate = shipping.get("shippingRate") or {}
        if isinstance(rate, dict):
            shipping_cost = _price(rate.get("value"))
            shipping_currency = rate.get("currency") or offers.get("priceCurrency")
    inventory = (offers.get("inventoryLevel") if isinstance(offers, dict) else None) or product.get("inventoryLevel")
    stock_quantity = None
    if isinstance(inventory, dict):
        stock_quantity = _price(inventory.get("value"))
        stock_quantity = int(stock_quantity) if stock_quantity is not None and stock_quantity >= 0 else None
    availability = offers.get("availability") if isinstance(offers, dict) else None
    in_stock = None
    if isinstance(availability, str):
        if "InStock" in availability or "LimitedAvailability" in availability: in_stock = True
        elif "OutOfStock" in availability or "SoldOut" in availability: in_stock = False
    return {
      "source": "aliexpress", "source_url": url,
      "source_product_id": (re.search(r"/item/(\d+)", url) or re.search(r"/(\d+)\.html", url)).group(1) if (re.search(r"/item/(\d+)", url) or re.search(r"/(\d+)\.html", url)) else None,
      "title": title, "cost_price": cost, "shipping_cost": shipping_cost, "shipping_currency": shipping_currency,
      "currency": (offers.get("priceCurrency") if isinstance(offers, dict) else None) or parser.meta.get("product:price:currency") or "USD",
      "images": list(dict.fromkeys([x for x in images if isinstance(x, str)])),
      "variants": variants, "availability": availability, "in_stock": in_stock, "stock_quantity": stock_quantity,
      "description": product.get("description") or parser.meta.get("og:description"),
      "collected_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
      "completeness": {"has_price": cost is not None, "has_images": bool(images), "has_variants": bool(variants), "has_availability": bool(availability), "has_shipping": shipping_cost is not None, "has_stock_quantity": stock_quantity is not None}
    }

def collect_product(reference: str) -> dict:
    """Fetch a public product page without bypassing access controls or anti-bot checks."""
    ref = reference.strip()
    if ref.isdigit():
        template = __import__("os").getenv("ALIEXPRESS_PRODUCT_URL_TEMPLATE", "https://www.aliexpress.com/item/{product_id}.html")
        url = template.format(product_id=ref)
    else:
        url = ref
    parsed = urlparse(url)
    if parsed.scheme != "https" or not ((parsed.hostname or "") == "aliexpress.com" or (parsed.hostname or "").endswith(".aliexpress.com")):
        raise ValueError("Informe um ID ou URL HTTPS de produto do domínio aliexpress.com")
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ProductCatalogCollector/1.0)", "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"}
    with httpx.Client(timeout=25, follow_redirects=True, headers=headers) as client:
        response = client.get(url)
        if response.status_code in (401,403,429): raise RuntimeError(f"AliExpress bloqueou/limitou a consulta (HTTP {response.status_code}); usar API autorizada ou revisar manualmente")
        response.raise_for_status()
    final_host = (urlparse(str(response.url)).hostname or "").lower()
    if not (final_host == "aliexpress.com" or final_host.endswith(".aliexpress.com")):
        raise ValueError("O link curto redirecionou para um domínio externo não autorizado")
    parser = ProductParser(); parser.feed(response.text)
    result = normalize_product(str(response.url), parser)
    if not result["title"]:
        raise ValueError("A página não forneceu dados estruturados suficientes")
    return result
