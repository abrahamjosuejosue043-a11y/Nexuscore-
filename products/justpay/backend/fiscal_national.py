"""National fiscal QR identification and conservative HTML item extraction.

This first-stage parser intentionally returns no items unless a row contains
all core monetary/quantity fields. State-specific connectors can be added
without changing the normalized contract.
"""
from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import parse_qs, urlparse
import re

UF_BY_CODE = {
    "11":"RO","12":"AC","13":"AM","14":"RR","15":"PA","16":"AP","17":"TO",
    "21":"MA","22":"PI","23":"CE","24":"RN","25":"PB","26":"PE","27":"AL",
    "28":"SE","29":"BA","31":"MG","32":"ES","33":"RJ","35":"SP","41":"PR",
    "42":"SC","43":"RS","50":"MS","51":"MT","52":"GO","53":"DF",
}

def is_official_fiscal_host(host: str) -> bool:
    labels = (host or "").lower().strip(".").split(".")
    return len(labels) >= 3 and labels[-2:] == ["gov", "br"] and any(
        label in {"fazenda", "sefaz", "nfce", "nfe"} for label in labels[:-2]
    )


def is_valid_access_key(value: str) -> bool:
    if not re.fullmatch(r"\d{44}", value or ""):
        return False
    weights = (2, 3, 4, 5, 6, 7, 8, 9)
    total = sum(int(digit) * weights[index % 8] for index, digit in enumerate(reversed(value[:43])))
    remainder = total % 11
    check_digit = 0 if remainder < 2 else 11 - remainder
    return check_digit == int(value[43])


def identify_fiscal_qr(raw: str) -> dict:
    value = (raw or "").strip()
    parsed = urlparse(value)
    query = parse_qs(parsed.query)
    candidates = [value]
    for key in ("p", "chNFe", "chave", "key"):
        candidates.extend(query.get(key, []))
    key = None
    for candidate in candidates:
        match = re.search(r"(?<!\d)(\d{44})(?!\d)", candidate)
        if match:
            key = match.group(1)
            break
    if not key:
        return {"access_key": None, "uf": None, "model": None, "document_type": None}
    uf = UF_BY_CODE.get(key[:2])
    model = key[20:22]
    doc_type = "NFC-e" if model == "65" else ("SAT/CF-e" if model == "59" else "desconhecido")
    return {"access_key": key, "uf": uf, "model": model, "document_type": doc_type}

class _Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.row, self.cell, self.in_cell = [], [], [], False
    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell, self.in_cell = [], True
    def handle_data(self, data):
        if self.in_cell:
            self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.in_cell:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell, self.in_cell = [], False
        elif tag == "tr" and self.row:
            self.rows.append(self.row)
            self.row = []

def _money(value: str):
    raw = re.sub(r"[^0-9,.-]", "", value or "").strip()
    if not raw:
        return None
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    try:
        number = float(raw)
        return round(number, 2) if number >= 0 else None
    except ValueError:
        return None

def _number(value: str):
    raw = re.sub(r"[^0-9,.-]", "", value or "").strip()
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    try:
        number = float(raw)
        return number if number > 0 else None
    except ValueError:
        return None

class _VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden_depth = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.hidden_depth += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.hidden_depth:
            self.hidden_depth -= 1
    def handle_data(self, data):
        if not self.hidden_depth and data.strip():
            self.parts.append(data.strip())

def extract_visible_text(html: str) -> str:
    parser = _VisibleText()
    parser.feed(html or "")
    return " ".join(parser.parts)


def extract_items_from_html(html: str) -> list[dict]:
    parser = _Rows()
    parser.feed(html or "")
    items = []
    for row in parser.rows:
        cells = [re.sub(r"\s+", " ", x).strip() for x in row if x.strip()]
        if len(cells) < 4:
            continue
        # Common fiscal table layout: description, quantity, unit, unit value, total.
        numeric = [(i, _money(v)) for i, v in enumerate(cells)]
        money_positions = [(i, n) for i, n in numeric if n is not None]
        if len(money_positions) < 2:
            continue
        desc_index = next((i for i, v in enumerate(cells) if len(v) >= 3 and not re.fullmatch(r"[0-9.,/ -]+", v)), None)
        if desc_index is None:
            continue
        desc = cells[desc_index][:160]
        qty_candidates = [(i, _number(v)) for i, v in enumerate(cells) if i > desc_index]
        qty_candidates = [(i, n) for i, n in qty_candidates if n is not None]
        if not qty_candidates:
            continue
        qty_index, quantity = qty_candidates[0]
        unit = cells[qty_index + 1][:20] if qty_index + 1 < len(cells) else "un"
        later_money = [(i, n) for i, n in money_positions if i > qty_index]
        if len(later_money) < 2:
            continue
        unit_price, line_total = later_money[-2][1], later_money[-1][1]
        if quantity <= 0 or unit_price is None or line_total is None:
            continue
        if abs(round(quantity * unit_price, 2) - line_total) > 0.02:
            continue
        items.append({
            "descricao": desc, "codigo_ean": None, "quantidade": quantity,
            "unidade": unit or "un", "valor_unitario": unit_price,
            "valor_total": line_total,
        })
    # De-duplicate exact repeated rows without merging distinct purchase lines.
    unique, seen = [], set()
    for item in items:
        signature = (item["descricao"].casefold(), item["quantidade"], item["valor_unitario"], item["valor_total"])
        if signature not in seen:
            seen.add(signature)
            unique.append(item)
    return unique[:100]
