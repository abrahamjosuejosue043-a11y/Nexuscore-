import unittest
from unittest.mock import patch

from backend.ai_gateway import complete, provider_from_model


class AIGatewayTests(unittest.IsolatedAsyncioTestCase):
    def test_provider_classification(self):
        self.assertEqual(provider_from_model("OpenAI/gpt-model"), "openai")
        self.assertEqual(provider_from_model("Groq fallback/llama"), "groq")
        self.assertEqual(provider_from_model("OpenRouter/model-x"), "openrouter")
        self.assertEqual(provider_from_model("Gemini vision/gemini-model"), "gemini")

    async def test_success_records_safe_metrics_without_content(self):
        async def provider(prompt, images):
            return "resposta privada", "OpenAI/gpt-model"

        with patch("backend.ai_gateway.storage.record_ai_usage") as record:
            result = await complete(
                provider, "prompt privado", images=["data:image/png;base64,abc"],
                department="programacao", conversation_id="conversation-1",
            )

        self.assertEqual(result.answer, "resposta privada")
        self.assertEqual(result.provider, "openai")
        record.assert_called_once()
        kwargs = record.call_args.kwargs
        self.assertEqual(kwargs["status"], "success")
        self.assertEqual(kwargs["department"], "programacao")
        self.assertGreater(kwargs["input_chars"], 0)
        self.assertEqual(kwargs["output_chars"], len("resposta privada"))
        self.assertNotIn("prompt privado", str(kwargs))
        self.assertNotIn("resposta privada", str(kwargs))

    async def test_failure_is_recorded_and_reraised(self):
        async def provider(prompt, images):
            raise RuntimeError("provider offline")

        with patch("backend.ai_gateway.storage.record_ai_usage") as record:
            with self.assertRaisesRegex(RuntimeError, "provider offline"):
                await complete(provider, "request", department="geral")

        self.assertEqual(record.call_args.kwargs["status"], "error")
        self.assertEqual(record.call_args.kwargs["error_type"], "RuntimeError")


if __name__ == "__main__":
    unittest.main()
