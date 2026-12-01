import unittest
from unittest.mock import AsyncMock, patch

import main



class FakeOpenAIResponse:
    def __init__(self, status_code=200):
        self.status_code = status_code

    def json(self):
        if self.status_code == 200:
            return {
                "output": [
                    {"type": "message", "content": [
                        {"type": "output_text", "text": "Resposta verificada da OpenAI."}
                    ]}
                ]
            }
        return {"error": {"message": "test"}}


class FakeOpenAIAsyncClient:
    last_request = None
    status_code = 200

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, *, headers, json):
        type(self).last_request = {"url": url, "headers": headers, "json": json}
        return FakeOpenAIResponse(type(self).status_code)


class OpenAIPrimaryProviderTests(unittest.IsolatedAsyncioTestCase):

    async def test_image_requests_try_gemini_first_even_when_groq_is_available(self):
        keys = {"OPENAI_API_KEY": "openai-test", "GROQ_API_KEY": "groq-test", "GEMINI_API_KEY": "gemini-test"}
        image = "data:image/png;base64,ZmFrZQ=="
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)), \
             patch("main.chamar_gemini", new_callable=AsyncMock) as gemini_call, \
             patch("main.chamar_openai", new_callable=AsyncMock) as openai_call, \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call:
            gemini_call.return_value = ("Gemini identificou a imagem.", "gemini-3.8-flash")
            answer, model = await main.chamar_ia_principal("Identifique a imagem.", imagens=[image])
        self.assertEqual(answer, "Gemini identificou a imagem.")
        self.assertEqual(model, "Gemini vision/gemini-3.8-flash")
        self.assertEqual(gemini_call.await_args.kwargs["imagens"], [image])
        gemini_call.assert_awaited_once()
        openai_call.assert_not_awaited()
        groq_call.assert_not_awaited()

    async def test_image_request_falls_back_to_openai_then_groq_if_gemini_fails(self):
        keys = {"OPENAI_API_KEY": "openai-test", "GROQ_API_KEY": "groq-test", "GEMINI_API_KEY": "gemini-test"}
        image = "data:image/png;base64,ZmFrZQ=="
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)), \
             patch("main.chamar_gemini", new_callable=AsyncMock) as gemini_call, \
             patch("main.chamar_openai", new_callable=AsyncMock) as openai_call, \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call:
            gemini_call.side_effect = main.GeminiProviderError("indisponível", 503)
            openai_call.return_value = ("Resposta OpenAI", "gpt-model")
            answer, model = await main.chamar_ia_principal("Analise a imagem.", imagens=[image])
        self.assertEqual(answer, "Resposta OpenAI")
        self.assertEqual(model, "OpenAI/gpt-model")
        gemini_call.assert_awaited_once()
        self.assertEqual(openai_call.await_args.kwargs["imagens"], [image])
        groq_call.assert_not_awaited()

    async def test_openai_responses_api_parses_text_and_sends_private_request(self):
        FakeOpenAIAsyncClient.status_code = 200
        with patch("main.get_secret", return_value="test-key"), \
             patch("main.httpx.AsyncClient", FakeOpenAIAsyncClient):
            answer, model = await main.chamar_openai(
                "Resuma o contexto.", imagens=["data:image/png;base64,ZmFrZQ=="], json_mode=True
            )
        self.assertEqual(answer, "Resposta verificada da OpenAI.")
        self.assertEqual(model, main.OPENAI_MODEL)
        request = FakeOpenAIAsyncClient.last_request
        self.assertEqual(request["headers"]["Authorization"], "Bearer test-key")
        self.assertFalse(request["json"]["store"])
        self.assertEqual(request["json"]["text"]["format"]["type"], "json_object")
        self.assertEqual(request["json"]["input"][0]["content"][1]["type"], "input_image")

    async def test_openai_responses_api_surfaces_rate_limit_without_leaking_body(self):
        FakeOpenAIAsyncClient.status_code = 429
        with patch("main.get_secret", return_value="test-key"), \
             patch("main.httpx.AsyncClient", FakeOpenAIAsyncClient):
            with self.assertRaises(main.ProviderError) as raised:
                await main.chamar_openai("Responda.")
        self.assertEqual(raised.exception.status_code, 429)
        self.assertNotIn("test-key", str(raised.exception))
        FakeOpenAIAsyncClient.status_code = 200

    async def test_external_research_uses_groq_browser_search_without_openai_key(self):
        from backend.research_providers import ResearchAdapterError
        with patch("main.get_secret", side_effect=lambda name: "test-key" if name == "GROQ_API_KEY" else None), \
             patch("main.pesquisar_com_rss_publico", new=AsyncMock(side_effect=ResearchAdapterError("Public RSS Search", "unavailable", 503))), \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call:
            groq_call.return_value = (
                "Fontes: https://example.com/research",
                "openai/gpt-oss-120b",
            )
            answer, model, provider, sources = await main.pesquisar_externamente(
                "Pesquise sobre o assunto."
            )
        self.assertEqual(provider, "Groq Browser Search")
        self.assertEqual(model, "openai/gpt-oss-120b")
        self.assertEqual(sources, [{"title": "example.com", "url": "https://example.com/research"}])
        self.assertIn("https://example.com/research", answer)
        groq_call.assert_awaited_once()

    async def test_uses_openai_as_primary_when_key_is_configured(self):
        with patch("main.get_secret", return_value="test-key"), \
             patch("main.chamar_openai", new_callable=AsyncMock) as openai_call, \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call:
            openai_call.return_value = ("Resposta OpenAI", "gpt-6.2-astra")
            answer, model = await main.chamar_ia_principal("Analise esta ideia.", reasoning_effort="low")
        self.assertEqual(answer, "Resposta OpenAI")
        self.assertEqual(model, "OpenAI/gpt-6.2-astra")
        openai_call.assert_awaited_once()
        self.assertEqual(openai_call.await_args.kwargs["reasoning_effort"], "low")
        groq_call.assert_not_awaited()

    async def test_provider_classification_reports_openrouter_correctly(self):
        self.assertEqual(
            main.classify_chat_provider("OpenRouter fallback/openai/gpt-oss-120b:free"),
            ("OpenRouter fallback", "openrouter", True),
        )

    async def test_uses_groq_when_openai_key_is_not_configured(self):
        with patch("main.get_secret", return_value=None), \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call, \
             patch("main.chamar_openai", new_callable=AsyncMock) as openai_call:
            groq_call.return_value = ("Resposta Groq", "llama-model")
            answer, model = await main.chamar_ia_principal("Analise esta ideia.")
        self.assertEqual(answer, "Resposta Groq")
        self.assertEqual(model, "Groq/llama-model")
        groq_call.assert_awaited_once()
        openai_call.assert_not_awaited()

    async def test_falls_back_to_groq_if_openai_fails(self):
        with patch("main.get_secret", return_value="test-key"), \
             patch("main.chamar_openai", new_callable=AsyncMock) as openai_call, \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call:
            openai_call.side_effect = main.ProviderError("OpenAI", "quota", 429)
            groq_call.return_value = ("Resposta alternativa", "llama-model")
            answer, model = await main.chamar_ia_principal("Analise esta ideia.")
        self.assertEqual(answer, "Resposta alternativa")
        self.assertEqual(model, "Groq fallback/llama-model")
        groq_call.assert_awaited_once()


    async def test_image_requests_use_gemini_first_with_same_image(self):
        keys = {"OPENAI_API_KEY": "openai-test", "GROQ_API_KEY": "groq-test", "GEMINI_API_KEY": "gemini-test"}
        image = "data:image/png;base64,ZmFrZQ=="
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)), \
             patch("main.chamar_openai", new_callable=AsyncMock) as openai_call, \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call, \
             patch("main.chamar_gemini", new_callable=AsyncMock) as gemini_call:
            openai_call.side_effect = main.ProviderError("OpenAI", "quota", 429)
            groq_call.side_effect = main.ProviderError("Groq", "indisponível", 503)
            gemini_call.return_value = ("Gemini analisou a imagem.", "gemini-3.8-flash")
            answer, model = await main.chamar_ia_principal(
                "Identifique a imagem.", imagens=[image]
            )

        self.assertEqual(answer, "Gemini analisou a imagem.")
        self.assertEqual(model, "Gemini vision/gemini-3.8-flash")
        self.assertEqual(gemini_call.await_args.kwargs["imagens"], [image])
        self.assertEqual(gemini_call.await_args.kwargs["purpose"], "chat")
        openai_call.assert_not_awaited()
        groq_call.assert_not_awaited()

    async def test_uses_gemini_when_openai_and_groq_keys_are_absent(self):
        keys = {"GEMINI_API_KEY": "gemini-test"}
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)), \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call, \
             patch("main.chamar_gemini", new_callable=AsyncMock) as gemini_call:
            groq_call.side_effect = main.ProviderError("Groq", "chave ausente", 503)
            gemini_call.return_value = ("Resposta Gemini", "gemini-3.8-flash")
            answer, model = await main.chamar_ia_principal("Responda.")
        self.assertEqual(answer, "Resposta Gemini")
        self.assertEqual(model, "Gemini fallback/gemini-3.8-flash")
        groq_call.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
