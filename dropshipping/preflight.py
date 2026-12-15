from __future__ import annotations

import csv
import os
from pathlib import Path

from .settings import get_store, SettingsError
from . import database


def check(store_slug: str = "amara-lar") -> tuple[bool, list[str], list[str]]:
    """Run safe local preflight checks. Never prints credential values."""
    ok: list[str] = []
    errors: list[str] = []
    try:
        database.init_db()
        with database.connection() as conn:
            conn.execute("SELECT 1").fetchone()
        if os.getenv("DROPSHIPPING_DATABASE_URL"):
            ok.append("PostgreSQL de DROPSHIPPING_DATABASE_URL conectado; tabelas/migrações verificadas")
        else:
            ok.append("Banco local SQLite conectado; DROPSHIPPING_DATABASE_URL ausente (não é validação do banco de produção)")
    except Exception as exc:
        errors.append(f"Banco/migrações: conexão ou migração falhou ({type(exc).__name__}); confira DROPSHIPPING_DATABASE_URL ou DROPSHIPPING_SQLITE_PATH. Detalhes de conexão foram ocultados.")

    try:
        store = get_store(store_slug)
        store_id = store.get("nuvemshop_store_id")
        token = store.get("nuvemshop_token")
        if not store_id:
            errors.append("Credencial ausente: NUVEMSHOP_AMARA_LAR_STORE_ID")
        elif not str(store_id).isdigit():
            errors.append("NUVEMSHOP_AMARA_LAR_STORE_ID deve conter o identificador numérico da loja")
        else:
            ok.append("Identificador da loja presente e em formato válido")
        if not token:
            errors.append("Credencial ausente: NUVEMSHOP_AMARA_LAR_TOKEN")
        elif len(str(token).strip()) < 16:
            errors.append("NUVEMSHOP_AMARA_LAR_TOKEN presente, mas parece curto/inválido")
        else:
            ok.append("Token da loja presente (valor oculto)")
        if not os.getenv("NUVEMSHOP_USER_AGENT", "").strip():
            errors.append("Credencial ausente: NUVEMSHOP_USER_AGENT (nome do aplicativo e contato)")
        else:
            ok.append("User-Agent da integração presente (valor não exibido)")
        rates = store.get("exchange_rates", {})
        if not rates or any(float(v) <= 0 for v in rates.values()):
            errors.append("Câmbio: configure taxas positivas em dropshipping/config/stores.json ou ALIEXPRESS_AMARA_LAR_USD_BRL_RATE / EUR_BRL_RATE")
        else:
            ok.append("Taxas de câmbio configuradas: " + ", ".join(sorted(rates)))
        if store.get("supplier_shipping_brl") is None:
            errors.append("Frete fallback ausente: configure supplier_shipping_brl ou ALIEXPRESS_AMARA_LAR_SHIPPING_BRL")
        elif float(store["supplier_shipping_brl"]) < 0:
            errors.append("Frete fallback deve ser zero ou positivo")
        else:
            ok.append("Frete fallback explicitamente configurado")
        if store.get("publish_on_create") is not False:
            errors.append("Segurança: publish_on_create precisa ser false para Amara Lar")
        else:
            ok.append("Publicação automática desativada (rascunho obrigatório)")
    except (SettingsError, ValueError, TypeError) as exc:
        errors.append(f"Configuração da loja {store_slug}: {exc}")

    sheet = os.getenv("GOOGLE_SHEETS_CSV_URL")
    inbox = Path(os.getenv("INPUT_CSV_PATH", "dropshipping/config/input.csv"))
    if sheet:
        try:
            import httpx
            response = httpx.get(sheet, timeout=15, follow_redirects=True)
            response.raise_for_status()
            if not response.text.strip():
                raise ValueError("arquivo vazio")
            ok.append("Google Sheets: leitura HTTP concluída")
        except Exception as exc:
            errors.append(f"Fila Google Sheets: falha de leitura ({type(exc).__name__}); confira GOOGLE_SHEETS_CSV_URL")
    elif inbox.is_file() and os.access(inbox, os.R_OK):
        try:
            with inbox.open(encoding="utf-8-sig", newline="") as stream:
                next(csv.reader(stream), None)
            ok.append(f"Fila CSV legível: {inbox}")
        except Exception as exc:
            errors.append(f"Fila CSV não pôde ser lida: {inbox} ({type(exc).__name__})")
    else:
        errors.append(f"Fila de entrada indisponível: configure INPUT_CSV_PATH legível ou GOOGLE_SHEETS_CSV_URL")

    return not errors, ok, errors


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Diagnóstico prévio seguro do NexusCore Dropshipping")
    parser.add_argument("--store", default="amara-lar")
    args = parser.parse_args()
    passed, checks, errors = check(args.store)
    for item in checks:
        print(f"[OK] {item}")
    for item in errors:
        print(f"[ERRO] {item}")
    print(f"PREflight: {'APROVADO' if passed else 'BLOQUEADO'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
