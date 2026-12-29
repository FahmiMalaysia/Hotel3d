"""Derive the final room-furniture albedo maps from the AI-generated source scans.

The AI scans are 1536x1024 and carry far more weave/speckle frequency than a 512 px
game texture can resolve, so a naive downscale turns linen into static and walnut into
mush. This script crops a representative patch and rescales it so the material's
structure (weave cells, grain lines, brush marks) is still readable at game texture size,
and lifts the walnut exposure to the satin mid-brown the reference sheet shows.

Sources stay untouched under `textures/room/*.png`; derived maps are `*_satin.png` /
`*_weave.png` / `*_fine.png` and are the files referenced by `models/*.py`.

Run:  python3 tools/asset-foundry/textures/room/prepare_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance

HERE = Path(__file__).resolve().parent


def derive(src: str, dst: str, crop: tuple[int, int], out_size: tuple[int, int],
           brightness: float = 1.0, contrast: float = 1.0, saturation: float = 1.0) -> dict:
    img = Image.open(HERE / src).convert("RGB")
    w, h = img.size
    cw = min(crop[0], w)
    ch = min(crop[1], h)
    left = (w - cw) // 2
    top = (h - ch) // 2
    img = img.crop((left, top, left + cw, top + ch))
    img = img.resize(out_size, Image.LANCZOS)
    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)
    if saturation != 1.0:
        img = ImageEnhance.Color(img).enhance(saturation)
    img.save(HERE / dst)
    arr = np.asarray(img).astype(float)
    return {"file": dst, "size": img.size, "mean": arr.mean(axis=(0, 1)).round(1).tolist()}


def main() -> None:
    jobs = [
        # walnut: long horizontal grain, lifted to satin mid-brown
        dict(src="walnut_grain.png", dst="walnut_satin.png", crop=(1100, 460), out_size=(512, 214),
             brightness=1.42, contrast=1.04, saturation=1.05),
        # linen: small patch so the basket weave stays legible at 512 px
        dict(src="linen_taupe.png", dst="linen_weave.png", crop=(420, 420), out_size=(512, 512),
             brightness=1.06, contrast=0.96),
        # brass: fine brush marks
        dict(src="brass_brushed.png", dst="brass_satin.png", crop=(420, 420), out_size=(256, 256),
             brightness=1.02, contrast=1.02),
        # chrome / stainless: fine vertical polish
        dict(src="chrome_brushed.png", dst="chrome_satin.png", crop=(420, 420), out_size=(256, 256),
             brightness=1.05, contrast=0.98),
        # quartz: fine mineral speckle
        dict(src="quartz_white.png", dst="quartz_fine.png", crop=(760, 760), out_size=(512, 512),
             brightness=1.02, contrast=1.0),
    ]
    # oak veneer for the shelf boards / desk top: warm, fine horizontal grain
    jobs.append(dict(src="oak_veneer_src.png", dst="oak_veneer.png", crop=(900, 700),
                     out_size=(384, 384), brightness=1.0, contrast=1.0, saturation=1.0))
    # framed-art print: keep the whole landscape, it is looked at square-on
    jobs.append(dict(src="art_landscape_src.png", dst="art_landscape.png", crop=(1400, 980),
                     out_size=(384, 269), brightness=1.02, contrast=1.0, saturation=1.02))
    for job in jobs:
        print(derive(**job))

    # vertical-grain walnut for cabinet/drawer faces: dedicated vertical straight-grain scan
    # (rotating the horizontal map left visible seams / figure patches at 512 px)
    print(derive(src="walnut_vertical_src.png", dst="walnut_satin_vertical.png",
                 crop=(460, 700), out_size=(256, 512), brightness=1.36, contrast=1.03,
                 saturation=1.04))


if __name__ == "__main__":
    main()
