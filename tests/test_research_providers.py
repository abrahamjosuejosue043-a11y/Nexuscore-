import unittest
from unittest.mock import AsyncMock, patch

from backend.research_providers import (
    parse_brave_results,
    parse_gemini_interaction,
    parse_tavily_results,
)


class GeminiInteractionParsingTests(unittest.TestCase):
    def test_extracts_text_and_url_annotations(self):
        payload = {
            "output_text": "A resposta pesquisada.",
            "steps": [{
                "type": "model_output",
                "content": [{
                    "type": "text",
                    "text": "A resposta pesquisada.",
                    "annotations": [{
                        "type": "url_citation",
                        "title": "Documentação oficial",
                        "url": "https://example.com/docs",
                    }],
                }],
            }],
        }
        answer, sources = parse_gemini_interaction(payload)
        self.assertEqual(answer, "A resposta pesquisada.")
        self.assertEqual(sources, [{"title": "Documentação oficial", "url": "https://example.com/docs"}])

    def test_extracts_grounding_chunks_and_rejects_invalid_urls(self):
        payload = {
            "steps": [{
                "type": "model_output",
                "content": [{
                    "type": "text",
                    "text": "Texto",
                    "groundingMetadata": {
                        "groundingChunks": [
                            {"web": {"title": "Fonte válida", "uri": "https://example.org"}},
                            {"web": {"title": "Fonte inválida", "uri": "javascript:alert(1)"}},
                        ]
                    },
                }],
            }],
        }
        answer, sources = parse_gemini_interaction(payload)
        self.assertEqual(answer, "Texto")
        self.assertEqual(sources, [{"title": "Fonte válida", "url": "https://example.org"}])


class OptionalSearchProviderParsingTests(unittest.TestCase):
    def test_tavily_answer_and_sources(self):
        answer, sources = parse_tavily_results({
            "answer": "Resumo da pesquisa",
            "results": [{"title": "Fonte", "url": "https://example.com", "content": "Trecho"}],
        })
        self.assertEqual(answer, "Resumo da pesquisa")
        self.assertEqual(sources, [{"title": "Fonte", "url": "https://example.com"}])

    def test_brave_results_are_not_presented_without_real_urls(self):
        answer, sources = parse_brave_results({
            "web": {"results": [
                {"title": "Fonte", "url": "https://example.com", "description": "Resumo"},
                {"title": "URL inválida", "url": "data:text/plain,hello"},
            ]}
        })
        self.assertIn("Resumo", answer)
        self.assertEqual(sources, [{"title": "Fonte", "url": "https://example.com"}])


class ResearchProviderChainTests(unittest.IsolatedAsyncioTestCase):
    async def test_openai_quota_falls_back_to_gemini_google_search(self):
        from main import ProviderError, pesquisar_externamente

        async def openai_failure(prompt):
            raise ProviderError("OpenAI Search", "quota", 429)

        keys = {"OPENAI_API_KEY": "configured", "GEMINI_API_KEY": "configured"}
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)):
            with patch("main._pesquisa_openai", new=AsyncMock(side_effect=openai_failure)):
                with patch(
                    "main.pesquisar_com_gemini",
                    new=AsyncMock(return_value=("Resposta com fontes", "gemini-3.8-flash", [{"title": "Fonte", "url": "https://example.com"}])),
                ) as gemini:
                    result = await pesquisar_externamente("pesquise isto")
        self.assertEqual(result[2], "Gemini Google Search")
        self.assertEqual(result[3][0]["url"], "https://example.com")
        gemini.assert_awaited_once()

    async def test_optional_tavily_is_used_after_gemini_failure(self):
        from main import ProviderError, pesquisar_externamente
        from backend.research_providers import ResearchAdapterError

        async def openai_failure(prompt):
            raise ProviderError("OpenAI Search", "quota", 429)

        keys = {"OPENAI_API_KEY": "configured", "GEMINI_API_KEY": "configured", "TAVILY_API_KEY": "configured"}
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)):
            with patch("main._pesquisa_openai", new=AsyncMock(side_effect=openai_failure)):
                with patch(
                    "main.pesquisar_com_gemini",
                    new=AsyncMock(side_effect=ResearchAdapterError("Gemini Search", "unavailable", 503)),
                ):
                    with patch(
                        "main.pesquisar_com_tavily",
                        new=AsyncMock(return_value=("Resposta Tavily", "tavily-search", [{"title": "Fonte", "url": "https://example.net"}])),
                    ) as tavily:
                        result = await pesquisar_externamente("pesquise isto")
        self.assertEqual(result[2], "Tavily Search API")
        tavily.assert_awaited_once()

    async def test_research_fails_closed_when_no_search_provider_is_configured(self):
        from main import ProviderError, pesquisar_externamente

        with patch("main.get_secret", return_value=None):
            with self.assertRaises(ProviderError) as caught:
                await pesquisar_externamente("pesquise isto")
        self.assertIn("Nenhum provedor de pesquisa configurado", caught.exception.message)


if __name__ == "__main__":
    unittest.main()
