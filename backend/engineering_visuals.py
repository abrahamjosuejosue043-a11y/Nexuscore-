"""Deterministic, specification-driven technical diagram renderer."""
from __future__ import annotations

from io import BytesIO
import math
import re
from typing import Any

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1600, 900
BG = (8, 18, 31)
PANEL = (17, 34, 52)
CARD = (24, 47, 67)
BORDER = (52, 83, 105)
TEAL = (42, 194, 173)
BLUE = (87, 164, 232)
GOLD = (236, 183, 93)
WHITE = (238, 246, 250)
MUTED = (157, 180, 196)
INK = (6, 16, 27)


class EngineeringVisualError(ValueError):
    """Raised when a technical diagram specification is incomplete or unsafe."""


def _font(size: int, bold: bool = False):
    candidates = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _text(value: Any, limit: int) -> str:
    return " ".join(str(value or "").split()).strip()[:limit]


def _wrap(draw, value: str, font, max_width: int, max_lines: int = 2):
    words = value.split()
    lines, current = [], ""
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


def normalize_engineering_visual_spec(spec: dict) -> dict:
    """Validate the exact graph that will be drawn and explained."""
    if not isinstance(spec, dict):
        raise EngineeringVisualError("A especificação do diagrama está ausente.")
    title = _text(spec.get("title"), 100)
    thesis = _text(spec.get("thesis"), 220)
    nodes = spec.get("nodes")
    edges = spec.get("edges")
    if not title or not thesis or not isinstance(nodes, list) or not 3 <= len(nodes) <= 10:
        raise EngineeringVisualError("O diagrama precisa de título, síntese e entre 3 e 10 componentes.")
    if not isinstance(edges, list) or len(edges) > 16:
        raise EngineeringVisualError("As conexões do diagrama estão em formato inválido.")
    clean_nodes, ids = [], set()
    for index, node in enumerate(nodes, start=1):
        if not isinstance(node, dict):
            raise EngineeringVisualError(f"O componente {index} está inválido.")
        node_id = _text(node.get("id"), 24)
        label = _text(node.get("label"), 48)
        detail = _text(node.get("detail"), 100)
        try:
            x, y = float(node.get("x")), float(node.get("y"))
        except (TypeError, ValueError):
            raise EngineeringVisualError(f"O componente {index} não possui posição válida.")
        if (not node_id or node_id in ids or not label or not detail
                or not math.isfinite(x) or not math.isfinite(y)
                or not 0.10 <= x <= 0.90 or not 0.24 <= y <= 0.82):
            raise EngineeringVisualError(f"O componente {index} possui dados ausentes ou posição fora da área útil.")
        for previous in clean_nodes:
            # The renderer uses 264x110 cards on a 1600x900 canvas.
            if abs(x - previous["x"]) < 0.18 and abs(y - previous["y"]) < 0.14:
                raise EngineeringVisualError("Dois componentes estão próximos demais e podem se sobrepor.")
        ids.add(node_id)
        clean_nodes.append({
            "id": node_id, "label": label, "detail": detail,
            "x": x, "y": y, "group": _text(node.get("group"), 32),
        })
    clean_edges = []
    seen_edges = set()
    for index, edge in enumerate(edges, start=1):
        if not isinstance(edge, dict):
            raise EngineeringVisualError(f"A conexão {index} está inválida.")
        source, target = _text(edge.get("from"), 24), _text(edge.get("to"), 24)
        label = _text(edge.get("label"), 44)
        if source not in ids or target not in ids or source == target:
            raise EngineeringVisualError(f"A conexão {index} referencia componentes inexistentes.")
        key = (source, target, label.lower())
        if key in seen_edges:
            raise EngineeringVisualError("O diagrama contém conexões repetidas.")
        seen_edges.add(key)
        clean_edges.append({"from": source, "to": target, "label": label})
    assumptions = spec.get("assumptions", [])
    if not isinstance(assumptions, list):
        assumptions = []
    clean_assumptions = [_text(value, 120) for value in assumptions[:3] if _text(value, 120)]
    return {
        "title": title, "thesis": thesis,
        "nodes": clean_nodes, "edges": clean_edges,
        "assumptions": clean_assumptions,
    }


def render_engineering_diagram(spec: dict) -> bytes:
    """Render a polished diagram directly from the validated graph specification."""
    data = normalize_engineering_visual_spec(spec)
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image, "RGBA")

    # Subtle technical grid and ambient glow.
    for x in range(40, WIDTH, 40):
        draw.line((x, 0, x, HEIGHT), fill=(40, 75, 96, 28), width=1)
    for y in range(40, HEIGHT, 40):
        draw.line((0, y, WIDTH, y), fill=(40, 75, 96, 28), width=1)
    draw.ellipse((1120, -360, 1780, 300), fill=(20, 110, 115, 24))

    draw.rounded_rectangle((54, 42, WIDTH - 54, HEIGHT - 42), radius=28,
                           fill=(10, 24, 39, 238), outline=BORDER, width=2)
    draw.text((92, 76), "NEXUSCORE  /  ENGINEERING", font=_font(18, True), fill=TEAL)
    draw.text((92, 118), data["title"], font=_font(42, True), fill=WHITE)
    thesis_lines = _wrap(draw, data["thesis"], _font(20), 1320, 2)
    y = 178
    for line in thesis_lines:
        draw.text((94, y), line, font=_font(20), fill=MUTED)
        y += 29
    draw.line((92, 245, WIDTH - 92, 245), fill=BORDER, width=2)

    # Draw labelled connections first so nodes remain visually on top.
    by_id = {node["id"]: node for node in data["nodes"]}
    centers = {
        node["id"]: (int(node["x"] * WIDTH), int(node["y"] * HEIGHT))
        for node in data["nodes"]
    }
    for edge in data["edges"]:
        sx, sy = centers[edge["from"]]
        tx, ty = centers[edge["to"]]
        dx, dy = tx - sx, ty - sy
        distance = max(1, math.hypot(dx, dy))
        ux, uy = dx / distance, dy / distance
        start = (int(sx + ux * 132), int(sy + uy * 52))
        end = (int(tx - ux * 132), int(ty - uy * 52))
        draw.line((start, end), fill=(75, 153, 177, 230), width=5)
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        size = 16
        p1 = (end[0] - size * math.cos(angle - 0.48), end[1] - size * math.sin(angle - 0.48))
        p2 = (end[0] - size * math.cos(angle + 0.48), end[1] - size * math.sin(angle + 0.48))
        draw.polygon([end, p1, p2], fill=TEAL)
        if edge["label"]:
            mx, my = (start[0] + end[0]) // 2, (start[1] + end[1]) // 2
            label_font = _font(13, True)
            box = draw.textbbox((0, 0), edge["label"], font=label_font)
            tw, th = box[2] - box[0], box[3] - box[1]
            draw.rounded_rectangle((mx - tw // 2 - 10, my - th // 2 - 7,
                                    mx + tw // 2 + 10, my + th // 2 + 7),
                                   radius=9, fill=(12, 30, 46, 245), outline=BORDER)
            draw.text((mx - tw // 2, my - th // 2 - box[1]), edge["label"],
                      font=label_font, fill=MUTED)

    accents = [TEAL, BLUE, GOLD]
    node_boxes = {}
    for index, node in enumerate(data["nodes"]):
        cx, cy = centers[node["id"]]
        left, top, right, bottom = cx - 132, cy - 55, cx + 132, cy + 55
        accent = accents[index % len(accents)]
        # Drop shadow, card, accent rail and numbered marker.
        draw.rounded_rectangle((left + 5, top + 7, right + 5, bottom + 7),
                               radius=18, fill=(0, 0, 0, 110))
        draw.rounded_rectangle((left, top, right, bottom), radius=18,
                               fill=CARD, outline=accent, width=3)
        draw.rounded_rectangle((left + 2, top + 12, left + 8, bottom - 12),
                               radius=3, fill=accent)
        draw.ellipse((left + 18, top + 16, left + 44, top + 42), fill=accent)
        number = str(index + 1)
        draw.text((left + 26, top + 19), number, font=_font(13, True), fill=INK)
        label_font = _font(19, True)
        detail_font = _font(14)
        label_lines = _wrap(draw, node["label"], label_font, 198, 2)
        text_y = top + 15
        for line in label_lines:
            draw.text((left + 54, text_y), line, font=label_font, fill=WHITE)
            text_y += 23
        detail_lines = _wrap(draw, node["detail"], detail_font, 218, 2)
        detail_y = max(top + 62, text_y + 2)
        for line in detail_lines:
            draw.text((left + 20, detail_y), line, font=detail_font, fill=MUTED)
            detail_y += 18
        node_boxes[node["id"]] = (left, top, right, bottom)

    # Footer makes scope and assumptions explicit rather than implying certainty.
    footer_y = HEIGHT - 112
    draw.line((92, footer_y - 16, WIDTH - 92, footer_y - 16), fill=BORDER, width=1)
    footer = ("PREMISSAS: " + " · ".join(data["assumptions"])) if data["assumptions"] else "VISÃO TÉCNICA · REPRESENTAÇÃO DERIVADA DA ESPECIFICAÇÃO ACIMA"
    footer_lines = _wrap(draw, footer, _font(13), 1360, 2)
    for index, line in enumerate(footer_lines):
        draw.text((94, footer_y + index * 19), line, font=_font(13), fill=MUTED)
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def format_engineering_visual_response(assets: list[dict]) -> str:
    """Explain exactly the nodes and connections rendered in each diagram."""
    lines = ["**Conjunto de diagramas de Engenharia**", "",
             "As descrições abaixo são derivadas das mesmas especificações usadas para desenhar as imagens."]
    for index, item in enumerate(assets, start=1):
        spec = normalize_engineering_visual_spec(item.get("visual_spec"))
        labels = {node["id"]: node["label"] for node in spec["nodes"]}
        lines.extend(["", f"**{index}. {spec['title']}**", spec["thesis"], "",
                      "**Componentes representados**"])
        lines.extend(f"- **{node['label']}**: {node['detail']}" for node in spec["nodes"])
        if spec["edges"]:
            lines.extend(["", "**Conexões representadas**"])
            for edge in spec["edges"]:
                relation = f" ({edge['label']})" if edge["label"] else ""
                lines.append(f"- {labels[edge['from']]} → {labels[edge['to']]}{relation}")
        if spec["assumptions"]:
            lines.extend(["", "**Premissas**"])
            lines.extend(f"- {value}" for value in spec["assumptions"])
    lines.extend(["", "Cada imagem e sua explicação usam a mesma lista validada de componentes e conexões. O diagrama não deve ser tratado como arquitetura confirmada quando houver premissas não verificadas."])
    return "\n".join(lines)
