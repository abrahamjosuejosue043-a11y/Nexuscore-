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
    }


class ProductFactoryTests(unittest.TestCase):
    def test_prompt_requires_structured_product_output(self):
        prompt = build_product_blueprint_prompt("Criar um simulador financeiro para testar estratégias.")
        self.assertIn("critérios de aceitação", prompt.lower())
        self.assertIn("JSON válido", prompt)
        self.assertIn("IDEIA ORIGINAL", prompt)

    def test_short_idea_is_rejected(self):
        with self.assertRaises(ValueError):
            build_product_blueprint_prompt("robô")

    def test_valid_blueprint_is_normalized(self):
        result = normalize_product_blueprint(valid_blueprint())
        self.assertEqual(result["tipo_prototipo"], "simulador")
        self.assertEqual(len(result["modulos"]), 3)
        self.assertEqual(result["schema_version"], "1.0")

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

    def test_serialization_is_utf8_json(self):
        encoded = serialize_product_blueprint(valid_blueprint())
        self.assertIn(b"Nexuscore Trader", encoded)
        self.assertTrue(encoded.endswith(b"\n"))


if __name__ == "__main__":
    unittest.main()
