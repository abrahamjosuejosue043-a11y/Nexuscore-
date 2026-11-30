import unittest

from backend.interactive_prototypes import (
    build_interactive_prototype_prompt,
    normalize_interactive_prototype,
)


def sample_payload(html=None):
    return {
        "nome": "Simulador de caixa eletrônico",
        "resumo": "Protótipo local para testar operações bancárias fictícias.",
        "problema": "Validar o fluxo de saque, depósito e consulta de saldo.",
        "usuarios": ["Pessoa usuária"],
        "funcionalidades": ["Consultar saldo", "Simular saque"],
        "arquitetura": ["Interface HTML local"],
        "fluxos": ["Selecionar operação e confirmar"],
        "premissas": ["Valores são fictícios"],
        "riscos": ["Não representa transação bancária real"],
        "dependencias": ["Integração bancária futura, a validar"],
        "testes": ["Saque dentro do saldo", "Saque acima do saldo"],
        "proximas_etapas": ["Validar com usuários"],
        "html": html or """<!doctype html><html><head><meta charset="utf-8"><title>Caixa</title><style>body{font:16px sans-serif}</style></head><body><button id="balance">Consultar saldo</button><output id="value">R$ 1.000,00</output><script>document.querySelector('#balance').onclick=()=>document.querySelector('#value').textContent='Saldo fictício: R$ 1.000,00';</script></body></html>""",
    }


class InteractivePrototypeTests(unittest.TestCase):
    def test_build_prompt_is_domain_open_and_requires_working_html(self):
        prompt = build_interactive_prototype_prompt("Crie uma simulação de caixa eletrônico para JustPay")
        self.assertIn("não force trading", prompt)
        self.assertIn("HTML interativo", prompt)
        self.assertIn("IDEIA DO USUÁRIO", prompt)

    def test_normalize_prototype_adds_isolation_policy(self):
        result = normalize_interactive_prototype(sample_payload())
        self.assertEqual(result["tipo"], "prototipo_html_interativo")
        self.assertIn("Content-Security-Policy", result["html"])
        self.assertIn("connect-src 'none'", result["html"])
        self.assertIn("same_origin", result["sandbox"])
        self.assertIn("<button", result["html"])

    def test_rejects_remote_resources(self):
        payload = sample_payload(
            '<!doctype html><html><head><script src="https://example.com/app.js"></script></head><body></body></html>'
        )
        with self.assertRaisesRegex(ValueError, "recursos externos"):
            normalize_interactive_prototype(payload)

    def test_rejects_network_apis(self):
        payload = sample_payload(
            "<!doctype html><html><head></head><body><script>fetch('/api')</script></body></html>"
        )
        with self.assertRaisesRegex(ValueError, "chamadas de rede"):
            normalize_interactive_prototype(payload)

    def test_rejects_missing_complete_html(self):
        payload = sample_payload("<div>não é um documento completo</div>")
        with self.assertRaisesRegex(ValueError, "documento HTML completo"):
            normalize_interactive_prototype(payload)


if __name__ == "__main__":
    unittest.main()
