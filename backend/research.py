"""Helpers for parsing sourced responses from the OpenAI Responses API."""
from __future__ import annotations

import re
from urllib.parse import urlparse
from typing import Any


def extract_response_text(payload: Any) -> str:
    """Collect output_text parts from a Responses API JSON payload."""
    if not isinstance(payload, dict):
        return ""
    direct = payload.get("output_text")
    if isinstance(direct, str) and direct.strip():
        return direct.strip()
    parts: list[str] = []
    output = payload.get("output")
    if not isinstance(output, list):
        return ""
    for item in output:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        content = item.get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if isinstance(part, dict) and part.get("type") in {"output_text", "text"}:
                value = part.get("text")
                if isinstance(value, str) and value.strip():
                    parts.append(value.strip())
    return "\n\n".join(parts).strip()


def extract_response_sources(payload: Any, limit: int = 12) -> list[dict[str, str]]:
    """Extract and normalize web_search source URLs and URL-citation annotations."""
    if not isinstance(payload, dict):
        return []
    candidates: list[dict[str, Any]] = []
    output = payload.get("output")
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "web_search_call":
                action = item.get("action")
                if isinstance(action, dict) and isinstance(action.get("sources"), list):
                    candidates.extend(source for source in action["sources"] if isinstance(source, dict))
            if item.get("type") == "message":
                content = item.get("content")
                if not isinstance(content, list):
                    continue
                for part in content:
                    if not isinstance(part, dict):
                        continue
                    annotations = part.get("annotations")
                    if not isinstance(annotations, list):
                        continue
                    for annotation in annotations:
                        if isinstance(annotation, dict) and annotation.get("type") == "url_citation":
                            candidates.append(annotation)

    sources: list[dict[str, str]] = []
    seen: set[str] = set()
    for candidate in candidates:
        url = str(candidate.get("url") or "").strip()
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or url in seen:
            continue
        title = str(candidate.get("title") or candidate.get("url") or parsed.netloc).strip()[:240]
        sources.append({"title": title, "url": url[:2000]})
        seen.add(url)
        if len(sources) >= max(1, min(int(limit), 30)):
            break
    return sources



def extract_text_sources(text: str, limit: int = 12) -> list[dict[str, str]]:
    """Recover explicit HTTP(S) links from a provider's cited research text."""
    candidates = re.findall(r"https?://[^\\s<>\\]\)]+", str(text or ""), flags=re.IGNORECASE)
    sources: list[dict[str, str]] = []
    seen: set[str] = set()
    for candidate in candidates:
        url = candidate.rstrip(".,;:!?)]}\\\"'")
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or url in seen:
            continue
        sources.append({"title": parsed.netloc, "url": url[:2000]})
        seen.add(url)
        if len(sources) >= max(1, min(int(limit), 30)):
            break
    return sources


def append_sources_to_text(text: str, sources: list[dict[str, str]]) -> str:
    """Append plain source URLs when the model omitted a readable source list."""
    answer = str(text or "").strip()
    if not sources:
        return answer
    source_block = "Fontes consultadas:\n" + "\n".join(
        f"- {item['title']} — {item['url']}" for item in sources
    )
    if all(item["url"] in answer for item in sources):
        return answer
    return (answer + "\n\n" + source_block).strip()
