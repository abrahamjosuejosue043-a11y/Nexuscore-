"""Universal, sandboxed HTML prototypes generated from open-ended product ideas.

Generated code is never executed on the server. The browser preview runs in an
opaque-origin iframe with scripts enabled but network, parent access and forms
blocked by sandbox/CSP.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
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
    context = str(conversation_context or "").strip()[:14000]
    return (
        "Você é o núcleo integrado de Pesquisa, Produto, UX, Arquitetura e Engenharia da Nexuscore. "
        "Converta a ideia original em um produto demonstrável, não em um painel genérico de métricas. "
        "O domínio é aberto: deduza o contexto a partir da ideia; não force trading nem reutilize templates de estoque, finanças ou qualquer outro domínio sem relação. "
        "Antes do código, defina objetivo, usuários, proposta de valor, módulos, regras de negócio, fluxos, estados, validações, exceções e critérios de sucesso coerentes com o domínio. "
        "O plano deve ser específico: explique decisões de arquitetura, etapas de execução em ordem, riscos, dependências reais e perguntas ainda não respondidas. "
        "Não invente pesquisas, fontes consultadas, estatísticas, integrações, credenciais ou fatos. Quando houver um bloco PESQUISA EXTERNA REALIZADA no contexto, use apenas as evidências e URLs nele contidas, confira se são pertinentes ao domínio e registre fontes relevantes no plano; se não houver esse bloco, não alegue pesquisa concluída e registre-a como pendente quando necessária. "
        "Crie uma direção visual original e específica para a ideia e forneça visual_prompt em português ou inglês, descrevendo uma imagem ilustrativa conceitual sem texto, adequada para gerar uma peça visual coerente com o produto. "
        "Depois construa um protótipo HTML interativo: uma aplicação HTML completa e responsiva, com identidade visual própria, navegação interna se fizer sentido, componentes específicos do domínio, dados demonstrativos claramente identificados e JavaScript funcional. "
        "Os controles precisam produzir efeitos observáveis e coerentes com regras do domínio; não basta alterar números sem relação entre si. Inclua estados vazios, validação de entradas, feedback de ações, pelo menos um fluxo completo de ponta a ponta e visualizações úteis quando fizerem sentido. "
        "O protótipo deve ser autocontido, CSS e JavaScript inline, sem dependências externas. Dados simulados devem estar claramente identificados como demonstração. "
        "Não invente integrações reais, autenticação, pagamentos, dados de mercado, pesquisas concluídas ou conexões externas. Se a ideia depender disso, represente a integração como mock e liste-a como dependência a validar. "
        "Não use fetch, XHR, WebSocket, EventSource, iframes, scripts externos, imagens remotas, fontes remotas, imports, formulários de envio ou navegação para fora. Não inclua segredos. O protótipo roda isolado no navegador. "
        "Não use rótulos abstratos como volume, capacidade, esforço, entradas e resultados, a menos que sejam conceitos naturais da ideia. Não apresente scaffold genérico como produto especializado. "
        "Responda SOMENTE JSON válido com chaves: nome, resumo, objetivo, problema, proposta_valor, usuarios (array strings), modulos (array strings), funcionalidades (array strings), regras_negocio (array strings), arquitetura (array strings), fluxos (array strings), plano_execucao (array strings), pesquisa_pendente (array strings), premissas (array strings), riscos (array strings), dependencias (array strings), testes (array strings), proximas_etapas (array strings), visual_prompt (string), html (string com documento HTML completo). "
        "Cada lista deve ter de 1 a 6 itens. visual_prompt deve ter de 40 a 1200 caracteres. Mantenha o HTML compacto (idealmente abaixo de 18 KB), mas funcional.\n\n"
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


class _PrototypeHTMLInspector(HTMLParser):
    """Collect structural facts without executing generated markup or scripts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_open = False
        self.html_close = False
        self.body_open = False
        self.body_close = False
        self.controls = 0
        self.ids: set[str] = set()
        self.duplicate_ids: set[str] = set()
        self.scripts: list[tuple[str, str]] = []
        self._script_type = ""
        self._script_parts: list[str] = []
        self._inside_script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "html":
            self.html_open = True
        elif tag == "body":
            self.body_open = True
        if tag in {"button", "input", "select", "textarea"} or values.get("role") in {"button", "switch", "checkbox", "tab"}:
            self.controls += 1
        element_id = values.get("id")
        if element_id:
            if element_id in self.ids:
                self.duplicate_ids.add(element_id)
            self.ids.add(element_id)
        if tag == "script":
            self._inside_script = True
            self._script_type = (values.get("type") or "").lower()
            self._script_parts = []

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self._inside_script:
            self._script_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "html":
            self.html_close = True
        elif tag == "body":
            self.body_close = True
        elif tag == "script" and self._inside_script:
            self.scripts.append((self._script_type, "".join(self._script_parts)))
            self._inside_script = False
            self._script_type = ""
            self._script_parts = []


def validate_prototype_quality(html: str) -> dict[str, Any]:
    """Validate document structure and inline JavaScript syntax without executing it.

    Node's --check parses source only; it does not run the generated application.
    When Node is unavailable, static HTML checks still run and the report says so.
    """
    inspector = _PrototypeHTMLInspector()
    try:
        inspector.feed(html)
        inspector.close()
    except Exception as exc:
        raise ValueError(f"HTML malformado: {str(exc)[:180]}") from exc

    if not (inspector.html_open and inspector.html_close):
        raise ValueError("O documento HTML precisa abrir e fechar a estrutura <html>.")
    if not (inspector.body_open and inspector.body_close):
        raise ValueError("O documento HTML precisa conter uma estrutura <body> completa.")
    if inspector.duplicate_ids:
        duplicates = ", ".join(sorted(inspector.duplicate_ids)[:5])
        raise ValueError(f"O HTML contém IDs duplicados: {duplicates}.")
    scripts = [
        source for script_type, source in inspector.scripts
        if script_type not in {"application/json", "application/ld+json"} and source.strip()
    ]
    if not scripts:
        raise ValueError("O protótipo precisa conter JavaScript inline funcional.")
    has_interaction = inspector.controls > 0 or any(
        re.search(r"\.addEventListener\s*\(|\bon(?:click|change|input|submit)\s*=", source, re.IGNORECASE)
        for source in scripts
    )
    if not has_interaction:
        raise ValueError("O protótipo não apresenta controles ou eventos interativos detectáveis.")

    node = shutil.which("node")
    syntax_status = "not_checked_node_unavailable"
    if node:
        for index, source in enumerate(scripts, start=1):
            try:
                checked = subprocess.run(
                    [node, "--check", "-"],
                    input=source,
                    text=True,
                    capture_output=True,
                    timeout=5,
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise ValueError(f"A verificação sintática do JavaScript {index} excedeu 5 segundos.") from exc
            if checked.returncode != 0:
                detail = (checked.stderr or checked.stdout or "erro sintático desconhecido").strip()
                raise ValueError(f"JavaScript inválido no bloco {index}: {detail[:260]}")
        syntax_status = "valid"

    return {
        "document_structure": "valid",
        "inline_scripts": len(scripts),
        "interactive_controls": inspector.controls,
        "javascript_syntax": syntax_status,
        "executed_on_server": False,
    }


def normalize_interactive_prototype_plan(payload: Any) -> dict[str, Any]:
    """Validate the domain-specific product brief before generating its UI."""
    data = _parse_payload(payload)
    result: dict[str, Any] = {}
    for field in ("nome", "resumo", "objetivo", "problema", "proposta_valor"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Campo obrigatório ausente: {field}.")
        result[field] = value.strip()[:2000]
    for field in ("usuarios", "modulos", "funcionalidades", "regras_negocio", "arquitetura", "fluxos",
                  "plano_execucao", "pesquisa_pendente", "premissas", "riscos", "dependencias", "testes", "proximas_etapas"):
        value = data.get(field)
        if not isinstance(value, list) or not 1 <= len(value) <= MAX_PLAN_ITEMS:
            raise ValueError(f"A lista {field} precisa ter de 1 a {MAX_PLAN_ITEMS} itens.")
        items = []
        for item in value:
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"Item inválido em {field}.")
            items.append(item.strip()[:700])
        result[field] = items
    visual_prompt = data.get("visual_prompt")
    if not isinstance(visual_prompt, str) or len(visual_prompt.strip()) < 40:
        raise ValueError("A IA não entregou uma direção visual específica para a ideia.")
    result["visual_prompt"] = visual_prompt.strip()[:1200]
    return result


def extract_interactive_html(payload: Any) -> str:
    """Extract only the HTML deliverable from the second generation stage."""
    data = _parse_payload(payload)
    html = data.get("html")
    if not isinstance(html, str) or not html.strip():
        raise ValueError("A etapa de interface não entregou o código HTML do protótipo.")
    return html.strip()


def normalize_interactive_prototype(payload: Any) -> dict[str, Any]:
    data = _parse_payload(payload)
    result = normalize_interactive_prototype_plan(data)
    html = extract_interactive_html(data)
    if len(html.encode("utf-8")) > MAX_HTML_BYTES:
        raise ValueError("O protótipo excede o limite de tamanho permitido.")
    if not re.search(r"<html\\b", html, re.IGNORECASE) or not re.search(r"</html\\s*>", html, re.IGNORECASE):
        raise ValueError("O protótipo precisa ser um documento HTML completo.")
    if _REMOTE_RESOURCE.search(html):
        raise ValueError("O protótipo contém recursos externos não permitidos.")
    if _NETWORK_API.search(html):
        raise ValueError("O protótipo tentou incluir chamadas de rede. Gere uma versão local isolada.")
    if re.search(r"(?:javascript\\s*:|<form\\b|\\bonsubmit\\s*=)", html, re.IGNORECASE):
        raise ValueError("O protótipo contém navegação ou envio de formulário não permitido.")
    if re.search(r"<meta[^>]+http-equiv\\s*=\\s*[^>]*content-security-policy", html, re.IGNORECASE):
        raise ValueError("O protótipo não pode substituir a política de segurança da prévia.")
    csp = f'<meta http-equiv="Content-Security-Policy" content="{_CSP}">'
    if re.search(r"<head\\b[^>]*>", html, re.IGNORECASE):
        html = re.sub(r"(<head\\b[^>]*>)", r"\\1" + csp + _LOCKDOWN, html, count=1, flags=re.IGNORECASE)
    else:
        html = "<!doctype html><html><head>" + csp + _LOCKDOWN + "</head><body>" + html + "</body></html>"
    result["html"] = html
    result["validacao_qualidade"] = validate_prototype_quality(html)
    result["tipo"] = "prototipo_html_interativo"
    result["sandbox"] = {"scripts": True, "same_origin": False, "network": False, "server_execution": False}
    return result
