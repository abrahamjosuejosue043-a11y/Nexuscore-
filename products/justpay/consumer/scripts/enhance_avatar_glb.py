#!/usr/bin/env python3
"""Enhance generated JustPay GLB PBR response while preserving meshes, skins and clips."""
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "public" / "models"
FILES = (
    "raposa_cibernetica.glb",
    "coruja_holografica.glb",
    "nucleo_energia_ai.glb",
    "robo_assistente.glb",
)

def enhance(path: Path) -> None:
    raw = path.read_bytes()
    if raw[:4] != b"glTF":
        raise ValueError(f"{path.name}: invalid GLB header")
    version, total = struct.unpack_from("<II", raw, 4)
    if version != 2 or total != len(raw):
        raise ValueError(f"{path.name}: unsupported or truncated GLB")
    json_len, json_type = struct.unpack_from("<I4s", raw, 12)
    if json_type != b"JSON":
        raise ValueError(f"{path.name}: JSON chunk missing")
    doc = json.loads(raw[20:20 + json_len].decode("utf-8").rstrip(" \t\r\n\0"))
    used = set(doc.get("extensionsUsed", []))
    required = set(doc.get("extensionsRequired", []))
    for material in doc.get("materials", []):
        name = material.get("name", "").lower()
        pbr = material.setdefault("pbrMetallicRoughness", {})
        rough = float(pbr.get("roughnessFactor", 0.32))
        metal = float(pbr.get("metallicFactor", 0.35))
        if any(k in name for k in ("silver", "titanium", "chrome", "metal", "navy", "black")):
            pbr["metallicFactor"] = max(metal, 0.78)
            pbr["roughnessFactor"] = min(rough, 0.23)
            coat = 0.42
        elif any(k in name for k in ("white", "shell", "plastic", "orange", "fur")):
            pbr["roughnessFactor"] = min(rough, 0.34)
            coat = 0.58
        else:
            pbr["roughnessFactor"] = min(rough, 0.24)
            coat = 0.48
        ext = material.setdefault("extensions", {})
        ext["KHR_materials_clearcoat"] = {
            "clearcoatFactor": coat,
            "clearcoatRoughnessFactor": 0.12 if coat > 0.5 else 0.18
        }
        used.add("KHR_materials_clearcoat")
        emissive = material.get("emissiveFactor", [0, 0, 0])
        if max(emissive or [0, 0, 0]) > 0.015 or any(k in name for k in ("cyan", "blue", "glow", "violet", "gold", "feather")):
            ext["KHR_materials_emissive_strength"] = {
                "emissiveStrength": 1.85 if any(k in name for k in ("glow", "cyan", "blue", "violet")) else 1.35
            }
            used.add("KHR_materials_emissive_strength")
        if any(k in name for k in ("visor", "hologram", "glass", "translucent")):
            ext["KHR_materials_transmission"] = {"transmissionFactor": 0.18}
            pbr["metallicFactor"] = min(float(pbr.get("metallicFactor", 0.0)), 0.45)
            pbr["roughnessFactor"] = min(float(pbr.get("roughnessFactor", 0.2)), 0.12)
            used.add("KHR_materials_transmission")
    doc["extensionsUsed"] = sorted(used)
    json_bytes = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    json_bytes += b" " * ((4 - len(json_bytes) % 4) % 4)
    binary_offset = 20 + json_len
    chunks = raw[binary_offset:]
    new_total = 12 + 8 + len(json_bytes) + len(chunks)
    output = b"glTF" + struct.pack("<II", 2, new_total)
    output += struct.pack("<I4s", len(json_bytes), b"JSON") + json_bytes + chunks
    path.write_bytes(output)
    # Re-read the GLB header and JSON to ensure the binary container remains valid.
    check_len, check_type = struct.unpack_from("<I4s", output, 12)
    assert check_type == b"JSON" and len(output) == new_total
    checked = json.loads(output[20:20 + check_len].decode("utf-8").rstrip(" \t\r\n\0"))
    assert len(checked.get("skins", [])) == 1
    assert {a.get("name") for a in checked.get("animations", [])} >= {"idle", "greeting", "talking", "roaming", "minimize"}
    print(f"Enhanced {path.name}: {len(checked.get('materials', []))} PBR materials, {len(checked.get('animations', []))} clips")

for filename in FILES:
    target = ROOT / filename
    if not target.is_file() or target.stat().st_size < 1024:
        raise SystemExit(f"Missing/invalid avatar model: {target}")
    enhance(target)
