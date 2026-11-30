import unittest

from backend.prototype_fallback import build_quota_fallback_prototype
from backend.interactive_prototypes import normalize_interactive_prototype


class PrototypeFallbackTests(unittest.TestCase):
    def test_finance_quota_fallback_is_a_valid_interactive_prototype(self):
        payload = build_quota_fallback_prototype(
            "Cria uma emulação interativa de um aplicativo de finanças com saldo, receitas e despesas"
        )
        normalized = normalize_interactive_prototype(payload)
        self.assertEqual(normalized["nome"], "Nexuscore Finance Lab")
        self.assertIn('id="add"', normalized["html"])
        self.assertIn("Saldo insuficiente", normalized["html"])
        self.assertFalse(normalized["sandbox"]["network"])

    def test_fallback_does_not_claim_unvalidated_support_for_other_domains(self):
        with self.assertRaisesRegex(ValueError, "Sem modelo local validado"):
            build_quota_fallback_prototype("Cria um simulador de voo espacial")


if __name__ == "__main__":
    unittest.main()
