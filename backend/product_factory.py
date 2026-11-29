"""Structured product-planning engine for turning ideas into testable projects.

This module validates AI-produced product blueprints. It does not execute generated
code, call external services, or claim that a prototype has been built.
"""
from __future__ import annotations

import json
from typing import Any

BLUEPRINT_SCHEMA_VERSION = "1.0"
MAX_LIST_ITEMS = 12
MAX_TEXT = 4000

REQUIRED_TEXT_FIELDS = (
    "nome",
    "visao_geral",
    "problema",
    "proposta_valor",
    "tipo_prototipo",
    "descricao_prototipo",
)
ALLOWED_PROTOTYPE_TYPES = {
    "simulador", "dashboard", "aplicacao_web", "api", "aplicacao_mobile",
    "fluxo_interativo", "outro",
}


def build_product_blueprint_prompt(idea: str, project_context: str = "") -> str:
    """Builds a constrained JSON-only prompt for product discovery."""
    clean_idea = str(idea or "").strip()
    if len(clean_idea) < 20:
        raise ValueError("Descreva a ideia com pelo menos 20 caracteres.")
    context = str(project_context or "").strip()[:4000]
    return (
        "Você é o núcleo de Pesquisa, Produto e Engenharia do Nexuscore AI. "
        "Transforme a ideia do proprietário em uma especificação de produto concreta, "
        "testável e honesta. Não responda como uma conversa; produza um blueprint de produto. "
        "Não invente pesquisas de mercado, concorrentes verificados, clientes, métricas, "
        "preços, integrações existentes ou resultados. Marque dados desconhecidos como "
        "'a validar'. Separe funcionalidades do MVP, evoluções futuras e dependências externas. "
        "Não gere código executável nesta etapa e não diga que o protótipo já existe. "
        "Inclua critérios de aceitação observáveis e um plano de validação. "
        "A resposta deve ser SOMENTE JSON válido, sem Markdown, seguindo exatamente esta estrutura: "
        '{"nome":"...","visao_geral":"...","problema":"...","usuarios":["..."],'
        '"proposta_valor":"...","tipo_prototipo":"simulador|dashboard|aplicacao_web|api|aplicacao_mobile|fluxo_interativo|outro",'
        '"descricao_prototipo":"...","fluxos_principais":[{"nome":"...","etapas":["..."]}],'
        '"modulos":[{"nome":"...","responsabilidade":"..."}],"mvp":["..."],'
        '"evolucoes_futuras":["..."],"criterios_aceitacao":["..."],'
        '"riscos":["..."],"dependencias_externas":["..."],"premissas":["..."],'
        '"plano_validacao":["..."],"proximas_etapas":["..."]}. '
        "Use 2 a 6 fluxos, 3 a 8 módulos, 3 a 8 itens de MVP e 3 a 8 critérios de aceitação. "
        "Se a ideia envolver finanças, inclua custos de negociação, spread, slippage, risco, "
        "dados de mercado e limites regulatórios como pontos a validar. "
        "\n\nIDEIA ORIGINAL DO PROPRIETÁRIO:\n" + clean_idea[:8000]
        + ("\n\nCONTEXTO DO PROJETO:\n" + context if context else "")
    )


def _text(value: Any, field: str, required: bool = False) -> str:
    if not isinstance(value, str):
        if required:
            raise ValueError(f"Campo obrigatório inválido: {field}.")
        return ""
    result = value.strip()
    if required and not result:
        raise ValueError(f"Campo obrigatório ausente: {field}.")
    return result[:MAX_TEXT]


def _string_list(value: Any, field: str, minimum: int = 0) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"Campo deve ser uma lista: {field}.")
    cleaned = []
    for item in value[:MAX_LIST_ITEMS]:
        if not isinstance(item, str) or not item.strip():
            continue
        cleaned.append(item.strip()[:1000])
    if len(cleaned) < minimum:
        raise ValueError(f"Informe pelo menos {minimum} itens em {field}.")
    return cleaned


def _object_list(value: Any, field: str, keys: tuple[str, ...],
                 minimum: int, maximum: int) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise ValueError(f"Campo deve ser uma lista: {field}.")
    result = []
    for item in value[:maximum]:
        if not isinstance(item, dict):
            continue
        normalized = {key: _text(item.get(key), f"{field}.{key}", required=True) for key in keys}
        if field == "fluxos_principais":
            normalized["etapas"] = _string_list(item.get("etapas"), f"{field}.etapas", 2)
        result.append(normalized)
    if len(result) < minimum:
        raise ValueError(f"Informe pelo menos {minimum} registros em {field}.")
    return result


def normalize_product_blueprint(payload: Any) -> dict[str, Any]:
    """Validates and bounds a product blueprint before persistence or display."""
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except (TypeError, ValueError) as exc:
            raise ValueError("A IA não retornou JSON válido para o blueprint.") from exc
    if not isinstance(payload, dict):
        raise ValueError("O blueprint precisa ser um objeto JSON.")

    result = {
        "schema_version": BLUEPRINT_SCHEMA_VERSION,
        **{
            field: _text(payload.get(field), field, required=True)
            for field in REQUIRED_TEXT_FIELDS
        },
    }
    prototype_type = result["tipo_prototipo"].lower()
    if prototype_type not in ALLOWED_PROTOTYPE_TYPES:
        raise ValueError("Tipo de protótipo não permitido.")
    result["tipo_prototipo"] = prototype_type
    result["usuarios"] = _string_list(payload.get("usuarios"), "usuarios", 1)
    result["fluxos_principais"] = _object_list(
        payload.get("fluxos_principais"), "fluxos_principais",
        ("nome",), 2, 6,
    )
    result["modulos"] = _object_list(
        payload.get("modulos"), "modulos", ("nome", "responsabilidade"), 3, 8
    )
    for field in (
        "mvp", "evolucoes_futuras", "criterios_aceitacao", "riscos",
        "dependencias_externas", "premissas", "plano_validacao", "proximas_etapas",
    ):
        minimum = 3 if field in {"mvp", "criterios_aceitacao", "plano_validacao"} else 0
        result[field] = _string_list(payload.get(field, []), field, minimum)
    return result


def serialize_product_blueprint(blueprint: dict[str, Any]) -> bytes:
    """Stable UTF-8 JSON representation for the Nexuscore artifact store."""
    normalized = normalize_product_blueprint(blueprint)
    return (json.dumps(normalized, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
