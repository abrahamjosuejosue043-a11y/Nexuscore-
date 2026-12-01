"""Regression tests for readable and provider-consistent admin diagnostics."""

import os
import unittest
from unittest.mock import patch

import main


class AdminDiagnosticTests(unittest.IsolatedAsyncioTestCase):
    async def test_openrouter_is_reported_with_same_priority_as_health_endpoint(self):
        env = {
            "OPENAI_API_KEY": "",
            "GROQ_API_KEY": "",
            "OPENROUTER_API_KEY": "configured-test-key",
            "GEMINI_API_KEY": "",
        }
        with patch.dict(os.environ, env):
            with patch.object(main, "require_admin_token"):
                with patch.object(main.storage, "health", return_value={"engine": "postgresql"}):
                    with patch.object(main, "agent_tools_status", return_value={"disponivel": False}):
                        with patch.object(main, "image_generation_status", return_value={"available": False}):
                            result = await main.diagnostico()
        variables = result["variaveis"]
        self.assertEqual(variables["PROVEDOR_PRINCIPAL"], "OpenRouter")
        self.assertEqual(variables["OPENROUTER_API_KEY"], "configurada")
        self.assertEqual(variables["OPENAI_API_KEY"], "ausente")
        self.assertIsInstance(variables["FERRAMENTAS_AGENTE"], dict)
        self.assertIsInstance(variables["GERACAO_VISUAL"], dict)


    async def test_service_worker_uses_new_shell_cache_epoch(self):
        response = await main.service_worker()
        script = response.body.decode("utf-8")
        self.assertIn("nexuscore-shell-v3", script)
        self.assertIn('cache: "reload"', script)



    async def test_boot_splash_has_bounded_retries_and_opens_interface(self):
        frontend = main.FRONTEND_FILE.read_text(encoding="utf-8")
        self.assertIn("const maxAttempts=3", frontend)
        self.assertIn('api("/api/saude",{timeoutMs:4000})', frontend)
        self.assertIn("new AbortController()", frontend)
        self.assertIn("nexuscoreBootReleased&&$(\"api-state\")?.textContent!==\"Online\"", frontend)
        self.assertIn("hideNexuscoreBootSplash();$(\"health-label\").textContent=\"Reconectando em segundo plano\"", frontend)
        self.assertNotIn("async function bootNexuscore(){let attempt=0;while(true)", frontend)
        for department in ("diretoria", "programacao", "publicidade"):
            self.assertIn(f"#view-{department}.view.active", frontend)
            self.assertIn(f"#view-{department} .composer-main", frontend)
            self.assertIn(f"#view-{department} .chat{{", frontend)
        self.assertIn(".composer-mic span", frontend)
        self.assertIn("grid-template-columns:36px minmax(0,1fr) 36px 38px!important", frontend)

if __name__ == "__main__":
    unittest.main()
