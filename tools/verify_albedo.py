#!/usr/bin/env python3
"""verify_albedo.py — UV-baked albedo verification gate for make-game Loop 4.

Usage:
    python ~/.claude/tools/verify_albedo.py <albedo.png> <uv_combined_ref.png>

Exit codes:
    0 — PASS (island count matches within tolerance)
    1 — FAIL (island count mismatch or one of the inputs missing)
    2 — usage error

The script's job is structural: count the visible "islands" in both images and compare. Replaces
the failure mode of the lead vibe-check approving an albedo whose UV layout has silently collapsed.

The check is intentionally simple — it does NOT have to be perfect. It has to catch:
  - "all islands merged into one blob" (the canonical failure)
  - "islands present but mostly the same flat color" (low per-island variance)
  - "wildly different island count from the reference"

Method:
  - UV ref: PNG with transparent background + opaque island shapes. Count connected components
    on the alpha channel (or on a thresholded luminance channel if no alpha).
  - Albedo: same canvas size, no alpha (filled). Run k-means on a downscaled version to find
    distinct color regions, then connected-component on the quantized image. Count components.

Tolerance: PASS if |albedo_islands - uv_islands| <= max(2, uv_islands * 0.15). Brick breaker
sessions had island counts ranging 4-22; the absolute floor of 2 catches the "off by 1-2 small
islands" noise; the 15% relative floor catches "halved the count" failures.

Dependencies: Pillow (PIL), numpy, scipy. If scipy is missing, falls back to a slower pure-PIL
connected-component implementation.
"""

import sys
import os
from pathlib import Path

try:
    from PIL import Image
    import numpy as np
except ImportError as e:
    print(f"FAIL: missing dependency — {e}. Install with: pip install Pillow numpy", file=sys.stderr)
    sys.exit(2)

try:
    from scipy.ndimage import label as scipy_label
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False


def _label_components(mask: np.ndarray) -> int:
    """Count connected components in a 2D boolean mask. Uses scipy if available, else BFS."""
    if HAS_SCIPY:
        _, n = scipy_label(mask)
        return int(n)
    # Fallback: iterative BFS flood-fill. Slow on 1024² but correct.
    visited = np.zeros_like(mask, dtype=bool)
    h, w = mask.shape
    count = 0
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not visited[y, x]:
                count += 1
                stack = [(y, x)]
                while stack:
                    cy, cx = stack.pop()
                    if cy < 0 or cy >= h or cx < 0 or cx >= w:
                        continue
                    if visited[cy, cx] or not mask[cy, cx]:
                        continue
                    visited[cy, cx] = True
                    stack.extend(((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)))
    return count


def count_uv_islands(uv_path: Path, downscale: int = 4) -> int:
    """Count UV islands from a reference PNG. Expects transparent background + opaque islands.
    If no alpha, threshold the luminance instead.
    """
    img = Image.open(uv_path)
    # Downscale to speed up component-labeling without losing island topology.
    target = (img.width // downscale, img.height // downscale)
    img = img.resize(target, Image.NEAREST)

    if img.mode == "RGBA":
        arr = np.array(img)
        mask = arr[..., 3] > 32  # alpha > ~12% = opaque
    else:
        gray = img.convert("L")
        arr = np.array(gray)
        # Background is usually black or white in non-alpha UV refs.
        # Decide by sampling the corners.
        corner_avg = (int(arr[0, 0]) + int(arr[0, -1]) + int(arr[-1, 0]) + int(arr[-1, -1])) / 4
        if corner_avg > 128:
            mask = arr < 200  # background is light, islands are dark
        else:
            mask = arr > 50   # background is dark, islands are light
    return _label_components(mask)


def count_albedo_regions(alb_path: Path, downscale: int = 4, n_colors: int = 12) -> int:
    """Count distinct color regions in an albedo. Quantize colors via simple histogram, then
    count connected components per quantized color, sum them.

    This is an approximation — multiple islands sharing the same color get counted as one
    component if they touch, but typically they don't (islands have UV-space gaps).
    """
    img = Image.open(alb_path).convert("RGB")
    target = (img.width // downscale, img.height // downscale)
    img = img.resize(target, Image.NEAREST)
    # Reduce to a palette of n_colors.
    quant = img.quantize(colors=n_colors)
    arr = np.array(quant)
    # Sum components across each color index.
    total = 0
    for idx in range(n_colors):
        mask = (arr == idx)
        # Ignore the most-populated color (the background "fill")
        if mask.sum() > (arr.size * 0.4):
            continue
        total += _label_components(mask)
    return total


def main(argv: list) -> int:
    if len(argv) != 3:
        print("Usage: verify_albedo.py <albedo.png> <uv_combined_ref.png>", file=sys.stderr)
        return 2

    alb_path = Path(argv[1])
    uv_path = Path(argv[2])

    if not alb_path.exists():
        print(f"FAIL: albedo not found at {alb_path}", file=sys.stderr)
        return 1
    if not uv_path.exists():
        print(f"FAIL: UV reference not found at {uv_path}", file=sys.stderr)
        return 1

    try:
        uv_n = count_uv_islands(uv_path)
        alb_n = count_albedo_regions(alb_path)
    except Exception as e:
        print(f"FAIL: error analyzing images — {e}", file=sys.stderr)
        return 1

    tolerance = max(2, int(uv_n * 0.15))
    diff = abs(alb_n - uv_n)

    if diff <= tolerance:
        print(f"PASS: albedo regions={alb_n} vs UV islands={uv_n} (diff={diff}, tolerance={tolerance})")
        return 0

    print(
        f"FAIL: albedo regions={alb_n} vs UV islands={uv_n} (diff={diff}, tolerance={tolerance}). "
        f"Re-gen with stricter prompt or different ref order.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
