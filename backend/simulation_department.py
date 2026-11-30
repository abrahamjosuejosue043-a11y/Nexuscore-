"""Isolated Simulation Department for explicit, CEO-requested interactive prototypes.

The central Nexuscore decides whether a request is an ordinary idea or an explicit
request for a simulation. This module owns the simulation brief, model call and
strict HTML validation. Generated HTML is previewed only in the existing opaque,
network-disabled browser sandbox.
"""
from __future__ import annotations

import os
import re
import unicodedata
from typing import Awaitable, Callable

from backend.interactive_prototypes import (
    build_interactive_prototype_prompt,
    build_interactive_prototype_plan_prompt,
    build_interactive_prototype_html_prompt,
    extract_interactive_html,
    normalize_interactive_prototype,
    normalize_interactive_prototype_plan,
    validate_prototype_domain_alignment,
)

DEPARTMENT_ID = "simulacao"
DEPARTMENT_NAME = "Departamento de Simulação"
DEFAULT_MODEL = "qwen/qwen3.8-27b"


def _plain(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(value or "").lower())
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def is_explicit_simulation_request(text: str) -> bool:
    """Route explicit simulations and requests for a runnable, self-contained HTML app."""
    value = _plain(text)
    if not value or "?" in value:
        return False
    explicit_output = re.search(
        r"\b(?:simulacao|simulador|simular|simule|emulacao|emulador|emular|"
        r"prototipo html|prototipo interativo|demo interativa|demonstracao interativa|"
        r"aplicacao demonstrativa|app demonstrativo|pre visualizacao funcional|"
        r"aplicacao html|aplicativo html|app html|aplicacao web interativa|"
        r"interface interativa diretamente nesta conversa)\b",
        value,
    )
    creation = re.search(
        r"\b(?:crie|criar|cria|construa|construir|desenvolva|desenvolver|"
        r"gere|gerar|faca|fazer|monte|montar|implemente|implementar|"
        r"quero|preciso|prepare|preparar|produza|produzir|execute|executar)\b",
        value,
    )
    return bool(explicit_output and creation)


def build_simulation_department_prompt(idea: str, conversation_context: str = "") -> str:
    """Build a domain-open brief for the isolated simulation department."""
    prompt = build_interactive_prototype_prompt(idea, conversation_context)
    return (
        "DEPARTAMENTO RESPONSÁVEL: Departamento de Simulação. "
        "A Nexuscore central já encaminhou uma solicitação explícita do CEO. "
        "Trabalhe exclusivamente no domínio descrito pelo CEO. Não reutilize "
        "simuladores de trading, estoque, finanças ou qualquer outro tema como template. "
        "Entregue um plano específico e um documento HTML completo, visual e funcional. "
        "O HTML deve implementar os fluxos centrais do domínio, com controles que "
        "alterem estado e resultados de forma coerente, validação, feedback e dados "
        "de demonstração identificados. Não entregue apenas um painel de sliders. "
        "Mantenha o HTML abaixo de 18 KB e priorize um fluxo funcional de ponta a ponta.\n\n"
        + prompt
    )


def build_simulation_department_plan_prompt(idea: str, conversation_context: str = "") -> str:
    """Build the first-stage domain analysis and product specification."""
    return (
        "DEPARTAMENTO RESPONSÁVEL: Departamento de Simulação. "
        "A Nexuscore encaminhou uma solicitação explícita. Primeiro compreenda o produto; não escreva código nesta etapa. "
        "Não reutilize templates de trading, estoque, finanças ou qualquer outro domínio sem relação. "
        + build_interactive_prototype_plan_prompt(idea, conversation_context)
    )


def build_simulation_department_html_prompt(
    idea: str, plan: dict, conversation_context: str = ""
) -> str:
    """Build the second-stage prompt that implements the approved product brief."""
    return (
        "DEPARTAMENTO RESPONSÁVEL: Departamento de Simulação. "
        "Implemente o plano validado em uma aplicação HTML completa, visual e funcional. "
        "Priorize um fluxo de ponta a ponta e controles ligados às regras reais do domínio; não entregue apenas um painel de sliders. "
        + build_interactive_prototype_html_prompt(idea, plan, conversation_context)
    )


async def create_simulation_prototype(
    idea: str,
    conversation_context: str,
    generate: Callable[..., Awaitable[tuple[str, str]]],
) -> tuple[dict, str]:
    """Plan the product first, generate its HTML separately, then validate both deliverables."""
    model = os.getenv("NEXUSCORE_SIMULATION_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    plan_prompt = build_simulation_department_plan_prompt(idea, conversation_context)
    raw_plan, plan_model = await generate(
        plan_prompt,
        json_mode=False,
        reasoning_effort="medium",
        model_override=model,
        max_completion_tokens=4096,
    )
    try:
        plan = normalize_interactive_prototype_plan(raw_plan)
    except ValueError as first_error:
        plan_recovery = (
            "O plano do produto não passou na validação. Corrija apenas o JSON do plano, "
            "sem escrever HTML ou código. Preserve a ideia e o domínio original. "
            "Retorne todas as chaves obrigatórias com arrays de strings completos.\n\n"
            + plan_prompt[:11000]
            + "\n\nERRO DE VALIDAÇÃO: "
            + str(first_error)[:500]
        )
        raw_plan, plan_model = await generate(
            plan_recovery,
            json_mode=False,
            reasoning_effort="medium",
            model_override=model,
            max_completion_tokens=4096,
        )
        plan = normalize_interactive_prototype_plan(raw_plan)

    # Bloqueia incompatibilidade de domínio antes de gastar tokens na geração do HTML.
    validate_prototype_domain_alignment(idea, plan)

    html_prompt = build_simulation_department_html_prompt(
        idea, plan, conversation_context
    )
    raw_html, html_model = await generate(
        html_prompt,
        json_mode=False,
        reasoning_effort="medium",
        model_override=model,
        max_completion_tokens=6144,
    )
    try:
        html = extract_interactive_html(raw_html)
        prototype = normalize_interactive_prototype({**plan, "html": html})
    except ValueError as first_error:
        html_recovery = (
            "O HTML gerado não passou na validação estrutural, de segurança ou de JavaScript. "
            "Corrija somente a aplicação HTML. Preserve o plano e o domínio. "
            "Retorne SOMENTE JSON válido com a chave html contendo o documento completo, "
            "responsivo, funcional, sem recursos externos ou chamadas de rede. "
            "Não reduza o produto a um painel genérico.\n\n"
            + html_prompt[:12000]
            + "\n\nERRO DE VALIDAÇÃO: "
            + str(first_error)[:700]
        )
        raw_html, html_model = await generate(
            html_recovery,
            json_mode=False,
            reasoning_effort="medium",
            model_override=model,
            max_completion_tokens=6144,
        )
        html = extract_interactive_html(raw_html)
        prototype = normalize_interactive_prototype({**plan, "html": html})

    # Verifica novamente o plano e o HTML final: o código também pode desviar do briefing.
    validate_prototype_domain_alignment(idea, prototype, prototype["html"])

    used_model = html_model if plan_model == html_model else f"{plan_model} / {html_model}"
    return prototype, used_model
