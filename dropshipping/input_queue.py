from __future__ import annotations
import csv, io, os, logging
from pathlib import Path
import httpx
from .database import enqueue\nfrom .settings import get_store

log = logging.getLogger(__name__)

def _read_csv(text: str):
    for row in csv.DictReader(io.StringIO(text)):
        ref = (row.get("url") or row.get("link") or row.get("product_id") or row.get("id") or "").strip()
        store = (row.get("store_slug") or os.getenv("DEFAULT_STORE_SLUG", "amara-lar")).strip()
        if ref:
            yield store, ref

def ingest_inputs() -> dict:
    """Import rows from a Google Sheets CSV export and/or local CSV inbox."""
    sources = []
    sheet_url = os.getenv("GOOGLE_SHEETS_CSV_URL")
    if sheet_url:
        try:
            response = httpx.get(sheet_url, timeout=20, follow_redirects=True)
            response.raise_for_status()
            sources.append(("google_sheets", response.text))
        except httpx.HTTPError as exc:
            log.error("Falha ao ler Google Sheets: %s", exc)
    inbox = Path(os.getenv("INPUT_CSV_PATH", "dropshipping/config/input.csv"))
    if inbox.exists():
        try:
            sources.append(("local_csv", inbox.read_text(encoding="utf-8-sig")))
        except OSError as exc:
            log.error("Falha ao ler fila local %s: %s", inbox, exc)
    added = duplicates = invalid = 0
    for source, content in sources:
        for store, ref in _read_csv(content):
            try:
                store_config = get_store(store)\n                if enqueue(store, ref, "aliexpress", store_config.get("nuvemshop_store_id")):
                    added += 1
                else:
                    duplicates += 1
            except Exception:
                invalid += 1
                log.exception("Não foi possível enfileirar %s (%s)", ref, store)
    return {"added": added, "duplicates": duplicates, "invalid": invalid}
