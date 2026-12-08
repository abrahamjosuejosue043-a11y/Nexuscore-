from __future__ import annotations

import base64
import json
import logging
import os
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Literal

import httpx
from fastapi import APIRouter, File, Header, HTTPException, UploadFile
from pydantic import BaseModel, Field, ConfigDict

from ai_gateway import _verify_supabase_user, _enforce_rate_limit, assistant_reply

logger = logging.getLogger("justpay.receipts")
router = APIRouter(prefix="/api/v1/cupom", tags=["NFC-e"])

MONEY = Decimal("0.01")
ZERO = Decimal("0")
MAX_IMAGE_BYTES = 4 * 1024 * 1024
KEY_RE = re.compile(r"(?<!\d)(\d{44})(?!\d)")

def valid_access_key(key: str) -> bool:
    if not re.fullmatch(r"\d{44}", key):
        return False
    weights = (2, 3, 4, 5, 6, 7, 8, 9)
    total = sum(int(digit) * weights[index % 8] for index, digit in enumerate(reversed(key[:43])))
    check = 11 - (total % 11)
    expected = 0 if check >= 10 else check
    return expected == int(key[43])

def money(value: Decimal) -> Decimal:
    return value.quantize(MONEY)

def decimal_value(value: object, field: str) -> Decimal:
    try:
        result = Decimal(str(value).replace(",", "."))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Campo numérico inválido: {field}") from exc
    if not result.is_finite() or result < ZERO:
        raise ValueError(f"Campo numérico inválido: {field}")
    return result

class QRRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    texto_qr: str = Field(min_length=10, max_length=4096)

class ReceiptItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    numero_item: int = Field(ge=1)
    codigo: str | None = Field(default=None, max_length=80)
    descricao: str = Field(min_length=1, max_length=300)
    quantidade: Decimal = Field(gt=0, max_digits=16, decimal_places=6)
    unidade: str = Field(default="UN", min_length=1, max_length=10)
    preco_unitario_caixa: Decimal = Field(ge=0, max_digits=16, decimal_places=6)
    desconto_item: Decimal = Field(default=ZERO, ge=0, max_digits=16, decimal_places=6)
    preco_total_item: Decimal = Field(ge=0, max_digits=16, decimal_places=2)

class ReceiptSummary(BaseModel):
    quantidade_linhas_itens: int
    quantidade_total_unidades: Decimal
    valor_bruto_itens: Decimal
    desconto_total: Decimal
    valor_final_passado_caixa: Decimal

class NormalizedReceipt(BaseModel):
    model_config = ConfigDict(extra="ignore")
    sucesso: bool
    origem: Literal["sefaz_api", "foto_ocr"]
    chave_acesso: str | None = None
    resumo_caixa: ReceiptSummary
    itens: list[ReceiptItem]

class ExpectedItem(BaseModel):
    codigo: str | None = Field(default=None, max_length=80)
    descricao: str = Field(min_length=1, max_length=300)
    quantidade: Decimal = Field(gt=0, max_digits=16, decimal_places=6)
    unidade: str = Field(default="UN", max_length=10)
    preco_unitario_esperado: Decimal = Field(ge=0, max_digits=16, decimal_places=6)

class DivergenceRequest(BaseModel):
    cupom: NormalizedReceipt
    itens_esperados: list[ExpectedItem] = Field(max_length=500)
    tolerancia_preco: Decimal = Field(default=Decimal("0.02"), ge=0, le=1000)
    tolerancia_quantidade: Decimal = Field(default=Decimal("0.001"), ge=0, le=1000)

def normalize_item(raw: dict, index: int) -> ReceiptItem:
    quantity = decimal_value(raw.get("quantidade", raw.get("quantity", 1)), "quantidade")
    unit_price = decimal_value(raw.get("preco_unitario_caixa", raw.get("unit_price", raw.get("valor_unitario", 0))), "preco_unitario_caixa")
    discount = decimal_value(raw.get("desconto_item", raw.get("discount", 0)), "desconto_item")
    total_raw = raw.get("preco_total_item", raw.get("total", raw.get("valor_total")))
    total = money(decimal_value(total_raw, "preco_total_item")) if total_raw is not None else money(quantity * unit_price - discount)
    return ReceiptItem(
        numero_item=int(raw.get("numero_item", raw.get("item", index))),
        codigo=str(raw.get("codigo") or raw.get("cProd") or raw.get("ean") or "")[:80] or None,
        descricao=str(raw.get("descricao") or raw.get("xProd") or raw.get("description") or "").strip()[:300],
        quantidade=quantity,
        unidade=str(raw.get("unidade") or raw.get("uCom") or raw.get("unit") or "UN").strip().upper()[:10],
        preco_unitario_caixa=unit_price,
        desconto_item=discount,
        preco_total_item=total,
    )

def normalize_receipt(raw: dict, origin: Literal["sefaz_api", "foto_ocr"], key: str | None) -> NormalizedReceipt:
    raw_items = raw.get("itens") or raw.get("items") or []
    if not isinstance(raw_items, list) or not raw_items:
        raise HTTPException(status_code=422, detail="A leitura não retornou itens fiscais válidos.")
    try:
        items = [normalize_item(item, index) for index, item in enumerate(raw_items, 1) if isinstance(item, dict)]
        if not items:
            raise ValueError("empty")
        gross = sum((money(i.quantidade * i.preco_unitario_caixa) for i in items), ZERO)
        item_discounts = sum((money(i.desconto_item) for i in items), ZERO)
        summary_raw = raw.get("resumo_caixa") if isinstance(raw.get("resumo_caixa"), dict) else {}
        total_discount = decimal_value(summary_raw.get("desconto_total", raw.get("desconto_total", item_discounts)), "desconto_total")
        final_total_raw = summary_raw.get("valor_final_passado_caixa", raw.get("valor_final_passado_caixa", raw.get("total_pago", raw.get("total"))))
        if final_total_raw is None:
            final_total = money(gross - total_discount)
        else:
            final_total = money(decimal_value(final_total_raw, "valor_final_passado_caixa"))
        units = sum((i.quantidade for i in items), ZERO)
        return NormalizedReceipt(
            sucesso=True, origem=origin, chave_acesso=key,
            resumo_caixa=ReceiptSummary(
                quantidade_linhas_itens=len(items),
                quantidade_total_unidades=units,
                valor_bruto_itens=money(gross),
                desconto_total=money(total_discount),
                valor_final_passado_caixa=final_total,
            ),
            itens=items,
        )
    except (ValueError, TypeError, InvalidOperation) as exc:
        raise HTTPException(status_code=422, detail="Dados do cupom incompletos ou inválidos.") from exc

@router.post("/extrair-qr", response_model=NormalizedReceipt)
async def extrair_qr(payload: QRRequest, authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    _enforce_rate_limit(user_id)
    match = KEY_RE.search(payload.texto_qr)
    if not match:
        raise HTTPException(status_code=422, detail="Não foi encontrada uma chave NFC-e de 44 dígitos no QR Code.")
    key = match.group(1)
    if not valid_access_key(key):
        raise HTTPException(status_code=422, detail="Dígito verificador da chave NFC-e inválido.")
    provider_url = os.getenv("PROVEDOR_NFCE_URL", "").strip()
    provider_token = os.getenv("PROVEDOR_NFCE_TOKEN", "").strip()
    if not provider_url or not provider_token:
        raise HTTPException(status_code=503, detail="Consulta NFC-e intermediada ainda não configurada no servidor.")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(25.0, connect=8.0), follow_redirects=False) as client:
            response = await client.post(
                provider_url,
                headers={"Authorization": f"Bearer {provider_token}", "Accept": "application/json"},
                json={"chave_acesso": key, "texto_qr": payload.texto_qr},
            )
    except httpx.HTTPError as exc:
        logger.warning("Provider NFC-e indisponível (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail="Serviço de consulta fiscal temporariamente indisponível.") from exc
    if response.status_code in (401, 403, 404, 429, 503):
        raise HTTPException(status_code=502, detail="O provedor não conseguiu consultar esta NFC-e.")
    if response.status_code < 200 or response.status_code >= 300:
        raise HTTPException(status_code=502, detail="Falha na consulta intermediada da NFC-e.")
    try:
        data = response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="O provedor retornou uma resposta inválida.") from exc
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        data = data["data"]
    if not isinstance(data, dict):
        raise HTTPException(status_code=502, detail="Formato de resposta fiscal não reconhecido.")
    return normalize_receipt(data, "sefaz_api", key)

@router.post("/extrair-foto", response_model=NormalizedReceipt)
async def extrair_foto(file: UploadFile = File(...), authorization: str | None = Header(default=None)):
    # assistant_reply validates the Supabase session and applies the rate limit.
    # Do not repeat those checks here: doing so would consume two rate-limit slots per photo.
    mime = (file.content_type or "").lower()
    if mime not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(status_code=415, detail="Envie uma imagem JPEG, PNG ou WEBP.")
    raw = await file.read(MAX_IMAGE_BYTES + 1)
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="A foto do cupom deve ter no máximo 4 MB.")
    signatures = {
        "image/jpeg": raw.startswith(b"\xff\xd8\xff"),
        "image/png": raw.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP",
    }
    if not signatures.get(mime, False):
        raise HTTPException(status_code=415, detail="O conteúdo do arquivo não corresponde ao formato informado.")
    encoded = base64.b64encode(raw).decode("ascii")
    prompt = (
        "Extraia exclusivamente dados visíveis deste cupom fiscal brasileiro NFC-e. "
        "Responda somente JSON válido, sem markdown, no formato: "
        '{"itens":[{"numero_item":1,"codigo":null,"descricao":"...","quantidade":1.000,"unidade":"UN","preco_unitario_caixa":0.00,"desconto_item":0.00,"preco_total_item":0.00}],"resumo_caixa":{"desconto_total":0.00,"valor_final_passado_caixa":0.00}}. '
        "Preserve quantidades decimais (inclusive kg) sem arredondar. Não invente texto ilegível; "
        "se não conseguir ler algum campo, não crie o item. Desconto geral não deve ser confundido com desconto por item."
    )
    try:
        result = await assistant_reply(
            message=prompt, images=[f"data:{mime};base64,{encoded}"],
            task="receipt_ocr", authorization=authorization,
        )
        answer = result.get("answer", "")
        cleaned = re.sub(r"^\s*```(?:json)?|\s*```\s*$", "", answer.strip(), flags=re.I)
        parsed = json.loads(cleaned)
        if not isinstance(parsed, dict):
            raise ValueError("not object")
        return normalize_receipt(parsed, "foto_ocr", None)
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("OCR NFC-e falhou (%s)", type(exc).__name__)
        raise HTTPException(status_code=422, detail="Não foi possível extrair itens legíveis da foto. Tente uma imagem mais nítida.") from exc

def fold(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.casefold())
    return "".join(ch for ch in text if not unicodedata.combining(ch)).strip()

def same_product(actual: ReceiptItem, expected: ExpectedItem) -> bool:
    if actual.codigo and expected.codigo and actual.codigo.strip() == expected.codigo.strip():
        return True
    return fold(actual.descricao) == fold(expected.descricao)

@router.post("/detectar-divergencias")
async def detectar_divergencias(payload: DivergenceRequest, authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    _enforce_rate_limit(user_id)
    actual = list(payload.cupom.itens)
    expected = list(payload.itens_esperados)
    used: set[int] = set()
    divergences: list[dict] = []
    for exp in expected:
        candidates = [(idx, item) for idx, item in enumerate(actual) if idx not in used and same_product(item, exp)]
        if not candidates:
            divergences.append({"tipo": "ITEM_FALTANDO_NO_CUPOM", "descricao": exp.descricao, "quantidade_esperada": str(exp.quantidade)})
            continue
        idx, item = candidates[0]
        used.add(idx)
        if abs(item.quantidade - exp.quantidade) > payload.tolerancia_quantidade:
            divergences.append({"tipo": "QUANTIDADE_DIVERGENTE", "descricao": item.descricao, "quantidade_esperada": str(exp.quantidade), "quantidade_cupom": str(item.quantidade), "unidade": item.unidade})
        if abs(item.preco_unitario_caixa - exp.preco_unitario_esperado) > payload.tolerancia_preco:
            divergences.append({"tipo": "PRECO_UNITARIO_DIVERGENTE", "descricao": item.descricao, "preco_esperado": str(exp.preco_unitario_esperado), "preco_unitario_caixa": str(item.preco_unitario_caixa)})
    for idx, item in enumerate(actual):
        if idx not in used:
            divergences.append({"tipo": "ITEM_A_MAIS_NO_CUPOM", "descricao": item.descricao, "codigo": item.codigo, "quantidade": str(item.quantidade)})
    return {
        "ha_divergencia": bool(divergences),
        "total_divergencias": len(divergences),
        "resumo_caixa": payload.cupom.resumo_caixa.model_dump(mode="json"),
        "divergencias": divergences,
    }
