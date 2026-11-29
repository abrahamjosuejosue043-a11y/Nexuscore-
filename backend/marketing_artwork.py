"""Deterministic typography overlay for Nexuscore marketing artwork."""
from __future__ import annotations

from io import BytesIO
from typing import Any

from PIL import Image, ImageDraw, ImageFont


class MarketingArtworkError(ValueError):
    """Raised when the generated image cannot be composed safely."""


def _font(size: int, bold: bool = False):
    candidates = (
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
         else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _clean_copy(value: Any, fallback: str, limit: int) -> str:
    text = " ".join(str(value or "").split()).strip()
    return (text or fallback)[:limit]


def _wrap(text: str, font, draw: ImageDraw.ImageDraw, max_width: int, max_lines: int):
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and draw.textlength(candidate, font=font) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and draw.textlength(lines[-1] + "…", font=font) > max_width:
            lines[-1] = lines[-1][:-1].rstrip()
        lines[-1] = lines[-1].rstrip(" .,;:") + "…"
    return lines


def compose_marketing_artwork(
    image_bytes: bytes,
    mime_type: str,
    plan: dict[str, Any],
) -> bytes:
    """Add accurate Portuguese campaign copy to the generated image base."""
    if not isinstance(plan, dict):
        raise MarketingArtworkError("O briefing da campanha está inválido.")
    try:
        base = Image.open(BytesIO(bytes(image_bytes))).convert("RGBA")
    except Exception as exc:
        raise MarketingArtworkError("A imagem base não pôde ser aberta para composição.") from exc

    width, height = base.size
    if width < 320 or height < 320:
        raise MarketingArtworkError("A imagem base tem resolução insuficiente para a peça publicitária.")

    headline = _clean_copy(plan.get("copy_headline"), "Conheça a Nexuscore", 100)
    support = _clean_copy(plan.get("copy_support"), "Conheça o ecossistema Nexuscore.", 160)
    cta = _clean_copy(plan.get("copy_cta"), "Saiba mais", 32)

    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    margin = max(18, int(width * 0.045))
    panel_top = int(height * 0.55)
    panel_left, panel_right = margin, width - margin
    panel_bottom = height - margin
    panel_radius = max(14, int(width * 0.022))
    draw.rounded_rectangle(
        (panel_left, panel_top, panel_right, panel_bottom),
        radius=panel_radius,
        fill=(7, 18, 31, 224),
    )
    stripe_width = max(5, int(width * 0.009))
    draw.rounded_rectangle(
        (panel_left + 15, panel_top + 16, panel_left + 15 + stripe_width, panel_bottom - 16),
        radius=max(3, stripe_width // 2),
        fill=(15, 118, 110, 255),
    )

    text_left = panel_left + max(34, int(width * 0.055))
    text_right = panel_right - max(20, int(width * 0.035))
    text_width = max(120, text_right - text_left)
    brand_font = _font(max(12, int(width * 0.018)), bold=True)
    title_font = _font(max(20, int(width * 0.042)), bold=True)
    support_font = _font(max(14, int(width * 0.021)), bold=False)
    cta_font = _font(max(13, int(width * 0.019)), bold=True)

    y = panel_top + max(16, int(height * 0.025))
    draw.text((text_left, y), "NEXUSCORE", font=brand_font, fill=(104, 220, 203, 255))
    y += max(24, int(height * 0.047))

    title_lines = _wrap(headline, title_font, draw, text_width, 2)
    title_line_height = max(25, int(width * 0.047))
    for line in title_lines:
        draw.text((text_left, y), line, font=title_font, fill=(255, 255, 255, 255))
        y += title_line_height

    y += max(3, int(height * 0.008))
    support_lines = _wrap(support, support_font, draw, text_width, 2)
    support_line_height = max(18, int(width * 0.027))
    for line in support_lines:
        if y + support_line_height > panel_bottom - 55:
            break
        draw.text((text_left, y), line, font=support_font, fill=(218, 230, 239, 255))
        y += support_line_height

    button_font = cta_font
    button_text_width = int(draw.textlength(cta, font=button_font))
    button_width = min(text_width, max(int(width * 0.19), button_text_width + 34))
    button_height = max(32, int(height * 0.065))
    button_x = text_left
    button_y = panel_bottom - button_height - max(14, int(height * 0.022))
    draw.rounded_rectangle(
        (button_x, button_y, button_x + button_width, button_y + button_height),
        radius=max(8, int(button_height * 0.25)),
        fill=(15, 118, 110, 255),
    )
    bbox = draw.textbbox((0, 0), cta, font=button_font)
    text_h = bbox[3] - bbox[1]
    draw.text(
        (button_x + 16, button_y + (button_height - text_h) // 2 - bbox[1]),
        cta,
        font=button_font,
        fill=(255, 255, 255, 255),
    )

    result = Image.alpha_composite(base, overlay)
    output = BytesIO()
    if mime_type == "image/png":
        result.save(output, format="PNG", optimize=True)
    elif mime_type == "image/webp":
        result.save(output, format="WEBP", quality=94, method=4)
    else:
        result.convert("RGB").save(output, format="JPEG", quality=94, optimize=True)
    return output.getvalue()
