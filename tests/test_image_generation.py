import base64
import os
import unittest
from io import BytesIO

from PIL import Image
from unittest.mock import patch

from main import (is_explicit_image_generation_request, is_marketing_campaign_image_request,
                  is_engineering_visual_request, requested_visual_batch_count)

from backend.visual_prompt import (
    VisualPromptError, build_visual_planning_prompt, compose_visual_prompt,
    normalize_visual_department, build_visual_batch_planning_prompt,
    normalize_visual_batch_plan, format_engineering_visual_response,
)

from backend.marketing_artwork import compose_marketing_artwork
from backend.image_generation import (
    ImageGenerationError,
    build_cloudflare_payload,
    build_interaction_payload,
    extract_cloudflare_image,
    extract_generated_image,
    generate_image,
    image_generation_status,
)


class ImageGenerationTests(unittest.TestCase):
    def test_visual_brief_composes_bounded_final_prompt(self):
        plan = {
            "conceito": "Cena cinematográfica",
            "sujeito": "Leão com armadura dourada",
            "final_prompt": "A majestic lion wearing ornate golden armor, standing before a medieval castle at sunset, cinematic composition, realistic materials and detailed fur.",
        }
        prompt = compose_visual_prompt(plan, "Quero uma imagem de um leão com armadura dourada")
        self.assertIn("majestic lion", prompt)
        self.assertIn("Preserve the user's requested subject", prompt)
        self.assertLessEqual(len(prompt), 1900)

    def test_marketing_campaign_brief_includes_execution_plan_and_fact_guardrails(self):
        prompt = build_visual_planning_prompt(
            "publicidade", "Crie uma campanha publicitária criativa da Nexuscore para Instagram"
        )
        self.assertIn("campaign_objective", prompt)
        self.assertIn("execution_steps", prompt)
        self.assertIn("content_calendar", prompt)
        self.assertIn("Não invente clientes", prompt)
        self.assertIn("hipóteses a validar", prompt)

    def test_marketing_campaign_request_triggers_image_generation_only_in_marketing(self):
        request = "Crie uma campanha publicitária criativa da Nexuscore para Instagram."
        self.assertTrue(is_marketing_campaign_image_request(request, "publicidade"))
        self.assertTrue(is_marketing_campaign_image_request(request, "marketing"))
        self.assertFalse(is_marketing_campaign_image_request(request, "geral"))
        self.assertFalse(is_marketing_campaign_image_request("Como criar uma campanha publicitária?", "publicidade"))

    def test_marketing_campaign_response_contains_execution_and_measurement(self):
        from backend.visual_prompt import format_marketing_campaign_response
        response = format_marketing_campaign_response({
            "campaign_name": "Nexuscore em ação",
            "campaign_objective": "Apresentar a plataforma",
            "target_audience": "Empresas interessadas em IA",
            "key_message": "Inteligência central",
            "campaign_explanation": "Mostrar uma situação real de uso",
            "execution_steps": ["Produzir arte", "Revisar alegações", "Publicar e acompanhar"],
            "content_calendar": ["Carrossel de apresentação", "Stories com demonstração"],
            "success_metrics": ["Cliques", "Contatos qualificados"],
            "cta_strategy": "Conheça a plataforma",
        })
        self.assertIn("**Como executar**", response)
        self.assertIn("Produzir arte", response)
        self.assertIn("**Plano de conteúdo**", response)
        self.assertIn("**Como medir**", response)
        self.assertIn("\n", response)

    def test_department_visual_briefs_apply_specialties(self):
        marketing = build_visual_planning_prompt("publicidade", "Cria uma imagem publicitária da Nexuscore")
        engineering = build_visual_planning_prompt("programacao", "Mostre a arquitetura de software")
        director = build_visual_planning_prompt("diretoria", "Crie um mapa estratégico")
        team = build_visual_planning_prompt("geral", "Uma paisagem natural")
        self.assertIn("campanhas e crescimento", marketing)
        self.assertIn("Nexuscore", marketing)
        self.assertIn("#0F766E", marketing)
        self.assertIn("engenharia de software", engineering)
        self.assertIn("Não invente indicadores", director)
        self.assertIn("diretor de arte generalista", team)
        self.assertEqual(normalize_visual_department("marketing"), "publicidade")
        self.assertEqual(normalize_visual_department("equipe"), "geral")

    def test_marketing_artwork_adds_exact_copy_and_preserves_dimensions(self):
        source = BytesIO()
        Image.new("RGB", (640, 640), (90, 110, 130)).save(source, format="JPEG")
        original = source.getvalue()
        composed = compose_marketing_artwork(
            original,
            "image/jpeg",
            {
                "copy_headline": "Conheça a Nexuscore",
                "copy_support": "Inteligência para transformar ideias em projetos.",
                "copy_cta": "Saiba mais",
            },
        )
        self.assertNotEqual(composed, original)
        with Image.open(BytesIO(composed)) as result:
            self.assertEqual(result.size, (640, 640))
            self.assertEqual(result.format, "JPEG")

    def test_marketing_artwork_uses_safe_copy_defaults(self):
        source = BytesIO()
        Image.new("RGB", (640, 640), (90, 110, 130)).save(source, format="JPEG")
        composed = compose_marketing_artwork(source.getvalue(), "image/jpeg", {})
        self.assertTrue(composed)

    def test_creative_visual_prompt_adds_specific_art_direction(self):
        plan = {
            "final_prompt": "A sculptural glass sphere floating above a dark reflective surface.",
            "creative_direction": "Premium surrealist product photography with a dramatic low angle.",
            "visual_hook": "The glass sphere refracts a miniature illuminated city.",
        }
        prompt = compose_visual_prompt(plan, "Crie uma imagem conceitual")
        self.assertIn("surrealist product photography", prompt)
        self.assertIn("miniature illuminated city", prompt)
        self.assertIn("memorable visual idea", prompt)
        self.assertIn("Avoid generic stock-photo aesthetics", prompt)

    def test_marketing_artwork_supports_multiple_art_directed_layouts(self):
        source = BytesIO()
        Image.new("RGB", (768, 1024), (70, 90, 120)).save(source, format="JPEG")
        original = source.getvalue()
        base_plan = {
            "copy_headline": "Ideias que ganham forma",
            "copy_support": "Um ecossistema para transformar projetos em realidade.",
            "copy_cta": "Conheça a Nexuscore",
        }
        left = compose_marketing_artwork(original, "image/jpeg", {**base_plan, "layout": "left-rail"})
        poster = compose_marketing_artwork(original, "image/jpeg", {**base_plan, "layout": "poster"})
        center = compose_marketing_artwork(original, "image/jpeg", {**base_plan, "layout": "center-panel"})
        self.assertNotEqual(left, poster)
        self.assertNotEqual(center, poster)
        with Image.open(BytesIO(left)) as image:
            self.assertEqual(image.size, (768, 1024))
        with Image.open(BytesIO(poster)) as image:
            self.assertEqual(image.size, (768, 1024))
        with Image.open(BytesIO(center)) as image:
            self.assertEqual(image.size, (768, 1024))

    def test_visual_brief_rejects_missing_final_prompt(self):
        with self.assertRaises(VisualPromptError):
            compose_visual_prompt({"conceito": "ideia"}, "Criar uma imagem")

    def test_explicit_image_creation_requests_are_routed_to_visual_provider(self):
        self.assertTrue(is_explicit_image_generation_request("Cria uma imagem do logo da Nexuscore em alta resolução"))
        self.assertTrue(is_explicit_image_generation_request("Pode criar uma imagem de uma casa inteligente?"))
        self.assertTrue(is_explicit_image_generation_request("Gere um logotipo minimalista para a empresa"))

    def test_natural_portuguese_image_requests_are_routed_to_visual_provider(self):
        self.assertTrue(is_explicit_image_generation_request("Quero uma imagem de um leão com armadura dourada diante de um castelo"))
        self.assertTrue(is_explicit_image_generation_request("Faz uma foto de uma casa moderna na praia"))
        self.assertTrue(is_explicit_image_generation_request("Desenha um dragão azul voando sobre uma montanha"))
        self.assertTrue(is_explicit_image_generation_request("Crie várias artes para Instagram"))

    def test_natural_spanish_image_request_is_routed_to_visual_provider(self):
        self.assertTrue(is_explicit_image_generation_request("Quiero una imagen de un caballo negro en un bosque"))

    def test_standalone_english_visual_prompt_is_routed_to_image_provider(self):
        prompt = (
            "Futuristic night cityscape with towering skyscrapers illuminated "
            "in blue and violet neon, sleek flying cars weaving between the "
            "buildings, cinematic lighting, ultra-realistic, high detail."
        )
        self.assertTrue(is_explicit_image_generation_request(prompt))

    def test_standalone_portuguese_visual_prompt_is_routed_to_image_provider(self):
        prompt = (
            "Cidade futurista à noite, arranha-céus iluminados, carros voadores "
            "e iluminação cinematográfica em estilo ultra realista."
        )
        self.assertTrue(is_explicit_image_generation_request(prompt))

    def test_non_creation_requests_do_not_trigger_visual_generation(self):
        self.assertFalse(is_explicit_image_generation_request("Pode analisar esta imagem?"))
        self.assertFalse(is_explicit_image_generation_request("Como funciona a geração de imagens?"))
        self.assertFalse(is_explicit_image_generation_request("Explique o conceito do logo da Nexuscore"))
        self.assertFalse(is_explicit_image_generation_request("What is a futuristic cityscape with neon lights?"))

    def test_generation_is_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            status = image_generation_status()
        self.assertFalse(status["enabled"])
        self.assertFalse(status["feature_enabled"])
        self.assertFalse(status["configured"])
        self.assertEqual(status["provider"], "cloudflare")

    def test_cloudflare_requires_account_and_token(self):
        with patch.dict(os.environ, {
            "NEXUSCORE_IMAGE_GENERATION_ENABLED": "true",
            "CLOUDFLARE_ACCOUNT_ID": "account",
        }, clear=True):
            status = image_generation_status()
        self.assertFalse(status["configured"])
        self.assertFalse(status["available"])

    def test_cloudflare_enabled_only_with_flag_and_credentials(self):
        env = {
            "NEXUSCORE_IMAGE_PROVIDER": "cloudflare",
            "NEXUSCORE_IMAGE_GENERATION_ENABLED": "true",
            "CLOUDFLARE_ACCOUNT_ID": "test-account",
            "CLOUDFLARE_API_TOKEN": "test-token",
        }
        with patch.dict(os.environ, env, clear=True):
            status = image_generation_status()
        self.assertTrue(status["configured"])
        self.assertTrue(status["enabled"])
        self.assertTrue(status["available"])
        self.assertEqual(status["model"], "@cf/black-forest-labs/flux-1-schnell")
        self.assertEqual(status["billing"], "free_tier_quota")
        self.assertEqual(status["estimated_cost_usd"], 0.0)

    def test_api_credentials_do_not_enable_feature_by_themselves(self):
        with patch.dict(os.environ, {
            "CLOUDFLARE_ACCOUNT_ID": "test-account",
            "CLOUDFLARE_API_TOKEN": "test-token",
        }, clear=True):
            status = image_generation_status()
        self.assertTrue(status["configured"])
        self.assertFalse(status["enabled"])

    def test_cloudflare_payload_uses_four_steps_and_prompt(self):
        payload = build_cloudflare_payload("A detailed futuristic smart home concept.")
        self.assertEqual(payload, {
            "prompt": "A detailed futuristic smart home concept.",
            "steps": 4,
        })

    def test_cloudflare_prompt_length_is_validated(self):
        with self.assertRaises(ImageGenerationError):
            build_cloudflare_payload("short")
        with self.assertRaises(ImageGenerationError):
            build_cloudflare_payload("x" * 2049)

    def test_gemini_payload_remains_available_as_explicit_alternative(self):
        with patch.dict(os.environ, {"GEMINI_IMAGE_MODEL": "gemini-test-image"}, clear=True):
            payload = build_interaction_payload("A detailed futuristic smart home concept.", "16:9")
        self.assertEqual(payload["model"], "gemini-test-image")
        self.assertEqual(payload["response_format"]["image_size"], "1K")
        self.assertEqual(payload["response_format"]["aspect_ratio"], "16:9")

    def test_invalid_gemini_ratio_is_rejected(self):
        with self.assertRaises(ImageGenerationError):
            build_interaction_payload("A detailed futuristic smart home concept.", "7:5")

    def test_extract_cloudflare_jpeg(self):
        encoded = base64.b64encode(b"fake-jpeg-bytes").decode("ascii")
        content, mime_type = extract_cloudflare_image({
            "result": {"image": encoded}
        })
        self.assertEqual(content, b"fake-jpeg-bytes")
        self.assertEqual(mime_type, "image/jpeg")

    def test_extract_gemini_image_payload(self):
        encoded = base64.b64encode(b"fake-image-bytes").decode("ascii")
        content, mime_type = extract_generated_image({
            "output_image": {"data": encoded, "mime_type": "image/png"}
        })
        self.assertEqual(content, b"fake-image-bytes")
        self.assertEqual(mime_type, "image/png")

    def test_missing_cloudflare_image_is_rejected(self):
        with self.assertRaises(ImageGenerationError):
            extract_cloudflare_image({"result": {}})

    def test_generation_does_not_call_provider_when_disabled(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ImageGenerationError):
                import asyncio
                asyncio.run(generate_image("A detailed futuristic smart home concept."))

    def test_batch_planner_is_limited_to_marketing_and_engineering(self):
        marketing = build_visual_batch_planning_prompt("publicidade", "Crie campanha para Instagram", 4)
        engineering = build_visual_batch_planning_prompt("programacao", "Crie vários diagramas de arquitetura", 3)
        self.assertIn("exatamente 4", marketing)
        self.assertIn("Não repita títulos", marketing)
        self.assertIn("pelo menos 10 entradas", marketing)
        self.assertIn("center-panel", marketing)
        self.assertIn("exatamente 3", engineering)
        with self.assertRaises(VisualPromptError):
            build_visual_batch_planning_prompt("diretoria", "Crie imagens", 3)

    def test_batch_plan_requires_exact_count_and_distinct_concepts(self):
        assets = [
            {"concept": "Arquitetura em camadas", "visual_hook": "camadas", "final_prompt": "A layered software architecture diagram with clear service boundaries and data flows."},
            {"concept": "Fluxo de eventos", "visual_hook": "eventos", "final_prompt": "An event-driven sequence diagram showing independent producers and consumers."},
        ]
        self.assertEqual(len(normalize_visual_batch_plan({"assets": assets}, 2, "programacao")), 2)
        with self.assertRaises(VisualPromptError):
            normalize_visual_batch_plan({"assets": assets[:1]}, 2, "programacao")
        duplicated = [assets[0], {**assets[1], "visual_hook": "camadas"}]
        with self.assertRaises(VisualPromptError):
            normalize_visual_batch_plan({"assets": duplicated}, 2, "programacao")

    def test_engineering_visual_response_explains_each_piece(self):
        response = format_engineering_visual_response([
            {"title": "Arquitetura", "description": "Camadas e limites dos serviços."},
            {"title": "Fluxo de dados", "description": "Entrada, processamento e saída."},
        ])
        self.assertIn("Arquitetura", response)
        self.assertIn("Fluxo de dados", response)
        self.assertIn("ordem apresentada", response)

    def test_batch_visual_scope_and_count_are_department_specific(self):
        campaign = "Crie uma campanha publicitária criativa da Nexuscore para Instagram"
        engineering = "Crie vários diagramas para explicar a arquitetura do sistema"
        self.assertEqual(requested_visual_batch_count(campaign, "publicidade", True), 4)
        self.assertEqual(requested_visual_batch_count("Crie 3 imagens para a campanha", "publicidade"), 3)
        self.assertEqual(requested_visual_batch_count(engineering, "programacao"), 4)
        self.assertEqual(requested_visual_batch_count(engineering, "diretoria"), 0)
        self.assertTrue(is_engineering_visual_request(engineering, "programacao"))
        self.assertTrue(is_engineering_visual_request("Desenhe um fluxograma da arquitetura", "programacao"))
        self.assertFalse(is_engineering_visual_request(engineering, "diretoria"))


if __name__ == "__main__":
    unittest.main()
