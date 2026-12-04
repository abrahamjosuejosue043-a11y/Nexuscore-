import base64
import os
import unittest
from io import BytesIO

from PIL import Image
from unittest.mock import AsyncMock, patch

from main import (is_explicit_image_generation_request, is_marketing_campaign_image_request,
                  is_engineering_visual_request, requested_visual_batch_count)

from backend.visual_prompt import (
    VisualPromptError, build_visual_planning_prompt, compose_visual_prompt,
    normalize_visual_department, build_visual_batch_planning_prompt,
    normalize_visual_batch_plan, format_engineering_visual_response,
)

from backend.marketing_artwork import compose_marketing_artwork
from backend.engineering_visuals import (
    EngineeringVisualError, normalize_engineering_visual_spec, render_engineering_diagram,
)
from backend.image_generation import (
    ImageGenerationError,
    build_cloudflare_payload,
    build_interaction_payload,
    build_openai_payload,
    extract_openai_image,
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

    def test_openai_image_provider_defaults_when_api_key_exists_but_stays_disabled(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True):
            status = image_generation_status()
        self.assertEqual(status["provider"], "openai")
        self.assertTrue(status["configured"])
        self.assertFalse(status["enabled"])
        self.assertFalse(status["available"])
        self.assertEqual(status["billing"], "paid_api")

    def test_openai_missing_key_error_names_the_correct_credential(self):
        with patch.dict(os.environ, {
            "NEXUSCORE_IMAGE_PROVIDER": "openai",
            "NEXUSCORE_IMAGE_GENERATION_ENABLED": "true",
        }, clear=True):
            with self.assertRaises(ImageGenerationError) as raised:
                import asyncio
                asyncio.run(generate_image("A detailed, premium visual concept with a modern architectural style."))
        self.assertIn("OPENAI_API_KEY", str(raised.exception))

    def test_openai_image_provider_requires_key_and_explicit_feature_flag(self):
        with patch.dict(os.environ, {
            "NEXUSCORE_IMAGE_PROVIDER": "openai",
            "NEXUSCORE_IMAGE_GENERATION_ENABLED": "true",
        }, clear=True):
            status = image_generation_status()
        self.assertFalse(status["configured"])
        self.assertFalse(status["available"])

    def test_openai_image_provider_enables_only_with_key_and_feature_flag(self):
        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-key",
            "NEXUSCORE_IMAGE_GENERATION_ENABLED": "true",
        }, clear=True):
            status = image_generation_status()
        self.assertEqual(status["provider"], "openai")
        self.assertTrue(status["enabled"])
        self.assertTrue(status["available"])
        self.assertEqual(status["model"], "gpt-image-2.5-sunburst")
        self.assertIsNone(status["estimated_cost_usd"])
        self.assertIn("variável", status["estimated_cost_label"])

    def test_openai_payload_uses_high_quality_and_aspect_ratio_dimensions(self):
        payload = build_openai_payload("A detailed, premium architectural visualization of a modern smart home.", "16:9")
        self.assertEqual(payload["model"], "gpt-image-2.5-sunburst")
        self.assertEqual(payload["size"], "1536x864")
        self.assertEqual(payload["quality"], "high")
        self.assertEqual(payload["output_format"], "png")
        self.assertEqual(payload["n"], 1)

    def test_openai_payload_rejects_invalid_ratio_and_short_prompt(self):
        with self.assertRaises(ImageGenerationError):
            build_openai_payload("A detailed visual concept with enough characters.", "7:5")
        with self.assertRaises(ImageGenerationError):
            build_openai_payload("short", "1:1")

    def test_extract_openai_png(self):
        encoded = base64.b64encode(b"fake-openai-png").decode("ascii")
        content, mime_type = extract_openai_image({"data": [{"b64_json": encoded}]})
        self.assertEqual(content, b"fake-openai-png")
        self.assertEqual(mime_type, "image/png")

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

    def test_openai_quota_automatically_falls_back_to_configured_free_cloudflare(self):
        import asyncio

        env = {
            "NEXUSCORE_IMAGE_GENERATION_ENABLED": "true",
            "NEXUSCORE_IMAGE_PROVIDER": "openai",
            "OPENAI_API_KEY": "test-openai-key",
            "CLOUDFLARE_ACCOUNT_ID": "test-account",
            "CLOUDFLARE_API_TOKEN": "test-token",
        }
        fallback_result = {
            "content": b"generated-image",
            "mime_type": "image/jpeg",
            "model": "@cf/black-forest-labs/flux-1-schnell",
        }
        with patch.dict(os.environ, env, clear=True):
            with patch("backend.image_generation._generate_openai", new=AsyncMock(
                side_effect=ImageGenerationError("OpenAI quota exhausted", 429)
            )):
                with patch("backend.image_generation._generate_cloudflare", new=AsyncMock(
                    return_value=fallback_result.copy()
                )) as cloudflare:
                    result = asyncio.run(generate_image(
                        "A detailed premium graphic illustration of the Nexuscore AI platform."
                    ))
        cloudflare.assert_awaited_once()
        self.assertEqual(result["provider"], "cloudflare")
        self.assertEqual(result["fallback_from"], "openai")
        self.assertIn("Cloudflare fallback", result["model"])
        self.assertEqual(result["content"], b"generated-image")

    def test_openai_quota_without_cloudflare_credentials_returns_actionable_error(self):
        import asyncio

        env = {
            "NEXUSCORE_IMAGE_GENERATION_ENABLED": "true",
            "NEXUSCORE_IMAGE_PROVIDER": "openai",
            "OPENAI_API_KEY": "test-openai-key",
        }
        with patch.dict(os.environ, env, clear=True):
            with patch("backend.image_generation._generate_openai", new=AsyncMock(
                side_effect=ImageGenerationError("OpenAI quota exhausted", 429)
            )):
                with self.assertRaises(ImageGenerationError) as raised:
                    asyncio.run(generate_image(
                        "A detailed premium graphic illustration of the Nexuscore AI platform."
                    ))
        self.assertEqual(raised.exception.status_code, 429)
        self.assertIn("CLOUDFLARE_ACCOUNT_ID", str(raised.exception))

    def test_batch_planner_is_limited_to_marketing_and_engineering(self):
        marketing = build_visual_batch_planning_prompt("publicidade", "Crie campanha para Instagram", 4)
        engineering = build_visual_batch_planning_prompt("programacao", "Crie vários diagramas de arquitetura", 3)
        self.assertIn("exatamente 4", marketing)
        self.assertIn("Não repita títulos", marketing)
        self.assertIn("pelo menos 10 entradas", marketing)
        self.assertIn("center-panel", marketing)
        self.assertIn("exatamente 3", engineering)
        self.assertIn("visual_spec", engineering)
        self.assertIn("mesmo visual_spec", engineering)
        self.assertIn("Não inclua final_prompt", engineering)
        with self.assertRaises(VisualPromptError):
            build_visual_batch_planning_prompt("diretoria", "Crie imagens", 3)

    def test_batch_plan_requires_exact_count_and_distinct_concepts(self):
        assets = [
            {"concept": "Arquitetura em camadas", "visual_hook": "Camadas e fronteiras de responsabilidade", "visual_spec": {
                "title": "Arquitetura em camadas", "thesis": "Três camadas organizam responsabilidades do sistema.",
                "nodes": [
                    {"id": "interface", "label": "Interface", "detail": "Ponto de interação com o usuário", "x": 0.22, "y": 0.48},
                    {"id": "services", "label": "Serviços", "detail": "Coordena regras e operações", "x": 0.50, "y": 0.48},
                    {"id": "data", "label": "Dados", "detail": "Armazena informações do sistema", "x": 0.78, "y": 0.48}],
                "edges": [{"from": "interface", "to": "services", "label": "solicitações"}, {"from": "services", "to": "data", "label": "leitura e gravação"}],
                "assumptions": ["Representação conceitual; validar detalhes reais."]}},
            {"concept": "Fluxo de eventos", "visual_hook": "Sequência de entrada, processamento e saída", "visual_spec": {
                "title": "Fluxo de eventos", "thesis": "A informação percorre três etapas sequenciais.",
                "nodes": [
                    {"id": "input", "label": "Entrada", "detail": "Recebe o evento inicial", "x": 0.22, "y": 0.68},
                    {"id": "process", "label": "Processamento", "detail": "Interpreta e transforma o evento", "x": 0.50, "y": 0.68},
                    {"id": "output", "label": "Saída", "detail": "Entrega o resultado do fluxo", "x": 0.78, "y": 0.68}],
                "edges": [{"from": "input", "to": "process", "label": "evento"}, {"from": "process", "to": "output", "label": "resultado"}],
                "assumptions": []}},
        ]
        self.assertEqual(len(normalize_visual_batch_plan({"assets": assets}, 2, "programacao")), 2)
        with self.assertRaises(VisualPromptError):
            normalize_visual_batch_plan({"assets": assets[:1]}, 2, "programacao")
        duplicated = [assets[0], {**assets[1], "visual_spec": {**assets[1]["visual_spec"], "thesis": assets[0]["visual_spec"]["thesis"]}}]
        with self.assertRaises(VisualPromptError):
            normalize_visual_batch_plan({"assets": duplicated}, 2, "programacao")

    def test_engineering_visual_response_explains_each_piece(self):
        assets = [
            {"visual_spec": {
                "title": "Arquitetura", "thesis": "Camadas e limites dos serviços.",
                "nodes": [
                    {"id": "a", "label": "Interface", "detail": "Recebe solicitações", "x": 0.25, "y": 0.5},
                    {"id": "b", "label": "Serviços", "detail": "Processa regras", "x": 0.50, "y": 0.5},
                    {"id": "c", "label": "Dados", "detail": "Persiste registros", "x": 0.75, "y": 0.5}],
                "edges": [{"from": "a", "to": "b", "label": "requisição"}, {"from": "b", "to": "c", "label": "persistência"}],
                "assumptions": ["Exemplo conceitual."]}},
            {"visual_spec": {
                "title": "Fluxo de dados", "thesis": "Entrada, processamento e saída em sequência.",
                "nodes": [
                    {"id": "in", "label": "Entrada", "detail": "Recebe dados", "x": 0.25, "y": 0.7},
                    {"id": "run", "label": "Processamento", "detail": "Transforma dados", "x": 0.50, "y": 0.7},
                    {"id": "out", "label": "Saída", "detail": "Entrega resultado", "x": 0.75, "y": 0.7}],
                "edges": [{"from": "in", "to": "run", "label": "dados"}, {"from": "run", "to": "out", "label": "resultado"}],
                "assumptions": []}},
        ]
        response = format_engineering_visual_response(assets)
        self.assertIn("Arquitetura", response)
        self.assertIn("Fluxo de dados", response)
        self.assertIn("Interface", response)
        self.assertIn("requisição", response)
        self.assertIn("mesmas especificações", response)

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

    def test_engineering_diagram_renderer_uses_exact_validated_spec(self):
        spec = {
            "title": "Fluxo principal",
            "thesis": "A solicitação atravessa três componentes.",
            "nodes": [
                {"id": "client", "label": "Cliente", "detail": "Inicia a solicitação", "x": 0.22, "y": 0.5},
                {"id": "core", "label": "Núcleo", "detail": "Coordena o processamento", "x": 0.5, "y": 0.5},
                {"id": "result", "label": "Resultado", "detail": "Retorna a resposta", "x": 0.78, "y": 0.5},
            ],
            "edges": [
                {"from": "client", "to": "core", "label": "pedido"},
                {"from": "core", "to": "result", "label": "resposta"},
            ],
            "assumptions": [],
        }
        normalized = normalize_engineering_visual_spec(spec)
        image_bytes = render_engineering_diagram(normalized)
        with Image.open(BytesIO(image_bytes)) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (1600, 900))
        explanation = format_engineering_visual_response([{"visual_spec": normalized}])
        self.assertIn(normalized["title"], explanation)
        self.assertIn("Cliente", explanation)
        self.assertIn("Cliente → Núcleo", explanation)

    def test_engineering_diagram_rejects_overlapping_nodes_and_unknown_edges(self):
        overlapping = {
            "title": "Diagrama", "thesis": "Teste de sobreposição.",
            "nodes": [
                {"id": "a", "label": "A", "detail": "Primeiro", "x": 0.5, "y": 0.5},
                {"id": "b", "label": "B", "detail": "Segundo", "x": 0.55, "y": 0.52},
                {"id": "c", "label": "C", "detail": "Terceiro", "x": 0.8, "y": 0.7},
            ],
            "edges": [], "assumptions": [],
        }
        with self.assertRaises(EngineeringVisualError):
            normalize_engineering_visual_spec(overlapping)
        unknown_edge = {
            "title": "Diagrama", "thesis": "Teste de conexão.",
            "nodes": [
                {"id": "a", "label": "A", "detail": "Primeiro", "x": 0.2, "y": 0.5},
                {"id": "b", "label": "B", "detail": "Segundo", "x": 0.5, "y": 0.5},
                {"id": "c", "label": "C", "detail": "Terceiro", "x": 0.8, "y": 0.5},
            ],
            "edges": [{"from": "a", "to": "missing", "label": "inválida"}], "assumptions": [],
        }
        with self.assertRaises(EngineeringVisualError):
            normalize_engineering_visual_spec(unknown_edge)


if __name__ == "__main__":
    unittest.main()
