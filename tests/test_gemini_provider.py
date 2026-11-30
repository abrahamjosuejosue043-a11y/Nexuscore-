import unittest
from unittest.mock import AsyncMock, patch

import httpx

from backend.gemini_provider import (
    GeminiProviderError,
    _response_text,
    _retry_delay,
    chamar_gemini,
)


class GeminiProviderTests(unittest.IsolatedAsyncioTestCase):
    def test_extracts_visible_text_and_ignores_thought_parts(self):
        result = _response_text({
            "candidates": [{
                "content": {"parts": [
                    {"text": "raciocínio interno", "thought": True},
                    {"text": '{"ok": true}'},
                ]}
            }]
        })
        self.assertEqual(result, '{"ok": true}')

    def test_joins_multiple_visible_text_parts_with_real_newlines(self):
        result = _response_text({
            "candidates": [{
                "content": {"parts": [{"text": "linha 1"}, {"text": "linha 2"}]}
            }]
        })
        self.assertEqual(result, "linha 1\nlinha 2")

    def test_retry_after_seconds_is_parsed(self):
        response = httpx.Response(503, headers={"retry-after": "12"})
        self.assertEqual(_retry_delay(response, 0, 30), 12)

    def test_retry_after_decimal_google_duration_is_parsed(self):
        response = httpx.Response(503, json={
            "error": {"details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "3.5s"}]}
        })
        self.assertEqual(_retry_delay(response, 0, 30), 3.5)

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
            answer, model = await chamar_gemini("Crie uma aplicação HTML", max_output_tokens=6144, purpose="simulation")

        self.assertEqual(answer, "HTML gerado")
        self.assertEqual(model, "gemini-3.1-pro-preview")
        args = client.post.call_args
        self.assertIn("x-goog-api-key", args.kwargs["headers"])
        self.assertNotIn("test-secret", args.args[0])
        self.assertEqual(args.kwargs["json"]["generationConfig"]["thinkingConfig"]["thinkingLevel"], "HIGH")

    async def test_503_switches_to_fallback_model_instead_of_repeating_primary(self):
        client = AsyncMock()
        client.post.side_effect = [
            httpx.Response(503, request=httpx.Request("POST", "https://example.test")),
            httpx.Response(503, request=httpx.Request("POST", "https://example.test")),
            httpx.Response(200, json={
                "modelVersion": "gemini-3.1-pro-preview",
                "candidates": [{"content": {"parts": [{"text": "protótipo pronto"}]}}],
            }, request=httpx.Request("POST", "https://example.test")),
        ]

        class ClientContext:
            async def __aenter__(self):
                return client
            async def __aexit__(self, *args):
                return False

        with patch.dict("os.environ", {
            "GEMINI_API_KEY": "test-secret",
            "GEMINI_SIMULATION_MODEL": "gemini-3.1-pro-preview",
            "GEMINI_SIMULATION_FALLBACK_MODEL": "gemini-3.8-flash",
            "GEMINI_RETRY_ATTEMPTS": "3",
        }, clear=True), patch("backend.gemini_provider.httpx.AsyncClient", return_value=ClientContext()), patch(
            "backend.gemini_provider.asyncio.sleep", new_callable=AsyncMock
        ) as sleep:
            answer, model = await chamar_gemini("Crie uma aplicação HTML", purpose="simulation")

        self.assertEqual(answer, "protótipo pronto")
        self.assertEqual(model, "gemini-3.8-flash")
        self.assertEqual(client.post.await_count, 2)
        self.assertEqual(sleep.await_count, 0)
        self.assertIn("gemini-3.1-pro-preview:generateContent", client.post.await_args_list[0].args[0])
        self.assertIn("gemini-3.8-flash:generateContent", client.post.await_args_list[1].args[0])

    async def test_quota_on_pro_and_flash_503_skip_to_flash_lite(self):
        client = AsyncMock()
        client.post.side_effect = [
            httpx.Response(429, headers={"retry-after": "120"}, request=httpx.Request("POST", "https://example.test/pro")),
            httpx.Response(503, request=httpx.Request("POST", "https://example.test/flash")),
            httpx.Response(200, json={
                "modelVersion": "gemini-3.8-flash",
                "candidates": [{"content": {"parts": [{"text": "HTML funcional"}]}}],
            }, request=httpx.Request("POST", "https://example.test/flash")),
        ]

        class ClientContext:
            async def __aenter__(self):
                return client
            async def __aexit__(self, *args):
                return False

        with patch.dict("os.environ", {
            "GEMINI_API_KEY": "test-secret",
            "GEMINI_SIMULATION_MODEL": "gemini-3.1-pro-preview",
            "GEMINI_SIMULATION_FALLBACK_MODEL": "gemini-3.8-flash",
            "GEMINI_RETRY_ATTEMPTS": "3",
            "GEMINI_MAX_RETRY_DELAY_SECONDS": "20",
        }, clear=True), patch("backend.gemini_provider.httpx.AsyncClient", return_value=ClientContext()), patch(
            "backend.gemini_provider.asyncio.sleep", new_callable=AsyncMock
        ) as sleep:
            answer, model = await chamar_gemini("Crie uma aplicação HTML", purpose="simulation")

        self.assertEqual(answer, "HTML funcional")
        self.assertEqual(model, "gemini-3.5-flash-lite")
        self.assertEqual(client.post.await_count, 3)
        self.assertEqual(sleep.await_count, 0)
        self.assertIn("gemini-3.1-pro-preview:generateContent", client.post.await_args_list[0].args[0])
        self.assertIn("gemini-3.8-flash:generateContent", client.post.await_args_list[1].args[0])
        self.assertIn("gemini-3.5-flash-lite:generateContent", client.post.await_args_list[2].args[0])


    async def test_uses_flash_lite_when_primary_and_flash_are_unavailable(self):
        client = AsyncMock()
        request = lambda name: httpx.Request("POST", f"https://example.test/{name}")
        client.post.side_effect = [
            httpx.Response(429, headers={"retry-after": "120"}, request=request("pro")),
            httpx.Response(503, request=request("flash")),
            httpx.Response(503, request=request("flash")),
            httpx.Response(200, json={
                "modelVersion": "gemini-3.5-flash-lite",
                "candidates": [{"content": {"parts": [{"text": "HTML recuperado"}]}}],
            }, request=request("flash-lite")),
        ]

        class ClientContext:
            async def __aenter__(self):
                return client
            async def __aexit__(self, *args):
                return False

        with patch.dict("os.environ", {
            "GEMINI_API_KEY": "test-secret",
            "GEMINI_SIMULATION_MODEL": "gemini-3.1-pro-preview",
            "GEMINI_SIMULATION_FALLBACK_MODELS": "gemini-3.8-flash,gemini-3.5-flash-lite",
            "GEMINI_RETRY_ATTEMPTS": "3",
            "GEMINI_MAX_RETRY_DELAY_SECONDS": "20",
        }, clear=True), patch("backend.gemini_provider.httpx.AsyncClient", return_value=ClientContext()), patch(
            "backend.gemini_provider.asyncio.sleep", new_callable=AsyncMock
        ):
            answer, model = await chamar_gemini("Crie uma aplicação HTML", purpose="simulation")

        self.assertEqual(answer, "HTML recuperado")
        self.assertEqual(model, "gemini-3.5-flash-lite")
        self.assertEqual(client.post.await_count, 3)
        self.assertIn("gemini-3.5-flash-lite:generateContent", client.post.await_args_list[-1].args[0])


    async def test_chat_uses_flash_and_sends_image_as_inline_data(self):
        client = AsyncMock()
        client.post.return_value = httpx.Response(200, json={
            "modelVersion": "gemini-3.8-flash",
            "candidates": [{"content": {"parts": [{"text": "A imagem mostra um objeto."}]}}],
        }, request=httpx.Request("POST", "https://example.test"))
        class ClientContext:
            async def __aenter__(self):
                return client
            async def __aexit__(self, *args):
                return False

        with patch.dict("os.environ", {
            "GEMINI_API_KEY": "test-secret",
            "GEMINI_CHAT_MODEL": "gemini-3.8-flash",
        }, clear=True), patch("backend.gemini_provider.httpx.AsyncClient", return_value=ClientContext()):
            answer, model = await chamar_gemini(
                "Identifique a imagem.",
                imagens=["data:image/png;base64,ZmFrZQ=="],
                purpose="chat",
            )

        self.assertEqual(answer, "A imagem mostra um objeto.")
        self.assertEqual(model, "gemini-3.8-flash")
        payload = client.post.call_args.kwargs["json"]
        self.assertEqual(payload["contents"][0]["parts"][1]["inline_data"], {
            "mime_type": "image/png",
            "data": "ZmFrZQ==",
        })
        self.assertIn("gemini-3.8-flash:generateContent", client.post.call_args.args[0])

    async def test_rejects_non_data_url_image_for_gemini(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-secret"}, clear=True):
            with self.assertRaises(GeminiProviderError) as caught:
                await chamar_gemini("Analise", imagens=["https://example.test/image.png"])
        self.assertEqual(caught.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
