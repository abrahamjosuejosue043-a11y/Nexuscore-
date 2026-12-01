import unittest
from unittest.mock import AsyncMock, patch

import main


class OpenRouterFallbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_openrouter_is_used_after_openai_and_groq_failures(self):
        keys = {
            "OPENAI_API_KEY": "openai-test",
            "GROQ_API_KEY": "groq-test",
            "OPENROUTER_API_KEY": "openrouter-test",
        }
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)), \
             patch("main.chamar_openai", new=AsyncMock(side_effect=main.ProviderError("OpenAI", "quota", 429))) as openai_call, \
             patch("main.chamar_groq", new=AsyncMock(side_effect=main.ProviderError("Groq", "quota", 429))) as groq_call, \
             patch("main.chamar_openrouter", new=AsyncMock(return_value=("Resposta OpenRouter", "openai/gpt-oss-120b:free"))) as router_call, \
             patch("main.chamar_gemini", new=AsyncMock()) as gemini_call:
            answer, provider = await main.chamar_ia_principal("Analise este problema.")

        self.assertEqual(answer, "Resposta OpenRouter")
        self.assertEqual(provider, "OpenRouter fallback/openai/gpt-oss-120b:free")
        openai_call.assert_awaited_once()
        groq_call.assert_awaited_once()
        router_call.assert_awaited_once()
        gemini_call.assert_not_awaited()

    async def test_openrouter_is_not_used_for_images_without_explicit_vision_model(self):
        keys = {
            "OPENAI_API_KEY": "openai-test",
            "GROQ_API_KEY": "groq-test",
            "OPENROUTER_API_KEY": "openrouter-test",
            "GEMINI_API_KEY": "gemini-test",
        }
        image = "data:image/png;base64,ZmFrZQ=="
        with patch("main.get_secret", side_effect=lambda name: keys.get(name)), \
             patch("main.chamar_gemini", new=AsyncMock(side_effect=main.GeminiProviderError("indisponível", 503))), \
             patch("main.chamar_openai", new=AsyncMock(side_effect=main.ProviderError("OpenAI", "quota", 429))), \
             patch("main.chamar_groq", new=AsyncMock(side_effect=main.ProviderError("Groq", "quota", 429))), \
             patch("main.chamar_openrouter", new=AsyncMock()) as router_call:
            with self.assertRaises(main.ProviderError):
                await main.chamar_ia_principal("Descreva a imagem.", imagens=[image])
        router_call.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
