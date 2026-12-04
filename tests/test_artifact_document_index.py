import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import storage
from backend.artifact_index import extract_document_text


class ArtifactDocumentIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.temp_dir.name) / "artifact-index.db")
        cls.db_path_patch = patch.object(storage, "DB_PATH", cls.db_path)
        cls.db_path_patch.start()
        storage.initialize()

    @classmethod
    def tearDownClass(cls):
        cls.db_path_patch.stop()
        cls.temp_dir.cleanup()

    def test_extracts_plain_text_and_json(self):
        text, status = extract_document_text(
            "brief.md", "md", "text/markdown",
            b"# Plano Aurora\n\nA prioridade e reduzir custos operacionais.",
        )
        self.assertEqual(status, "indexed")
        self.assertIn("Plano Aurora", text)
        json_text, json_status = extract_document_text(
            "dados.json", "json", "application/json",
            b'{"receita": 1200, "moeda": "BRL"}',
        )
        self.assertEqual(json_status, "indexed")
        self.assertIn("BRL", json_text)

    def test_extracts_docx_text(self):
        from docx import Document
        from io import BytesIO
        document = Document()
        document.add_paragraph("Relatorio financeiro Aurora")
        buffer = BytesIO()
        document.save(buffer)
        text, status = extract_document_text(
            "relatorio.docx", "docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            buffer.getvalue(),
        )
        self.assertEqual(status, "indexed")
        self.assertIn("Relatorio financeiro Aurora", text)

    def test_extracts_pdf_text(self):
        from io import BytesIO
        from reportlab.pdfgen import canvas
        buffer = BytesIO()
        pdf = canvas.Canvas(buffer)
        pdf.drawString(72, 720, "Relatorio financeiro Aurora")
        pdf.save()
        text, status = extract_document_text(
            "relatorio.pdf", "pdf", "application/pdf", buffer.getvalue(),
        )
        self.assertEqual(status, "indexed")
        self.assertIn("Relatorio financeiro Aurora", text)

    def test_reindexes_legacy_artifact_without_index_row(self):
        with storage.connection() as db:
            cur = db.execute(
                "INSERT INTO artifacts(title,filename,format,mime_type,content,project_id) VALUES(?,?,?,?,?,NULL)",
                ("Legado financeiro", "legado.txt", "txt", "text/plain", b"balanco patrimonial legado"),
            )
            artifact_id = cur.lastrowid
        summary = storage.reindex_artifacts(limit=20)
        self.assertGreaterEqual(summary["indexed"], 1)
        results = storage.search_artifact_text("balanco patrimonial")
        self.assertIn(artifact_id, {item["id"] for item in results})

    def test_save_artifact_indexes_and_searches_global_document(self):
        artifact_id = storage.save_artifact(
            "Plano de crescimento", "plano.md", "md", "text/markdown",
            b"Plano Aurora: ampliar receita recorrente e reduzir custos operacionais.",
        )
        results = storage.search_artifact_text(
            "receita recorrente Aurora", project_id=None,
        )
        self.assertIn(artifact_id, {item["id"] for item in results})
        self.assertEqual(results[0]["extraction_status"], "indexed")

    def test_search_is_case_insensitive_for_document_text(self):
        artifact_id = storage.save_artifact(
            "Relatório de CAIXA", "caixa.txt", "txt", "text/plain",
            "RECEITA OPERACIONAL E FLUXO DE CAIXA".encode("utf-8"),
        )
        results = storage.search_artifact_text("receita operacional fluxo de caixa")
        self.assertIn(artifact_id, {item["id"] for item in results})

    def test_relevance_ranking_prefers_title_and_phrase_matches(self):
        from main import select_relevant_artifacts

        artifacts = [
            {
                "id": 1, "title": "Arquivo genérico", "filename": "notas.txt",
                "extracted_text": "O documento registra vários dados operacionais e algumas observações.",
                "indexed_at": "2026-12-01",
            },
            {
                "id": 2, "title": "Fluxo de caixa mensal", "filename": "fluxo-caixa.md",
                "extracted_text": "Fluxo de caixa mensal: receita operacional, despesas e saldo projetado.",
                "indexed_at": "2026-11-30",
            },
        ]
        ranked = select_relevant_artifacts("fluxo de caixa mensal", artifacts, limit=2)
        self.assertEqual(ranked[0]["id"], 2)
        self.assertIn("Fluxo de caixa mensal", ranked[0]["excerpt"])

    def test_relevance_ranking_normalizes_accents(self):
        from main import select_relevant_artifacts

        artifacts = [{
            "id": 7, "title": "Relatório financeiro", "filename": "relatorio.md",
            "extracted_text": "Análise de receitas, despesas e patrimônio líquido.",
            "indexed_at": "2026-12-01",
        }]
        ranked = select_relevant_artifacts("analise de receitas", artifacts, limit=1)
        self.assertEqual(ranked[0]["id"], 7)

    def test_project_artifact_is_not_visible_from_another_project(self):
        project_a = storage.save_project("Projeto A", "Documento interno A.")
        project_b = storage.save_project("Projeto B", "Documento interno B.")
        artifact_id = storage.save_artifact(
            "Estratégia confidencial Aurora", "estrategia.md", "md", "text/markdown",
            "Estratégia Aurora reservada ao Projeto A.".encode("utf-8"),
            project_id=project_a,
        )
        a_results = storage.search_artifact_text(
            "estratégia Aurora", project_id=project_a,
        )
        b_results = storage.search_artifact_text(
            "estratégia Aurora", project_id=project_b,
        )
        self.assertIn(artifact_id, {item["id"] for item in a_results})
        self.assertNotIn(artifact_id, {item["id"] for item in b_results})

    def test_delete_artifact_deletes_its_search_index(self):
        artifact_id = storage.save_artifact(
            "Documento temporário", "temp.txt", "txt", "text/plain",
            b"conteudo que sera removido",
        )
        self.assertTrue(storage.delete_artifact(artifact_id))
        self.assertNotIn(
            artifact_id,
            {item["id"] for item in storage.search_artifact_text("conteudo removido")},
        )

    def test_unsupported_files_remain_saved_but_are_not_searchable(self):
        artifact_id = storage.save_artifact(
            "Arquivo binário", "arquivo.bin", "bin", "application/octet-stream",
            b"\\x00\\x01\\x02",
        )
        self.assertIsNotNone(storage.artifact(artifact_id))
        self.assertNotIn(
            artifact_id,
            {item["id"] for item in storage.search_artifact_text("arquivo binário")},
        )


if __name__ == "__main__":
    unittest.main()
