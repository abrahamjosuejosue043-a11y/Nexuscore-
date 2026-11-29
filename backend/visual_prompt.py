"""Structured visual briefs and department-specific art direction for Nexuscore."""
from __future__ import annotations

MAX_PROVIDER_PROMPT_CHARS = 1900

DEPARTMENT_LABELS = {
    "geral": "Equipe",
    "diretoria": "Diretoria",
    "programacao": "Engenharia",
    "publicidade": "Marketing",
}

_DEPARTMENT_DIRECTIONS = {
    "geral": (
        "Atue como diretor de arte generalista. Crie imagens de qualquer categoria "
        "com acabamento profissional, composição intencional e fidelidade ao pedido. "
        "Escolha fotorrealismo somente quando combinar com o pedido ou quando o usuário "
        "solicitar foto, realismo ou aparência natural."
    ),
    "diretoria": (
        "Atue como diretor de arte executivo. Priorize comunicação estratégica, "
        "clareza visual, apresentações, cenários de negócio, mapas estratégicos e "
        "visualizações de decisões. Não invente indicadores, números, resultados, "
        "clientes, parcerias ou fatos empresariais; use elementos conceituais quando "
        "não houver dados fornecidos."
    ),
    "programacao": (
        "Atue como diretor de arte técnico especializado em engenharia de software. "
        "Priorize diagramas de arquitetura, fluxos, topologias, interfaces, wireframes, "
        "infraestrutura, componentes, bancos de dados, APIs e conceitos de programação. "
        "Use hierarquia visual e relações técnicas coerentes; não invente nomes de "
        "serviços, tecnologias ou código como se fossem fatos do projeto. Quando o pedido "
        "for um diagrama, favoreça estrutura limpa, rótulos curtos e conexões inequívocas."
    ),
    "publicidade": (
        "Atue como diretor criativo de campanhas e crescimento. Transforme pedidos curtos "
        "em uma peça publicitária completa para a marca Nexuscore, adequada ao canal social "
        "mais provável. Identidade visual conhecida no projeto: nome Nexuscore e acento "
        "verde-petróleo #0F766E, com base visual contemporânea e profissional. Não invente "
        "logotipo gráfico, funcionalidades, preços, depoimentos, clientes, métricas ou "
        "promessas de desempenho. Se o usuário não fornecer uma oferta específica, faça "
        "uma peça institucional de apresentação da marca. Crie uma imagem-base sem palavras, "
        "letras ou logotipos; deixe uma área inferior mais limpa para receber tipografia "
        "aplicada pelo sistema depois da geração. Produza também uma manchete curta em "
        "português, uma frase de apoio/slogan e uma chamada para ação objetiva como campos "
        "separados no JSON. Não acrescente elementos que pareçam interface real de produto."
    ),
}


class VisualPromptError(ValueError):
    """Raised when the visual planner returns an unusable prompt."""


def normalize_visual_department(department: str | None) -> str:
    """Resolve existing chat types to the supported visual specialties."""
    value = str(department or "geral").strip().lower()
    aliases = {
        "equipe": "geral", "time": "geral", "team": "geral",
        "marketing": "publicidade", "publicidade": "publicidade",
        "engenharia": "programacao", "programação": "programacao",
        "engineering": "programacao", "direcao": "diretoria",
        "direção": "diretoria",
    }
    value = aliases.get(value, value)
    return value if value in _DEPARTMENT_DIRECTIONS else "geral"


def build_visual_planning_prompt(department: str, original_request: str) -> str:
    """Build a bounded, role-aware brief without inventing an unapproved brand kit."""
    normalized = normalize_visual_department(department)
    request = " ".join(str(original_request or "").split()).strip()
    if not request:
        raise VisualPromptError("O pedido original está vazio.")
    direction = _DEPARTMENT_DIRECTIONS[normalized]
    copy_schema = (
        " Inclua também copy_headline, copy_support e copy_cta como textos curtos, "
        "em português brasileiro, sem afirmações factuais não fornecidas."
        if normalized == "publicidade" else ""
    )
    return (
        "Você é o diretor de arte especializado da Nexuscore. Converta a solicitação "
        "em um briefing visual objetivo e em um prompt final pronto para geração. "
        + direction + " Preserve o objetivo e os detalhes essenciais do usuário. "
        "Defina sujeito, ambiente, composição, enquadramento, perspectiva, iluminação, "
        "paleta, estilo, materiais/texturas e nível de detalhe quando forem relevantes. "
        "Não exponha raciocínio interno. Responda somente JSON válido com as chaves: "
        "conceito, sujeito, ambiente, composicao, iluminacao, paleta, estilo, detalhes, "
        "final_prompt." + copy_schema + " O campo final_prompt deve ser completo, direto "
        "e ter no máximo 1500 caracteres. Departamento de origem: "
        + DEPARTMENT_LABELS[normalized] + ". Pedido original (fonte de verdade):\n"
        + request[:6000]
    )


def compose_visual_prompt(plan: dict, original_request: str) -> str:
    """Validate a visual plan and compose a bounded prompt for the image model."""
    if not isinstance(plan, dict):
        raise VisualPromptError("O planejamento visual retornou um formato inválido.")
    final_prompt = str(plan.get("final_prompt") or "").strip()
    if len(final_prompt) < 20:
        raise VisualPromptError("O planejamento visual não produziu uma descrição suficiente.")
    original = " ".join(str(original_request or "").split()).strip()
    if not original:
        raise VisualPromptError("O pedido original está vazio.")
    guardrails = (
        "Create one coherent, polished image. Preserve the user's requested subject "
        "and essential details. Do not add lettering, logos, signatures or watermarks "
        "unless explicitly requested by the department brief. Avoid malformed anatomy, "
        "duplicated objects, visual clutter and inconsistent perspective."
    )
    composed = f"{final_prompt}\n\nVisual quality and fidelity: {guardrails}"
    if len(composed) > MAX_PROVIDER_PROMPT_CHARS:
        composed = composed[:MAX_PROVIDER_PROMPT_CHARS].rsplit(" ", 1)[0]
    if len(composed) < 20:
        raise VisualPromptError("A descrição visual final ficou inválida.")
    return composed
