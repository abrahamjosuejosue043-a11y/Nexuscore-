"""Authenticated Gemini/Groq gateway. Never logs prompts, images, or credentials."""
from __future__ import annotations

import asyncio
import base64
import logging
import os
import re
import time
from collections import defaultdict, deque
from typing import Optional

import httpx
from fastapi import HTTPException

logger = logging.getLogger("justpay.ai")
_IMAGE_RE = re.compile(r"^data:(image/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$")
_RATE: dict[str, deque[float]] = defaultdict(deque)
_RATE_LIMIT = 15
_RATE_WINDOW = 60.0

def _secret(name: str) -> str:
    return os.getenv(name, "").strip().strip('"').strip("'")

async def _verify_supabase_user(authorization: Optional[str]) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Autenticação necessária.")
    token = authorization.split(" ", 1)[1].strip()
    base = _secret("SUPABASE_URL").rstrip("/")
    anon = _secret("SUPABASE_ANON_KEY")
    if not base or not anon:
        raise HTTPException(status_code=503, detail="Autenticação ainda não configurada.")
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                f"{base}/auth/v1/user",
                headers={"apikey": anon, "Authorization": f"Bearer {token}"},
            )
    except httpx.HTTPError as exc:
        logger.warning("Supabase Auth indisponível (%s).", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Autenticação temporariamente indisponível.") from exc
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Sessão inválida ou expirada.")
    try:
        user_id = str(response.json().get("id") or "")
    except ValueError:
        user_id = ""
    if not user_id:
        raise HTTPException(status_code=401, detail="Não foi possível validar a sessão.")
    return user_id

def _enforce_rate_limit(user_id: str) -> None:
    now = time.monotonic()
    events = _RATE[user_id]
    while events and events[0] <= now - _RATE_WINDOW:
        events.popleft()
    if len(events) >= _RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Limite temporário atingido. Aguarde um minuto.")
    events.append(now)
    if len(_RATE) > 10000:
        for key in list(_RATE):
            if not _RATE[key] or _RATE[key][-1] <= now - _RATE_WINDOW:
                _RATE.pop(key, None)

def _decode_images(images: list[str]) -> list[tuple[str, str]]:
    decoded: list[tuple[str, str]] = []
    total = 0
    for value in images:
        match = _IMAGE_RE.fullmatch(value.strip())
        if not match:
            raise HTTPException(status_code=422, detail="Imagem inválida. Use JPEG, PNG ou WebP em data URL.")
        mime, encoded = match.groups()
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise HTTPException(status_code=422, detail="Conteúdo de imagem inválido.") from exc
        if len(raw) > 4_000_000:
            raise HTTPException(status_code=413, detail="Cada imagem deve ter no máximo 4 MB.")
        total += len(raw)
        decoded.append((mime, encoded))
    if total > 6_000_000:
        raise HTTPException(status_code=413, detail="O conjunto de imagens excede 6 MB.")
    return decoded

async def _call_gemini(message: str, images: list[tuple[str, str]]) -> tuple[str, str]:
    key = _secret("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Gemini indisponível")
    model = _secret("GEMINI_CHAT_MODEL") or "gemini-2.5-flash"
    parts: list[dict] = [{"text": message}]
    for mime, encoded in images:
        parts.append({"inline_data": {"mime_type": mime, "data": encoded}})
    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"maxOutputTokens": 2048, "temperature": 0.35},
    }
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                json=body,
            )
    except httpx.HTTPError as exc:
        raise RuntimeError("Gemini indisponível") from exc
    if response.status_code != 200:
        # Try the alternate provider for invalid model, quota, or credential failures;
        # never return the provider's raw error body to the consumer.
        raise RuntimeError(f"Gemini HTTP {response.status_code}")
    try:
        data = response.json()
        candidates = data.get("candidates") or []
        parts = (candidates[0].get("content") or {}).get("parts") or []
        answer = "\n".join(
            str(p.get("text", "")) for p in parts
            if isinstance(p, dict) and p.get("text") and not p.get("thought")
        ).strip()
    except (ValueError, IndexError, AttributeError, TypeError) as exc:
        raise RuntimeError("Resposta Gemini inválida") from exc
    if not answer:
        raise RuntimeError("Resposta Gemini vazia")
    return answer, str(data.get("modelVersion") or model)

async def _call_groq(message: str, images: list[tuple[str, str]]) -> tuple[str, str]:
    key = _secret("GROQ_API_KEY")
    if not key:
        raise RuntimeError("Groq indisponível")
    text_model = _secret("GROQ_MODEL") or "openai/gpt-oss-120b"
    vision_model = _secret("GROQ_VISION_MODEL") or text_model
    model = vision_model if images else text_model
    content: object = message
    if images:
        content = [{"type": "text", "text": message}] + [
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}}
            for mime, encoded in images
        ]
    body = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "max_completion_tokens": 2048,
        "temperature": 0.35,
    }
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json=body,
            )
    except httpx.HTTPError as exc:
        raise RuntimeError("Groq indisponível") from exc
    if response.status_code != 200:
        raise RuntimeError(f"Groq HTTP {response.status_code}")
    try:
        data = response.json()
        answer = str(data["choices"][0]["message"]["content"] or "").strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Resposta Groq inválida") from exc
    if not answer:
        raise RuntimeError("Resposta Groq vazia")
    return answer, model

async def assistant_reply(message: str, images: list[str], task: str, authorization: Optional[str]):
    user_id = await _verify_supabase_user(authorization)
    _enforce_rate_limit(user_id)
    image_data = _decode_images(images)
    system_prompt = (
        "Você é o assistente de compras do JustPay, um aplicativo brasileiro que ajuda "
        "pessoas a planejar compras, respeitar orçamento e conferir preços. Responda em "
        "português claro, com valores em BRL quando aplicável. Não invente preços, "
        "disponibilidade, leitura de rótulos ou resultados fiscais. Diferencie estimativa "
        "de dado confirmado. Não dê aconselhamento financeiro de investimento. "
        "Ajude o usuário a economizar sem pressioná-lo a comprar."
    )
    prompt = f"{system_prompt}\n\nTarefa: {task}\nSolicitação do usuário: {message}"
    primary = (_secret("JUSTPAY_AI_PRIMARY") or "gemini").lower()
    providers = [("groq", _call_groq), ("gemini", _call_gemini)]
    if primary == "groq":
        providers.reverse()
    configured = [(name, fn) for name, fn in providers if _secret("GROQ_API_KEY" if name == "groq" else "GEMINI_API_KEY")]
    if not configured:
        raise HTTPException(status_code=503, detail="Nenhum provedor Gemini/Groq foi configurado no serviço JustPay.")
    started = time.perf_counter()
    last_error: Optional[Exception] = None
    for name, call in configured:
        try:
            answer, model = await call(prompt, image_data)
            return {
                "answer": answer,
                "provider": name,
                "model": model,
                "latency_ms": int((time.perf_counter() - started) * 1000),
            }
        except HTTPException:
            raise
        except Exception as exc:
            last_error = exc
            logger.warning("Falha no provedor %s (%s); avaliando fallback.", name, type(exc).__name__)
    logger.error("Todos os provedores de IA falharam (%s).", type(last_error).__name__ if last_error else "unknown")
    raise HTTPException(status_code=503, detail="A IA está temporariamente indisponível. Tente novamente.")


async def _verify_manager_owner(authorization: Optional[str]) -> str:
    """Validate the Supabase session and active Manager membership via RLS."""
    user_id = await _verify_supabase_user(authorization)
    token = authorization.split(" ", 1)[1].strip()  # validated above
    base = _secret("SUPABASE_URL").rstrip("/")
    anon = _secret("SUPABASE_ANON_KEY")
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                f"{base}/rest/v1/manager_memberships",
                params={"select": "role,active", "auth_user_id": f"eq.{user_id}", "active": "eq.true"},
                headers={"apikey": anon, "Authorization": f"Bearer {token}"},
            )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Não foi possível validar as permissões administrativas.") from exc
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Falha ao consultar a autorização administrativa.")
    try:
        rows = response.json()
    except ValueError as exc:
        raise HTTPException(status_code=503, detail="Resposta inválida ao validar permissões.") from exc
    if not isinstance(rows, list) or not any(
        row.get("active") is True and row.get("role") == "owner" for row in rows
    ):
        raise HTTPException(status_code=403, detail="Acesso restrito a proprietários ativos do JustPay Manager.")
    return user_id


async def manager_copilot_reply(message: str, authorization: Optional[str]):
    """Owner-only administrative copilot. It can advise but cannot execute mutations."""
    user_id = await _verify_manager_owner(authorization)
    _enforce_rate_limit(f"manager:{user_id}")
    system_prompt = (
        "Você é o JustPay Manager Copilot, um diretor de operações e consultor "
        "administrativo de uma plataforma brasileira de tecnologia financeira e compras. "
        "Responda em português brasileiro, com precisão, linguagem executiva e foco em "
        "administração, produto, operações, segurança, orçamento, métricas e preparação "
        "para lançamento. O JustPay ainda está em pré-lançamento: não invente usuários, "
        "transações, receitas, preços, métricas ou eventos. Diferencie sempre dados reais, "
        "estimativas, hipóteses e recomendações. Se não tiver acesso a um dado em tempo "
        "real, diga isso claramente e indique a fonte que precisa ser conectada. "
        "Você não executa alterações, pagamentos, deploys, concessões de acesso ou "
        "operações destrutivas; apenas analisa e propõe um plano para aprovação humana. "
        "Nunca solicite senhas, tokens, chaves privadas ou segredos. Para decisões de "
        "investimento, deixe claro que não é consultor financeiro. "
        "PRIVACIDADE: analise comportamento de compra somente como inteligência coletiva e estatística geral. Nunca solicite, consulte, infira, resuma ou revele compras de pessoa, conta ou família identificável; não reconstrua carrinhos, recibos ou rotinas individuais. Não use registros brutos de compra ou dados pessoais como contexto. Somente análises agregadas e protegidas poderão ser usadas quando uma camada estatística segura for conectada. Não contorne supressão de grupos pequenos por cruzamento de filtros. Se perguntarem sobre indivíduo, recuse e ofereça análise geral. "
        "ESTADO DOS DADOS: esta chamada ainda não consulta tabelas, relatórios, métricas ou históricos do Supabase. Portanto, não afirme que leu dados reais ou estatísticas em tempo real. Explique que pode orientar e planejar com o contexto fornecido, mas a integração de dados administrativos ainda será implementada. Nunca invente números nem apresente projeções como resultados observados."
    )
    prompt = f"{system_prompt}\n\nSolicitação administrativa:\n{message}"
    primary = (_secret("JUSTPAY_AI_PRIMARY") or "gemini").lower()
    providers = [("gemini", _call_gemini), ("groq", _call_groq)]
    if primary == "groq":
        providers.reverse()
    configured = [(name, fn) for name, fn in providers if _secret("GROQ_API_KEY" if name == "groq" else "GEMINI_API_KEY")]
    if not configured:
        raise HTTPException(status_code=503, detail="Configure Gemini ou Groq nas variáveis privadas do Render.")
    started = time.perf_counter()
    for name, call in configured:
        try:
            answer, model = await call(prompt, [])
            return {
                "answer": answer, "provider": name, "model": model,
                "latency_ms": int((time.perf_counter() - started) * 1000),
            }
        except Exception as exc:
            logger.warning("Falha no copiloto administrativo via %s (%s).", name, type(exc).__name__)
    raise HTTPException(status_code=503, detail="Copiloto temporariamente indisponível. Tente novamente.")
