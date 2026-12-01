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


class GeminiSearchFallbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_interactions_outage_falls_back_to_generate_content_google_search(self):
        import os
        from backend.research_providers import pesquisar_com_gemini

        class FakeResponse:
            def __init__(self, status_code, payload):
                self.status_code = status_code
                self._payload = payload
            def json(self):
                return self._payload

        class FakeClient:
            def __init__(self, *args, **kwargs):
                self.calls = []
            async def __aenter__(self):
                return self
            async def __aexit__(self, *args):
                return None
            async def post(self, url, **kwargs):
                self.calls.append((url, kwargs))
                if url.endswith("/interactions"):
                    return FakeResponse(503, {})
                return FakeResponse(200, {
                    "candidates": [{
                        "content": {"parts": [{"text": "Resposta pesquisada via grounding."}]},
                        "groundingMetadata": {"groundingChunks": [
                            {"web": {"title": "Fonte oficial", "uri": "https://example.com/source"}}
                        ]},
                    }]
                })

        env = {"GEMINI_API_KEY": "test-key", "GEMINI_RESEARCH_MODEL": "gemini-3.8-flash", "GEMINI_RESEARCH_FALLBACK_MODELS": ""}
        with patch.dict(os.environ, env, clear=False):
            with patch("backend.research_providers.httpx.AsyncClient", FakeClient):
                answer, model, sources = await pesquisar_com_gemini("pesquise um assunto")
        self.assertIn("Resposta pesquisada via grounding.", answer)
        self.assertEqual(model, "gemini-3.8-flash")
        self.assertEqual(sources[0]["url"], "https://example.com/source")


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
        from backend.research_providers import ResearchAdapterError

        async def openai_failure(prompt):
            raise ProviderError("OpenAI Search", "quota", 429)

        keys = {"OPENAI_API_KEY": "configured", "GEMINI_API_KEY": "configured"}
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)):
            with patch("main._pesquisa_openai", new=AsyncMock(side_effect=openai_failure)):
                with patch(
                    "main.pesquisar_com_rss_publico",
                    new=AsyncMock(side_effect=ResearchAdapterError("Public RSS Search", "unavailable", 503)),
                ):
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

    async def test_research_fails_closed_when_public_rss_fallback_is_unavailable(self):
        from main import ProviderError, pesquisar_externamente
        from backend.research_providers import ResearchAdapterError

        with patch("main.get_secret", return_value=None), \
             patch("main.pesquisar_com_rss_publico", new=AsyncMock(side_effect=ResearchAdapterError("Public RSS Search", "unavailable", 503))):
            with self.assertRaises(ProviderError) as caught:
                await pesquisar_externamente("pesquise isto")
        self.assertIn("Public RSS Search", caught.exception.message)


class GeminiSearchRequestTests(unittest.IsolatedAsyncioTestCase):
    async def test_uses_interactions_google_search_and_falls_through_models(self):
        import os
        from unittest.mock import patch
        from backend.research_providers import pesquisar_com_gemini

        class FakeResponse:
            def __init__(self, status_code, payload):
                self.status_code = status_code
                self._payload = payload

            def json(self):
                return self._payload

        class FakeClient:
            def __init__(self, *args, **kwargs):
                self.calls = 0
                self.requests = []

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def post(self, url, **kwargs):
                self.requests.append((url, kwargs))
                self.calls += 1
                if self.calls <= 2:
                    return FakeResponse(503, {})
                return FakeResponse(200, {
                    "output_text": "Resposta atualizada.",
                    "steps": [{
                        "type": "model_output",
                        "content": [{
                            "type": "text",
                            "text": "Resposta atualizada.",
                            "annotations": [{
                                "type": "url_citation",
                                "title": "Fonte oficial",
                                "url": "https://example.com/source",
                            }],
                        }],
                    }],
                })

        client = FakeClient()
        with patch.dict(os.environ, {
            "GEMINI_API_KEY": "test-key",
            "GEMINI_RESEARCH_MODEL": "primary-model",
            "GEMINI_RESEARCH_FALLBACK_MODELS": "fallback-model",
        }):
            with patch("backend.research_providers.httpx.AsyncClient", return_value=client):
                answer, model, sources = await pesquisar_com_gemini("Pesquise um fato atual")

        self.assertEqual(model, "fallback-model")
        self.assertIn("Resposta atualizada.", answer)
        self.assertEqual(sources[0]["url"], "https://example.com/source")
        self.assertEqual(client.requests[0][0], "https://generativelanguage.googleapis.com/v1beta/interactions")
        self.assertIn(":generateContent", client.requests[1][0])
        self.assertEqual(client.requests[2][1]["json"]["tools"], [{"type": "google_search"}])

    async def test_gemini_without_citations_is_not_marked_as_research(self):
        import os
        from unittest.mock import patch
        from backend.research_providers import ResearchAdapterError, pesquisar_com_gemini

        class FakeResponse:
            status_code = 200

            def json(self):
                return {"output_text": "Resposta sem fontes.", "steps": []}

        class FakeClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def post(self, *args, **kwargs):
                return FakeResponse()

        with patch.dict(os.environ, {
            "GEMINI_API_KEY": "test-key",
            "GEMINI_RESEARCH_MODEL": "only-model",
            "GEMINI_RESEARCH_FALLBACK_MODELS": "",
            "GEMINI_CHAT_MODEL": "",
            "GEMINI_CHAT_FALLBACK_MODELS": "",
        }):
            with patch("backend.research_providers.httpx.AsyncClient", return_value=FakeClient()):
                with self.assertRaises(ResearchAdapterError) as caught:
                    await pesquisar_com_gemini("Pesquise um fato atual")
        self.assertIn("sem citações", caught.exception.message)


    async def test_groq_browser_search_is_last_fallback_and_requires_urls(self):
        from main import ProviderError, pesquisar_externamente
        from backend.research_providers import ResearchAdapterError

        async def openai_failure(prompt):
            raise ProviderError("OpenAI Search", "quota", 429)

        keys = {
            "OPENAI_API_KEY": "configured",
            "GEMINI_API_KEY": "configured",
            "GROQ_API_KEY": "configured",
        }
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)):
            with patch("main._pesquisa_openai", new=AsyncMock(side_effect=openai_failure)):
                with patch(
                    "main.pesquisar_com_rss_publico",
                    new=AsyncMock(side_effect=ResearchAdapterError("Public RSS Search", "unavailable", 503)),
                ):
                    with patch(
                        "main.pesquisar_com_gemini",
                        new=AsyncMock(side_effect=ResearchAdapterError("Gemini Search", "unavailable", 503)),
                    ):
                        with patch(
                            "main.chamar_groq",
                            new=AsyncMock(return_value=("Resultado com fonte https://example.org/report", "openai/gpt-oss-120b")),
                        ) as groq:
                            result = await pesquisar_externamente("pesquise isto")
        self.assertEqual(result[2], "Groq Browser Search")
        self.assertEqual(result[3][0]["url"], "https://example.org/report")
        self.assertEqual(groq.await_args.kwargs["reasoning_effort"], "low")
        self.assertTrue(groq.await_args.kwargs["pesquisa_externa"])


if __name__ == "__main__":
    unittest.main()



class PublicRSSFallbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_public_rss_search_extracts_only_http_sources(self):
        from backend.research_providers import pesquisar_com_rss_publico

        class FakeResponse:
            status_code = 200
            text = """<?xml version="1.0"?>
            <rss><channel><item>
              <title>Notícia de teste</title>
              <link>https://publisher.example/article</link>
              <description>Resumo da notícia.</description>
            </item><item>
              <title>URL inválida</title><link>javascript:alert(1)</link>
            </item></channel></rss>"""

        class FakeClient:
            def __init__(self, *args, **kwargs): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return None
            async def get(self, url): return FakeResponse()

        with patch("backend.research_providers.httpx.AsyncClient", FakeClient):
            answer, provider, sources = await pesquisar_com_rss_publico("economia brasileira")
        self.assertIn("Notícia de teste", answer)
        self.assertEqual(provider, "Bing News RSS")
        self.assertEqual(sources, [{"title": "Notícia de teste", "url": "https://publisher.example/article"}])

    async def test_public_rss_is_used_when_all_configured_api_providers_are_exhausted(self):
        from main import ProviderError, pesquisar_externamente

        async def failure(*args, **kwargs):
            raise ProviderError("provider", "quota", 429)

        keys = {
            "OPENAI_API_KEY": "configured",
            "GEMINI_API_KEY": "configured",
            "TAVILY_API_KEY": "configured",
            "BRAVE_SEARCH_API_KEY": "configured",
        }
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)):
            with patch("main._pesquisa_openai", new=AsyncMock(side_effect=failure)):
                with patch("main.pesquisar_com_gemini", new=AsyncMock(side_effect=failure)):
                    with patch("main.pesquisar_com_tavily", new=AsyncMock(side_effect=failure)):
                        with patch("main.pesquisar_com_brave", new=AsyncMock(side_effect=failure)):
                            with patch(
                                "main.pesquisar_com_rss_publico",
                                new=AsyncMock(return_value=(
                                    "Resultado RSS com fonte", "Bing News RSS",
                                    [{"title": "Fonte", "url": "https://example.org/news"}],
                                )),
                            ) as rss:
                                result = await pesquisar_externamente("pesquise isto")
        self.assertEqual(result[2], "Bing News RSS")
        self.assertEqual(result[3][0]["url"], "https://example.org/news")
        rss.assert_awaited_once()


    async def test_gdelt_is_used_when_public_rss_feeds_have_no_results(self):
        from backend.research_providers import pesquisar_com_rss_publico

        class FakeResponse:
            def __init__(self, status_code=200, text="", payload=None):
                self.status_code = status_code
                self.text = text
                self._payload = payload or {}
            def json(self):
                return self._payload

        class FakeClient:
            def __init__(self, *args, **kwargs):
                self.calls = 0
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return None
            async def get(self, url, **kwargs):
                self.calls += 1
                if "gdeltproject.org" in url:
                    return FakeResponse(payload={"articles": [{
                        "title": "Artigo indexado",
                        "url": "https://publisher.example/story",
                        "seendate": "20261201T000000Z",
                    }]})
                return FakeResponse(text="<rss><channel></channel></rss>")

        with patch("backend.research_providers.httpx.AsyncClient", FakeClient):
            answer, provider, sources = await pesquisar_com_rss_publico("assunto para pesquisar")
        self.assertEqual(provider, "GDELT DOC API")
        self.assertIn("Artigo indexado", answer)
        self.assertEqual(sources[0]["url"], "https://publisher.example/story")


class AutomaticResearchDegradationTests(unittest.IsolatedAsyncioTestCase):
    async def test_automatic_search_failure_does_not_block_chat(self):
        from main import ProviderError, pesquisar_sem_bloquear_chat

        with patch(
            "main.pesquisar_externamente",
            new=AsyncMock(side_effect=ProviderError("Nexuscore Research", "all providers unavailable", 503)),
        ):
            result, error = await pesquisar_sem_bloquear_chat("pergunta atual", obrigatoria=False)

        self.assertIsNone(result)
        self.assertEqual(error.status_code, 503)
        self.assertIn("all providers unavailable", error.message)

    async def test_explicit_search_failure_remains_strict(self):
        from main import ProviderError, pesquisar_sem_bloquear_chat

        with patch(
            "main.pesquisar_externamente",
            new=AsyncMock(side_effect=ProviderError("Nexuscore Research", "no verified sources", 503)),
        ):
            with self.assertRaises(ProviderError):
                await pesquisar_sem_bloquear_chat("pesquisa solicitada", obrigatoria=True)
