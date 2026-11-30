"""Tests for automatic work-plan dispatch from the central chat."""

import json
import os
import tempfile
import unittest
import uuid
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from backend import storage
import main


VALID_PLAN = {
    "titulo": "Plano automático de execução",
    "resumo": "Plano dividido em entregas por departamento.",
    "tarefas": [
        {
            "titulo": "Definir escopo",
            "descricao": "Documentar o escopo, resultado esperado e critérios de aceitação.",
            "departamento": "diretoria",
            "prioridade": "media",
        },
        {
            "titulo": "Preparar entrega técnica",
            "descricao": "Preparar a solução técnica e registrar evidências verificáveis.",
            "departamento": "programacao",
            "prioridade": "alta",
        },
        {
            "titulo": "Revisar comunicação",
            "descricao": "Revisar a comunicação e documentar o material final.",
            "departamento": "publicidade",
            "prioridade": "baixa",
        },
    ],
}


class AutomaticDirectorDispatchTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_path = storage.DB_PATH
        self.old_database_url = os.environ.pop("DATABASE_URL", None)
        self.old_admin_token = os.environ.get("ADMIN_TOKEN")
        self.old_groq_key = os.environ.pop("GROQ_API_KEY", None)
        os.environ["ADMIN_TOKEN"] = "test-admin-token"
        storage.DB_PATH = os.path.join(self.temp_dir.name, "auto-dispatch.db")
        storage.initialize()
        self.project_id = storage.save_project(
            "Projeto automático",
            "Projeto isolado para testar delegação automática.",
        )
        storage.decide_project(self.project_id, "aprovado", actor="ceo")
        main._CHAT_REQUEST_TIMESTAMPS.clear()

    def tearDown(self):
        storage.DB_PATH = self.old_path
        if self.old_database_url is not None:
            os.environ["DATABASE_URL"] = self.old_database_url
        else:
            os.environ.pop("DATABASE_URL", None)
        if self.old_admin_token is not None:
            os.environ["ADMIN_TOKEN"] = self.old_admin_token
        else:
            os.environ.pop("ADMIN_TOKEN", None)
        if self.old_groq_key is not None:
            os.environ["GROQ_API_KEY"] = self.old_groq_key
        else:
            os.environ.pop("GROQ_API_KEY", None)
        self.temp_dir.cleanup()

    def _login(self, client):
        response = client.post(
            "/api/auth/login", json={"token": "test-admin-token"}
        )
        self.assertEqual(response.status_code, 200, response.text)

    def _plan_response(self):
        return AsyncMock(return_value=(json.dumps(VALID_PLAN), "test-model"))

    def _request(self, text, conversation_id=None):
        return {
            "texto": text,
            "tipo": "geral",
            "conversa_id": conversation_id or str(uuid.uuid4()),
        }

    def _counts(self):
        with storage.connection() as db:
            plans = db.execute("SELECT COUNT(*) AS n FROM work_plans").fetchone()["n"]
            tasks = db.execute("SELECT COUNT(*) AS n FROM department_tasks").fetchone()["n"]
        return plans, tasks

    def test_clear_execute_command_generates_and_dispatches_without_second_approval(self):
        objective = (
            f"Execute o trabalho no projeto #{self.project_id}: preparar uma melhoria "
            "com escopo, entrega técnica e revisão."
        )
        model = self._plan_response()
        with patch("main.chamar_groq", new=model):
            with TestClient(main.app) as client:
                self._login(client)
                response = client.post("/api/chat", json=self._request(objective), headers={"Origin": "http://testserver"})

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertTrue(body["delegado_automaticamente"])
        self.assertEqual(len(body["tarefas_criadas"]), 3)
        self.assertEqual(body["projeto_id"], self.project_id)
        self.assertIn("encaminhei", body["resposta"])
        self.assertEqual(self._counts(), (1, 3))
        plan = storage.get_work_plan(body["plano_id"])
        self.assertEqual(plan["status"], "aprovado")
        tasks = storage.list_department_tasks(limit=20, project_id=self.project_id)
        self.assertEqual({task["assigned_department"] for task in tasks},
                         {"diretoria", "programacao", "publicidade"})
        self.assertEqual(model.await_count, 1)

    def test_same_conversation_retry_reuses_plan_without_duplicate_tasks(self):
        objective = (
            f"Execute no projeto #{self.project_id}: organizar a entrega, "
            "implementar a melhoria e revisar os resultados."
        )
        conversation_id = str(uuid.uuid4())
        model = self._plan_response()
        with patch("main.chamar_groq", new=model):
            with TestClient(main.app) as client:
                self._login(client)
                first = client.post(
                    "/api/chat", json=self._request(objective, conversation_id),
                    headers={"Origin": "http://testserver"},
                )
                second = client.post(
                    "/api/chat", json=self._request(objective, conversation_id),
                    headers={"Origin": "http://testserver"},
                )

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(first.json()["plano_id"], second.json()["plano_id"])
        self.assertTrue(second.json()["reutilizado"])
        self.assertEqual(self._counts(), (1, 3))
        self.assertEqual(model.await_count, 1)

    def test_execute_without_project_creates_and_approves_project_automatically(self):
        model = self._plan_response()
        conversation_id = str(uuid.uuid4())
        with patch("main.chamar_groq", new=model):
            with TestClient(main.app) as client:
                self._login(client)
                response = client.post(
                    "/api/chat",
                    json=self._request(
                        "Execute o trabalho e organize as próximas entregas.",
                        conversation_id,
                    ),
                    headers={"Origin": "http://testserver"},
                )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertTrue(body["delegado_automaticamente"])
        self.assertNotEqual(body["projeto_id"], self.project_id)
        self.assertTrue(storage.project_is_approved(body["projeto_id"]))
        conversation = storage.get_conversation(conversation_id)
        self.assertEqual(conversation["project_id"], body["projeto_id"])
        self.assertEqual(self._counts(), (1, 3))
        model.assert_awaited_once()

    def test_execute_command_requires_admin_session(self):
        objective = (
            f"Execute o trabalho no projeto #{self.project_id}: "
            "organize as próximas entregas."
        )
        model = self._plan_response()
        with patch("main.chamar_groq", new=model):
            with TestClient(main.app) as client:
                response = client.post("/api/chat", json=self._request(objective))

        self.assertEqual(response.status_code, 401, response.text)
        self.assertEqual(self._counts(), (0, 0))
        model.assert_not_awaited()

    def test_engineering_analysis_tasks_are_executed_but_code_changes_stay_blocked(self):
        analysis = {
            "assigned_department": "programacao",
            "title": "Analisar arquitetura do simulador",
            "description": "Produzir arquitetura, componentes, riscos e critérios de teste.",
        }
        code_change = {
            "assigned_department": "programacao",
            "title": "Alterar código do backend",
            "description": "Editar código e fazer commit no repositório.",
        }
        self.assertIsNone(main.automated_task_block_reason(analysis))
        self.assertIsNotNone(main.automated_task_block_reason(code_change))

    def test_creation_request_in_central_chat_starts_automatic_dispatch(self):
        model = self._plan_response()
        with patch("main.chamar_groq", new=model):
            with TestClient(main.app) as client:
                self._login(client)
                response = client.post(
                    "/api/chat",
                    json=self._request("Crie um projeto e organize as entregas entre Engenharia e Marketing."),
                    headers={"Origin": "http://testserver"},
                )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["delegado_automaticamente"])
        self.assertEqual(len(response.json()["tarefas_criadas"]), 3)

    def test_financial_plan_request_stays_in_normal_chat(self):
        self.assertFalse(main.is_explicit_execution_request(
            "Crie um plano para organizar minhas finanças em curto, médio e longo prazo."
        ))
        self.assertFalse(main.is_explicit_execution_request(
            "Tenho R$ 5.000 disponíveis e quero organizar minhas finanças."
        ))

    def test_explicit_project_and_department_delegation_still_dispatches(self):
        self.assertTrue(main.is_explicit_execution_request(
            "Crie um projeto e organize as entregas entre Engenharia e Marketing."
        ))
        self.assertTrue(main.is_explicit_execution_request(
            "Execute o trabalho no projeto: preparar e implementar a melhoria."
        ))

    def test_auto_research_detects_current_and_research_intents(self):
        self.assertTrue(main.should_auto_research(
            "Faça uma pesquisa geral sobre os principais problemas operacionais das empresas hoje."
        ))
        self.assertTrue(main.should_auto_research(
            "Quais são as mudanças recentes na taxa Selic e na inflação?"
        ))
        self.assertFalse(main.should_auto_research(
            "Explique o que são juros compostos com um exemplo simples."
        ))
        self.assertFalse(main.should_auto_research(
            "Analise minha organização financeira usando apenas os dados que forneci."
        ))
        self.assertTrue(main.should_auto_research(
            "Pesquise tendências atuais", images=["data:image/png;base64,ZmFrZQ=="]
        ))

    def test_auto_research_can_be_combined_with_image_attachments(self):
        self.assertTrue(main.should_auto_research(
            "Pesquise dados recentes e analise esta imagem.",
            images=["data:image/png;base64,ZmFrZQ=="],
        ))

    def test_visual_analysis_prompt_contains_image_inspection_and_medical_safety_rules(self):
        prompt = main.build_visual_analysis_prompt(
            "Analise este exame.", "O que aparece nesta foto?"
        )
        self.assertIn("examine diretamente todas as imagens anexadas", prompt)
        self.assertIn("cardiotocografia", prompt)
        self.assertIn("não dê diagnóstico", prompt.lower())
        self.assertIn("PEDIDO ORIGINAL DO USUÁRIO", prompt)

    def test_question_about_how_to_execute_does_not_auto_dispatch(self):
        model = AsyncMock(return_value=("Explique o procedimento em etapas.", "test-model"))
        with patch("main.chamar_groq", new=model):
            with TestClient(main.app) as client:
                response = client.post(
                    "/api/chat",
                    json=self._request("Como executar uma implantação com segurança?"),
                )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn("delegado_automaticamente", response.json())
        self.assertEqual(self._counts(), (0, 0))
        model.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
