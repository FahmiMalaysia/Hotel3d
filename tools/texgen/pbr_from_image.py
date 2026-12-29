#!/usr/bin/env python3
"""Tukar imej tekstur yang dijana (PNG) menjadi set PBR termampat yang **seamless**.

Rupa tekstur datang 100% daripada imej (`docs/catalogue/texgen-src/*.png`). Skrip ini
tidak mereka corak — ia hanya memproses imej supaya boleh diulang tanpa jahitan:

  1. PERMUKAAN BERGRID (jubin, papan, panel, blok): kesan garisan sambungan pada
     profil kecerahan, kemudian resample supaya garisan itu jatuh tepat pada k/ n.
     Selepas itu tepi kiri dan tepi kanan kedua-duanya di tengah-tengah garisan
     sambungan — jadi ulangan bersambung seperti mana-mana sambungan di dalam jubin.
  2. PERMUKAAN BERTABURAN (plaster, konkrit, kain): campuran half-shift dengan tetingkap
     kosinus. Content yang digeser separuh membawa sambungan yang betul merentas tepi,
     jadi nilai DAN kecerunan tepat berterusan.
  3. Normal & roughness diterbitkan daripada kecerahan imej (Sobel + heuristik
     roughness) — peta sokongan standard, bukan corak baharu.

Guna:
    python3 tools/texgen/pbr_from_image.py            # jana semua set
    python3 tools/texgen/pbr_from_image.py --check    # sahkan sahaja
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "docs" / "catalogue" / "texgen-src"
OUT = ROOT / "public" / "assets" / "textures" / "pbr"
PREVIEW = ROOT / "docs" / "catalogue" / "pbr-preview"

# nama: (sel_x, sel_y, tile_m, saiz, kekuatan_normal, roughness asas, netralkan_kroma)
#   sel = bilangan sel grid yang dijangka dalam imej (0 = tekstur bertaburan)
SURFACES: dict[str, dict] = {
    "lantai_bilik":       dict(cx=8, cy=8, tile=1.60, size=512, nmap=3.2, rough=0.52, neutral=False),
    "lantai_bilik_kotor": dict(cx=8, cy=8, tile=1.60, size=512, nmap=3.6, rough=0.62, neutral=False),
    "lantai_kosong":      dict(cx=0, cy=0, tile=1.20, size=512, nmap=2.6, rough=0.80, neutral=False),
    "lantai_lobi":        dict(cx=2, cy=2, tile=1.60, size=512, nmap=2.4, rough=0.30, neutral=False),
    "lantai_laluan":      dict(cx=4, cy=4, tile=1.20, size=512, nmap=2.8, rough=0.55, neutral=False),
    "dinding_bilik":      dict(cx=0, cy=0, tile=1.50, size=512, nmap=1.8, rough=0.88, neutral=True),
    "dinding_lobi":       dict(cx=2, cy=0, tile=1.80, size=512, nmap=2.6, rough=0.85, neutral=False),
    "dinding_laluan":     dict(cx=8, cy=8, tile=1.60, size=512, nmap=2.4, rough=0.86, neutral=False),
    "syiling_bilik":      dict(cx=0, cy=0, tile=2.00, size=512, nmap=1.6, rough=0.92, neutral=False),
    "syiling_lobi":       dict(cx=2, cy=2, tile=1.20, size=256, nmap=2.2, rough=0.88, neutral=False),
    # Laluan: panel akustik lebih kecil (grid 4x4) supaya jelas berbeza dari lobi (2x2)
    "syiling_laluan":     dict(cx=4, cy=4, tile=1.20, size=256, nmap=2.0, rough=0.90, neutral=False,
                               src="syiling_lobi", grade=(0.965, 0.978, 1.0), rep=(2, 2)),
    # Perabot: papan kayu kaunter resepsi. Grain lurus mendatar (imej sebenar, bukan kod),
    # jadi tiada garisan sendi dalam tekstur — sendi papan ialah GEOMETRI dalam model.
    "kayu_kaunter":       dict(cx=0, cy=0, tile=1.20, size=384, nmap=1.6, rough=0.42, neutral=False),
    # Panel hadapan kaunter: walnut gelap, grain menegak.
    "kayu_kaunter_panel": dict(cx=0, cy=0, tile=0.90, size=512, nmap=1.9, rough=0.38, neutral=False),
}

WORK = 768  # saiz kerja: cukup untuk kesan grid, kemudian turun ke 256/512


# ------------------------------------------------------------------ asas imej
def smooth(values: np.ndarray, window: int) -> np.ndarray:
    if window <= 1:
        return values
    k = np.ones(window) / window
    padded = np.concatenate([values[-window:], values, values[:window]])
    return np.convolve(padded, k, mode="same")[window:-window]


def sample_axis(img: np.ndarray, coords: np.ndarray, axis: int) -> np.ndarray:
    """Sampel linear (bilinear pada satu paksi) dengan bungkus. coords dalam piksel."""
    n = img.shape[axis]
    coords = np.mod(coords, n)
    i0 = np.floor(coords).astype(int) % n
    i1 = (i0 + 1) % n
    frac = coords - np.floor(coords)
    a = np.take(img, i0, axis=axis)
    b = np.take(img, i1, axis=axis)
    if axis == 0:
        frac = frac[:, None, None] if img.ndim == 3 else frac[:, None]
    else:
        frac = frac[None, :, None] if img.ndim == 3 else frac[None, :]
    return a * (1.0 - frac) + b * frac


def snap_boundaries(img: np.ndarray, axis: int, cells: int) -> list[float]:
    """Kedudukan garis sambungan yang dijangka, digeser ke piksel tergelap berdekatan."""
    # profil purata merentas paksi yang satu lagi (dan merentas saluran warna)
    other = 1 - axis
    profile = img.mean(axis=(other, 2)) if img.ndim == 3 else img.mean(axis=other)
    n = profile.shape[0]
    cell = n / cells
    profile = smooth(profile, max(3, int(cell / 6)))
    positions: list[float] = []
    for k in range(cells):
        nominal = k * cell
        lo = int(round(nominal - cell * 0.35))
        hi = int(round(nominal + cell * 0.35))
        idx = np.arange(lo, hi)
        # minimum tempatan dalam tetingkap (bungkus)
        values = profile[idx % n]
        best = idx[int(np.argmin(values))]
        positions.append(float(best % n))
    positions.sort()
    return positions


def remap_to_grid(img: np.ndarray, axis: int, cells: int) -> np.ndarray:
    """Resample supaya garis sambungan yang dikesan jatuh tepat pada k/n."""
    n = img.shape[axis]
    boundaries = snap_boundaries(img, axis, cells)
    src = np.array(boundaries + [boundaries[0] + n], dtype=np.float64)
    # pastikan monotone (kalau dua garis tercantum, tambah sedikit)
    for i in range(1, len(src)):
        if src[i] <= src[i - 1] + 1.0:
            src[i] = src[i - 1] + 1.0
    dst = np.linspace(src[0], src[0] + n, cells + 1)
    xs = np.linspace(src[0], src[0] + n, n, endpoint=False)
    coords = np.interp(xs, dst, src)
    return sample_axis(img, coords, axis)


def half_shift_blend(img: np.ndarray, axis: int, feather: int) -> np.ndarray:
    """Campuran half-shift: tepat berterusan pada tepi (nilai + kecerunan)."""
    n = img.shape[axis]
    if feather <= 1:
        return img
    idx = np.arange(n)
    t = np.clip(np.minimum(idx, n - 1 - idx) / feather, 0.0, 1.0)
    w = 0.5 - 0.5 * np.cos(np.pi * t)  # 0 di tepi -> 1 di dalam
    shape = [1] * img.ndim
    shape[axis] = n
    w = w.reshape(shape)
    rolled = np.roll(img, n // 2, axis=axis)
    return img * w + rolled * (1.0 - w)


def box_blur(img: np.ndarray, radius: int) -> np.ndarray:
    if radius < 1:
        return img
    out = img
    for axis in (0, 1):
        acc = np.zeros_like(out)
        count = 0
        for shift in range(-radius, radius + 1):
            acc += np.roll(out, shift, axis=axis)
            count += 1
        out = acc / count
    return out


# ------------------------------------------------------------------ peta PBR
def normal_map_from(lum: np.ndarray, strength: float) -> np.ndarray:
    height = box_blur(lum, 1)
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dx * strength * 8.0
    ny = -dy * strength * 8.0
    nz = np.ones_like(nx)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    norm = np.stack([nx / length, ny / length, nz / length], axis=-1)
    return norm * 0.5 + 0.5


def roughness_from(lum: np.ndarray, base: float) -> np.ndarray:
    detail = box_blur(lum, 2)
    rough = base + 0.34 * (1.0 - detail) + 0.10 * (1.0 - lum)
    return np.clip(rough, 0.12, 0.99)


def seam_report(array: np.ndarray, cells_x: int = 0, cells_y: int = 0) -> dict:
    """Ukur jahitan dengan betul, ikut struktur tekstur.

    Untuk permukaan BERGRID, jahitan yang betul jatuh pada garis grout — jadi lompatan
    di tepi mesti dibandingkan dengan lompatan di garis grout DALAM tekstur, bukan dengan
    piksel biasa. Nisbah ~1.0 bermakna tepi itu sama seperti sambungan jubin biasa.
    Untuk permukaan bertaburan, bandingkan dengan p95 lompatan tempatan.
    """
    a = array.astype(np.float64)
    if a.ndim == 3:
        a = a.mean(axis=2)
    h, w = a.shape
    reports: dict[str, float] = {}
    for axis, label, cells, n in ((1, "x", cells_x, w), (0, "y", cells_y, h)):
        wrap = np.abs(np.take(a, [0], axis=axis) - np.take(a, [-1], axis=axis)).mean()
        if cells > 1:
            jumps = []
            for k in range(1, cells):
                edge = int(round(k * n / cells)) % n
                prev = (edge - 1) % n
                jumps.append(
                    np.abs(np.take(a, [edge], axis=axis) - np.take(a, [prev], axis=axis)).mean()
                )
            reference = float(np.mean(jumps))
        else:
            reference = float(np.percentile(np.abs(np.diff(a, axis=axis)), 95))
        # peta yang hampir rata (roughness plaster) ada rujukan ~0: guna lantai mutlak
        # 4/255 supaya nisbah tidak meletup hanya kerana penyebutnya kecil.
        reference = max(reference, 4.0 / 255.0)
        reports[label] = round(float(wrap / max(reference, 1e-6)), 3)
    reports["edge_jump"] = round(
        float(np.abs(a[0, :] - a[-1, :]).mean() + np.abs(a[:, 0] - a[:, -1]).mean()), 4
    )
    return reports


# ------------------------------------------------------------------ proses
def build(name: str, cfg: dict, check_only: bool) -> dict | None:
    src_path = SRC / f"{cfg.get('src', name)}.png"
    if not src_path.exists():
        print(f"  ! {name}: imej sumber tiada ({src_path.relative_to(ROOT)})", file=sys.stderr)
        return None

    img = Image.open(src_path).convert("RGB").resize((WORK, WORK), Image.LANCZOS)
    rgb = np.asarray(img, dtype=np.float64) / 255.0

    cx, cy = cfg["cx"], cfg["cy"]
    # grid rujukan untuk ukuran jahitan (grid sebenar imej sumber)
    rx, ry = cfg.get("rep", (cx, cy))
    # Campuran half-shift pada kedua-dua paksi. Grid dalam imej ini semuanya ada
    # bilangan sel GENAP (8 papan, 4 jubin, 2 panel, 8 baris blok), jadi geseran
    # separuh imej jatuh tepat pada satu sel penuh — garis grout bertemu garis grout,
    # bukan grout bertemu batu. Sebab itu campuran ini tidak "membayang".
    feather = max(8, WORK // 8)
    rgb = half_shift_blend(rgb, 1, feather)
    rgb = half_shift_blend(rgb, 0, feather)

    grade = cfg.get("grade")
    if grade:
        rgb = rgb * np.array(grade, dtype=np.float64)

    # albedo akhir
    size = cfg["size"]
    out_img = Image.fromarray(np.clip(rgb, 0, 1).__mul__(255).astype(np.uint8), "RGB").resize(
        (size, size), Image.LANCZOS
    )
    albedo = np.asarray(out_img, dtype=np.float64) / 255.0

    if cfg["neutral"]:
        # Dinding bilik: buang warna supaya hex cat bilik jadi warna dominan.
        lum = albedo @ np.array([0.2126, 0.7152, 0.0722])
        lum = lum / max(lum.mean(), 1e-6) * 0.955
        albedo = np.repeat(np.clip(lum, 0, 1)[..., None], 3, axis=2)

    lum = albedo @ np.array([0.2126, 0.7152, 0.0722])
    normal = normal_map_from(lum, cfg["nmap"])
    rough = roughness_from(lum, cfg["rough"])

    OUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    entry = {
        "name": name,
        "size": size,
        "tile_m": cfg["tile"],
        "source": str(src_path.relative_to(ROOT)),
        "neutral": bool(cfg["neutral"]),
        "grid": {"x": rx, "y": ry},
        "files": {},
    }

    maps = {
        "diff": (albedo, 76),
        "nor_gl": (normal, 84),
    }
    if not name.startswith("syiling"):
        maps["rough"] = (np.repeat(rough[..., None], 3, axis=2), 78)

    for suffix, (array, quality) in maps.items():
        path = OUT / f"{name}_{suffix}.webp"
        if not check_only:
            Image.fromarray(np.clip(array, 0, 1).__mul__(255).astype(np.uint8), "RGB").save(
                path, "WEBP", quality=quality, method=6
            )
        entry["files"][suffix] = {
            "kb": round(path.stat().st_size / 1024, 1) if path.exists() else None,
            "seam": seam_report(array, rx, ry),
        }

    # pratonton 3x3 albedo — di sinilah jahitan akan nampak
    tiles = np.tile(albedo, (3, 3, 1))
    preview = Image.fromarray(np.clip(tiles, 0, 1).__mul__(255).astype(np.uint8), "RGB")
    preview.thumbnail((720, 720), Image.LANCZOS)
    if not check_only:
        preview.save(PREVIEW / f"{name}.png")
    entry["tile_preview"] = str((PREVIEW / f"{name}.png").relative_to(ROOT))
    return entry


def verify_shipped() -> int:
    """Sahkan WebP yang dihantar: wujud, WebP sah, saiz, dan seam ikut struktur."""
    index_path = OUT / "index.json"
    if not index_path.exists():
        print("index.json tiada", file=sys.stderr)
        return 1
    index = json.loads(index_path.read_text())
    problems = 0
    for entry in index["sets"]:
        cx, cy = entry["grid"]["x"], entry["grid"]["y"]
        for suffix, info in entry["files"].items():
            path = OUT / f"{entry['name']}_{suffix}.webp"
            if not path.exists():
                print(f"  ! {path.name} tiada", file=sys.stderr)
                problems += 1
                continue
            if path.read_bytes()[:4] != b"RIFF":
                print(f"  ! {path.name} bukan WebP", file=sys.stderr)
                problems += 1
                continue
            kb = path.stat().st_size / 1024
            if kb > 600:
                print(f"  ! {path.name} {kb:.0f} KB > 600 KB", file=sys.stderr)
                problems += 1
            array = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) / 255.0
            seams = seam_report(array, cx, cy)
            worst = max(seams["x"], seams["y"])
            if worst > 1.6:
                print(f"  ! {path.name} seam {worst:.2f} > 1.6", file=sys.stderr)
                problems += 1
    total = sum(
        (OUT / f"{e['name']}_{sfx}.webp").stat().st_size
        for e in index["sets"]
        for sfx in e["files"]
        if (OUT / f"{e['name']}_{sfx}.webp").exists()
    ) / 1024
    print(f"semak {len(index['sets'])} set, {total:.1f} KB: {'OK' if problems == 0 else f'{problems} masalah'}")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="sahkan fail yang dihantar (tiada imej sumber diperlukan)")
    args = parser.parse_args()

    if args.check:
        return verify_shipped()

    report = []
    warnings = 0
    for name, cfg in SURFACES.items():
        entry = build(name, cfg, args.check)
        if entry is None:
            warnings += 1
            continue
        report.append(entry)
        total = sum(f["kb"] or 0 for f in entry["files"].values())
        worst = max(max(f["seam"]["x"], f["seam"]["y"]) for f in entry["files"].values())
        jump = max(f["seam"]["edge_jump"] for f in entry["files"].values())
        flag = ""
        if worst > 1.6:
            flag = "  <-- SEMAK"
            warnings += 1
        print(
            f"{name:20} {entry['size']}²  {entry['tile_m']:4.2f} m  grid {cfg['cx']}x{cfg['cy']}  "
            f"{total:7.1f} KB  seam x/y {worst:.2f}  edge {jump:.3f}{flag}"
        )

    grand = sum(sum(f["kb"] or 0 for f in e["files"].values()) for e in report)
    print(f"\nJumlah {len(report)} set: {grand:.1f} KB")
    if not args.check and report:
        index = {
            "generated": "tools/texgen/pbr_from_image.py",
            "base": "/assets/textures/pbr/",
            "total_kb": round(grand, 1),
            "sets": report,
        }
        (OUT / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    return 1 if warnings and not args.check else 0


if __name__ == "__main__":
    raise SystemExit(main())
