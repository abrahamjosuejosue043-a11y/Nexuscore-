from __future__ import annotations
import json, os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = Path(os.getenv("DROPSHIPPING_STORES_FILE", ROOT / "config" / "stores.json"))

class SettingsError(RuntimeError):
    pass

def load_stores() -> dict[str, dict[str, Any]]:
    try:
        payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        stores = payload.get("stores", {})
        if not isinstance(stores, dict):
            raise ValueError("'stores' precisa ser um objeto")
        for slug, cfg in stores.items():
            if not cfg.get("supplier") or not 0 <= float(cfg.get("pix_discount_rate", 0)) < 1:
                raise ValueError(f"Configuração inválida para a loja {slug}")
            cfg.setdefault("enabled", True)
        return stores
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        raise SettingsError(f"Não foi possível carregar {CONFIG_PATH}: {exc}") from exc

def get_store(slug: str) -> dict[str, Any]:
    stores = load_stores()
    cfg = stores.get(slug)
    if not cfg or not cfg.get("enabled", True):
        raise SettingsError(f"Loja inexistente ou desativada: {slug}")
    result = dict(cfg)
    result["nuvemshop_store_id"] = os.getenv(cfg.get("nuvemshop_store_id_env", "")) or None
    result["nuvemshop_token"] = os.getenv(cfg.get("nuvemshop_token_env", "")) or None
    return result
