from __future__ import annotations

import html
import json
import logging
import os
import re
from typing import Any

import httpx

log = logging.getLogger(__name__)


def _plain(value: Any) -> str:
    text = html.unescape(str(value or ""))
    text = re.sub(r"<(script|style)\\b[^>]*>.*?</\\1>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\\s+", " ", text).strip()
    return text


def _deterministic_title(value: Any) -> str:
    title = _plain(value)
    title = re.sub(r"(?i)^acabei de encontrar isso no aliexpress:?\\s*", "", title)
    title = re.sub(r"(?i)^just found this on aliexpress:?\\s*", "", title)
    title = re.sub(r"\\s*[|–-]\\s*AliExpress.*$", "", title, flags=re.I)
    title = re.sub(r"\\s+", " ", title).strip(" -|:")
    return title[:180]


def _deterministic_description(product: dict[str, Any]) -> str:
    raw = _plain(product.get("description"))
    title = _deterministic_title(product.get("title"))
    if raw and raw.lower() != title.lower():
        return "<p>" + html.escape(raw[:12000]) + "</p>"
    return (
        "<p>" + html.escape(title) + "</p>"
        "<p>Confira as imagens e as informações do anúncio antes de publicar.</p>"
    )


def _extract_json(content: str) -> dict[str, Any]:
    content = content.strip()
    content = re.sub(r"^\`\`\`(?:json)?\\s*|\\s*\`\`\`$", "", content, flags=re.I)
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Resposta de IA sem objeto JSON")
    data = json.loads(content[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("Resposta de IA inválida")
    return data


def _groq(prompt: str) -> dict[str, Any] | None:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        return None
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    with httpx.Client(timeout=httpx.Timeout(22.0, connect=6.0)) as client:
        response = client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": "Você é editor de catálogo de ecommerce brasileiro. Responda apenas JSON válido."},
                    {"role": "user", "content": prompt},
                ],
            },
        )
        response.raise_for_status()
        return _extract_json(response.json()["choices"][0]["message"]["content"])


def _openai(prompt: str) -> dict[str, Any] | None:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    model = os.getenv("OPENAI_TEXT_MODEL", "gpt-4o-mini")
    with httpx.Client(timeout=httpx.Timeout(22.0, connect=6.0)) as client:
        response = client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": "Você é editor de catálogo de ecommerce brasileiro. Responda apenas JSON válido."},
                    {"role": "user", "content": prompt},
                ],
            },
        )
        response.raise_for_status()
        return _extract_json(response.json()["choices"][0]["message"]["content"])


def _gemini(prompt: str) -> dict[str, Any] | None:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    model = os.getenv("GEMINI_TEXT_MODEL", "gemini-2.0-flash")
    with httpx.Client(timeout=httpx.Timeout(22.0, connect=6.0)) as client:
        response = client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            params={"key": key},
            json={
                "contents": [{"parts": [{"text": prompt + "\\nResponda somente com JSON válido."}]}],
                "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
            },
        )
        response.raise_for_status()
        text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        return _extract_json(text)


def enrich_product(product: dict[str, Any]) -> dict[str, Any]:
    """Improve only display copy. Never alter supplier cost, currency, stock or variants."""
    enriched = dict(product)
    original_title = _deterministic_title(product.get("title"))
    original_description = _plain(product.get("description"))
    enriched["title"] = original_title
    enriched["description"] = _deterministic_description(product)
    enriched["ai_enrichment"] = "deterministic"

    if not original_title:
        return enriched

    prompt = (
        "Prepare o cadastro abaixo para a loja brasileira Amara Lar.\n"
        "Retorne JSON com as chaves title e description_html.\n"
        "Regras: PT-BR; título comercial claro e fiel; descrição HTML simples com parágrafos e listas; "
        "não invente material, dimensões, compatibilidade, garantia, certificações, conteúdo da embalagem, "
        "marca ou benefícios não presentes nos dados. Remova prefixos de compartilhamento e lixo SEO. "
        "Não inclua preço, frete, estoque, moeda ou promessas. Se não houver detalhe suficiente, use texto "
        "objetivo sem preencher lacunas. Preserve apenas fatos encontrados no texto original.\n"
        f"Título original: {original_title[:1000]}\n"
        f"Descrição original: {original_description[:9000]}"
    )

    providers = (
        ("groq", _groq),
        ("openai", _openai),
        ("gemini", _gemini),
    )
    for provider, call in providers:
        try:
            data = call(prompt)
            if not data:
                continue
            title = _plain(data.get("title"))
            description = str(data.get("description_html") or "").strip()
            if title:
                enriched["title"] = title[:180]
            if description:
                # Do not accept scripts/styles or remote embeds from model output.
                description = re.sub(r"<(script|style|iframe)\\b[^>]*>.*?</\\1>", "", description, flags=re.I | re.S)
                description = re.sub(r"\\s+on[a-z]+\\s*=\\s*(['\"]).*?\\1", "", description, flags=re.I | re.S)
                enriched["description"] = description[:16000]
            enriched["ai_enrichment"] = provider
            return enriched
        except Exception as exc:
            log.warning("Enriquecimento por %s indisponível; tentando fallback: %s", provider, str(exc)[:240])

    return enriched
