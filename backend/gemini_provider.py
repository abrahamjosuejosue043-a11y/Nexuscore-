"""Gemini Developer API adapter used as the isolated Simulation Department fallback."""
from __future__ import annotations

import os
from typing import Optional

import httpx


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


async def chamar_gemini(
    prompt: str,
    *,
    max_output_tokens: int = 6144,
) -> tuple[str, str]:
    """Calls Gemini Pro Preview using the API key in a header, never in the URL."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    if not api_key:
        raise GeminiProviderError("GEMINI_API_KEY não está configurada no Render.", 503)

    model = os.getenv(
        "GEMINI_SIMULATION_MODEL", "gemini-3.1-pro-preview"
    ).strip() or "gemini-3.1-pro-preview"
    thinking_level = os.getenv(
        "GEMINI_SIMULATION_THINKING_LEVEL", "high"
    ).strip().lower()
    if thinking_level not in {"low", "medium", "high"}:
        thinking_level = "high"

    try:
        timeout = max(20.0, min(float(os.getenv("GEMINI_REQUEST_TIMEOUT", "90")), 180.0))
    except (TypeError, ValueError):
        timeout = 90.0

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": str(prompt)}]}],
        "generationConfig": {
            "maxOutputTokens": max(1024, min(int(max_output_tokens), 8192)),
            "thinkingConfig": {"thinkingLevel": thinking_level.upper()},
        },
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                url,
                headers={
                    "x-goog-api-key": api_key,
                    "Content-Type": "application/json",
                },
                json=payload,
            )
    except httpx.TimeoutException as exc:
        raise GeminiProviderError("Tempo limite excedido ao consultar Gemini.", 504) from exc
    except httpx.HTTPError as exc:
        raise GeminiProviderError("Não foi possível conectar ao Gemini.", 502) from exc

    if response.status_code != 200:
        retry_after = response.headers.get("retry-after")
        if response.status_code == 429:
            message = "Limite de solicitações do Gemini atingido."
        elif response.status_code in {401, 403}:
            message = "Gemini recusou a chave ou as permissões da API."
        elif response.status_code == 404:
            message = f"Modelo Gemini '{model}' não encontrado ou indisponível para esta chave."
        elif response.status_code == 400:
            message = "Gemini recusou o formato da solicitação ou a configuração do modelo."
        else:
            message = f"Gemini retornou HTTP {response.status_code}."
        raise GeminiProviderError(message, response.status_code, retry_after)

    try:
        data = response.json()
    except ValueError as exc:
        raise GeminiProviderError("Gemini retornou uma resposta inválida.", 502) from exc

    answer = _response_text(data)
    actual_model = str(data.get("modelVersion") or model)
    return answer, actual_model
