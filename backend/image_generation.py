"""Image generation adapters for Nexuscore: OpenAI, Gemini, and Cloudflare Workers AI."""
from __future__ import annotations

import base64
import binascii
import os
from typing import Any

import httpx

GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
OPENAI_IMAGES_URL = "https://api.openai.com/v1/images/generations"
CLOUDFLARE_API_URL = "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
GEMINI_DEFAULT_MODEL = "gemini-3.1-flash-image"
CLOUDFLARE_DEFAULT_MODEL = "@cf/black-forest-labs/flux-1-schnell"
GEMINI_ESTIMATED_COST_USD_1K = 0.067
MAX_IMAGE_BYTES = 15 * 1024 * 1024
ALLOWED_ASPECT_RATIOS = {"1:1", "3:2", "2:3", "4:3", "3:4", "16:9", "9:16"}


class ImageGenerationError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _enabled() -> bool:
    return os.getenv("NEXUSCORE_IMAGE_GENERATION_ENABLED", "false").strip().lower() in {
        "1", "true", "yes", "on"
    }


def _provider() -> str:
    selected = os.getenv("NEXUSCORE_IMAGE_PROVIDER", "").strip().lower()
    if selected in {"cloudflare", "gemini", "openai"}:
        return selected
    return "openai" if os.getenv("OPENAI_API_KEY", "").strip() else "cloudflare"


def _cloudflare_model() -> str:
    return os.getenv("CLOUDFLARE_IMAGE_MODEL", CLOUDFLARE_DEFAULT_MODEL).strip() or CLOUDFLARE_DEFAULT_MODEL


def image_generation_status() -> dict[str, Any]:
    provider = _provider()
    enabled_flag = _enabled()
    if provider == "openai":
        configured = bool(os.getenv("OPENAI_API_KEY", "").strip())
        return {
            "provider": "openai",
            "model": os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2.5-sunburst").strip() or "gpt-image-2.5-sunburst",
            "configured": configured,
            "enabled": enabled_flag and configured,
            "feature_enabled": enabled_flag,
            "available": enabled_flag and configured,
            "resolution": "até 1536 px, conforme proporção e modelo",
            "estimated_cost_usd": None,
            "estimated_cost_label": "variável conforme tokens de imagem, tamanho e qualidade",
            "billing": "paid_api",
            "aspect_ratios": sorted(ALLOWED_ASPECT_RATIOS),
        }
    if provider == "cloudflare":
        configured = bool(
            os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
            and os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
        )
        return {
            "provider": "cloudflare",
            "model": _cloudflare_model(),
            "configured": configured,
            "enabled": enabled_flag and configured,
            "feature_enabled": enabled_flag,
            "available": enabled_flag and configured,
            "resolution": "padrão do modelo",
            "estimated_cost_usd": 0.0,
            "estimated_cost_label": "cota gratuita sujeita aos limites do provedor",
            "billing": "free_tier_quota",
            "aspect_ratios": [],
            "quota_note": "Uso sujeito à cota gratuita diária da Cloudflare; chamadas podem falhar quando a cota acabar.",
        }

    configured = bool(os.getenv("GEMINI_API_KEY", "").strip())
    return {
        "provider": "gemini",
        "model": os.getenv("GEMINI_IMAGE_MODEL", GEMINI_DEFAULT_MODEL).strip() or GEMINI_DEFAULT_MODEL,
        "configured": configured,
        "enabled": enabled_flag and configured,
        "feature_enabled": enabled_flag,
        "available": enabled_flag and configured,
        "resolution": "1K",
        "estimated_cost_usd": GEMINI_ESTIMATED_COST_USD_1K,
        "estimated_cost_label": f"aproximadamente US$ {GEMINI_ESTIMATED_COST_USD_1K:.3f} por imagem 1K",
        "billing": "paid_api",
        "aspect_ratios": sorted(ALLOWED_ASPECT_RATIOS),
    }


def build_interaction_payload(prompt: str, aspect_ratio: str = "16:9") -> dict[str, Any]:
    ratio = str(aspect_ratio or "16:9").strip()
    if ratio not in ALLOWED_ASPECT_RATIOS:
        raise ImageGenerationError("Proporção de imagem não suportada.", 422)
    clean_prompt = str(prompt or "").strip()
    if len(clean_prompt) < 20 or len(clean_prompt) > 6000:
        raise ImageGenerationError("A descrição visual deve ter entre 20 e 6000 caracteres.", 422)
    return {
        "model": os.getenv("GEMINI_IMAGE_MODEL", GEMINI_DEFAULT_MODEL).strip() or GEMINI_DEFAULT_MODEL,
        "input": clean_prompt,
        "response_format": {
            "type": "image",
            "mime_type": "image/png",
            "aspect_ratio": ratio,
            "image_size": "1K",
        },
    }



def build_openai_payload(prompt: str, aspect_ratio: str = "16:9") -> dict[str, Any]:
    clean_prompt = str(prompt or "").strip()
    ratio = str(aspect_ratio or "16:9").strip()
    if ratio not in ALLOWED_ASPECT_RATIOS:
        raise ImageGenerationError("Proporção de imagem não suportada.", 422)
    if len(clean_prompt) < 20 or len(clean_prompt) > 6000:
        raise ImageGenerationError("A descrição visual deve ter entre 20 e 6000 caracteres.", 422)
    sizes = {
        "1:1": "1024x1024",
        "16:9": "1536x864",
        "9:16": "864x1536",
        "3:2": "1536x1024",
        "2:3": "1024x1536",
        "4:3": "1408x1056",
        "3:4": "1056x1408",
    }
    return {
        "model": os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2.5-sunburst").strip() or "gpt-image-2.5-sunburst",
        "prompt": clean_prompt,
        "n": 1,
        "size": sizes[ratio],
        "quality": "high",
        "output_format": "png",
    }


def extract_openai_image(payload: dict[str, Any]) -> tuple[bytes, str]:
    data = payload.get("data")
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        raise ImageGenerationError("A OpenAI não retornou uma imagem.")
    return _decode_image(data[0].get("b64_json"), "image/png")


def build_cloudflare_payload(prompt: str) -> dict[str, Any]:
    clean_prompt = str(prompt or "").strip()
    if len(clean_prompt) < 20 or len(clean_prompt) > 2048:
        raise ImageGenerationError("A descrição visual para FLUX deve ter entre 20 e 2048 caracteres.", 422)
    return {"prompt": clean_prompt, "steps": 4}


def _decode_image(encoded: Any, mime_type: str) -> tuple[bytes, str]:
    if not isinstance(encoded, str) or not encoded:
        raise ImageGenerationError("O provedor não retornou uma imagem. Nenhum arquivo foi salvo.")
    if mime_type not in {"image/png", "image/jpeg", "image/webp"}:
        raise ImageGenerationError("O provedor retornou um formato de imagem não permitido.")
    try:
        content = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError, TypeError):
        raise ImageGenerationError("A imagem retornada pelo provedor está em formato inválido.")
    if not content or len(content) > MAX_IMAGE_BYTES:
        raise ImageGenerationError("A imagem retornada está vazia ou excede o limite de 15 MB.")
    return content, mime_type


def extract_generated_image(payload: dict[str, Any]) -> tuple[bytes, str]:
    output = payload.get("output_image")
    if not isinstance(output, dict):
        for item in payload.get("output", []) if isinstance(payload.get("output"), list) else []:
            if isinstance(item, dict) and item.get("type") == "image":
                output = item
                break
    if not isinstance(output, dict):
        raise ImageGenerationError("O provedor não retornou uma imagem. Nenhum arquivo foi salvo.")
    encoded = output.get("data") or output.get("image") or ""
    mime_type = str(output.get("mime_type") or output.get("mimeType") or "image/png").lower()
    return _decode_image(encoded, mime_type)


def extract_cloudflare_image(payload: dict[str, Any]) -> tuple[bytes, str]:
    result = payload.get("result")
    if not isinstance(result, dict):
        raise ImageGenerationError("A Cloudflare não retornou o resultado da imagem.")
    return _decode_image(result.get("image"), "image/jpeg")


async def _generate_cloudflare(prompt: str) -> dict[str, Any]:
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise ImageGenerationError("Configure CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN no Render. Nenhuma chamada foi realizada.", 503)

    model = _cloudflare_model()
    url = CLOUDFLARE_API_URL.format(account_id=account_id, model=model)
    payload = build_cloudflare_payload(prompt)
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                url,
                headers={"Authorization": f"Bearer {api_token}", "Content-Type": "application/json"},
                json=payload,
            )
    except httpx.TimeoutException as exc:
        raise ImageGenerationError("A geração visual excedeu o tempo limite. Tente novamente mais tarde.", 504) from exc
    except httpx.HTTPError as exc:
        raise ImageGenerationError("Não foi possível conectar à Cloudflare Workers AI.", 502) from exc

    if response.status_code != 200:
        if response.status_code == 429:
            raise ImageGenerationError("Limite de uso ou cota da Cloudflare Workers AI atingido. Tente novamente após a renovação da cota.", 429)
        if response.status_code in {401, 403}:
            raise ImageGenerationError("A Cloudflare recusou o token ou suas permissões de Workers AI.", 502)
        if response.status_code in {400, 404}:
            raise ImageGenerationError("A Cloudflare recusou o modelo ou os parâmetros de geração configurados.", 502)
        raise ImageGenerationError(f"A Cloudflare Workers AI retornou HTTP {response.status_code}.", 502)

    try:
        data = response.json()
    except ValueError as exc:
        raise ImageGenerationError("A Cloudflare retornou uma resposta inválida.") from exc
    if data.get("success") is False:
        raise ImageGenerationError("A Cloudflare não concluiu a geração da imagem.")
    content, mime_type = extract_cloudflare_image(data)
    return {"content": content, "mime_type": mime_type, "model": model}



async def _generate_openai(prompt: str, aspect_ratio: str) -> dict[str, Any]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ImageGenerationError("OPENAI_API_KEY não está configurada. Nenhuma chamada foi realizada.", 503)
    model = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2.5-sunburst").strip() or "gpt-image-2.5-sunburst"
    payload = build_openai_payload(prompt, aspect_ratio)
    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                OPENAI_IMAGES_URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=payload,
            )
    except httpx.TimeoutException as exc:
        raise ImageGenerationError("A geração de imagem da OpenAI excedeu o tempo limite.", 504) from exc
    except httpx.HTTPError as exc:
        raise ImageGenerationError("Não foi possível conectar à API de imagens da OpenAI.", 502) from exc

    if response.status_code != 200:
        if response.status_code == 429:
            raise ImageGenerationError("A API de imagens da OpenAI atingiu o limite de uso ou de solicitações.", 429)
        if response.status_code in {401, 403}:
            raise ImageGenerationError("A OpenAI recusou a chave ou as permissões de geração de imagens.", 502)
        if response.status_code in {400, 404}:
            raise ImageGenerationError("A OpenAI recusou o modelo ou os parâmetros de geração de imagem.", 502)
        raise ImageGenerationError(f"A API de imagens da OpenAI retornou HTTP {response.status_code}.", 502)

    try:
        data = response.json()
    except ValueError as exc:
        raise ImageGenerationError("A OpenAI retornou uma resposta de imagem inválida.", 502) from exc
    content, mime_type = extract_openai_image(data)
    return {"content": content, "mime_type": mime_type, "model": model}


async def _generate_gemini(prompt: str, aspect_ratio: str) -> dict[str, Any]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ImageGenerationError("GEMINI_API_KEY não está configurada. Nenhuma chamada foi realizada.", 503)
    request_payload = build_interaction_payload(prompt, aspect_ratio)
    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                GEMINI_INTERACTIONS_URL,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json=request_payload,
            )
    except httpx.TimeoutException as exc:
        raise ImageGenerationError("A geração visual excedeu o tempo limite. Tente novamente mais tarde.", 504) from exc
    except httpx.HTTPError as exc:
        raise ImageGenerationError("Não foi possível conectar ao provedor Gemini.", 502) from exc
    if response.status_code != 200:
        if response.status_code == 429:
            raise ImageGenerationError("Limite de solicitações do provedor de imagens atingido. Tente mais tarde.", 429)
        if response.status_code in {401, 403}:
            raise ImageGenerationError("O provedor recusou a chave ou as permissões da Gemini API.", 502)
        if response.status_code in {400, 404}:
            raise ImageGenerationError("O provedor recusou o modelo ou os parâmetros de geração configurados.", 502)
        raise ImageGenerationError(f"O provedor de imagens retornou HTTP {response.status_code}.", 502)
    try:
        data = response.json()
    except ValueError as exc:
        raise ImageGenerationError("O provedor retornou uma resposta inválida.") from exc
    content, mime_type = extract_generated_image(data)
    return {
        "content": content,
        "mime_type": mime_type,
        "model": str(data.get("model") or request_payload["model"]),
    }


def _cloudflare_is_configured() -> bool:
    return bool(
        os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
        and os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    )


async def generate_image(prompt: str, aspect_ratio: str = "16:9") -> dict[str, Any]:
    status = image_generation_status()
    if not status["feature_enabled"]:
        raise ImageGenerationError("A geração visual está desativada no servidor. Nenhuma chamada ou cobrança foi realizada.", 503)
    if not status["configured"]:
        if status["provider"] == "cloudflare":
            missing = "CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN"
        elif status["provider"] == "openai":
            missing = "OPENAI_API_KEY"
        else:
            missing = "GEMINI_API_KEY"
        raise ImageGenerationError(f"Configure {missing} no Render. Nenhuma chamada foi realizada.", 503)
    if status["provider"] == "cloudflare":
        return await _generate_cloudflare(prompt)
    if status["provider"] == "openai":
        try:
            return await _generate_openai(prompt, aspect_ratio)
        except ImageGenerationError as primary_error:
            # A alternativa gratuita só é usada se estiver realmente configurada.
            # Não redireciona erros de autenticação/permissão nem erros de validação.
            if primary_error.status_code not in {429, 504} or not _cloudflare_is_configured():
                if primary_error.status_code == 429 and not _cloudflare_is_configured():
                    raise ImageGenerationError(
                        "A cota de imagens da OpenAI foi atingida. Configure CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN para habilitar a alternativa gratuita, sujeita à cota da Cloudflare.",
                        429,
                    ) from primary_error
                raise
            try:
                fallback = await _generate_cloudflare(prompt)
            except ImageGenerationError as fallback_error:
                raise ImageGenerationError(
                    "A OpenAI atingiu seu limite e a alternativa Cloudflare também não concluiu a geração: "
                    + fallback_error.message,
                    fallback_error.status_code,
                ) from fallback_error
            fallback["model"] = f"Cloudflare fallback / {fallback['model']}"
            fallback["provider"] = "cloudflare"
            fallback["fallback_from"] = "openai"
            return fallback
    return await _generate_gemini(prompt, aspect_ratio)
