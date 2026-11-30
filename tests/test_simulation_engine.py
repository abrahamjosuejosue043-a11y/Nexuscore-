"""Tests for the bounded declarative simulation engine."""
import unittest

from backend.simulation_engine import (
    SimulationError,
    normalize_simulation_model,
    run_simulation,
    step_simulation,
)


def model():
    return {
        "titulo": "Capital acumulado",
        "descricao": "Evolução determinística do capital por período.",
        "unidade_tempo": "período",
        "estado_inicial": {"capital": 1000, "saques": 0},
        "parametros": [
            {"chave": "taxa", "nome": "Taxa", "valor_inicial": 2, "minimo": -10, "maximo": 10, "passo": 0.5},
            {"chave": "limite", "nome": "Limite", "valor_inicial": 1100, "minimo": 1000, "maximo": 2000, "passo": 10},
        ],
        "regras": [
            {"alvo": "capital", "operacao": "variacao_percentual", "origem": "taxa"},
            {"alvo": "saques", "operacao": "somar", "valor": 5,
             "condicao": {"variavel": "capital", "operador": "gte", "valor": 1000}},
        ],
        "metricas": [
            {"chave": "capital_final", "nome": "Capital final", "variavel": "capital", "unidade": "BRL"},
            {"chave": "saques", "nome": "Saques", "variavel": "saques", "unidade": "BRL"},
        ],
    }


class SimulationEngineTests(unittest.TestCase):
    def test_normalizes_numeric_declarative_model(self):
        result = normalize_simulation_model(model())
        self.assertEqual(result["estado_inicial"]["capital"], 1000.0)
        self.assertEqual(len(result["regras"]), 2)

    def test_runs_deterministic_steps_and_returns_metrics(self):
        result = run_simulation(model(), steps=3)
        self.assertEqual(result["passos"], 3)
        self.assertAlmostEqual(result["estado_final"]["capital"], 1061.208)
        self.assertEqual(result["estado_final"]["saques"], 15.0)
        self.assertFalse(result["execucao_real"])
        self.assertFalse(result["efeitos_externos"])
        self.assertEqual(len(result["historico"]), 4)
        self.assertEqual(result["metricas"][0]["valor"], result["estado_final"]["capital"])

    def test_parameter_override_is_bounded(self):
        result = run_simulation(model(), steps=1, parameters={"taxa": 5})
        self.assertEqual(result["estado_final"]["capital"], 1050.0)
        with self.assertRaises(SimulationError):
            run_simulation(model(), steps=1, parameters={"taxa": 50})

    def test_rejects_executable_or_unknown_operations(self):
        invalid = model()
        invalid["regras"][0]["operacao"] = "eval"
        with self.assertRaises(SimulationError):
            normalize_simulation_model(invalid)

    def test_rejects_unknown_state_targets(self):
        invalid = model()
        invalid["regras"][0]["alvo"] = "arquivo"
        with self.assertRaises(SimulationError):
            normalize_simulation_model(invalid)

    def test_supports_multiple_conditions_on_a_rule(self):
        data = model()
        data["regras"] = [{
            "alvo": "saques",
            "operacao": "somar",
            "valor": 10,
            "condicoes": [
                {"variavel": "capital", "operador": "gt", "valor": 900},
                {"variavel": "taxa", "operador": "gt", "valor": 0},
            ],
        }]
        result = run_simulation(data, steps=1)
        self.assertEqual(result["estado_final"]["saques"], 10.0)

    def test_condition_can_compare_state_to_parameter(self):
        data = model()
        data["regras"] = [{
            "alvo": "saques",
            "operacao": "somar",
            "valor": 10,
            "condicao": {
                "variavel": "capital",
                "operador": "lt",
                "origem": "limite",
            },
        }]
        result = run_simulation(data, steps=1, parameters={"limite": 1200})
        self.assertEqual(result["estado_final"]["saques"], 10.0)

    def test_blocks_division_by_zero(self):
        invalid = model()
        invalid["regras"] = [{"alvo": "capital", "operacao": "dividir", "valor": 0}]
        with self.assertRaises(SimulationError):
            step_simulation(invalid)

    def test_rejects_unbounded_step_count(self):
        with self.assertRaises(SimulationError):
            run_simulation(model(), steps=1001)


if __name__ == "__main__":
    unittest.main()
