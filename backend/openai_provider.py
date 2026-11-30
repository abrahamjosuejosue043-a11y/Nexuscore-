"""OpenAI Responses API request construction for Nexuscore's primary reasoning provider."""
from __future__ import annotations

from typing import Any


CORE_INSTRUCTIONS = (
    "Você é o núcleo central de inteligência da Nexuscore. Interprete a intenção e o resultado que a pessoa espera, "
    "não confunda códigos HTTP, detalhes de API ou mensagens internas com a entrega solicitada. "
    "Para tarefas complexas, analise o domínio, requisitos, dependências, riscos, premissas e critérios de sucesso antes de responder. "
    "Entregue o artefato pedido quando as ferramentas disponíveis permitirem; não substitua uma aplicação por uma explicação ou por um painel genérico. "
    "Não invente fatos, pesquisas, fontes, integrações, execuções ou resultados. Diferencie evidências, hipóteses e limitações. "
    "Se uma ferramenta falhar, explique com precisão e não declare a tarefa concluída. Preserve segredos e dados privados."
)


def build_responses_payload(
    prompt: str,
    images: list[str] | None = None,
    *,
    model: str = "gpt-6.2-astra",
    reasoning_effort: str = "high",
    max_output_tokens: int = 8192,
    json_mode: bool = False,
) -> dict[str, Any]:
    """Build a Responses API request with text, optional image inputs, and bounded reasoning."""
    clean_prompt = str(prompt or "").strip()
    if not clean_prompt:
        raise ValueError("O prompt da solicitação está vazio.")
    effort = str(reasoning_effort or "high").strip().lower()
    if effort not in {"low", "medium", "high", "xhigh"}:
        effort = "high"
    tokens = max(256, min(int(max_output_tokens), 16384))
    content: list[dict[str, str]] = [{"type": "input_text", "text": clean_prompt}]
    for image in images or []:
        value = str(image or "").strip()
        if not value.startswith(("data:image/", "https://", "http://")):
            raise ValueError("A imagem anexada precisa ser uma URL HTTP(S) ou data URL de imagem.")
        content.append({"type": "input_image", "image_url": value, "detail": "high"})

    payload: dict[str, Any] = {
        "model": str(model or "gpt-6.2-astra").strip(),
        "instructions": CORE_INSTRUCTIONS,
        "input": [{"role": "user", "content": content}],
        "reasoning": {"effort": effort},
        "max_output_tokens": tokens,
        "store": False,
    }
    if json_mode:
        payload["text"] = {"format": {"type": "json_object"}}
    return payload
