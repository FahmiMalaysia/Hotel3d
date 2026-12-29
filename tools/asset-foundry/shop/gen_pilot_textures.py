#!/usr/bin/env python3
"""Reference-region textures for the four pilot assets.

Real image textures (not flat colours): moulded ABS grain, acrylic diffuser,
brushed aluminium badge, speaker-grille perforation. Written as PNG and then
compressed to JPEG by the Asset Foundry `MaterialRegistry` so the measured
payload stays inside the 600 KB per-asset budget.

Run: python3 tools/asset-foundry/shop/gen_pilot_textures.py
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "tools" / "asset-foundry" / "textures" / "pilot"
SIZE = 512
random.seed(7)


def _noise(img: Image.Image, amount: int = 12) -> Image.Image:
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            n = random.randint(-amount, amount)
            r, g, b = px[x, y][:3]
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)))
    return img


def abs_plastic(base=(246, 246, 243)) -> Image.Image:
    """Moulded ABS shell: fine grain + soft mould-flow shading."""
    img = Image.new("RGB", (SIZE, SIZE), base)
    d = ImageDraw.Draw(img)
    for i in range(0, SIZE, 32):
        shade = 2 - (i // 32) % 3
        d.rectangle([0, i, SIZE, i + 31], outline=(base[0] - shade, base[1] - shade, base[2] - shade))
    img = _noise(img, 6).filter(ImageFilter.GaussianBlur(0.6))
    d = ImageDraw.Draw(img)
    # parting line + ejector-pin shadows, as on a real injection-moulded part
    d.line([(0, SIZE // 2), (SIZE, SIZE // 2)], fill=(228, 228, 224), width=2)
    for cx, cy in [(96, 128), (416, 128), (96, 384), (416, 384)]:
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=(232, 232, 228), width=2)
    return img


def acrylic_diffuser() -> Image.Image:
    """Opal acrylic light diffuser: milky centre, brighter core, micro-speckle."""
    img = Image.new("RGB", (SIZE, SIZE), (250, 250, 246))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = (x - SIZE / 2) / (SIZE / 2), (y - SIZE / 2) / (SIZE / 2)
            r = math.hypot(dx, dy)
            core = max(0.0, 1.0 - r) ** 2
            v = 236 + 19 * core
            px[x, y] = (int(v), int(min(255, v + 1)), int(min(255, v - 6)))
    img = _noise(img, 3)
    d = ImageDraw.Draw(img)
    for i in range(72):
        x, y = random.randint(0, SIZE), random.randint(0, SIZE)
        d.ellipse([x, y, x + 3, y + 3], fill=(252, 252, 250))
    return img.filter(ImageFilter.GaussianBlur(0.4))


def brushed_alu() -> Image.Image:
    """Brushed aluminium badge strip."""
    img = Image.new("RGB", (SIZE, SIZE), (188, 192, 197))
    d = ImageDraw.Draw(img)
    for x in range(SIZE):
        v = 178 + int(16 * math.sin(x * 0.7) + random.randint(-5, 5))
        d.line([(x, 0), (x, SIZE)], fill=(v, v + 3, v + 7))
    return img.filter(ImageFilter.GaussianBlur(0.5))


def grille_perf() -> Image.Image:
    """Speaker / vent perforation mask for the smoke alarm and AC grille."""
    img = Image.new("RGB", (SIZE, SIZE), (240, 240, 236))
    d = ImageDraw.Draw(img)
    step = 18
    for y in range(step // 2, SIZE, step):
        for x in range(step // 2, SIZE, step):
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(198, 200, 198))
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(160, 163, 162))
    return img.filter(ImageFilter.GaussianBlur(0.6))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    made = {
        "abs_plastic_white.png": abs_plastic(),
        "acrylic_diffuser.png": acrylic_diffuser(),
        "brushed_alu.png": brushed_alu(),
        "grille_perf.png": grille_perf(),
    }
    for name, img in made.items():
        path = OUT / name
        img.save(path, format="PNG", optimize=True)
        print(f"{name:26} {img.width}x{img.height} {path.stat().st_size / 1024:.1f} KB (png source)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
