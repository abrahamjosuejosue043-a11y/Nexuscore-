"""Regressions for provider selection and automatic department execution policy."""

import unittest
from unittest.mock import patch

import main


class OrchestratorPolicyTests(unittest.TestCase):
    def test_automatic_executor_activates_with_any_configured_chat_provider(self):
        for configured_provider in (
            "OPENAI_API_KEY", "GROQ_API_KEY",
            "OPENROUTER_API_KEY", "GEMINI_API_KEY",
        ):
            with self.subTest(provider=configured_provider):
                with patch(
                    "main.get_secret",
                    side_effect=lambda name, active=configured_provider: (
                        "configured-test-key" if name == active else None
                    ),
                ), patch(
                    "main.os.getenv",
                    side_effect=lambda name, default=None: (
                        "true" if name == "NEXUSCORE_AUTO_EXECUTION" else default
                    ),
                ):
                    self.assertTrue(main.automatic_execution_enabled())

    def test_automatic_executor_respects_explicit_disable_flag(self):
        with patch("main.get_secret", return_value="configured-test-key"), patch(
            "main.os.getenv",
            side_effect=lambda name, default=None: (
                "false" if name == "NEXUSCORE_AUTO_EXECUTION" else default
            ),
        ):
            self.assertFalse(main.automatic_execution_enabled())

    def test_openrouter_is_classified_as_its_own_fallback_provider(self):
        self.assertEqual(
            main.classify_chat_provider("OpenRouter fallback/openai/gpt-oss-120b:free"),
            ("OpenRouter fallback", "openrouter", True),
        )


if __name__ == "__main__":
    unittest.main()
