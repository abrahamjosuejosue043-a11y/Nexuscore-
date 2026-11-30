"""Structured product-planning engine for turning ideas into testable projects.

This module validates AI-produced product blueprints. It does not execute generated
code, call external services, or claim that a prototype has been built.
"""
from __future__ import annotations

import json
from typing import Any

from backend.simulation_engine import SimulationError, normalize_simulation_model

BLUEPRINT_SCHEMA_VERSION = "1.1"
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
        '"plano_validacao":["..."],"proximas_etapas":["..."],"simulacao":{"titulo":"...","descricao":"...","unidade_tempo":"...","estado_inicial":{"capital":1000},"parametros":[],"regras":[{"alvo":"capital","operacao":"somar","valor":1}],"metricas":[{"chave":"capital","nome":"Capital","variavel":"capital","unidade":"..."}]}}. '
        "Use 2 a 6 fluxos, 3 a 8 módulos, 3 a 8 itens de MVP e 3 a 8 critérios de aceitação. "
        "Para tipo_prototipo=simulador, simulacao é obrigatória e deve ser um modelo declarativo numérico, "
        "nunca código: {titulo,descricao,unidade_tempo,estado_inicial:{variavel:numero},"
        "parametros:[{chave,nome,valor_inicial,minimo,maximo,passo}],"
        "regras:[{alvo,operacao,origem OU valor,condicao opcional:{variavel,operador,valor}}],"
        "metricas:[{chave,nome,variavel,unidade}]}. "
        "Operações permitidas: somar, subtrair, multiplicar, dividir, definir, minimo, maximo, variacao_percentual. "
        "Operadores de condição permitidos: lt, lte, gt, gte, eq, neq. "
        "Use 1 a 20 variáveis de estado, até 12 parâmetros, 1 a 48 regras e 1 a 12 métricas. "
        "Cada regra altera uma variável de estado existente e usa exatamente uma origem (outra variável/parâmetro) ou valor numérico. "
        "Não inclua expressões, funções, scripts, código, loops ou chamadas externas. Para tipos diferentes de simulador, use simulacao:null. "
        "Se a ideia envolver finanças, inclua custos de negociação, spread, slippage, risco, "
        "dados de mercado e limites regulatórios como pontos a validar; não prometa previsões nem retornos. "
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
        raw_text = payload.strip()
        try:
            payload = json.loads(raw_text)
        except (TypeError, ValueError):
            # Recupera respostas em texto simples que vieram cercadas por Markdown
            # ou por uma frase introdutória; a validação abaixo continua obrigatória.
            start = raw_text.find("{")
            end = raw_text.rfind("}")
            if start < 0 or end <= start:
                raise ValueError("A IA não retornou JSON válido para o blueprint.")
            try:
                payload = json.loads(raw_text[start:end + 1])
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
    raw_simulation = payload.get("simulacao")
    if prototype_type == "simulador":
        try:
            result["simulacao"] = normalize_simulation_model(raw_simulation)
        except SimulationError as exc:
            raise ValueError(f"O modelo de simulação não passou pelas regras de segurança: {exc}") from exc
    else:
        result["simulacao"] = None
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



def is_inventory_simulation_idea(idea: str) -> bool:
    """Recognizes inventory/retail simulation requests for deterministic fallback."""
    normalized = str(idea or "").casefold()
    terms = ("estoque", "inventario", "inventário", "reposição", "reposicao", "loja", "armazem", "armazém")
    return any(term in normalized for term in terms)


def build_inventory_simulator_blueprint(idea: str) -> dict[str, Any]:
    """Builds a real, deterministic stock-flow simulator without an LLM dependency."""
    blueprint = {
        "nome": "Simulador operacional de estoque",
        "visao_geral": (
            "Simulador determinístico por período para testar demanda, ponto de pedido, "
            "prazo de reposição, perdas por falta e custo de armazenagem."
        ),
        "problema": "Evitar decisões de compra baseadas apenas em estimativas sem testar cenários.",
        "proposta_valor": "Executar cenários reproduzíveis e observar estoque, perdas e custos a cada período.",
        "tipo_prototipo": "simulador",
        "descricao_prototipo": "Modelo de estoque por períodos com demanda, reposição condicionada e métricas acumuladas.",
        "usuarios": ["Gestor de loja", "Responsável por compras", "Analista de operações"],
        "fluxos_principais": [
            {"nome": "Configurar operação", "etapas": ["Definir estoque inicial", "Ajustar demanda e parâmetros de reposição"]},
            {"nome": "Executar cenários", "etapas": ["Executar períodos", "Comparar estoque, perdas e custos"]},
        ],
        "modulos": [
            {"nome": "Estado do estoque", "responsabilidade": "Mantém saldo disponível e pedidos em trânsito."},
            {"nome": "Demanda", "responsabilidade": "Desconta a demanda de cada período e registra vendas não atendidas."},
            {"nome": "Reposição", "responsabilidade": "Abre pedido ao atingir o ponto de pedido e recebe após o prazo configurado."},
            {"nome": "Custos", "responsabilidade": "Acumula custo de armazenagem por período."},
            {"nome": "Indicadores", "responsabilidade": "Apresenta estoque final, perdas, custo acumulado e prazo pendente."},
        ],
        "mvp": ["Ajuste de demanda por período", "Ponto de pedido e quantidade de reposição", "Prazo de entrega ajustável", "Cálculo de perdas por ruptura", "Custo acumulado de armazenagem"],
        "evolucoes_futuras": ["Múltiplos produtos e fornecedores", "Demanda sazonal", "Lotes e validade", "Importação de dados reais da loja"],
        "criterios_aceitacao": ["Mesmo cenário produz os mesmos resultados", "Demanda não atendida é contabilizada", "Reposição respeita o prazo configurado", "Parâmetros respeitam limites validados", "Resultados ficam salvos como artefato"],
        "riscos": ["Demanda real pode variar", "O modelo inicial não considera múltiplos SKUs", "Custos e prazos precisam ser calibrados com dados da operação"],
        "dependencias_externas": ["Nenhuma para a simulação matemática local", "Integração com ERP ou estoque real é futura e requer autorização"],
        "premissas": ["Um produto agregado é simulado", "Cada passo representa um dia", "A reposição chega integralmente após o prazo configurado"],
        "plano_validacao": ["Conferir cálculo manual de um cenário curto", "Testar ruptura e reposição", "Comparar projeções com dados históricos da loja"],
        "proximas_etapas": ["Executar cenário-base", "Ajustar parâmetros com dados reais", "Adicionar comparação entre cenários"],
        "simulacao": {
            "titulo": "Fluxo diário de estoque",
            "descricao": "Calcula saldo, demanda não atendida, reposição com prazo e custo de armazenagem por dia.",
            "unidade_tempo": "dia",
            "estado_inicial": {
                "estoque": 100.0, "demanda_nao_atendida": 0.0, "vendas_perdidas": 0.0,
                "custo_periodo": 0.0, "custo_armazenagem_acumulado": 0.0,
                "dias_para_entrega": -1.0, "pedido_pendente": 0.0,
            },
            "parametros": [
                {"chave": "demanda_dia", "nome": "Demanda diária", "valor_inicial": 12, "minimo": 0, "maximo": 500, "passo": 1},
                {"chave": "quantidade_reposicao", "nome": "Quantidade por reposição", "valor_inicial": 80, "minimo": 1, "maximo": 2000, "passo": 1},
                {"chave": "prazo_entrega", "nome": "Prazo de entrega (dias)", "valor_inicial": 3, "minimo": 1, "maximo": 60, "passo": 1},
                {"chave": "ponto_pedido", "nome": "Ponto de pedido", "valor_inicial": 35, "minimo": 0, "maximo": 1000, "passo": 1},
                {"chave": "custo_unitario_dia", "nome": "Custo por unidade armazenada/dia", "valor_inicial": 0.05, "minimo": 0, "maximo": 100, "passo": 0.01},
            ],
            "regras": [
                {"alvo": "demanda_nao_atendida", "operacao": "definir", "valor": 0},
                {"alvo": "demanda_nao_atendida", "operacao": "definir", "origem": "demanda_dia", "condicao": {"variavel": "estoque", "operador": "lt", "origem": "demanda_dia"}},
                {"alvo": "demanda_nao_atendida", "operacao": "subtrair", "origem": "estoque", "condicao": {"variavel": "estoque", "operador": "lt", "origem": "demanda_dia"}},
                {"alvo": "estoque", "operacao": "subtrair", "origem": "demanda_dia"},
                {"alvo": "estoque", "operacao": "maximo", "valor": 0},
                {"alvo": "vendas_perdidas", "operacao": "somar", "origem": "demanda_nao_atendida"},
                {"alvo": "custo_periodo", "operacao": "definir", "origem": "custo_unitario_dia"},
                {"alvo": "custo_periodo", "operacao": "multiplicar", "origem": "estoque"},
                {"alvo": "custo_armazenagem_acumulado", "operacao": "somar", "origem": "custo_periodo"},
                {"alvo": "dias_para_entrega", "operacao": "subtrair", "valor": 1, "condicoes": [{"variavel": "pedido_pendente", "operador": "eq", "valor": 2}, {"variavel": "dias_para_entrega", "operador": "gt", "valor": 0}]},
                {"alvo": "estoque", "operacao": "somar", "origem": "quantidade_reposicao", "condicoes": [{"variavel": "pedido_pendente", "operador": "eq", "valor": 2}, {"variavel": "dias_para_entrega", "operador": "eq", "valor": 0}]},
                {"alvo": "pedido_pendente", "operacao": "definir", "valor": 0, "condicoes": [{"variavel": "pedido_pendente", "operador": "eq", "valor": 2}, {"variavel": "dias_para_entrega", "operador": "eq", "valor": 0}]},
                {"alvo": "dias_para_entrega", "operacao": "definir", "valor": -1, "condicoes": [{"variavel": "pedido_pendente", "operador": "eq", "valor": 0}, {"variavel": "dias_para_entrega", "operador": "eq", "valor": 0}]},
                {"alvo": "pedido_pendente", "operacao": "definir", "valor": 1, "condicoes": [{"variavel": "estoque", "operador": "lte", "valor": 35}, {"variavel": "pedido_pendente", "operador": "eq", "valor": 0}]},
                {"alvo": "dias_para_entrega", "operacao": "definir", "origem": "prazo_entrega", "condicoes": [{"variavel": "pedido_pendente", "operador": "eq", "valor": 1}, {"variavel": "dias_para_entrega", "operador": "eq", "valor": -1}]},
                {"alvo": "pedido_pendente", "operacao": "definir", "valor": 2, "condicoes": [{"variavel": "pedido_pendente", "operador": "eq", "valor": 1}, {"variavel": "dias_para_entrega", "operador": "gt", "valor": 0}]},
            ],
            "metricas": [
                {"chave": "estoque_atual", "nome": "Estoque disponível", "variavel": "estoque", "unidade": "unidades"},
                {"chave": "vendas_perdidas", "nome": "Demanda não atendida acumulada", "variavel": "vendas_perdidas", "unidade": "unidades"},
                {"chave": "custo_acumulado", "nome": "Custo de armazenagem acumulado", "variavel": "custo_armazenagem_acumulado", "unidade": "BRL"},
                {"chave": "prazo_pendente", "nome": "Dias para entrega", "variavel": "dias_para_entrega", "unidade": "dias"},
            ],
        },
    }
    return normalize_product_blueprint(blueprint)


def is_trading_simulation_idea(idea: str) -> bool:
    """Recognizes requests for a local strategy/backtest simulator."""
    normalized = str(idea or "").casefold()
    terms = (
        "trader", "trading", "robô", "robo", "bot de trade", "bot trader",
        "estratégia de negociação", "estrategia de negociacao", "simulador de mercado",
        "compra e venda", "ativo financeiro",
    )
    return any(term in normalized for term in terms)


def build_trading_simulator_blueprint(idea: str) -> dict[str, Any]:
    """Builds a deterministic one-position strategy backtest using only safe numeric rules."""
    model = {
        "titulo": "Backtest de estratégia trader",
        "descricao": (
            "Simulação determinística de uma entrada e saída automática por alvo de lucro "
            "ou limite de perda. A variação do ativo é um cenário hipotético ajustável."
        ),
        "unidade_tempo": "período",
        "estado_inicial": {
            "capital": 10000.0, "capital_inicial": 10000.0, "preco": 100.0,
            "quantidade": 0.0, "preco_entrada": 100.0, "valor_alvo": 101.0,
            "distancia_stop": 1.0, "valor_stop": 99.0, "orcamento": 0.0,
            "taxa_compra": 0.0, "quantidade_compra": 0.0, "valor_venda": 0.0,
            "taxa_venda": 0.0, "resultado": 0.0, "patrimonio": 10000.0, "valor_posicao": 0.0,
            "operacoes": 0.0, "taxas_acumuladas": 0.0,
        },
        "parametros": [
            {"chave":"capital_inicial_param","nome":"Capital inicial (R$)","valor_inicial":10000,"minimo":100,"maximo":1000000,"passo":100},
            {"chave":"variacao_preco_pct","nome":"Variação do ativo por período (%)","valor_inicial":0.25,"minimo":-10,"maximo":10,"passo":0.05},
            {"chave":"percentual_compra","nome":"Capital por entrada (%)","valor_inicial":10,"minimo":1,"maximo":100,"passo":1},
            {"chave":"alvo_lucro_pct","nome":"Alvo de lucro (%)","valor_inicial":1.5,"minimo":0.1,"maximo":50,"passo":0.1},
            {"chave":"limite_perda_pct","nome":"Stop loss (%)","valor_inicial":1,"minimo":0.1,"maximo":50,"passo":0.1},
            {"chave":"taxa_pct","nome":"Taxa por ordem (%)","valor_inicial":0.1,"minimo":0,"maximo":5,"passo":0.01},
        ],
        "regras": [
            {"alvo":"capital_inicial","operacao":"definir","origem":"capital_inicial_param","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"capital","operacao":"definir","origem":"capital_inicial_param","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"preco","operacao":"variacao_percentual","origem":"variacao_preco_pct"},
            {"alvo":"valor_alvo","operacao":"definir","origem":"preco_entrada"},
            {"alvo":"valor_alvo","operacao":"variacao_percentual","origem":"alvo_lucro_pct"},
            {"alvo":"distancia_stop","operacao":"definir","origem":"preco_entrada"},
            {"alvo":"distancia_stop","operacao":"multiplicar","origem":"limite_perda_pct"},
            {"alvo":"distancia_stop","operacao":"dividir","valor":100},
            {"alvo":"valor_stop","operacao":"definir","origem":"preco_entrada"},
            {"alvo":"valor_stop","operacao":"subtrair","origem":"distancia_stop"},
            {"alvo":"orcamento","operacao":"definir","origem":"capital","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"orcamento","operacao":"multiplicar","origem":"percentual_compra","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"orcamento","operacao":"dividir","valor":100,"condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"taxa_compra","operacao":"definir","origem":"orcamento","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"taxa_compra","operacao":"multiplicar","origem":"taxa_pct","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"taxa_compra","operacao":"dividir","valor":100,"condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"quantidade_compra","operacao":"definir","origem":"orcamento","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"quantidade_compra","operacao":"subtrair","origem":"taxa_compra","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"quantidade_compra","operacao":"dividir","origem":"preco","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"quantidade","operacao":"definir","origem":"quantidade_compra","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"preco_entrada","operacao":"definir","origem":"preco","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"capital","operacao":"subtrair","origem":"orcamento","condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"operacoes","operacao":"definir","valor":1,"condicao":{"variavel":"operacoes","operador":"eq","valor":0}},
            {"alvo":"valor_venda","operacao":"definir","origem":"quantidade","condicao":{"variavel":"quantidade","operador":"gt","valor":0}},
            {"alvo":"valor_venda","operacao":"multiplicar","origem":"preco","condicao":{"variavel":"quantidade","operador":"gt","valor":0}},
            {"alvo":"taxa_venda","operacao":"definir","origem":"valor_venda","condicao":{"variavel":"quantidade","operador":"gt","valor":0}},
            {"alvo":"taxa_venda","operacao":"multiplicar","origem":"taxa_pct","condicao":{"variavel":"quantidade","operador":"gt","valor":0}},
            {"alvo":"taxa_venda","operacao":"dividir","valor":100,"condicao":{"variavel":"quantidade","operador":"gt","valor":0}},
            {"alvo":"capital","operacao":"somar","origem":"valor_venda","condicoes":[{"variavel":"quantidade","operador":"gt","valor":0},{"variavel":"preco","operador":"gte","origem":"valor_alvo"}]},
            {"alvo":"capital","operacao":"subtrair","origem":"taxa_venda","condicoes":[{"variavel":"quantidade","operador":"gt","valor":0},{"variavel":"preco","operador":"gte","origem":"valor_alvo"}]},
            {"alvo":"capital","operacao":"somar","origem":"valor_venda","condicoes":[{"variavel":"quantidade","operador":"gt","valor":0},{"variavel":"preco","operador":"lte","origem":"valor_stop"}]},
            {"alvo":"capital","operacao":"subtrair","origem":"taxa_venda","condicoes":[{"variavel":"quantidade","operador":"gt","valor":0},{"variavel":"preco","operador":"lte","origem":"valor_stop"}]},
            {"alvo":"taxas_acumuladas","operacao":"somar","origem":"taxa_compra","condicao":{"variavel":"operacoes","operador":"eq","valor":1}},
            {"alvo":"taxa_compra","operacao":"definir","valor":0,"condicao":{"variavel":"operacoes","operador":"eq","valor":1}},
            {"alvo":"taxas_acumuladas","operacao":"somar","origem":"taxa_venda","condicoes":[{"variavel":"quantidade","operador":"gt","valor":0},{"variavel":"preco","operador":"gte","origem":"valor_alvo"}]},
            {"alvo":"taxas_acumuladas","operacao":"somar","origem":"taxa_venda","condicoes":[{"variavel":"quantidade","operador":"gt","valor":0},{"variavel":"preco","operador":"lte","origem":"valor_stop"}]},
            {"alvo":"quantidade","operacao":"definir","valor":0,"condicoes":[{"variavel":"quantidade","operador":"gt","valor":0},{"variavel":"preco","operador":"gte","origem":"valor_alvo"}]},
            {"alvo":"quantidade","operacao":"definir","valor":0,"condicoes":[{"variavel":"quantidade","operador":"gt","valor":0},{"variavel":"preco","operador":"lte","origem":"valor_stop"}]},
            {"alvo":"operacoes","operacao":"definir","valor":2,"condicoes":[{"variavel":"operacoes","operador":"eq","valor":1},{"variavel":"quantidade","operador":"eq","valor":0}]},
            {"alvo":"valor_posicao","operacao":"definir","origem":"quantidade"},
            {"alvo":"valor_posicao","operacao":"multiplicar","origem":"preco"},
            {"alvo":"patrimonio","operacao":"definir","origem":"capital"},
            {"alvo":"patrimonio","operacao":"somar","origem":"valor_posicao"},
            {"alvo":"resultado","operacao":"definir","origem":"patrimonio"},
            {"alvo":"resultado","operacao":"subtrair","origem":"capital_inicial"},
        ],
        "metricas": [
            {"chave":"patrimonio","nome":"Patrimônio total","variavel":"patrimonio","unidade":"R$"},
            {"chave":"preco","nome":"Preço do ativo","variavel":"preco","unidade":"R$"},
            {"chave":"resultado","nome":"Lucro / prejuízo","variavel":"resultado","unidade":"R$"},
            {"chave":"quantidade","nome":"Posição aberta","variavel":"quantidade","unidade":"unidades"},
            {"chave":"taxas","nome":"Taxas acumuladas","variavel":"taxas_acumuladas","unidade":"R$"},
        ],
    }
    blueprint = {
        "nome":"Simulador de estratégia trader",
        "visao_geral":"Backtest matemático com entrada única, alvo de lucro e stop loss, custos por ordem e painel de patrimônio, posição e resultado.",
        "problema":"Avaliar regras de entrada e saída antes de qualquer uso em mercado real.",
        "proposta_valor":"Testar cenários hipotéticos com parâmetros ajustáveis e resultados reproduzíveis.",
        "tipo_prototipo":"simulador",
        "descricao_prototipo":"Backtest determinístico de uma operação por cenário.",
        "usuarios":["Pessoa desenvolvedora de estratégias","Analista quantitativo"],
        "fluxos_principais":[
            {"nome":"Configurar estratégia","etapas":["Definir capital e ativo hipotético","Ajustar tamanho da entrada, alvo, stop e taxas"]},
            {"nome":"Executar backtest","etapas":["Simular a evolução do preço","Aplicar alvo ou stop e calcular patrimônio"]},
        ],
        "modulos":[
            {"nome":"Mercado hipotético","responsabilidade":"Aplica a variação percentual configurada a cada período."},
            {"nome":"Gestão de posição","responsabilidade":"Calcula entrada, quantidade, taxas e saída por alvo ou stop."},
            {"nome":"Risco","responsabilidade":"Expõe tamanho da posição, alvo, stop e resultado."},
            {"nome":"Relatórios","responsabilidade":"Apresenta histórico, métricas e exportação do cenário."},
        ],
        "mvp":["Capital e tamanho de posição ajustáveis","Variação hipotética do ativo por período","Alvo de lucro e stop loss","Taxas de compra e venda","Histórico, gráfico e exportação CSV"],
        "evolucoes_futuras":["Séries históricas importadas com autorização","Múltiplas operações e estratégias","Custos de spread e slippage calibrados"],
        "criterios_aceitacao":["Parâmetros respeitam limites","Entrada e saída obedecem alvo ou stop","Taxas reduzem o patrimônio","Mesmo cenário produz o mesmo resultado","Nenhuma ordem real é enviada"],
        "riscos":["A trajetória de preço é hipotética, não previsão","Modelo de entrada única não representa execução de corretora","Spread e slippage ainda não calibrados"],
        "dependencias_externas":["Nenhuma para o backtest local","Cotações e corretora exigem integração e autorização futuras"],
        "premissas":["Um ativo e uma posição por cenário","Uma variação percentual constante por período","Uma entrada e uma saída no máximo"],
        "plano_validacao":["Conferir cálculos com cenário manual","Testar alvo e stop em trajetórias distintas","Comparar taxas com cálculo independente"],
        "proximas_etapas":["Validar o modelo com dados históricos","Adicionar múltiplas entradas e saídas","Integrar dados reais somente após autorização"],
        "simulacao":model,
    }
    return normalize_product_blueprint(blueprint)

def serialize_product_blueprint(blueprint: dict[str, Any]) -> bytes:
    """Stable UTF-8 JSON representation for the Nexuscore artifact store."""
    normalized = normalize_product_blueprint(blueprint)
    return (json.dumps(normalized, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
