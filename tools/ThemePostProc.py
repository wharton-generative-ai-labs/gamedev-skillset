#!/usr/bin/env python3
"""ThemePostProc.py — generalized theme post-processing for the make-game theming pipeline.

Replaces the per-theme copies (AbyssalPostProc.py, AwadhPostProc.py, AbyssalIronPostProc.py) with a
single config-driven script. New themes = a new JSON config + same script. Eliminates the
copy-paste drift the brick breaker retrospective called out.

Usage:
    python ~/.claude/tools/ThemePostProc.py <theme.json>

Config schema (see example below):
{
  "themeName": "Awadh",
  "themeDir": "Assets/Textures/Themes/awadh_session",      // dir where Phase B/C gens landed
  "surfaces": ["floor", "wall", "ball", "paddle"],         // which non-kind surfaces to process
  "kinds": ["Iron", "Glass", "Bomb", "Rubber", "ChainPair"],
  "metallicMask": { "threshold": 0.45, "softness": 0.12 }, // for cleaning the metallic map
  "aoMode": "tile",                                        // "tile" = SSAO-friendly tile, "uv" = bake to UV
  "aoIntensity": 0.6,
  "saveBackups": true                                       // write <name>.preproc.bak.png alongside
}

Outputs (overwriting in themeDir):
  <surface>_metallic.png   — cleaned to binary-ish via threshold+softness
  <surface>_ao.png         — generated from albedo darkness (if missing) or cleaned (if present)
  <surface>_metallicGloss.png — packed: R=metallic, A=smoothness (1-roughness)

Per surface and per kind:
  same operations applied.

Pre-flight: the script expects the Phase B/C gens to already exist under themeDir/. It does NOT
generate textures itself. It's the cleanup pass that runs AFTER the gens.
"""

import json
import sys
from pathlib import Path

try:
    from PIL import Image, ImageFilter
    import numpy as np
except ImportError as e:
    print(f"missing dependency — {e}. Install with: pip install Pillow numpy", file=sys.stderr)
    sys.exit(2)


def _backup(path: Path):
    if path.exists():
        bak = path.with_suffix(".preproc.bak.png")
        if not bak.exists():
            Image.open(path).save(bak)


def clean_metallic(path: Path, threshold: float, softness: float, save_backup: bool) -> bool:
    """Push gray pixels toward 0 or 1 per threshold + softness; preserve only transition zones."""
    if not path.exists():
        return False
    if save_backup:
        _backup(path)
    img = Image.open(path).convert("L")
    arr = np.array(img, dtype=np.float32) / 255.0
    # Soft step around threshold: smoothstep within [threshold - softness, threshold + softness].
    lo = max(0.0, threshold - softness)
    hi = min(1.0, threshold + softness)
    t = np.clip((arr - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    out = t * t * (3.0 - 2.0 * t)
    Image.fromarray((out * 255.0).astype(np.uint8), mode="L").save(path)
    return True


def build_ao_from_albedo(albedo_path: Path, out_path: Path, intensity: float, mode: str,
                        save_backup: bool) -> bool:
    """Procedural AO: darker albedo areas → darker AO. Cheap but reads as occlusion under SSAO.
    The `mode` parameter is reserved for future "uv" path (bake to UV layout); currently both
    paths produce a tileable AO from albedo luminance.
    """
    if not albedo_path.exists():
        return False
    if save_backup and out_path.exists():
        _backup(out_path)

    alb = Image.open(albedo_path).convert("RGB")
    gray = alb.convert("L")
    arr = np.array(gray, dtype=np.float32) / 255.0
    # AO = lerp(white, darkness, intensity) — darker albedo regions get more occlusion.
    occlusion = 1.0 - (1.0 - arr) * intensity
    # Slight blur smooths quantization artifacts from the gen.
    out = Image.fromarray((occlusion * 255.0).astype(np.uint8), mode="L")
    out = out.filter(ImageFilter.GaussianBlur(radius=1.5))
    out.save(out_path)
    return True


def pack_metallic_smoothness(metallic_path: Path, roughness_path: Path, out_path: Path,
                             save_backup: bool) -> bool:
    """Pack URP's MetallicGloss: RGB = metallic, A = smoothness (= 1 - roughness)."""
    if not metallic_path.exists() or not roughness_path.exists():
        return False
    if save_backup and out_path.exists():
        _backup(out_path)

    m = np.array(Image.open(metallic_path).convert("L"), dtype=np.uint8)
    r = np.array(Image.open(roughness_path).convert("L"), dtype=np.uint8)
    # URP smoothness = 1 - roughness
    s = 255 - r
    # Output RGBA: R=G=B=metallic, A=smoothness
    h, w = m.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., 0] = m
    rgba[..., 1] = m
    rgba[..., 2] = m
    rgba[..., 3] = s
    Image.fromarray(rgba, mode="RGBA").save(out_path)
    return True


def process_surface(theme_dir: Path, name: str, config: dict) -> dict:
    """Process one surface or kind. Returns a per-step status dict."""
    metallic = theme_dir / f"{name}_metallic.png"
    roughness = theme_dir / f"{name}_roughness.png"
    albedo = theme_dir / f"{name}_albedo.png"
    ao = theme_dir / f"{name}_ao.png"
    packed = theme_dir / f"{name}_metallicGloss.png"

    status = {"surface": name, "metallic_clean": False, "ao_built": False, "packed": False}

    mm = config.get("metallicMask", {})
    status["metallic_clean"] = clean_metallic(
        metallic,
        threshold=mm.get("threshold", 0.45),
        softness=mm.get("softness", 0.12),
        save_backup=config.get("saveBackups", True),
    )
    status["ao_built"] = build_ao_from_albedo(
        albedo,
        ao,
        intensity=config.get("aoIntensity", 0.6),
        mode=config.get("aoMode", "tile"),
        save_backup=config.get("saveBackups", True),
    )
    status["packed"] = pack_metallic_smoothness(
        metallic, roughness, packed,
        save_backup=config.get("saveBackups", True),
    )
    return status


def main(argv):
    if len(argv) != 2:
        print("Usage: ThemePostProc.py <theme.json>", file=sys.stderr)
        return 2

    config_path = Path(argv[1])
    if not config_path.exists():
        print(f"config not found: {config_path}", file=sys.stderr)
        return 2

    with open(config_path) as f:
        cfg = json.load(f)

    theme_dir = Path(cfg["themeDir"])
    if not theme_dir.exists():
        print(f"theme dir not found: {theme_dir}", file=sys.stderr)
        return 2

    print(f"ThemePostProc: theme={cfg.get('themeName', '?')} dir={theme_dir}")
    results = []
    for surf in cfg.get("surfaces", []):
        results.append(process_surface(theme_dir, surf, cfg))
    for kind in cfg.get("kinds", []):
        results.append(process_surface(theme_dir, kind, cfg))

    # Summary.
    for r in results:
        flags = []
        if r["metallic_clean"]: flags.append("metallic")
        if r["ao_built"]: flags.append("ao")
        if r["packed"]: flags.append("metallicGloss")
        print(f"  {r['surface']:<14} → {', '.join(flags) if flags else 'no inputs (skipped)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
