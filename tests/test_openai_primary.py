import unittest
from unittest.mock import AsyncMock, patch

import main


class OpenAIPrimaryProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_uses_openai_as_primary_when_key_is_configured(self):
        with patch("main.get_secret", return_value="test-key"), \
             patch("main.chamar_openai", new_callable=AsyncMock) as openai_call, \
             patch("main.chamar_groq", new_callable=AsyncMock) as groq_call:
            openai_call.return_value = ("Resposta OpenAI", "gpt-6.2-astra")
            answer, model = await main.chamar_ia_principal("Analise esta ideia.")
        self.assertEqual(answer, "Resposta OpenAI")
        self.assertEqual(model, "OpenAI/gpt-6.2-astra")
        openai_call.assert_awaited_once()
        groq_call.assert_not_awaited()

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


if __name__ == "__main__":
    unittest.main()
