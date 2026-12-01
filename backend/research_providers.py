"""Independent, source-first web research adapters for Nexuscore.

Google Search grounding uses the existing Gemini API key. Brave and Tavily are
optional independent search indexes and are enabled only when their keys exist.
"""
from __future__ import annotations

import os
import re
import html
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import urlparse, quote_plus

import httpx

from backend.research import append_sources_to_text


class ResearchAdapterError(Exception):
    def __init__(self, provider: str, message: str, status_code: int = 502):
        self.provider = provider
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _valid_source(title: Any, url: Any) -> dict[str, str] | None:
    value = str(url or "").strip()
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return {
        "title": str(title or parsed.netloc).strip()[:240],
        "url": value[:2000],
    }


def _unique_sources(items: list[dict[str, str]], limit: int = 12) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in items:
        source = _valid_source(item.get("title"), item.get("url"))
        if not source or source["url"] in seen:
            continue
        seen.add(source["url"])
        result.append(source)
        if len(result) >= max(1, min(int(limit), 30)):
            break
    return result


def parse_gemini_interaction(payload: Any) -> tuple[str, list[dict[str, str]]]:
    """Read final model text and structured URL citations from Gemini Interactions."""
    if not isinstance(payload, dict):
        return "", []
    answer = str(payload.get("output_text") or "").strip()
    source_items: list[dict[str, str]] = []
    steps = payload.get("steps") or payload.get("outputs") or []
    if isinstance(steps, list):
        for step in steps:
            if not isinstance(step, dict) or step.get("type") not in {"model_output", "message"}:
                continue
            blocks = step.get("content") or step.get("parts") or []
            if not isinstance(blocks, list):
                continue
            for block in blocks:
                if not isinstance(block, dict):
                    continue
                if block.get("type") in {"text", "output_text"}:
                    value = str(block.get("text") or "").strip()
                    if value and value not in answer:
                        answer = (answer + "\n\n" + value).strip() if answer else value
                    for annotation in block.get("annotations") or []:
                        if isinstance(annotation, dict) and annotation.get("type") == "url_citation":
                            source_items.append({
                                "title": str(annotation.get("title") or annotation.get("url") or ""),
                                "url": str(annotation.get("url") or annotation.get("uri") or ""),
                            })
                grounding = block.get("groundingMetadata") or block.get("grounding_metadata") or {}
                for chunk in grounding.get("groundingChunks") or grounding.get("grounding_chunks") or []:
                    web = chunk.get("web") if isinstance(chunk, dict) else None
                    if isinstance(web, dict):
                        source_items.append({"title": str(web.get("title") or ""), "url": str(web.get("uri") or "")})
    return answer.strip(), _unique_sources(source_items)


def parse_tavily_results(payload: Any) -> tuple[str, list[dict[str, str]]]:
    if not isinstance(payload, dict):
        return "", []
    answer = str(payload.get("answer") or "").strip()
    results = payload.get("results") or []
    source_items = [
        {"title": str(item.get("title") or ""), "url": str(item.get("url") or "")}
        for item in results if isinstance(item, dict)
    ]
    sources = _unique_sources(source_items)
    if not answer:
        snippets = [
            f"{index}. {item.get('title') or item.get('url')}\n{item.get('content') or item.get('snippet') or ''}\n{item.get('url') or ''}"
            for index, item in enumerate(results[:8], 1) if isinstance(item, dict)
        ]
        answer = "Resultados encontrados pela pesquisa Tavily:\n\n" + "\n\n".join(snippets) if snippets else ""
    return answer, sources


def parse_brave_results(payload: Any) -> tuple[str, list[dict[str, str]]]:
    if not isinstance(payload, dict):
        return "", []
    results = (payload.get("web") or {}).get("results") or []
    source_items = [
        {"title": str(item.get("title") or ""), "url": str(item.get("url") or "")}
        for item in results if isinstance(item, dict)
    ]
    sources = _unique_sources(source_items)
    snippets = [
        f"{index}. {item.get('title') or item.get('url')}\n{item.get('description') or ''}\n{item.get('url') or ''}"
        for index, item in enumerate(results[:8], 1) if isinstance(item, dict)
    ]
    answer = "Resultados encontrados pela pesquisa Brave:\n\n" + "\n\n".join(snippets) if snippets else ""
    return answer, sources


def parse_gemini_generate_content(payload: Any) -> tuple[str, list[dict[str, str]]]:
    """Parse Gemini generateContent Google Search grounding metadata."""
    if not isinstance(payload, dict):
        return "", []
    answer_parts: list[str] = []
    source_items: list[dict[str, str]] = []
    for candidate in payload.get("candidates") or []:
        if not isinstance(candidate, dict):
            continue
        content = candidate.get("content") or {}
        for part in content.get("parts") or []:
            if isinstance(part, dict) and isinstance(part.get("text"), str) and part["text"].strip():
                answer_parts.append(part["text"].strip())
        metadata = candidate.get("groundingMetadata") or candidate.get("grounding_metadata") or {}
        chunks = metadata.get("groundingChunks") or metadata.get("grounding_chunks") or []
        for chunk in chunks:
            web = chunk.get("web") if isinstance(chunk, dict) else None
            if isinstance(web, dict):
                source_items.append({"title": str(web.get("title") or ""), "url": str(web.get("uri") or web.get("url") or "")})
    return "\n\n".join(answer_parts).strip(), _unique_sources(source_items)


def _model_candidates() -> list[str]:
    primary = (
        os.getenv("GEMINI_RESEARCH_MODEL", "").strip()
        or os.getenv("GEMINI_CHAT_MODEL", "").strip()
        or "gemini-3.8-flash"
    )
    fallback_raw = (
        os.getenv("GEMINI_RESEARCH_FALLBACK_MODELS", "").strip()
        or os.getenv("GEMINI_CHAT_FALLBACK_MODELS", "").strip()
        or "gemini-3.5-flash-lite"
    )
    return list(dict.fromkeys([primary, *[value.strip() for value in fallback_raw.split(",") if value.strip()]]))


async def pesquisar_com_gemini(prompt: str) -> tuple[str, str, list[dict[str, str]]]:
    """Use Gemini Google Search with Interactions API and generateContent fallback."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
    if not api_key:
        raise ResearchAdapterError("Gemini Search", "GEMINI_API_KEY não está configurada.", 503)
    instruction = (
        "Pesquise na web usando Google Search. Responda em português do Brasil. "
        "Use informações atuais, diferencie fatos de inferências e não invente fontes. "
        "Inclua referências sustentadas pelos resultados da pesquisa.\n\n"
        + str(prompt or "").strip()
    )
    last_error = ResearchAdapterError("Gemini Search", "Gemini Search não retornou fontes verificáveis.", 502)
    async with httpx.AsyncClient(timeout=90.0) as client:
        for model in _model_candidates():
            try:
                response = await client.post(
                    "https://generativelanguage.googleapis.com/v1beta/interactions",
                    headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                    json={"model": model, "input": instruction, "tools": [{"type": "google_search"}]},
                )
            except httpx.TimeoutException:
                response = None
                last_error = ResearchAdapterError("Gemini Search", "Tempo limite excedido na Interactions API.", 504)
            except httpx.HTTPError:
                response = None
                last_error = ResearchAdapterError("Gemini Search", "Falha de conexão na Interactions API.", 502)

            if response is not None and response.status_code == 200:
                try:
                    answer, sources = parse_gemini_interaction(response.json())
                except ValueError:
                    answer, sources = "", []
                if answer and sources:
                    return append_sources_to_text(answer, sources), model, sources
                last_error = ResearchAdapterError("Gemini Search", "Interactions API respondeu sem citações URL verificáveis.", 502)
            elif response is not None:
                last_error = ResearchAdapterError("Gemini Search", f"Interactions API retornou HTTP {response.status_code}.", response.status_code)
                if response.status_code in {401, 403}:
                    raise last_error

            # Endpoint alternativo oficial, mesma chave e Google Search grounding.
            try:
                legacy = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                    json={
                        "contents": [{"role": "user", "parts": [{"text": instruction}]}],
                        "tools": [{"google_search": {}}],
                        "generationConfig": {"temperature": 0.2},
                    },
                )
            except httpx.TimeoutException:
                last_error = ResearchAdapterError("Gemini Search", "Tempo limite excedido no fallback generateContent.", 504)
                continue
            except httpx.HTTPError:
                last_error = ResearchAdapterError("Gemini Search", "Falha de conexão no fallback generateContent.", 502)
                continue
            if legacy.status_code != 200:
                last_error = ResearchAdapterError("Gemini Search", f"Gemini generateContent retornou HTTP {legacy.status_code}.", legacy.status_code)
                if legacy.status_code in {401, 403}:
                    raise last_error
                continue
            try:
                answer, sources = parse_gemini_generate_content(legacy.json())
            except ValueError:
                answer, sources = "", []
            if answer and sources:
                return append_sources_to_text(answer, sources), model, sources
            last_error = ResearchAdapterError("Gemini Search", "Gemini generateContent respondeu sem citações URL verificáveis.", 502)
    raise last_error


async def pesquisar_com_tavily(prompt: str) -> tuple[str, str, list[dict[str, str]]]:
    api_key = os.getenv("TAVILY_API_KEY", "").strip().strip('"').strip("'")
    if not api_key:
        raise ResearchAdapterError("Tavily", "TAVILY_API_KEY não configurada.", 503)
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "query": str(prompt or "").strip()[:6000],
                    "topic": "general",
                    "search_depth": "advanced",
                    "max_results": 8,
                    "include_answer": True,
                    "include_raw_content": False,
                },
            )
    except httpx.HTTPError as exc:
        raise ResearchAdapterError("Tavily", "Não foi possível conectar à API Tavily.", 502) from exc
    if response.status_code != 200:
        raise ResearchAdapterError("Tavily", f"Tavily retornou HTTP {response.status_code}.", response.status_code)
    try:
        answer, sources = parse_tavily_results(response.json())
    except ValueError as exc:
        raise ResearchAdapterError("Tavily", "Tavily retornou JSON inválido.", 502) from exc
    if not answer or not sources:
        raise ResearchAdapterError("Tavily", "Tavily não retornou conteúdo e fontes utilizáveis.", 502)
    return append_sources_to_text(answer, sources), "tavily-search", sources


async def pesquisar_com_brave(prompt: str) -> tuple[str, str, list[dict[str, str]]]:
    api_key = os.getenv("BRAVE_SEARCH_API_KEY", "").strip().strip('"').strip("'")
    if not api_key:
        raise ResearchAdapterError("Brave Search", "BRAVE_SEARCH_API_KEY não configurada.", 503)
    try:
        async with httpx.AsyncClient(timeout=35.0) as client:
            response = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers={"X-Subscription-Token": api_key, "Accept": "application/json"},
                params={
                    "q": str(prompt or "").strip()[:600],
                    "count": 8,
                    "country": "BR",
                    "search_lang": "pt",
                    "safesearch": "moderate",
                },
            )
    except httpx.HTTPError as exc:
        raise ResearchAdapterError("Brave Search", "Não foi possível conectar à API Brave Search.", 502) from exc
    if response.status_code != 200:
        raise ResearchAdapterError("Brave Search", f"Brave Search retornou HTTP {response.status_code}.", response.status_code)
    try:
        answer, sources = parse_brave_results(response.json())
    except ValueError as exc:
        raise ResearchAdapterError("Brave Search", "Brave Search retornou JSON inválido.", 502) from exc
    if not answer or not sources:
        raise ResearchAdapterError("Brave Search", "Brave Search não retornou resultados utilizáveis.", 502)
    return append_sources_to_text(answer, sources), "brave-web-search", sources



async def pesquisar_com_rss_publico(prompt: str) -> tuple[str, str, list[dict[str, str]]]:
    """Fallback público sem chave: consulta feeds RSS de notícias e exige URLs HTTP(S)."""
    query = str(prompt or "").strip()[:500]
    if not query:
        raise ResearchAdapterError("Public RSS Search", "A consulta de pesquisa está vazia.", 400)

    feeds = [
        (
            "Bing News RSS",
            "https://www.bing.com/news/search?q=" + quote_plus(query) + "&format=rss&setlang=pt-br",
        ),
        (
            "Google News RSS",
            "https://news.google.com/rss/search?q=" + quote_plus(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419",
        ),
    ]
    failures: list[str] = []
    async with httpx.AsyncClient(
        timeout=18.0,
        follow_redirects=True,
        headers={"User-Agent": "NexuscoreResearch/1.0 (+https://nexuscore-1-ljbi.onrender.com)"},
    ) as client:
        for provider, url in feeds:
            try:
                response = await client.get(url)
            except httpx.HTTPError:
                failures.append(provider + ": falha de conexão")
                continue
            if response.status_code != 200:
                failures.append(provider + ": HTTP " + str(response.status_code))
                continue
            try:
                root = ET.fromstring(response.text)
            except ET.ParseError:
                failures.append(provider + ": RSS inválido")
                continue

            source_items: list[dict[str, str]] = []
            notes: list[str] = []
            for item in root.findall(".//item")[:10]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                description = item.findtext("description") or ""
                description = re.sub(r"<[^>]+>", " ", html.unescape(description))
                description = re.sub(r"\s+", " ", description).strip()
                source = _valid_source(title, link)
                if not source:
                    continue
                source_items.append(source)
                notes.append(
                    f"{len(notes) + 1}. {source['title']}\n"
                    f"{description[:700]}\n{source['url']}"
                )
            sources = _unique_sources(source_items, limit=10)
            if sources:
                answer = (
                    "Resultados de notícias obtidos por " + provider
                    + " (fallback público sem chave; cobertura focada em notícias):\n\n"
                    + "\n\n".join(notes[:10])
                )
                return append_sources_to_text(answer, sources), provider, sources

    # Terceira fonte pública independente: GDELT DOC API (sem chave).
    # Diferentemente dos feeds RSS, cobre artigos indexados em múltiplos idiomas.
    try:
        async with httpx.AsyncClient(timeout=18.0, follow_redirects=True) as gdelt_client:
            response = await gdelt_client.get(
                "https://api.gdeltproject.org/api/v2/doc/doc",
                params={
                    "query": query,
                    "mode": "ArtList",
                    "format": "json",
                    "maxrecords": 10,
                    "sort": "DateDesc",
                },
            )
        if response.status_code == 200:
            try:
                payload = response.json()
            except ValueError:
                payload = {}
            articles = payload.get("articles") if isinstance(payload, dict) else []
            source_items = []
            notes = []
            for article in articles or []:
                if not isinstance(article, dict):
                    continue
                source = _valid_source(article.get("title"), article.get("url"))
                if not source:
                    continue
                source_items.append(source)
                notes.append(
                    f"{len(notes) + 1}. {source['title']}\\n"
                    f"Publicado: {article.get('seendate') or 'data não informada'}\\n"
                    f"{source['url']}"
                )
            sources = _unique_sources(source_items, limit=10)
            if sources:
                answer = (
                    "Resultados de artigos obtidos pelo GDELT DOC API "
                    "(índice público de notícias; sem chave de API):\\n\\n"
                    + "\\n\\n".join(notes[:10])
                )
                return append_sources_to_text(answer, sources), "GDELT DOC API", sources
        else:
            failures.append("GDELT DOC API: HTTP " + str(response.status_code))
    except (httpx.HTTPError, ValueError, TypeError):
        failures.append("GDELT DOC API: falha de conexão ou resposta inválida")

    detail = "; ".join(failures) if failures else "nenhum item com URL válida"
    raise ResearchAdapterError(
        "Public Search Fallback",
        "Bing News RSS, Google News RSS e GDELT não retornaram resultados verificáveis: " + detail,
        503,
    )
