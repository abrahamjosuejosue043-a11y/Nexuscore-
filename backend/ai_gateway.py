"""Gateway central de IA: encapsula a cadeia de provedores existente e mede execuções.

Não guarda prompts, respostas, imagens, credenciais ou tokens. Como os adaptadores
atuais não expõem usage consistente entre provedores, registra caracteres e latência,
sem inventar consumo de tokens ou custos.
"""
from __future__ import annotations

import time
from typing import Awaitable, Callable, Optional

from pydantic import BaseModel, Field

from backend import storage


class GatewayResult(BaseModel):
    answer: str
    model: str
    provider: str
    latency_ms: int = Field(ge=0)


def provider_from_model(model: str) -> str:
    value = str(model or "").strip().lower()
    for prefix, provider in (
        ("openai/", "openai"),
        ("groq fallback/", "groq"),
        ("groq/", "groq"),
        ("openrouter/", "openrouter"),
        ("gemini", "gemini"),
    ):
        if value.startswith(prefix):
            return provider
    if "openrouter" in value:
        return "openrouter"
    if "gemini" in value:
        return "gemini"
    return "nexuscore"


async def complete(
    provider_call: Callable[..., Awaitable[tuple[str, str]]],
    prompt: str,
    *,
    images: Optional[list[str]] = None,
    department: str = "geral",
    conversation_id: Optional[str] = None,
) -> GatewayResult:
    """Executa a cadeia existente como ponto único de entrada e registra telemetria."""
    started = time.perf_counter()
    input_chars = len(str(prompt or "")) + sum(len(str(item or "")) for item in (images or []))
    try:
        answer, model = await provider_call(prompt, images)
    except Exception as exc:
        storage.record_ai_usage(
            provider="indisponivel", model="", department=department,
            conversation_id=conversation_id, latency_ms=int((time.perf_counter() - started) * 1000),
            input_chars=input_chars, output_chars=0, status="error",
            error_type=type(exc).__name__,
        )
        raise
    latency_ms = int((time.perf_counter() - started) * 1000)
    result = GatewayResult(
        answer=str(answer or ""), model=str(model or ""),
        provider=provider_from_model(str(model or "")), latency_ms=latency_ms,
    )
    storage.record_ai_usage(
        provider=result.provider, model=result.model, department=department,
        conversation_id=conversation_id, latency_ms=latency_ms,
        input_chars=input_chars, output_chars=len(result.answer), status="success",
        error_type="",
    )
    return result
