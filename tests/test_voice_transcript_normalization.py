import unittest

import main


class VoiceTranscriptNormalizationTests(unittest.TestCase):
    def test_repairs_nexuscore_name_when_readiness_context_is_present(self):
        self.assertEqual(
            main.normalize_voice_transcript("anexos cores está pronta para trabalhar"),
            "Nexuscore está pronta para trabalhar",
        )
        self.assertEqual(
            main.normalize_voice_transcript("Nexus core está pronta para trabalhar"),
            "Nexuscore está pronta para trabalhar",
        )

    def test_does_not_rewrite_unrelated_words_without_context(self):
        original = "Os anexos cores do projeto estão organizados"
        self.assertEqual(main.normalize_voice_transcript(original), original)

    def test_repairs_common_short_portuguese_dictation_errors(self):
        self.assertEqual(
            main.normalize_voice_transcript("Vc e especialista em.q ?"),
            "Você é especialista em quê?",
        )

    def test_readiness_call_gets_short_acknowledgment_intent(self):
        normalized = main.normalize_voice_transcript(
            "anexos cores está pronta para trabalhar"
        )
        self.assertTrue(main.is_assistant_readiness_check(normalized))

    def test_explicit_execution_is_not_misclassified_as_readiness(self):
        self.assertFalse(
            main.is_assistant_readiness_check(
                "Nexuscore, comece a trabalhar no projeto número 7"
            )
        )


if __name__ == "__main__":
    unittest.main()
