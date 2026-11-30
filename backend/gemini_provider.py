"""Gemini Developer API adapter with bounded, provider-aware recovery."""
from __future__ import annotations

import asyncio
import base64
import logging
import os
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Optional

import httpx

logger = logging.getLogger("nexuscore.gemini")


class GeminiProviderError(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = 502,
        retry_after: Optional[str] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        super().__init__(message)


def _response_text(payload: dict) -> str:
    """Extract only user-facing text parts; never expose internal thought parts."""
    candidates = payload.get("candidates") or []
    if not candidates:
        feedback = payload.get("promptFeedback") or {}
        if feedback.get("blockReason"):
            raise GeminiProviderError("Gemini bloqueou a solicitação pelas políticas de segurança.", 422)
        raise GeminiProviderError("Gemini respondeu sem candidatos de conteúdo.", 502)

    candidate = candidates[0] if isinstance(candidates[0], dict) else {}
    content = candidate.get("content") or {}
    parts = content.get("parts") or []
    pieces = [
        str(part.get("text") or "")
        for part in parts
        if isinstance(part, dict) and part.get("text") and not part.get("thought")
    ]
    answer = "\n".join(pieces).strip()
    if not answer:
        finish_reason = str(candidate.get("finishReason") or "sem conteúdo")
        raise GeminiProviderError(
            f"Gemini não retornou texto utilizável ({finish_reason}).", 502
        )
    return answer


def _retry_delay(response: httpx.Response, attempt: int, max_delay: float = 30.0) -> float:
    """Honor Retry-After/Google RetryInfo, including HTTP dates, with a safe cap."""
    raw = response.headers.get("retry-after", "").strip()
    if not raw:
        try:
            data = response.json()
            for detail in (data.get("error") or {}).get("details", []):
                if isinstance(detail, dict) and detail.get("@type", "").endswith("RetryInfo"):
                    raw = str(detail.get("retryDelay", "")).strip()
                    break
        except (ValueError, AttributeError, TypeError):
            pass

    if raw:
        match = re.match(r"^([0-9]+(?:\.[0-9]+)?)s$", raw, re.IGNORECASE)
        if match:
            return min(max_delay, max(0.5, float(match.group(1))))
        try:
            retry_at = parsedate_to_datetime(raw)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            seconds = (retry_at - datetime.now(timezone.utc)).total_seconds()
            return min(max_delay, max(0.5, seconds))
        except (TypeError, ValueError, OverflowError):
            try:
                return min(max_delay, max(0.5, float(raw)))
            except (TypeError, ValueError):
                pass

    return min(max_delay, float(2 ** (attempt + 1)))


def _retry_settings() -> tuple[int, float]:
    try:
        attempts = max(1, min(4, int(os.getenv("GEMINI_RETRY_ATTEMPTS", "3"))))
    except (TypeError, ValueError):
        attempts = 3
    try:
        max_delay = max(1.0, min(60.0, float(os.getenv("GEMINI_MAX_RETRY_DELAY_SECONDS", "20"))))
    except (TypeError, ValueError):
        max_delay = 20.0
    return attempts, max_delay


async def chamar_gemini(
    prompt: str,
    *,
    imagens: Optional[list[str]] = None,
    max_output_tokens: int = 6144,
    purpose: str = "chat",
) -> tuple[str, str]:
    """Call Gemini with optional image inputs and purpose-specific model fallback."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    if not api_key:
        raise GeminiProviderError("GEMINI_API_KEY não está configurada no Render.", 503)

    purpose = "simulation" if str(purpose).lower() == "simulation" else "chat"
    if purpose == "simulation":
        primary_model = os.getenv("GEMINI_SIMULATION_MODEL", "gemini-3.1-pro-preview").strip()
        configured_fallbacks = os.getenv("GEMINI_SIMULATION_FALLBACK_MODELS", "").strip()
        legacy_fallback = os.getenv("GEMINI_SIMULATION_FALLBACK_MODEL", "gemini-3.8-flash").strip()
        fallback_models = (
            [item.strip() for item in configured_fallbacks.split(",") if item.strip()]
            if configured_fallbacks else [legacy_fallback or "gemini-3.8-flash", "gemini-3.5-flash-lite"]
        )
        thinking_setting = "GEMINI_SIMULATION_THINKING_LEVEL"
    else:
        primary_model = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.8-flash").strip()
        configured_fallbacks = os.getenv("GEMINI_CHAT_FALLBACK_MODELS", "").strip()
        fallback_models = (
            [item.strip() for item in configured_fallbacks.split(",") if item.strip()]
            if configured_fallbacks else ["gemini-3.5-flash-lite"]
        )
        thinking_setting = "GEMINI_CHAT_THINKING_LEVEL"

    primary_model = primary_model or ("gemini-3.1-pro-preview" if purpose == "simulation" else "gemini-3.8-flash")
    models = list(dict.fromkeys([primary_model, *fallback_models]))
    thinking_level = os.getenv(thinking_setting, "high").strip().lower()
    if thinking_level not in {"low", "medium", "high"}:
        thinking_level = "high"

    parts: list[dict] = [{"text": str(prompt)}]
    for image in imagens or []:
        value = str(image or "").strip()
        match = re.match(r"^data:(image/[a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=]+)$", value)
        if not match:
            raise GeminiProviderError(
                "Gemini precisa receber a imagem anexada como data URL base64 (image/*).", 422
            )
        mime_type, image_data = match.groups()
        try:
            base64.b64decode(image_data, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise GeminiProviderError("A imagem anexada contém dados base64 inválidos.", 422) from exc
        parts.append({"inline_data": {"mime_type": mime_type.lower(), "data": image_data}})

    try:
        timeout = max(20.0, min(float(os.getenv("GEMINI_REQUEST_TIMEOUT", "90")), 180.0))
    except (TypeError, ValueError):
        timeout = 90.0

    attempts, max_delay = _retry_settings()
    last_error: Optional[GeminiProviderError] = None

    async with httpx.AsyncClient(timeout=timeout) as client:
        for model_index, model in enumerate(models):
            level = thinking_level if model_index == 0 else "medium"
            payload = {
                "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {
                    "maxOutputTokens": max(1024, min(int(max_output_tokens), 6144)),
                    "thinkingConfig": {"thinkingLevel": level.upper()},
                },
            }
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

            for attempt in range(attempts):
                try:
                    response = await client.post(
                        url,
                        headers={
                            "x-goog-api-key": api_key,
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )
                except httpx.TimeoutException:
                    last_error = GeminiProviderError("Tempo limite excedido ao consultar Gemini.", 504)
                    if attempt + 1 < attempts:
                        delay = min(max_delay, float(2 ** (attempt + 1)))
                        logger.warning("Timeout no Gemini %s; nova tentativa em %.1fs.", model, delay)
                        await asyncio.sleep(delay)
                        continue
                    break
                except httpx.HTTPError as exc:
                    last_error = GeminiProviderError("Não foi possível conectar ao Gemini.", 502)
                    if attempt + 1 < attempts:
                        delay = min(max_delay, float(2 ** (attempt + 1)))
                        logger.warning("Falha de conexão no Gemini %s (%s); nova tentativa em %.1fs.", model, type(exc).__name__, delay)
                        await asyncio.sleep(delay)
                        continue
                    break

                if response.status_code == 200:
                    try:
                        data = response.json()
                    except ValueError as exc:
                        raise GeminiProviderError("Gemini retornou uma resposta inválida.", 502) from exc
                    answer = _response_text(data)
                    return answer, str(data.get("modelVersion") or model)

                status = response.status_code
                retry_after = response.headers.get("retry-after")
                if status in {429, 503, 504}:
                    message = (
                        "Limite temporário de tokens/capacidade do Gemini atingido."
                        if status == 429
                        else f"Gemini temporariamente indisponível (HTTP {status})."
                    )
                    last_error = GeminiProviderError(message, status, retry_after)

                    # Quota e indisponibilidade do serviço devem acionar outro modelo
                    # imediatamente; insistir no mesmo endpoint não recupera quota.
                    if status in {429, 503}:
                        logger.warning(
                            "Gemini %s retornou HTTP %s; acionando o próximo modelo sem repetir.",
                            model, status,
                        )
                        break

                    # Gateway timeout pode ser transitório: no máximo uma repetição
                    # curta antes de avançar para o próximo modelo.
                    if attempt == 0 and attempts > 1:
                        delay = _retry_delay(response, attempt, max_delay)
                        logger.warning(
                            "Gemini %s retornou HTTP %s; única repetição em %.1fs.",
                            model, status, delay,
                        )
                        await asyncio.sleep(delay)
                        continue
                    logger.warning("Gemini %s esgotou a tentativa permitida com HTTP %s.", model, status)
                    break

                if status in {401, 403}:
                    raise GeminiProviderError("Gemini recusou a chave ou as permissões da API.", status)
                if status == 404:
                    last_error = GeminiProviderError(
                        f"Modelo Gemini '{model}' não encontrado ou indisponível.", 404
                    )
                    logger.warning("Modelo Gemini %s não encontrado; tentando o próximo modelo.", model)
                    break
                if status == 400:
                    raise GeminiProviderError("Gemini recusou o formato da solicitação ou a configuração do modelo.", 400)
                raise GeminiProviderError(f"Gemini retornou HTTP {status}.", status)

            if model_index + 1 < len(models):
                logger.warning("Acionando modelo alternativo Gemini após falha do modelo %s.", model)

    if last_error:
        raise last_error
    raise GeminiProviderError("Gemini não retornou uma resposta utilizável.", 502)
