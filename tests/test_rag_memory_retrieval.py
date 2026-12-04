import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import storage


class SharedMemoryRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.temp_dir.name) / "rag-test.db")
        cls.db_path_patch = patch.object(storage, "DB_PATH", cls.db_path)
        cls.db_path_patch.start()
        storage.initialize()

    @classmethod
    def tearDownClass(cls):
        cls.db_path_patch.stop()
        cls.temp_dir.cleanup()

    def test_search_finds_relevant_memory_older_than_latest_fifty(self):
        memory_id = storage.save_shared_memory(
            "Plano Aurora", "A estratégia Aurora define prioridades de crescimento.",
            "objetivo", "todos",
        )
        for index in range(70):
            storage.save_shared_memory(
                f"Registro recente {index}",
                f"Conteúdo sem relação com o termo de pesquisa {index}.",
                "contexto", "todos",
            )
        results = storage.search_shared_memories(
            "Como está o plano Aurora?", department="geral",
            prompt_context=True, candidate_limit=500,
        )
        self.assertIn(memory_id, {item["id"] for item in results})

    def test_search_respects_department_scope(self):
        engineering_id = storage.save_shared_memory(
            "Orquestração técnica", "Orquestração interna do departamento técnico.",
            "processo", "programacao",
        )
        marketing = storage.search_shared_memories(
            "orquestração", department="publicidade", prompt_context=True,
        )
        engineering = storage.search_shared_memories(
            "orquestração", department="programacao", prompt_context=True,
        )
        self.assertNotIn(engineering_id, {item["id"] for item in marketing})
        self.assertIn(engineering_id, {item["id"] for item in engineering})

    def test_search_keeps_global_and_current_project_but_excludes_other_projects(self):
        project_a = storage.save_project("Projeto A", "Projeto de finanças.")
        project_b = storage.save_project("Projeto B", "Projeto de marketing.")
        global_id = storage.save_shared_memory(
            "Política financeira global", "Regra de orçamento compartilhada.",
            "processo", "todos",
        )
        a_id = storage.save_shared_memory(
            "Plano financeiro A", "Alocação de orçamento do projeto.",
            "objetivo", "todos", project_id=project_a,
        )
        b_id = storage.save_shared_memory(
            "Plano financeiro B", "Alocação de orçamento isolada.",
            "objetivo", "todos", project_id=project_b,
        )
        results = storage.search_shared_memories(
            "orçamento financeiro", department="geral",
            project_id=project_a, prompt_context=True,
        )
        ids = {item["id"] for item in results}
        self.assertIn(global_id, ids)
        self.assertIn(a_id, ids)
        self.assertNotIn(b_id, ids)

    def test_empty_or_stopword_only_query_returns_no_candidates(self):
        self.assertEqual(
            storage.search_shared_memories("para com que", prompt_context=True),
            [],
        )


if __name__ == "__main__":
    unittest.main()
