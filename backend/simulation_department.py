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
    normalize_interactive_prototype,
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


async def create_simulation_prototype(
    idea: str,
    conversation_context: str,
    generate: Callable[..., Awaitable[tuple[str, str]]],
) -> tuple[dict, str]:
    """Generate, recover once from malformed JSON, then validate the complete prototype."""
    prompt = build_simulation_department_prompt(idea, conversation_context)
    model = os.getenv("NEXUSCORE_SIMULATION_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    raw, used_model = await generate(
        prompt,
        # Qwen's Groq endpoint can reject constrained JSON mode with HTTP 400
        # ("Failed to generate JSON"). The prompt already requires strict JSON;
        # parse and validate the returned text locally instead.
        json_mode=False,
        reasoning_effort="medium",
        model_override=model,
        max_completion_tokens=6144,
    )
    try:
        prototype = normalize_interactive_prototype(raw)
        return prototype, used_model
    except ValueError as first_error:
        recovery = (
            "A resposta anterior não passou na validação. Corrija somente os problemas "
            "de estrutura e entregue um JSON completo, sem Markdown. Preserve o domínio "
            "original. O campo html deve conter uma aplicação completa, responsiva e "
            "interativa, abaixo de 18 KB, sem recursos externos ou chamadas de rede. "
            "Não substitua por painel genérico.\n\n"
            + prompt[:10000]
            + "\n\nERRO DE VALIDAÇÃO: "
            + str(first_error)[:500]
        )
        raw, used_model = await generate(
            recovery,
            json_mode=False,
            reasoning_effort="medium",
            model_override=model,
            max_completion_tokens=6144,
        )
        prototype = normalize_interactive_prototype(raw)
        return prototype, used_model
