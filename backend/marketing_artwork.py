"""Creative, layout-aware typography composition for Nexuscore campaigns."""
from __future__ import annotations

from io import BytesIO
from typing import Any

from PIL import Image, ImageDraw, ImageFont


class MarketingArtworkError(ValueError):
    """Raised when the generated image cannot be composed safely."""


TEAL = (15, 118, 110, 255)
WHITE = (255, 255, 255, 255)
SOFT_WHITE = (235, 243, 245, 255)
INK = (5, 15, 25)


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


def _gradient(draw: ImageDraw.ImageDraw, box, direction: str, bands: int = 72):
    left, top, right, bottom = box
    span = max(1, (right - left) if direction in {"left", "right"} else (bottom - top))
    for index in range(bands):
        ratio = index / max(1, bands - 1)
        alpha = int(218 * (1.0 - ratio) ** 1.35)
        if direction == "left":
            x1 = left + int(span * index / bands)
            x2 = left + int(span * (index + 1) / bands) + 1
            rect = (x1, top, x2, bottom)
        elif direction == "right":
            x1 = right - int(span * (index + 1) / bands) - 1
            x2 = right - int(span * index / bands)
            rect = (x1, top, x2, bottom)
        elif direction == "top":
            y1 = top + int(span * index / bands)
            y2 = top + int(span * (index + 1) / bands) + 1
            rect = (left, y1, right, y2)
        else:
            y1 = bottom - int(span * (index + 1) / bands) - 1
            y2 = bottom - int(span * index / bands)
            rect = (left, y1, right, y2)
        draw.rectangle(rect, fill=(*INK, alpha))


def _draw_lines(draw, lines, xy, font, fill, line_gap):
    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_gap
    return y


def compose_marketing_artwork(
    image_bytes: bytes,
    mime_type: str,
    plan: dict[str, Any],
) -> bytes:
    """Apply exact campaign copy using a layout chosen by the creative planner."""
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
    layout = str(plan.get("layout") or "poster").strip().lower()
    if layout not in {"left-rail", "right-rail", "top-banner", "bottom-banner", "poster", "center-panel"}:
        layout = "poster"

    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    margin = max(22, int(width * 0.065))
    band = max(int(width * 0.43), int(width * 0.52))

    if layout == "left-rail":
        _gradient(draw, (0, 0, band, height), "left")
        text_left, text_top, text_width = margin, int(height * 0.22), band - margin * 2
        align = "left"
    elif layout == "right-rail":
        _gradient(draw, (width - band, 0, width, height), "right")
        text_left, text_top, text_width = width - band + margin, int(height * 0.22), band - margin * 2
        align = "left"
    elif layout == "top-banner":
        _gradient(draw, (0, 0, width, int(height * 0.62)), "top")
        text_left, text_top, text_width = margin, margin, width - margin * 2
        align = "left"
    elif layout == "bottom-banner":
        _gradient(draw, (0, int(height * 0.38), width, height), "bottom")
        text_left, text_top, text_width = margin, int(height * 0.52), width - margin * 2
        align = "left"
    elif layout == "center-panel":
        _gradient(draw, (0, int(height * 0.22), width, int(height * 0.82)), "bottom")
        text_left, text_top, text_width = margin, int(height * 0.30), width - margin * 2
        align = "left"
    else:
        _gradient(draw, (0, int(height * 0.32), width, height), "bottom")
        text_left, text_top, text_width = margin, int(height * 0.57), width - margin * 2
        align = "left"

    # Editorial accent: a restrained oversized corner geometry, not a fixed card.
    accent = max(5, int(width * 0.012))
    if layout in {"left-rail", "right-rail"}:
        edge_x = margin if layout == "left-rail" else width - margin - accent
        draw.rounded_rectangle(
            (edge_x, text_top - int(height * 0.045), edge_x + accent, text_top + int(height * 0.22)),
            radius=accent // 2,
            fill=TEAL,
        )
        if layout == "left-rail":
            text_left += accent + max(12, int(width * 0.025))
            text_width -= accent + max(12, int(width * 0.025))
        else:
            text_left += accent + max(12, int(width * 0.025))
            text_width -= accent + max(12, int(width * 0.025))

    kicker_font = _font(max(12, int(width * 0.018)), bold=True)
    title_size = max(25, int(width * (0.052 if layout != "poster" else 0.058)))
    title_font = _font(title_size, bold=True)
    support_font = _font(max(15, int(width * 0.022)), bold=False)
    cta_font = _font(max(14, int(width * 0.019)), bold=True)

    y = text_top
    draw.text((text_left, y), "NEXUSCORE  /  INTELIGÊNCIA EM MOVIMENTO", font=kicker_font, fill=(120, 226, 210, 255))
    y += max(32, int(height * 0.065))

    title_lines = _wrap(headline, title_font, draw, text_width, 3)
    y = _draw_lines(draw, title_lines, (text_left, y), title_font, WHITE, max(28, int(title_size * 1.13)))
    y += max(10, int(height * 0.018))

    support_lines = _wrap(support, support_font, draw, text_width, 3)
    y = _draw_lines(draw, support_lines, (text_left, y), support_font, SOFT_WHITE, max(20, int(width * 0.029)))
    y += max(18, int(height * 0.025))

    button_width = min(text_width, max(int(width * 0.19), int(draw.textlength(cta, font=cta_font)) + 42))
    button_height = max(38, int(height * 0.067))
    button_x = text_left
    button_y = min(y, height - margin - button_height)
    draw.rounded_rectangle(
        (button_x, button_y, button_x + button_width, button_y + button_height),
        radius=button_height // 2,
        fill=TEAL,
    )
    bbox = draw.textbbox((0, 0), cta, font=cta_font)
    text_h = bbox[3] - bbox[1]
    draw.text(
        (button_x + 20, button_y + (button_height - text_h) // 2 - bbox[1]),
        cta, font=cta_font, fill=WHITE,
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
