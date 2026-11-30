import unittest

from main import (
    is_assistant_readiness_check,
    is_explicit_execution_request,
    normalize_voice_transcript,
)


class ChatIntentRegressionTests(unittest.TestCase):
    def test_voice_readiness_alias_is_normalized_and_not_routed_as_work(self):
        transcript = normalize_voice_transcript("anexos cores está pronta para trabalhar")
        self.assertEqual(transcript, "Nexuscore está pronta para trabalhar")
        self.assertTrue(is_assistant_readiness_check(transcript))
        self.assertFalse(is_explicit_execution_request(transcript))

    def test_readiness_phrase_with_nexus_core_is_a_readiness_check(self):
        transcript = normalize_voice_transcript("Nexus core está pronta para trabalhar")
        self.assertTrue(is_assistant_readiness_check(transcript))

    def test_analysis_request_does_not_create_or_dispatch_a_plan(self):
        self.assertFalse(is_explicit_execution_request(
            "Analise esta solicitação e explique quais etapas você precisa executar antes de responder."
        ))

    def test_plan_only_request_does_not_dispatch_tasks(self):
        self.assertFalse(is_explicit_execution_request(
            "Sobre as três opções, crie um plano detalhado."
        ))
        self.assertFalse(is_explicit_execution_request(
            "Crie um plano de desenvolvimento e comece a análise."
        ))

    def test_clear_execution_command_still_dispatches(self):
        self.assertTrue(is_explicit_execution_request(
            "Crie um projeto com tarefas e distribua as tarefas aos departamentos."
        ))
        self.assertTrue(is_explicit_execution_request(
            "Implemente a funcionalidade aprovada."
        ))


if __name__ == "__main__":
    unittest.main()
