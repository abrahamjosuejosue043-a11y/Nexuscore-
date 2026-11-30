"""Tests for the structured product blueprint engine."""
import unittest

from backend.product_factory import (
    build_product_blueprint_prompt,
    normalize_product_blueprint,
    serialize_product_blueprint,
)


def valid_blueprint():
    return {
        "nome": "Nexuscore Trader",
        "visao_geral": "Ambiente de pesquisa e simulação de estratégias financeiras.",
        "problema": "Avaliar estratégias sem expor capital real.",
        "proposta_valor": "Testar hipóteses com custos e risco explícitos.",
        "tipo_prototipo": "simulador",
        "descricao_prototipo": "Simulador interativo com carteira fictícia e histórico.",
        "usuarios": ["Operador", "Analista"],
        "fluxos_principais": [
            {"nome": "Configurar", "etapas": ["Definir capital", "Escolher estratégia"]},
            {"nome": "Avaliar", "etapas": ["Executar simulação", "Revisar resultado"]},
        ],
        "modulos": [
            {"nome": "Dados", "responsabilidade": "Receber cotações históricas"},
            {"nome": "Estratégias", "responsabilidade": "Calcular sinais"},
            {"nome": "Risco", "responsabilidade": "Aplicar limites"},
        ],
        "mvp": ["Carteira fictícia", "Custos", "Histórico"],
        "criterios_aceitacao": ["Não enviar ordens", "Calcular taxas", "Registrar operações"],
        "plano_validacao": ["Testes unitários", "Dados históricos", "Revisão dos resultados"],
        "simulacao": {
            "titulo": "Evolução do capital",
            "descricao": "Simula crescimento por período.",
            "unidade_tempo": "período",
            "estado_inicial": {"capital": 1000},
            "parametros": [{"chave": "taxa", "nome": "Taxa por período", "valor_inicial": 2, "minimo": -10, "maximo": 10, "passo": 0.5}],
            "regras": [{"alvo": "capital", "operacao": "variacao_percentual", "origem": "taxa"}],
            "metricas": [{"chave": "capital_final", "nome": "Capital final", "variavel": "capital", "unidade": "BRL"}],
        },
    }


class ProductFactoryTests(unittest.TestCase):
    def test_prompt_requires_structured_product_output(self):
        prompt = build_product_blueprint_prompt("Criar um simulador financeiro para testar estratégias.")
        self.assertIn("critérios de aceitação", prompt.lower())
        self.assertIn("JSON válido", prompt)
        self.assertIn("modelo declarativo numérico", prompt)
        self.assertIn("simulacao", prompt)
        self.assertIn("IDEIA ORIGINAL", prompt)

    def test_short_idea_is_rejected(self):
        with self.assertRaises(ValueError):
            build_product_blueprint_prompt("robô")

    def test_valid_blueprint_is_normalized(self):
        result = normalize_product_blueprint(valid_blueprint())
        self.assertEqual(result["tipo_prototipo"], "simulador")
        self.assertEqual(len(result["modulos"]), 3)
        self.assertEqual(result["schema_version"], "1.1")
        self.assertEqual(result["simulacao"]["estado_inicial"]["capital"], 1000.0)

    def test_missing_acceptance_criteria_is_rejected(self):
        data = valid_blueprint()
        data["criterios_aceitacao"] = ["Só um critério"]
        with self.assertRaises(ValueError):
            normalize_product_blueprint(data)

    def test_unknown_prototype_type_is_rejected(self):
        data = valid_blueprint()
        data["tipo_prototipo"] = "executar_codigo_arbitrario"
        with self.assertRaises(ValueError):
            normalize_product_blueprint(data)


    def test_simulator_blueprint_requires_valid_simulation_model(self):
        data = valid_blueprint()
        data["simulacao"]["regras"][0]["operacao"] = "executar_codigo"
        with self.assertRaises(ValueError):
            normalize_product_blueprint(data)

    def test_non_simulator_blueprint_has_no_simulation_model(self):
        data = valid_blueprint()
        data["tipo_prototipo"] = "dashboard"
        data["simulacao"] = None
        result = normalize_product_blueprint(data)
        self.assertIsNone(result["simulacao"])

    def test_inventory_fallback_builds_executable_validated_simulation(self):
        from backend.product_factory import build_inventory_simulator_blueprint, is_inventory_simulation_idea
        from backend.simulation_engine import run_simulation

        idea = "Crie um simulador de estoque para uma loja com demanda e reposição."
        self.assertTrue(is_inventory_simulation_idea(idea))
        blueprint = build_inventory_simulator_blueprint(idea)
        self.assertEqual(blueprint["tipo_prototipo"], "simulador")
        result = run_simulation(blueprint["simulacao"], steps=12)
        self.assertEqual(result["passos"], 12)
        self.assertEqual(len(result["historico"]), 13)
        self.assertTrue(all(item["estoque"] >= 0 for item in result["historico"]))
        # Com demanda 12/dia, o pedido dispara ao chegar a 28 unidades
        # e chega após os três períodos configurados.
        self.assertEqual(result["historico"][6]["dias_para_entrega"], 3.0)
        self.assertEqual(result["historico"][9]["estoque"], 80.0)
        self.assertEqual(result["historico"][9]["vendas_perdidas"], 8.0)
        self.assertIn("custo_acumulado", [item["chave"] for item in result["metricas"]])

    def test_trading_fallback_builds_runnable_strategy_backtest(self):
        from backend.product_factory import build_trading_simulator_blueprint, is_trading_simulation_idea
        from backend.simulation_engine import run_simulation

        idea = "Crie um simulador de estratégia para um robô trader com capital, alvo e stop."
        self.assertTrue(is_trading_simulation_idea(idea))
        blueprint = build_trading_simulator_blueprint(idea)
        model = blueprint["simulacao"]
        self.assertEqual(blueprint["tipo_prototipo"], "simulador")
        self.assertLessEqual(len(model["regras"]), 48)
        result = run_simulation(model, steps=12)
        self.assertEqual(result["passos"], 12)
        self.assertEqual(len(result["historico"]), 13)
        self.assertTrue(all(isinstance(item["patrimonio"], float) for item in result["historico"]))
        self.assertTrue(all(item["capital"] >= 0 for item in result["historico"]))

    def test_trading_fallback_stop_scenario_closes_position(self):
        from backend.product_factory import build_trading_simulator_blueprint
        from backend.simulation_engine import run_simulation

        model = build_trading_simulator_blueprint("simulador de robô trader")["simulacao"]
        result = run_simulation(model, steps=12, parameters={"variacao_preco_pct": -2.0})
        self.assertEqual(result["estado_final"]["quantidade"], 0.0)
        self.assertGreater(result["estado_final"]["taxas_acumuladas"], 0.0)

    def test_serialization_is_utf8_json(self):
        encoded = serialize_product_blueprint(valid_blueprint())
        self.assertIn(b"Nexuscore Trader", encoded)
        self.assertTrue(encoded.endswith(b"\n"))


    def test_normalize_recovers_json_wrapped_in_markdown(self):
        import json

        raw = "Resultado:\\n```json\\n" + json.dumps(valid_blueprint()) + "\\n```"
        result = normalize_product_blueprint(raw)
        self.assertEqual(result["nome"], "Nexuscore Trader")


if __name__ == "__main__":
    unittest.main()
