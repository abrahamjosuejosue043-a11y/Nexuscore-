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
        self.assertIn("Registrar nota", payload["html"])

    def test_arbitrary_open_domain_gets_a_valid_scaffold(self):
        payload = normalize_interactive_prototype(build_quota_fallback_prototype(
            "Crie um simulador de voo espacial com controle de combustível e trajetória"
        ))
        self.assertIn("voo espacial", payload["problema"])
        self.assertIn("Executar cenário", payload["html"])
        self.assertIn("sem rede", " ".join(payload["arquitetura"]))

    def test_short_idea_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "pelo menos 12"):
            build_quota_fallback_prototype("oi")


if __name__ == "__main__":
    unittest.main()
