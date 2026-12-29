#!/usr/bin/env python3
"""Render bilik maya daripada set tekstur PBR sebenar — bukti jubin & jahitan.

Ini **bukan** tangkapan skrin enjin (sandbox tiada GPU/browser). Ia penyurih sinar
satah yang membaca fail WebP yang sama, memetakan UV dengan formula yang sama
seperti `applyWorldSpaceUV` (u = x / tile_m, v = −z / tile_m), dan menyinari
permukaan dengan anggaran lampu enjin (hemisphere + directional + persekitaran).
Tujuannya dua:
  1. Tunjukkan corak berulang pada skala sebenar (1 ulangan = tile_m meter) —
     kalau ada jahitan, ia akan muncul di sini.
  2. Tunjukkan relief: normal map + roughness digunakan, bukan albedo rata.

Guna:
    python3 tools/texgen/scene_preview.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PBR = ROOT / "public" / "assets" / "textures" / "pbr"
OUT = ROOT / "docs" / "catalogue" / "pbr-rooms"

W, H = 900, 520
SS = 2  # supersample: anggaran kasar mipmap (enjin sebenar lebih licin)
FOV = 62.0


def load(name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    def img(suffix: str) -> np.ndarray:
        arr = np.asarray(Image.open(PBR / f"{name}_{suffix}.webp").convert("RGB"), dtype=np.float64) / 255.0
        return arr

    albedo = img("diff") ** 2.2  # sRGB -> linear
    normal = img("nor_gl") * 2.0 - 1.0
    normal /= np.maximum(1e-6, np.linalg.norm(normal, axis=2, keepdims=True))
    rough = None
    if (PBR / f"{name}_rough.webp").exists():
        rough = np.asarray(Image.open(PBR / f"{name}_rough.webp").convert("L"), dtype=np.float64) / 255.0
    return albedo, normal, rough


def sample(tex: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Bilinear dengan bungkus (persis seperti GL_REPEAT + LINEAR)."""
    h, w = tex.shape[:2]
    x = (u % 1.0) * w - 0.5
    y = (v % 1.0) * h - 0.5
    x0 = np.floor(x).astype(int)
    y0 = np.floor(y).astype(int)
    fx = (x - x0)[..., None]
    fy = (y - y0)[..., None]
    x0 %= w
    y0 %= h
    x1 = (x0 + 1) % w
    y1 = (y0 + 1) % h
    if tex.ndim == 2:
        fx = fx[..., 0]
        fy = fy[..., 0]
        a = tex[y0, x0]
        b = tex[y0, x1]
        c = tex[y1, x0]
        d = tex[y1, x1]
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
    a = tex[y0, x0]
    b = tex[y0, x1]
    c = tex[y1, x0]
    d = tex[y1, x1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _srgb_to_linear(value: int) -> np.ndarray:
    c = np.array([(value >> 16) & 255, (value >> 8) & 255, value & 255], dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# Palet ini mesti sama dengan src/game/goldenHour.ts (disemak oleh npm run test:lighting).
PALETTE_DAY = dict(
    sun=_srgb_to_linear(0xfff1dd), sun_i=1.2, sun_pos=(-6.0, 12.0, 8.0),
    hemi_sky=_srgb_to_linear(0xfff4e6), hemi_ground=_srgb_to_linear(0x5a4a3a), hemi_i=0.6,
    ambient=0.13, ambient_up=0.12, exposure=1.0, grade=False,
    lamp=_srgb_to_linear(0xfff2c8), sun_wash=_srgb_to_linear(0xfff2c8),
)
PALETTE_GOLDEN = dict(
    sun=_srgb_to_linear(0xffb070), sun_i=1.8, sun_pos=(-17.0, 4.5, 15.0),
    hemi_sky=_srgb_to_linear(0xffd6a3), hemi_ground=_srgb_to_linear(0x241811), hemi_i=0.50,
    ambient=0.07, ambient_up=0.07, exposure=0.9, grade=True,
    lamp=_srgb_to_linear(0xffc271), sun_wash=_srgb_to_linear(0xffd9a0),
)

# Kolam cahaya palsu (sama seperti HotelEngine.buildGoldenFakes) + limpahan pintu masuk.
FAKE_POOLS = [(-5.2, 3.0, 2.4), (-2.2, 8.8, 2.2), (-6.8, -4.8, 2.0),
              (2.2, -4.8, 2.0), (2.5, 4.9, 1.8), (4.5, 9.8, 2.0)]
SUN_WASH = (-7.2, 12.0, 3.8, 6.5)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def golden_grade(c: np.ndarray) -> np.ndarray:
    """Sama seperti GRADE_GLSL dalam src/game/goldenHour.ts (ruang sRGB)."""
    l = np.sum(c * np.array([0.2126, 0.7152, 0.0722]), axis=2, keepdims=True)
    c = np.clip((c - 0.5) * 1.18 + 0.5, 0.0, 1.0) * 0.95 + 0.018
    warm = np.array([1.10, 0.985, 0.82])
    cool = np.array([0.93, 0.955, 1.03])
    c = c * (cool + (warm - cool) * smoothstep(0.05, 0.62, l))
    l2 = np.sum(c * np.array([0.2126, 0.7152, 0.0722]), axis=2, keepdims=True)
    c = l2 + (c - l2) * (0.78 + 0.22 * smoothstep(0.0, 0.42, l2))
    return np.clip(c, 0.0, 1.0)


def aces(x: np.ndarray) -> np.ndarray:
    a, b, c, d, e = 0.59719, 0.07600, 0.02840, 0.43251, 0.01410
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)


def shade(
    albedo: np.ndarray,
    normal_ts: np.ndarray,
    rough: np.ndarray | None,
    tangent: np.ndarray,
    bitangent: np.ndarray,
    normal_world: np.ndarray,
    mask: np.ndarray,
    is_ceiling: bool = False,
    palette: dict = PALETTE_DAY,
) -> np.ndarray:
    # normal map (ruang tangen) -> ruang dunia
    n = (
        normal_ts[..., 0:1] * tangent
        + normal_ts[..., 1:2] * bitangent
        + normal_ts[..., 2:3] * normal_world
    )
    n /= np.maximum(1e-6, np.linalg.norm(n, axis=2, keepdims=True))

    sky = palette["hemi_sky"] * palette["hemi_i"]
    ground = palette["hemi_ground"] * palette["hemi_i"]
    up = np.clip(0.5 + 0.5 * n[..., 1:2], 0.0, 1.0)
    hemi = ground + (sky - ground) * up

    light_dir = np.array(palette["sun_pos"], dtype=np.float64) * -1.0
    light_dir /= np.linalg.norm(light_dir)
    light_color = palette["sun"] * palette["sun_i"]
    ndotl = np.clip(np.sum(n * light_dir, axis=2, keepdims=True), 0.0, 1.0)

    r = np.ones_like(ndotl) * 0.85 if rough is None else rough[..., None]
    # GGX ringkas untuk kilau lampu arah
    view = np.array([0.0, 0.0, -1.0])
    half = light_dir + view
    half /= np.linalg.norm(half)
    ndoth = np.clip(np.sum(n * half, axis=2, keepdims=True), 0.0, 1.0)
    alpha = np.maximum(r * r, 0.02)
    spec = (alpha**2 / np.maximum(np.pi * ((ndoth**2) * (alpha**2 - 1.0) + 1.0) ** 2, 1e-5)) * 0.25

    # persekitaran: anggaran RoomEnvironment (tulen lembut) + kilauan persekitaran
    ambient = palette["ambient"] + palette["ambient_up"] * up
    env = 0.05 * (1.0 - r) ** 3

    color = albedo * (hemi / np.pi * 0.9 + light_color * ndotl / np.pi * 1.15 + ambient)
    # siling ada emissive 0x2b2620 dalam enjin (diterangi dari bawah oleh lekapan lampu)
    if is_ceiling:
        color = color + np.array([0.0268, 0.0202, 0.0141])
    color = color + spec * light_color * ndotl * 0.6 + env
    color = aces(color * palette["exposure"])
    return np.where(mask[..., None], color, 0.0)


def render(floor_name: str, wall_name: str, ceil_name: str, out_file: Path, label: str,
           palette: dict = PALETTE_DAY, fake_lights: bool = False, sun_wash: bool = False) -> None:
    idx = json.loads((PBR / "index.json").read_text())
    tiles = {s["name"]: s["tile_m"] for s in idx["sets"]}
    fl = load(floor_name)
    wl = load(wall_name)
    cl = load(ceil_name)

    # kamera: mata 1.62 m di tengah bilik, pandang sedikit ke bawah dan ke dinding
    eye = np.array([0.0, 1.62, -2.6])
    yaw = np.deg2rad(6.0)
    pitch = np.deg2rad(-9.0)
    forward = np.array([np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch)])
    forward /= np.linalg.norm(forward)
    right = np.cross(np.array([0.0, 1.0, 0.0]), forward)
    right /= np.linalg.norm(right)
    up = np.cross(forward, right)

    w, h = W * SS, H * SS
    aspect = W / H
    tan_half = np.tan(np.deg2rad(FOV) / 2.0)
    xs = (np.arange(w) + 0.5) / w * 2.0 - 1.0
    ys = 1.0 - (np.arange(h) + 0.5) / h * 2.0
    px, py = np.meshgrid(xs * tan_half * aspect, ys * tan_half)
    direction = forward[None, None, :] + px[..., None] * right[None, None, :] + py[..., None] * up[None, None, :]
    direction /= np.linalg.norm(direction, axis=2, keepdims=True)

    o = np.broadcast_to(eye, direction.shape)
    huge = np.full((h, w), np.inf)
    best_t = huge.copy()
    color = np.zeros((h, w, 3))
    floor_mask = np.zeros((h, w))

    rects = [
        # (titik, normal, nama set)
        (np.array([0.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0]), floor_name, fl),
        (np.array([0.0, 0.0, 4.2]), np.array([0.0, 0.0, -1.0]), wall_name, wl),
        (np.array([0.0, 3.05, 0.0]), np.array([0.0, -1.0, 0.0]), ceil_name, cl),
        (np.array([-3.1, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]), wall_name, wl),
        (np.array([3.1, 0.0, 0.0]), np.array([-1.0, 0.0, 0.0]), wall_name, wl),
    ]

    for point, nrm, name, tex in rects:
        denom = np.sum(direction * nrm, axis=2)
        t = np.sum((point - o) * nrm, axis=2) / np.where(np.abs(denom) < 1e-6, np.nan, denom)
        hit = o + direction * t[..., None]
        # epsilon: titik hit tepat pada sempadan (4.2 + 1e-16) tidak boleh tercicir
        eps = 1e-3
        inside = (
            np.isfinite(t)
            & (t > 0.05)
            & (np.abs(hit[..., 0]) <= 3.1 + eps)
            & (hit[..., 1] >= -eps)
            & (hit[..., 1] <= 3.05 + eps)
            & (np.abs(hit[..., 2]) <= 4.2 + eps)
        )
        mask = inside & (t < best_t)
        if not np.any(mask):
            continue
        best_t = np.where(mask, t, best_t)

        tile = tiles[name]
        x = hit[..., 0]
        y = hit[..., 1]
        z = hit[..., 2]
        if abs(nrm[1]) > 0.5:  # lantai / siling
            u = x / tile
            v = (-z if nrm[1] > 0 else z) / tile
            tangent = np.broadcast_to(np.array([1.0, 0.0, 0.0]), (h, w, 3))
            bitangent = np.broadcast_to(np.array([0.0, 0.0, 1.0]), (h, w, 3))
        else:  # dinding
            sign = 1.0 if nrm[2] > 0 else -1.0
            if abs(nrm[2]) > 0.5:
                u = sign * x / tile
                v = y / tile
                tangent = np.broadcast_to(np.array([sign, 0.0, 0.0]), (h, w, 3))
                bitangent = np.broadcast_to(np.array([0.0, 1.0, 0.0]), (h, w, 3))
            else:
                u = -sign * z / tile
                v = y / tile
                tangent = np.broadcast_to(np.array([0.0, 0.0, -sign]), (h, w, 3))
                bitangent = np.broadcast_to(np.array([0.0, 1.0, 0.0]), (h, w, 3))

        if abs(nrm[1]) > 0.5 and nrm[1] > 0:
            floor_mask = np.where(mask, 1.0, floor_mask)
        albedo, normal, rough = tex
        lit = shade(
            sample(albedo, u, v),
            sample(normal, u, v),
            None if rough is None else sample(rough, u, v),
            tangent,
            bitangent,
            np.broadcast_to(nrm, (h, w, 3)),
            mask,
            is_ceiling=bool(nrm[1] < -0.5),
            palette=palette,
        )
        color = np.where(mask[..., None], lit, color)

    # langit/horizon di luar bilik (jarang kelihatan) — kelabu gelap neutral
    color = np.where(np.isinf(best_t)[..., None], 0.04, color)

    # Sumber cahaya PALSU (lukisan aditif, bukan lampu): kolam di lantai + limpahan pintu.
    if fake_lights:
        glow = np.zeros((h, w, 3))
        for px_, pz_, radius in FAKE_POOLS:
            dist = np.sqrt((hit[..., 0] - px_) ** 2 + (hit[..., 2] - pz_) ** 2)
            falloff = np.exp(-(dist / radius) ** 2) * np.where(floor_mask, 1.0, 0.0)
            glow += falloff[..., None] * palette["lamp"] * 0.30
        if sun_wash:  # hanya lobi ada pintu masuk kaca
            sx, sz, sw, sd = SUN_WASH
            wash = ((np.abs(hit[..., 0] - sx) < sw / 2) & (hit[..., 2] < sz) & (hit[..., 2] > sz - sd)
                    & (hit[..., 1] < 0.05))
            glow += wash[..., None] * palette["sun_wash"] * 0.22
        color = color + glow

    srgb = np.clip(color, 0.0, 1.0) ** (1 / 2.2)
    if palette["grade"]:
        srgb = golden_grade(srgb)
        # vignette CSS (radial-gradient) ditiru di sini
        vy, vx = np.mgrid[0:1:h * 1j, 0:1:w * 1j]
        rad = np.sqrt(((vx - 0.52) / 0.56) ** 2 + ((vy - 0.45) / 0.56) ** 2)
        shade_mask = 1.0 - 0.62 * smoothstep(0.55, 1.15, rad)
        srgb = srgb * shade_mask[..., None]
    if SS > 1:
        srgb = srgb.reshape(H, SS, W, SS, 3).mean(axis=(1, 3))
    image = Image.fromarray((srgb * 255).astype(np.uint8), "RGB")
    OUT.mkdir(parents=True, exist_ok=True)
    image.save(out_file)
    print(f"{label}: {out_file.relative_to(ROOT)}  ({out_file.stat().st_size / 1024:.0f} KB)")


def main() -> int:
    scenes = [
        ("lantai_bilik", "dinding_bilik", "syiling_bilik", "bilik", "Bilik (kayu + plaster)"),
        ("lantai_bilik_kotor", "dinding_bilik", "syiling_bilik", "bilik-kotor", "Bilik kotor"),
        ("lantai_lobi", "dinding_lobi", "syiling_lobi", "lobi", "Lobi (batu + panel)"),
        ("lantai_laluan", "dinding_laluan", "syiling_laluan", "laluan", "Laluan (jubin + blok)"),
    ]
    only_golden = "--golden-only" in sys.argv
    for floor, wall, ceil, name, label in scenes:
        if not only_golden:
            render(floor, wall, ceil, OUT / f"{name}.png", f"{label} — siang")
        render(floor, wall, ceil, OUT / f"{name}-golden.png", f"{label} — golden hour",
               palette=PALETTE_GOLDEN, fake_lights=True, sun_wash=(name == "lobi"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
