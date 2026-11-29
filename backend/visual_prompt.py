"""Structured visual briefs for turning rough image ideas into production prompts.

This module deliberately stores a concise visual specification, not private
chain-of-thought. The original user request remains the source of truth.
"""
from __future__ import annotations

MAX_PROVIDER_PROMPT_CHARS = 1900


class VisualPromptError(ValueError):
    """Raised when the visual planner returns an unusable prompt."""


def compose_visual_prompt(plan: dict, original_request: str) -> str:
    """Validate a visual plan and compose a bounded prompt for the image model."""
    if not isinstance(plan, dict):
        raise VisualPromptError("O planejamento visual retornou um formato inválido.")

    final_prompt = str(plan.get("final_prompt") or "").strip()
    if len(final_prompt) < 20:
        raise VisualPromptError("O planejamento visual não produziu uma descrição suficiente.")

    # Preserve the user's key intent as a constraint, without forwarding an
    # unbounded or untrusted payload to the image provider.
    original = " ".join(str(original_request or "").split()).strip()
    if not original:
        raise VisualPromptError("O pedido original está vazio.")

    guardrails = (
        "Create one coherent, polished image. Preserve the user's requested "
        "subject and essential details. Do not add lettering, logos, signatures "
        "or watermarks unless explicitly requested. Avoid malformed anatomy, "
        "duplicated objects, visual clutter and inconsistent perspective."
    )
    composed = f"{final_prompt}\n\nVisual quality and fidelity: {guardrails}"
    if len(composed) > MAX_PROVIDER_PROMPT_CHARS:
        composed = composed[:MAX_PROVIDER_PROMPT_CHARS].rsplit(" ", 1)[0]
    if len(composed) < 20:
        raise VisualPromptError("A descrição visual final ficou inválida.")
    return composed
