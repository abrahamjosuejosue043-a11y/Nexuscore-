"""Universal, sandboxed HTML prototypes generated from open-ended product ideas.

Generated code is never executed on the server. The browser preview runs in an
opaque-origin iframe with scripts enabled but network, parent access and forms
blocked by sandbox/CSP.
"""
from __future__ import annotations

import json
import re
from typing import Any

MAX_HTML_BYTES = 80_000
MAX_PLAN_ITEMS = 12
_REMOTE_RESOURCE = re.compile(
    r"""(?:<script[^>]+src\s*=|<iframe\b|<object\b|<embed\b|<link[^>]+href\s*=\s*["']https?://|"""
    r"""(?:src|href)\s*=\s*["']\s*https?://|@import\s+url|url\(\s*["']?https?://)""",
    re.IGNORECASE,
)
_NETWORK_API = re.compile(
    r"""\b(?:fetch\s*\(|XMLHttpRequest|WebSocket\s*\(|EventSource\s*\(|"""
    r"""sendBeacon\s*\(|importScripts\s*\(|serviceWorker|navigator\.sendBeacon)""",
    re.IGNORECASE,
)
_CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src data: blob:; font-src data:; media-src data: blob:; "
    "connect-src 'none'; object-src 'none'; frame-src 'none'; "
    "form-action 'none'; base-uri 'none';"
)
_LOCKDOWN = """<script>
(() => {
  const deny = () => { throw new Error('A prévia funciona sem acesso à rede ou a serviços externos.'); };
  for (const key of ['fetch','XMLHttpRequest','WebSocket','EventSource']) {
    try { Object.defineProperty(window, key, { value: deny, writable: false, configurable: false }); } catch (_) {}
  }
  try { Object.defineProperty(navigator, 'sendBeacon', { value: deny }); } catch (_) {}
})();
</script>"""


def build_interactive_prototype_prompt(idea: str, conversation_context: str = "") -> str:
    clean = str(idea or "").strip()
    if len(clean) < 12:
        raise ValueError("Descreva a ideia com pelo menos 12 caracteres.")
    context = str(conversation_context or "").strip()[:1200]
    return (
        "Você é o núcleo autônomo de Pesquisa, Produto, UX e Engenharia da Nexuscore. "
        "Transforme a ideia em um plano concreto e um protótipo HTML interativo e funcional. "
        "O tema é aberto: não force trading, estoque ou qualquer domínio pré-definido. "
        "Primeiro identifique o domínio e os objetivos. Projete os controles, estados, validações, "
        "fluxos e resultados adequados à ideia. O protótipo deve ser uma página HTML completa, "
        "responsiva, com CSS e JavaScript inline, sem dependências externas. Botões e controles "
        "devem funcionar localmente; dados simulados devem estar claramente identificados como "
        "demonstração. Não invente integrações reais, autenticação, pagamentos, dados de mercado, "
        "pesquisas concluídas ou conexões externas. Se a ideia depender disso, represente a integração "
        "como mock e liste-a como dependência a validar. Não use fetch, XHR, WebSocket, EventSource, "
        "iframes, scripts externos, imagens remotas, fontes remotas, imports, formulários de envio "
        "ou navegação para fora. Não inclua segredos. O protótipo roda isolado no navegador. "
        "Produza plano conciso: problema, usuários, proposta, funcionalidades, arquitetura, "
        "fluxos, premissas, riscos, dependências, testes e próximas etapas. Se houver incerteza, "
        "declare-a sem travar a criação. Responda SOMENTE JSON válido com chaves: "
        "nome, resumo, problema, usuarios (array strings), funcionalidades (array strings), "
        "arquitetura (array strings), fluxos (array strings), premissas (array strings), "
        "riscos (array strings), dependencias (array strings), testes (array strings), "
        "proximas_etapas (array strings), html (string com documento HTML completo). "
        "Cada lista deve ter de 1 a 5 itens. Mantenha o HTML compacto (idealmente abaixo de 25 KB), mas funcional.\n\n"
        f"IDEIA DO USUÁRIO:\n{clean[:4000]}\n\nCONTEXTO DA CONVERSA:\n{context}"
    )


def _parse_payload(payload: Any) -> dict[str, Any]:
    if isinstance(payload, str):
        raw = payload.strip()
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError):
            start, end = raw.find("{"), raw.rfind("}")
            if start < 0 or end <= start:
                raise ValueError("A IA não retornou um JSON completo para o protótipo.")
            try:
                payload = json.loads(raw[start:end + 1])
            except (TypeError, ValueError) as exc:
                raise ValueError("A IA não retornou um JSON válido para o protótipo.") from exc
    if not isinstance(payload, dict):
        raise ValueError("O protótipo precisa ser um objeto JSON.")
    return payload


def normalize_interactive_prototype(payload: Any) -> dict[str, Any]:
    data = _parse_payload(payload)
    result: dict[str, Any] = {}
    for field in ("nome", "resumo", "problema"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Campo obrigatório ausente: {field}.")
        result[field] = value.strip()[:2000]
    for field in ("usuarios", "funcionalidades", "arquitetura", "fluxos",
                  "premissas", "riscos", "dependencias", "testes", "proximas_etapas"):
        value = data.get(field)
        if not isinstance(value, list) or not 1 <= len(value) <= MAX_PLAN_ITEMS:
            raise ValueError(f"A lista {field} precisa ter de 1 a {MAX_PLAN_ITEMS} itens.")
        items = []
        for item in value:
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"Item inválido em {field}.")
            items.append(item.strip()[:700])
        result[field] = items
    html = data.get("html")
    if not isinstance(html, str) or not html.strip():
        raise ValueError("A IA não entregou o código HTML do protótipo.")
    html = html.strip()
    if len(html.encode("utf-8")) > MAX_HTML_BYTES:
        raise ValueError("O protótipo excede o limite de tamanho permitido.")
    if not re.search(r"<html\b", html, re.IGNORECASE) or not re.search(r"</html\s*>", html, re.IGNORECASE):
        raise ValueError("O protótipo precisa ser um documento HTML completo.")
    if _REMOTE_RESOURCE.search(html):
        raise ValueError("O protótipo contém recursos externos não permitidos.")
    if _NETWORK_API.search(html):
        raise ValueError("O protótipo tentou incluir chamadas de rede. Gere uma versão local isolada.")
    if re.search(r"(?:javascript\s*:|<form\b|\bonsubmit\s*=)", html, re.IGNORECASE):
        raise ValueError("O protótipo contém navegação ou envio de formulário não permitido.")
    if re.search(r"<meta[^>]+http-equiv\s*=\s*[^>]*content-security-policy", html, re.IGNORECASE):
        raise ValueError("O protótipo não pode substituir a política de segurança da prévia.")
    csp = f'<meta http-equiv="Content-Security-Policy" content="{_CSP}">'
    if re.search(r"<head\b[^>]*>", html, re.IGNORECASE):
        html = re.sub(r"(<head\b[^>]*>)", r"\1" + csp + _LOCKDOWN, html, count=1, flags=re.IGNORECASE)
    else:
        html = "<!doctype html><html><head>" + csp + _LOCKDOWN + "</head><body>" + html + "</body></html>"
    result["html"] = html
    result["tipo"] = "prototipo_html_interativo"
    result["sandbox"] = {"scripts": True, "same_origin": False, "network": False, "server_execution": False}
    return result
