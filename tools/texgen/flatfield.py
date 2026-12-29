#!/usr/bin/env python3
"""Ratakan nada besar (flat-field) pada imej kayu sumber.

Imej jana AI untuk papan kayu selalunya ada variasi terang/gelap berskala besar
(seperti vignette). Bila imej itu dijadikan 5 papan berasingan, setiap papan
mendapat nada berbeza dan kaunter nampak seperti tampalan.

Skrip ini membahagi imej dengan versi kabur dirinya (gain = min/median kabur),
jadi:
  * corak grain (frekuensi tinggi) kekal 100% daripada imej asal — tiada corak
    yang dilukis oleh kod,
  * hanya kecerahan *purata* setiap kawasan diseimbangkan, seperti teknik
    flat-field dalam fotografi.

Guna: python3 tools/texgen/flatfield.py <imej> [<imej> ...] --also <salinan> ...
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def flatten(path: Path, clip: float = 0.18, radius: float = None) -> None:
    img = Image.open(path).convert("RGB")
    arr = np.asarray(img, dtype=np.float64) / 255.0
    if radius is None:
        # jejari kira-kira 1/8 lebar imej: cukup besar untuk tangkap variasi skala
        # besar, cukup kecil untuk tidak sentuh grain papan.
        radius = max(12.0, img.width / 8.0)
    low = np.asarray(img.filter(ImageFilter.GaussianBlur(radius)).convert("RGB"), dtype=np.float64) / 255.0
    lum = low @ np.array([0.2126, 0.7152, 0.0722])
    target = float(np.median(lum))
    gain = target / np.maximum(lum, 1e-4)
    gain = np.clip(gain, 1.0 - clip, 1.0 + clip)
    out = np.clip(arr * gain[..., None], 0.0, 1.0)
    Image.fromarray((out * 255.0 + 0.5).astype(np.uint8), "RGB").save(path, optimize=True)
    spread_before = float(np.percentile(lum, 90) / max(np.percentile(lum, 10), 1e-4))
    after = np.asarray(Image.open(path).convert("RGB").filter(ImageFilter.GaussianBlur(radius)), dtype=np.float64) / 255.0
    spread_after = float(np.percentile(after @ np.array([0.2126, 0.7152, 0.0722]), 90)
                         / max(np.percentile(after @ np.array([0.2126, 0.7152, 0.0722]), 10), 1e-4))
    print(f"{path.name}: spread p90/p10 {spread_before:.2f} → {spread_after:.2f}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+")
    ap.add_argument("--also", nargs="*", default=[], help="laluan tambahan yang disalin dari imej pertama")
    ap.add_argument("--clip", type=float, default=0.18)
    args = ap.parse_args()

    for item in args.images:
        flatten(Path(item), clip=args.clip)

    # salinan (contoh: tekstur foundry) mesti menerima imej yang SAMA supaya render
    # semakan dan permainan tidak menunjukkan kayu yang berbeza.
    for pair in args.also:
        src, dst = (p for p in pair.split(":"))
        img = Image.open(src).convert("RGB")
        if img.width != 512 or img.height != 512:
            img = img.resize((512, 512), Image.LANCZOS)
        img.save(dst, optimize=True)
        print(f"  salin {src} → {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
