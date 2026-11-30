import unittest
from unittest.mock import AsyncMock, patch

import httpx

from backend.gemini_provider import (
    GeminiProviderError,
    _response_text,
    chamar_gemini,
)


class GeminiProviderTests(unittest.IsolatedAsyncioTestCase):
    def test_extracts_visible_text_and_ignores_thought_parts(self):
        result = _response_text({
            "candidates": [{
                "content": {"parts": [
                    {"text": "raciocínio interno", "thought": True},
                    {"text": "{\\"ok\\": true}"},
                ]}
            }]
        })
        self.assertEqual(result, '{\\"ok\\": true}')

    async def test_requires_api_key_without_network(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(GeminiProviderError) as caught:
                await chamar_gemini("Crie um protótipo")
        self.assertEqual(caught.exception.status_code, 503)

    async def test_uses_pro_model_high_thinking_and_api_key_header(self):
        response = httpx.Response(
            200,
            json={
                "modelVersion": "gemini-3.1-pro-preview",
                "candidates": [{
                    "content": {"parts": [{"text": "HTML gerado"}]},
                    "finishReason": "STOP",
                }],
            },
        )
        client = AsyncMock()
        client.post.return_value = response

        class ClientContext:
            async def __aenter__(self):
                return client
            async def __aexit__(self, *args):
                return False

        with patch.dict("os.environ", {
            "GEMINI_API_KEY": "test-secret",
            "GEMINI_SIMULATION_MODEL": "gemini-3.1-pro-preview",
            "GEMINI_SIMULATION_THINKING_LEVEL": "high",
        }, clear=True), patch("backend.gemini_provider.httpx.AsyncClient", return_value=ClientContext()):
            answer, model = await chamar_gemini("Crie uma aplicação HTML", max_output_tokens=6144)

        self.assertEqual(answer, "HTML gerado")
        self.assertEqual(model, "gemini-3.1-pro-preview")
        args = client.post.call_args
        self.assertIn("x-goog-api-key", args.kwargs["headers"])
        self.assertNotIn("test-secret", args.args[0])
        self.assertEqual(args.kwargs["json"]["generationConfig"]["thinkingConfig"]["thinkingLevel"], "HIGH")
