import unittest

from backend.prototype_fallback import build_quota_fallback_prototype
from backend.interactive_prototypes import normalize_interactive_prototype


class PrototypeFallbackTests(unittest.TestCase):
    def test_finance_idea_gets_a_valid_interactive_scaffold(self):
        payload = normalize_interactive_prototype(build_quota_fallback_prototype(
            "Cria uma emulação interativa de um aplicativo de finanças com saldo, receitas e despesas"
        ))
        self.assertIn("Nexuscore Lab", payload["nome"])
        self.assertIn('id="run"', payload["html"])
        self.assertIn('id="chart"', payload["html"])
        self.assertFalse(payload["sandbox"]["network"])

    def test_health_idea_gets_a_generic_exploratory_scaffold(self):
        payload = normalize_interactive_prototype(build_quota_fallback_prototype(
            "Cria uma emulação de uma app de cuidado e saúde"
        ))
        self.assertIn("saúde", payload["problema"])
        self.assertIn("estrutura exploratória genérica", " ".join(payload["premissas"]))
        self.assertIn("Pacientes", payload["html"])
        self.assertIn("Atendimentos", payload["html"])

    def test_arbitrary_open_domain_gets_a_valid_scaffold(self):
        payload = normalize_interactive_prototype(build_quota_fallback_prototype(
            "Crie um simulador de voo espacial com controle de combustível e trajetória"
        ))
        self.assertIn("voo espacial", payload["problema"])
        self.assertIn("Executar cenário", payload["html"])
        self.assertIn("sem rede", " ".join(payload["arquitetura"]))


    def test_inventory_idea_gets_inventory_specific_interface_labels(self):
        payload = normalize_interactive_prototype(build_quota_fallback_prototype(
            "Crie um simulador de estoque para uma loja com vendas e reposição"
        ))
        self.assertIn("Itens em estoque", payload["html"])
        self.assertIn("Capacidade de reposição", payload["html"])
        self.assertIn("Falta estimada", payload["html"])

    def test_arbitrary_idea_keeps_custom_title_and_operable_preview(self):
        payload = normalize_interactive_prototype(build_quota_fallback_prototype(
            "Crie uma plataforma para organizar missões de exploração submarina"
        ))
        self.assertIn("plataforma para organizar missões", payload["html"])
        self.assertIn('id="run"', payload["html"])
        self.assertIn('id="chart"', payload["html"])

    def test_short_idea_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "pelo menos 12"):
            build_quota_fallback_prototype("oi")


if __name__ == "__main__":
    unittest.main()
