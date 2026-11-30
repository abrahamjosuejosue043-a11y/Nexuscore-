import unittest

from backend.simulation_department import (
    DEFAULT_MODEL,
    build_simulation_department_prompt,
    build_simulation_department_plan_prompt,
    build_simulation_department_html_prompt,
    create_simulation_prototype,
    is_explicit_simulation_request,
)
from backend.interactive_prototypes import validate_prototype_domain_alignment


def valid_payload():
    return {
        "nome": "Simulador de segurança residencial",
        "resumo": "Protótipo local para avaliar alertas e resposta a incidentes.",
        "objetivo": "Testar cenários de segurança residencial.",
        "problema": "Avaliar como diferentes eventos geram alertas e ações.",
        "proposta_valor": "Permitir testar regras sem conectar dispositivos reais.",
        "usuarios": ["Morador", "Operador"],
        "modulos": ["Cenários", "Alertas"],
        "funcionalidades": ["Criar evento", "Avaliar alerta"],
        "regras_negocio": ["Eventos críticos geram alerta prioritário."],
        "arquitetura": ["Aplicação local HTML com estado em memória."],
        "fluxos": ["Selecionar cenário e observar resposta."],
        "plano_execucao": ["Implementar cenários", "Validar regras"],
        "pesquisa_pendente": ["Validar normas locais antes de uso real."],
        "premissas": ["Todos os eventos são fictícios."],
        "riscos": ["Não substitui sistema de segurança certificado."],
        "dependencias": ["Sensores reais, somente em fase futura."],
        "testes": ["Evento normal", "Evento crítico"],
        "proximas_etapas": ["Testar com usuários."],
        "visual_prompt": "Ilustração conceitual de uma casa protegida por camadas de segurança, sem texto, estilo 3D editorial.",
        "html": """<!doctype html><html><head><title>Segurança</title></head><body><button id="alarm">Testar alerta</button><output id="state">Sistema em espera</output><script>document.querySelector('#alarm').onclick=()=>document.querySelector('#state').textContent='Alerta demonstrativo ativo';</script></body></html>""",
    }


class SimulationDepartmentTests(unittest.IsolatedAsyncioTestCase):
    def test_only_explicit_simulation_requests_are_routed(self):
        self.assertFalse(is_explicit_simulation_request("Crie um aplicativo de segurança residencial com plano de desenvolvimento."))
        self.assertFalse(is_explicit_simulation_request("Analise minha ideia de aplicativo financeiro."))
        self.assertTrue(is_explicit_simulation_request("Crie uma simulação interativa de segurança residencial."))
        self.assertTrue(is_explicit_simulation_request("Quero um protótipo HTML funcional deste aplicativo."))
        self.assertTrue(is_explicit_simulation_request(
            "Crie uma aplicação HTML interativa e funcional de gestão financeira pessoal."
        ))
        self.assertTrue(is_explicit_simulation_request(
            "Desenvolva um app HTML funcional com controles interativos."
        ))
        self.assertFalse(is_explicit_simulation_request("O que é uma simulação interativa?"))

    def test_department_prompt_is_domain_open_and_isolated(self):
        prompt = build_simulation_department_prompt("Crie uma simulação de segurança residencial.")
        self.assertIn("Departamento de Simulação", prompt)
        self.assertIn("Não reutilize", prompt)
        self.assertIn("IDEIA DO USUÁRIO", prompt)

    def test_department_uses_separate_planning_and_implementation_prompts(self):
        plan_prompt = build_simulation_department_plan_prompt(
            "Crie uma simulação de segurança residencial."
        )
        html_prompt = build_simulation_department_html_prompt(
            "Crie uma simulação de segurança residencial.", valid_payload()
        )
        self.assertIn("não escreva código", plan_prompt.lower())
        self.assertIn("aplicação html", html_prompt.lower())
        self.assertIn("Não reutilize", plan_prompt)

    def test_financial_request_rejects_home_security_blueprint(self):
        plan = {
            "nome": "HomeShield",
            "resumo": "Sistema de segurança residencial para monitoramento de invasões.",
            "objetivo": "Monitorar alarmes e sensores da casa.",
            "problema": "Detectar invasões, incêndios e eventos domésticos.",
            "proposta_valor": "Centralizar câmeras, portas e alertas.",
            "usuarios": ["Moradores"],
            "modulos": ["Alarmes", "Sensores"],
            "funcionalidades": ["Detectar invasões", "Monitorar câmeras"],
            "regras_negocio": ["Gerar alerta em caso de invasão."],
        }
        with self.assertRaisesRegex(ValueError, "não corresponde ao domínio"):
            validate_prototype_domain_alignment(
                "Crie uma aplicação HTML interativa de gestão financeira pessoal.",
                plan,
            )

    def test_financial_request_accepts_financial_blueprint(self):
        plan = {
            "nome": "Controle Financeiro Pessoal",
            "resumo": "Aplicativo para controle de receitas, despesas e orçamento.",
            "objetivo": "Organizar as finanças pessoais e acompanhar o saldo.",
            "modulos": ["Receitas", "Despesas", "Orçamento"],
        }
        result = validate_prototype_domain_alignment(
            "Crie uma aplicação HTML interativa de gestão financeira pessoal.",
            plan,
        )
        self.assertGreater(result["finance"], 0)

    def test_financial_plan_rejects_home_security_html(self):
        plan = {
            "nome": "Controle Financeiro",
            "resumo": "Controle de receitas, despesas e orçamento.",
            "objetivo": "Organizar finanças pessoais.",
        }
        wrong_html = (
            "<html><body><h1>HomeShield</h1><p>Monitoramento de segurança residencial</p>"
            "<button>Ativar alarme</button></body></html>"
        )
        with self.assertRaisesRegex(ValueError, "não corresponde ao domínio"):
            validate_prototype_domain_alignment(
                "Crie uma aplicação HTML interativa de gestão financeira pessoal.",
                plan,
                wrong_html,
            )

    def test_security_request_is_not_mistaken_for_finance(self):
        plan = {
            "nome": "HomeShield",
            "resumo": "Monitoramento de segurança residencial com sensores e alarmes.",
            "objetivo": "Detectar invasões e alertar moradores.",
        }
        result = validate_prototype_domain_alignment(
            "Crie uma simulação interativa de segurança residencial.",
            plan,
        )
        self.assertGreater(result["home_security"], 0)

    async def test_wrong_domain_plan_stops_before_html_generation(self):
        import json
        calls = []

        async def fake_generate(prompt, **kwargs):
            calls.append(prompt)
            wrong = {
                "nome": "HomeShield",
                "resumo": "Sistema de segurança residencial para monitoramento de invasões.",
                "objetivo": "Monitorar alarmes e sensores da casa.",
                "problema": "Detectar invasões, incêndios e eventos domésticos.",
                "proposta_valor": "Centralizar câmeras, portas e alertas.",
                "usuarios": ["Moradores"],
                "modulos": ["Alarmes"],
                "funcionalidades": ["Detectar invasões"],
                "regras_negocio": ["Gerar alerta em caso de invasão."],
                "arquitetura": ["Painel de segurança residencial."],
                "fluxos": ["Armar alarme."],
                "plano_execucao": ["Configurar sensores."],
                "pesquisa_pendente": ["Validar sensores."],
                "premissas": ["Casa com sensores."],
                "riscos": ["Falha de alarme."],
                "dependencias": ["Câmeras e sensores."],
                "testes": ["Testar invasão."],
                "proximas_etapas": ["Instalar sensores."],
                "visual_prompt": "Ilustração de casa com sensores e câmeras, sem texto, estilo editorial.",
            }
            return json.dumps(wrong), "test-model"

        with self.assertRaisesRegex(ValueError, "não corresponde ao domínio"):
            await create_simulation_prototype(
                "Crie uma aplicação HTML interativa de gestão financeira pessoal.",
                "",
                fake_generate,
            )
        self.assertEqual(len(calls), 1)

    async def test_generation_uses_dedicated_model_and_validates_html(self):
        calls = []

        async def fake_generate(prompt, **kwargs):
            calls.append({"prompt": prompt, **kwargs})
            import json
            return json.dumps(valid_payload()), "qwen/qwen3.8-27b"

        prototype, model = await create_simulation_prototype(
            "Crie uma simulação interativa de segurança residencial.", "", fake_generate
        )
        self.assertEqual(model, "qwen/qwen3.8-27b")
        self.assertEqual(prototype["tipo"], "prototipo_html_interativo")
        self.assertIn("connect-src 'none'", prototype["html"])
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["model_override"], DEFAULT_MODEL)
        self.assertEqual(calls[1]["model_override"], DEFAULT_MODEL)
        self.assertFalse(calls[0]["json_mode"])
        self.assertFalse(calls[1]["json_mode"])
        self.assertEqual(calls[0]["max_completion_tokens"], 4096)
        self.assertEqual(calls[1]["max_completion_tokens"], 6144)
        self.assertIn("Não escreva HTML", calls[0]["prompt"])
        self.assertIn("PLANO DO PRODUTO", calls[1]["prompt"])
