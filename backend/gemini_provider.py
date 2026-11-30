"""Gemini Developer API adapter with bounded retries and a model fallback."""
from __future__ import annotations

import asyncio
import logging
import os
import re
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
    answer = "\\n".join(pieces).strip()
    if not answer:
        finish_reason = str(candidate.get("finishReason") or "sem conteúdo")
        raise GeminiProviderError(
            f"Gemini não retornou texto utilizável ({finish_reason}).", 502
        )
    return answer


def _retry_delay(response: httpx.Response, attempt: int) -> float:
    """Read Retry-After/Google RetryInfo, bounded to keep requests responsive."""
    raw = response.headers.get("retry-after", "")
    if not raw:
        try:
            data = response.json()
            for detail in (data.get("error") or {}).get("details", []):
                if detail.get("@type", "").endswith("RetryInfo"):
                    raw = str(detail.get("retryDelay", ""))
                    break
        except (ValueError, AttributeError, TypeError):
            pass
    match = re.match(r"^([0-9]+(?:\\.[0-9]+)?)s$", raw.strip())
    if match:
        return min(5.0, max(0.5, float(match.group(1))))
    try:
        return min(5.0, 1.0 * (2 ** attempt))
    except (TypeError, ValueError):
        return 1.0


async def chamar_gemini(
    prompt: str,
    *,
    max_output_tokens: int = 6144,
) -> tuple[str, str]:
    """Calls the configured Gemini model, then a Flash fallback on quota/capacity errors."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    if not api_key:
        raise GeminiProviderError("GEMINI_API_KEY não está configurada no Render.", 503)

    primary_model = os.getenv(
        "GEMINI_SIMULATION_MODEL", "gemini-3.1-pro-preview"
    ).strip() or "gemini-3.1-pro-preview"
    fallback_model = os.getenv(
        "GEMINI_SIMULATION_FALLBACK_MODEL", "gemini-3.8-flash"
    ).strip() or "gemini-3.8-flash"
    models = [primary_model]
    if fallback_model != primary_model:
        models.append(fallback_model)

    thinking_level = os.getenv(
        "GEMINI_SIMULATION_THINKING_LEVEL", "high"
    ).strip().lower()
    if thinking_level not in {"low", "medium", "high"}:
        thinking_level = "high"

    try:
        timeout = max(20.0, min(float(os.getenv("GEMINI_REQUEST_TIMEOUT", "90")), 180.0))
    except (TypeError, ValueError):
        timeout = 90.0

    last_error: Optional[GeminiProviderError] = None
    async with httpx.AsyncClient(timeout=timeout) as client:
        for model_index, model in enumerate(models):
            level = thinking_level if model_index == 0 else "medium"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": str(prompt)}]}],
                "generationConfig": {
                    "maxOutputTokens": max(1024, min(int(max_output_tokens), 6144)),
                    "thinkingConfig": {"thinkingLevel": level.upper()},
                },
            }
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

            for attempt in range(2):
                try:
                    response = await client.post(
                        url,
                        headers={
                            "x-goog-api-key": api_key,
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )
                except httpx.TimeoutException as exc:
                    last_error = GeminiProviderError("Tempo limite excedido ao consultar Gemini.", 504)
                    if attempt == 0:
                        await asyncio.sleep(1.0)
                        continue
                    break
                except httpx.HTTPError as exc:
                    last_error = GeminiProviderError("Não foi possível conectar ao Gemini.", 502)
                    if attempt == 0:
                        await asyncio.sleep(1.0)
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
                    last_error = GeminiProviderError(
                        "Limite temporário de tokens/capacidade do Gemini atingido."
                        if status == 429 else f"Gemini temporariamente indisponível (HTTP {status}).",
                        status,
                        retry_after,
                    )
                    if attempt == 0:
                        delay = _retry_delay(response, attempt)
                        logger.warning("Gemini %s retornou HTTP %s; repetindo após %.1fs.", model, status, delay)
                        await asyncio.sleep(delay)
                        continue
                    logger.warning("Gemini %s continua indisponível (HTTP %s).", model, status)
                    break

                if status in {401, 403}:
                    raise GeminiProviderError("Gemini recusou a chave ou as permissões da API.", status)
                if status == 404:
                    raise GeminiProviderError(f"Modelo Gemini '{model}' não encontrado ou indisponível.", 404)
                if status == 400:
                    raise GeminiProviderError("Gemini recusou o formato da solicitação ou a configuração do modelo.", 400)
                raise GeminiProviderError(f"Gemini retornou HTTP {status}.", status)

            if model_index + 1 < len(models):
                logger.warning("Acionando modelo alternativo Gemini após falha do modelo %s.", model)

    if last_error:
        raise last_error
    raise GeminiProviderError("Gemini não retornou uma resposta utilizável.", 502)
