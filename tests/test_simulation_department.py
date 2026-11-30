import unittest

from backend.simulation_department import (
    DEFAULT_MODEL,
    build_simulation_department_prompt,
    build_simulation_department_plan_prompt,
    build_simulation_department_html_prompt,
    create_simulation_prototype,
    is_explicit_simulation_request,
)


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
