import unittest

from backend.openai_provider import build_responses_payload


class OpenAIResponsesPayloadTests(unittest.TestCase):
    def test_builds_high_reasoning_text_request_without_server_storage(self):
        payload = build_responses_payload("Analise esta ideia.", model="gpt-6.2-astra")
        self.assertEqual(payload["model"], "gpt-6.2-astra")
        self.assertEqual(payload["reasoning"]["effort"], "high")
        self.assertFalse(payload["store"])
        self.assertEqual(payload["input"][0]["content"][0]["type"], "input_text")
        self.assertNotIn("text", payload)

    def test_supports_image_inputs_and_json_mode(self):
        payload = build_responses_payload(
            "Analise esta imagem e retorne JSON.",
            ["data:image/png;base64,ZmFrZQ=="],
            json_mode=True,
        )
        self.assertEqual(payload["input"][0]["content"][1]["type"], "input_image")
        self.assertEqual(payload["input"][0]["content"][1]["detail"], "high")
        self.assertEqual(payload["text"]["format"]["type"], "json_object")

    def test_rejects_invalid_image_input(self):
        with self.assertRaises(ValueError):
            build_responses_payload("Analise a imagem.", ["not-a-url"])

    def test_bounds_output_tokens_and_normalizes_reasoning_effort(self):
        payload = build_responses_payload(
            "Faça uma análise.", reasoning_effort="unknown", max_output_tokens=999999
        )
        self.assertEqual(payload["reasoning"]["effort"], "high")
        self.assertEqual(payload["max_output_tokens"], 16384)


if __name__ == "__main__":
    unittest.main()
