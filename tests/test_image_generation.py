import base64
import os
import unittest
from unittest.mock import patch

from backend.image_generation import (
    ImageGenerationError,
    build_interaction_payload,
    extract_generated_image,
    image_generation_status,
)


class ImageGenerationTests(unittest.TestCase):
    def test_generation_is_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            status = image_generation_status()
        self.assertFalse(status["enabled"])
        self.assertFalse(status["feature_enabled"])
        self.assertFalse(status["configured"])

    def test_api_key_does_not_enable_feature_by_itself(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
            status = image_generation_status()
        self.assertTrue(status["configured"])
        self.assertFalse(status["enabled"])

    def test_enabled_status_requires_key_and_flag(self):
        with patch.dict(os.environ, {
            "GEMINI_API_KEY": "test-key",
            "NEXUSCORE_IMAGE_GENERATION_ENABLED": "true",
        }, clear=True):
            status = image_generation_status()
        self.assertTrue(status["enabled"])

    def test_payload_uses_single_1k_image_and_selected_ratio(self):
        with patch.dict(os.environ, {"GEMINI_IMAGE_MODEL": "gemini-test-image"}, clear=True):
            payload = build_interaction_payload("A detailed futuristic smart home concept.", "16:9")
        self.assertEqual(payload["model"], "gemini-test-image")
        self.assertEqual(payload["response_format"]["image_size"], "1K")
        self.assertEqual(payload["response_format"]["aspect_ratio"], "16:9")
        self.assertEqual(payload["response_format"]["type"], "image")

    def test_invalid_ratio_is_rejected(self):
        with self.assertRaises(ImageGenerationError):
            build_interaction_payload("A detailed futuristic smart home concept.", "7:5")

    def test_extract_image_payload(self):
        encoded = base64.b64encode(b"fake-image-bytes").decode("ascii")
        content, mime_type = extract_generated_image({
            "output_image": {"data": encoded, "mime_type": "image/png"}
        })
        self.assertEqual(content, b"fake-image-bytes")
        self.assertEqual(mime_type, "image/png")

    def test_missing_image_is_rejected(self):
        with self.assertRaises(ImageGenerationError):
            extract_generated_image({"output": []})


if __name__ == "__main__":
    unittest.main()
