"""Creative art direction and department-specific visual briefs for Nexuscore."""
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
        "Atue como diretor de arte generalista sênior, não como gerador de imagens genéricas. "
        "Procure uma ideia visual memorável e específica para o pedido. Defina um "
        "conceito visual forte, um ponto focal claro, profundidade em primeiro plano, "
        "plano médio e fundo, iluminação intencional, materiais convincentes e uma "
        "composição com personalidade. Evite clichês, imagens de banco genéricas, "
        "objetos flutuantes sem função, excesso de elementos e aparência de template. "
        "Escolha fotorrealismo, ilustração, 3D ou linguagem editorial conforme a intenção."
    ),
    "diretoria": (
        "Atue como diretor de arte executivo e designer de informação. Transforme "
        "conceitos estratégicos em narrativas visuais claras e sofisticadas: metáforas "
        "visuais relevantes, mapas, diagramas, cenários e apresentações com hierarquia "
        "forte. Não use ícones genéricos como substituto de conteúdo. Não invente "
        "indicadores, números, resultados, clientes, parcerias ou fatos empresariais; "
        "use elementos conceituais quando não houver dados fornecidos."
    ),
    "programacao": (
        "Atue como diretor de arte técnico especializado em engenharia de software. "
        "Crie diagramas e visualizações técnicas com arquitetura legível, relações "
        "precisas, agrupamentos claros, camadas, fluxos e hierarquia visual. Para "
        "conceitos abstratos, use metáforas visuais originais mas tecnicamente coerentes. "
        "Evite circuitos aleatórios, telas falsas cheias de texto e estética cyberpunk "
        "genérica. Não invente nomes de serviços, tecnologias ou código como fatos."
    ),
    "publicidade": (
        "Atue como diretor criativo de campanhas e crescimento em uma agência de publicidade de alto nível. "
        "Transforme o pedido curto em uma campanha visual com ideia central memorável, "
        "conceito criativo, gancho visual, composição editorial ousada e acabamento "
        "profissional. Não produza apenas um fundo genérico com um painel de texto. "
        "Escolha uma direção de arte específica entre fotografia publicitária premium, "
        "editorial contemporâneo, colagem conceitual, still-life 3D sofisticado, "
        "composição tipográfica ousada ou campanha cinematográfica, conforme a ideia. "
        "Varie enquadramento, escala, ponto de vista, contraste, profundidade e espaço "
        "negativo; use um único foco visual forte e detalhes que contem uma história. "
        "Identidade conhecida: nome Nexuscore e acento verde-petróleo #0F766E; não "
        "presuma logo, fontes ou paleta oficial completa. Não invente funcionalidades, "
        "preços, clientes, métricas ou promessas. Se não houver oferta específica, "
        "crie uma campanha institucional de apresentação da marca. A imagem-base deve "
        "ser visualmente completa e sem palavras, letras ou logotipos; reserve espaço "
        "negativo de forma integrada à composição, na posição escolhida para a tipografia. "
        "Retorne copy_headline, copy_support e copy_cta em campos separados, em português "
        "brasileiro. Escolha layout entre left-rail, right-rail, top-banner, bottom-banner "
        "e poster, alinhado ao espaço negativo da imagem."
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
    """Build a high-level creative brief with explicit, varied art direction."""
    normalized = normalize_visual_department(department)
    request = " ".join(str(original_request or "").split()).strip()
    if not request:
        raise VisualPromptError("O pedido original está vazio.")
    direction = _DEPARTMENT_DIRECTIONS[normalized]
    copy_schema = (
        " Inclua também creative_direction, visual_hook e layout, além de copy_headline, "
        "copy_support e copy_cta. O campo layout deve ser um destes: left-rail, "
        "right-rail, top-banner, bottom-banner, poster. A copy deve ser curta, específica "
        "e em português brasileiro, sem afirmações factuais não fornecidas. "
        "Como o pedido é uma campanha, inclua também campaign_name, campaign_objective, "
        "target_audience, key_message, campaign_explanation, execution_steps, "
        "content_calendar, success_metrics e cta_strategy. execution_steps, "
        "content_calendar e success_metrics devem ser listas de textos curtos. "
        "Explique como produzir, publicar e acompanhar a campanha. Não invente clientes, "
        "cases, funcionalidades, preços, resultados, números históricos ou métricas reais. "
        "Se sugerir metas numéricas, identifique-as explicitamente como hipóteses a validar."
        if normalized == "publicidade" else
        " Inclua também creative_direction e visual_hook para explicitar a ideia visual."
    )
    return (
        "Você é diretor de criação e diretor de arte especializado da Nexuscore. "
        "Não entregue a primeira solução óbvia. Antes de escrever o prompt, escolha "
        "uma ideia visual singular que traduza o pedido e uma linguagem estética coerente. "
        "O resultado deve parecer uma peça criada por um estúdio profissional, não um "
        "template genérico. Preserve o objetivo e os detalhes essenciais do usuário. "
        + direction + " Defina sujeito, cenário, conceito, composição, enquadramento, "
        "perspectiva, escala, ponto focal, profundidade, iluminação, paleta, materiais, "
        "texturas e detalhes de acabamento quando forem relevantes. Pense em primeiro "
        "plano, plano médio e fundo; use assimetria, contraste e espaço negativo com "
        "intenção. Não acrescente elementos decorativos sem função. Não exponha raciocínio "
        "interno. Responda somente JSON válido com as chaves: conceito, creative_direction, "
        "visual_hook, sujeito, ambiente, composicao, iluminacao, paleta, estilo, detalhes, "
        "final_prompt." + copy_schema + " O campo final_prompt deve descrever somente o "
        "conteúdo visual, sem instruir o modelo a escrever texto; máximo 1500 caracteres. "
        "Departamento: " + DEPARTMENT_LABELS[normalized] +
        ". Pedido original (fonte de verdade):\n" + request[:6000]
    )


def compose_visual_prompt(plan: dict, original_request: str) -> str:
    """Validate and enrich a visual plan into a bounded image-model prompt."""
    if not isinstance(plan, dict):
        raise VisualPromptError("O planejamento visual retornou um formato inválido.")
    final_prompt = str(plan.get("final_prompt") or "").strip()
    if len(final_prompt) < 20:
        raise VisualPromptError("O planejamento visual não produziu uma descrição suficiente.")
    original = " ".join(str(original_request or "").split()).strip()
    if not original:
        raise VisualPromptError("O pedido original está vazio.")
    creative_direction = " ".join(str(plan.get("creative_direction") or "").split()).strip()
    visual_hook = " ".join(str(plan.get("visual_hook") or "").split()).strip()
    art_direction = " ".join(part for part in (creative_direction, visual_hook) if part)
    quality = (
        "Create a distinctive, art-directed image with a memorable visual idea, "
        "clear focal hierarchy, intentional asymmetry, layered depth, convincing "
        "materials, refined lighting, rich but controlled detail and professional "
        "composition. Avoid generic stock-photo aesthetics, template layouts, random "
        "floating icons, repetitive centered compositions and visual clichés. "
        "Preserve the user's requested subject and essential relationships exactly."
    )
    composed = " ".join(part for part in (final_prompt, art_direction, quality) if part)
    if len(composed) > MAX_PROVIDER_PROMPT_CHARS:
        composed = composed[:MAX_PROVIDER_PROMPT_CHARS].rsplit(" ", 1)[0]
    if len(composed) < 20:
        raise VisualPromptError("A descrição visual final ficou inválida.")
    return composed



def format_marketing_campaign_response(plan: dict) -> str:
    """Render the strategy and execution plan that accompanies a generated campaign image."""
    if not isinstance(plan, dict):
        raise VisualPromptError("O planejamento da campanha está inválido.")

    def field(name: str, fallback: str, limit: int = 700) -> str:
        value = " ".join(str(plan.get(name) or "").split()).strip()
        return value[:limit] if value else fallback

    def items(name: str, fallback: list[str], limit: int = 5) -> list[str]:
        raw = plan.get(name)
        if not isinstance(raw, list):
            raw = fallback
        cleaned = []
        for value in raw[:limit]:
            text = " ".join(str(value or "").split()).strip()
            if text:
                cleaned.append(text[:260])
        return cleaned or fallback

    def bullet_list(values: list[str]) -> str:
        return "\\n".join(f"- {value}" for value in values)

    campaign_name = field("campaign_name", "Apresentação da Nexuscore")
    objective = field(
        "campaign_objective",
        "Apresentar a Nexuscore AI e gerar interesse qualificado pela plataforma.",
    )
    audience = field(
        "target_audience",
        "Pessoas e empresas interessadas em aplicar inteligência artificial em seus processos.",
    )
    message = field(
        "key_message",
        "Conheça a Nexuscore AI: inteligência central e execução coordenada.",
    )
    explanation = field(
        "campaign_explanation",
        "A campanha apresenta a marca por meio de uma mensagem simples, demonstração visual do produto e convite para conhecer a plataforma.",
    )
    steps = items(
        "execution_steps",
        [
            "Definir a oferta e confirmar quais funcionalidades podem ser demonstradas publicamente.",
            "Produzir a arte e revisar textos, identidade e alegações antes da publicação.",
            "Publicar o criativo e acompanhar comentários, cliques e contatos recebidos.",
            "Comparar os resultados com a linha de base e ajustar a próxima peça.",
        ],
    )
    calendar = items(
        "content_calendar",
        [
            "Post 1: apresentação da marca e proposta de valor.",
            "Post 2: demonstração de um fluxo real da plataforma, com dados autorizados.",
            "Stories: bastidores, pergunta ao público e convite para conhecer a Nexuscore.",
        ],
    )
    metrics = items(
        "success_metrics",
        [
            "Alcance e visualizações do conteúdo.",
            "Cliques no link e visitas à página.",
            "Mensagens recebidas e contatos qualificados.",
        ],
    )
    cta_strategy = field(
        "cta_strategy",
        "Use um único convite claro: conhecer a plataforma ou solicitar uma demonstração.",
    )
    return (
        f"**Campanha: {campaign_name}**\\n\\n"
        f"**Objetivo**\\n{objective}\\n\\n"
        f"**Público-alvo**\\n{audience}\\n\\n"
        f"**Mensagem principal**\\n{message}\\n\\n"
        f"**Conceito da campanha**\\n{explanation}\\n\\n"
        f"**Como executar**\\n{bullet_list(steps)}\\n\\n"
        f"**Plano de conteúdo**\\n{bullet_list(calendar)}\\n\\n"
        f"**Como medir**\\n{bullet_list(metrics)}\\n\\n"
        f"**Chamada para ação**\\n{cta_strategy}\\n\\n"
        "_As metas e hipóteses devem ser validadas com dados reais antes de virar promessa publicitária._"
    )
