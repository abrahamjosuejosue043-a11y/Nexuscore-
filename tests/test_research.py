import unittest

from main import should_auto_research


class AutomaticResearchDecisionTests(unittest.TestCase):
    def test_current_facts_trigger_research(self):
        self.assertTrue(should_auto_research("Quais são os preços atuais no mercado brasileiro?"))

    def test_social_media_and_public_sentiment_trigger_research(self):
        self.assertTrue(should_auto_research("Analise comentários e tendências recentes no Instagram e TikTok."))

    def test_stable_explanation_does_not_trigger_research(self):
        self.assertFalse(should_auto_research("Explique de forma simples o que é uma função matemática."))

    def test_general_question_triggers_research_without_current_keywords(self):
        self.assertTrue(should_auto_research("Como funciona a energia solar?"))

    def test_question_without_question_mark_triggers_research(self):
        self.assertTrue(should_auto_research("Quem criou a linguagem Python"))

    def test_greeting_does_not_trigger_research(self):
        self.assertFalse(should_auto_research("Oi, tudo bem?"))

    def test_translation_request_does_not_trigger_research(self):
        self.assertFalse(should_auto_research("Traduza esta frase para inglês: bom dia"))


from backend.research import (
    append_sources_to_text,
    extract_response_sources,
    extract_text_sources,
    extract_response_text,
)


class OpenAIResearchParsingTests(unittest.TestCase):
    def test_extracts_response_text_and_sources(self):
        payload = {
            "output": [
                {
                    "type": "web_search_call",
                    "action": {
                        "type": "search",
                        "sources": [
                            {"title": "Official documentation", "url": "https://example.com/docs"},
                            {"title": "Invalid source", "url": "javascript:alert(1)"},
                        ],
                    },
                },
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": "The verified finding.",
                            "annotations": [
                                {"type": "url_citation", "url": "https://example.com/docs", "title": "Official documentation"}
                            ],
                        }
                    ],
                },
            ]
        }
        self.assertEqual(extract_response_text(payload), "The verified finding.")
        self.assertEqual(
            extract_response_sources(payload),
            [{"title": "Official documentation", "url": "https://example.com/docs"}],
        )

    def test_supports_top_level_output_text(self):
        self.assertEqual(extract_response_text({"output_text": "Direct result"}), "Direct result")

    def test_appends_sources_without_duplicating_them(self):
        sources = [{"title": "Source", "url": "https://example.com"}]
        answer = append_sources_to_text("Finding.", sources)
        self.assertIn("https://example.com", answer)
        self.assertIn("Fontes consultadas:", answer)
        self.assertEqual(append_sources_to_text(answer, sources), answer)

    def test_recovers_http_links_from_groq_citations(self):
        sources = extract_text_sources("See https://example.com/article and https://example.org/docs.")
        self.assertEqual(
            sources,
            [
                {"title": "example.com", "url": "https://example.com/article"},
                {"title": "example.org", "url": "https://example.org/docs"},
            ],
        )

    def test_ignores_invalid_or_duplicate_urls(self):
        payload = {
            "output": [
                {"type": "web_search_call", "action": {"sources": [
                    {"title": "One", "url": "https://example.com"},
                    {"title": "Duplicate", "url": "https://example.com"},
                    {"title": "Invalid", "url": "file:///etc/passwd"},
                ]}}
            ]
        }
        self.assertEqual(
            extract_response_sources(payload),
            [{"title": "One", "url": "https://example.com"}],
        )


if __name__ == "__main__":
    unittest.main()
