#!/usr/bin/env python3
"""Render GLB bertekstur pada CPU — semakan visual tanpa GPU/pelayar.

Sandbox ini tiada WebGL, jadi `docs/` tidak boleh bergantung pada tangkapan skrin.
Modul ini meraster GLB sebenar (trimesh) dengan:
  * albedo dari tekstur yang tertanam dalam GLB (bilinear, sRGB→linear),
  * pencahayaan lambert matahari rendah + ambien hemisfera + specular ringan
    untuk bahan logam,
  * lantai maya dengan grid halus dan bayang kontak lembut (bukan shadow map),
  * ton ACES + gamma, 2× supersample.

Ia untuk **semakan bentuk dan tekstur**, bukan pengganti enjin sebenar.

    python3 tools/preview/textured_render.py public/assets/models/kaunter.glb \\
        --out tools/asset-foundry/out/kaunter_resepsi/hero.png --view hero
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

NEAR = 0.05


# ------------------------------------------------------------------ scene → arrays
def load_glb(path: Path):
    scene = trimesh.load(str(path), force="scene")
    tris, norms, uvs, mats = [], [], [], []
    textures: list[np.ndarray] = []
    for name, geom in scene.geometry.items():
        mesh = geom if isinstance(geom, trimesh.Trimesh) else geom.dump(concatenate=True)
        if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces) == 0:
            continue
        v = np.asarray(mesh.vertices, dtype=np.float64)
        f = np.asarray(mesh.faces, dtype=np.int64)
        n = np.asarray(mesh.vertex_normals, dtype=np.float64)
        mat = getattr(mesh.visual, "material", None)
        uv = getattr(mesh.visual, "uv", None)
        if uv is None:
            uv = np.zeros((len(v), 2))
        uv = np.asarray(uv, dtype=np.float64)

        albedo = None
        rough = 0.5
        metal = 0.0
        base = np.array([0.72, 0.70, 0.68])
        if mat is not None:
            bcf = getattr(mat, "baseColorFactor", None)
            if bcf is not None:
                base = np.asarray(bcf[:3], dtype=np.float64) / 255.0
            rough = float(getattr(mat, "roughnessFactor", 0.5) or 0.5)
            metal = float(getattr(mat, "metallicFactor", 0.0) or 0.0)
            tex = getattr(mat, "baseColorTexture", None)
            if tex is not None:
                img = np.asarray(tex.convert("RGB"), dtype=np.float64) / 255.0
                textures.append(img)
                albedo = len(textures) - 1

        tris.append(v[f])
        norms.append(n[f])
        uvs.append(uv[f])
        count = len(f)
        mats.append(np.column_stack([
            np.full(count, albedo if albedo is not None else -1),
            np.full(count, rough),
            np.full(count, metal),
            np.tile(base, (count, 1)),
        ]))

    tri = np.concatenate(tris)
    nrm = np.concatenate(norms)
    uv = np.concatenate(uvs)
    mat = np.concatenate(mats)
    return tri, nrm, uv, mat, textures


# ------------------------------------------------------------------ kamera
def look_at(eye, target, up=(0, 1, 0)):
    eye = np.asarray(eye, dtype=np.float64)
    target = np.asarray(target, dtype=np.float64)
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, np.asarray(up, dtype=np.float64))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return eye, np.stack([r, u, -f])


def project(points, basis, eye, fov_deg, width, height):
    local = (points - eye) @ basis.T  # x right, y up, z = -forward (depth positive)
    depth = -local[..., 2]
    f = 1.0 / np.tan(np.radians(fov_deg) / 2.0)
    aspect = width / height
    x = local[..., 0] * f / aspect / np.maximum(depth, 1e-6)
    y = local[..., 1] * f / np.maximum(depth, 1e-6)
    sx = (x * 0.5 + 0.5) * width
    sy = (0.5 - y * 0.5) * height
    return sx, sy, depth


# ------------------------------------------------------------------ raster
def render(tri, nrm, uv, mat, textures, view, width, height, ss=2):
    W, H = width * ss, height * ss
    eye, target, fov = view["eye"], view["target"], view.get("fov", 42.0)
    eye, basis = look_at(eye, target, view.get("up", (0, 1, 0)))

    sx, sy, depth = project(tri.reshape(-1, 3), basis, eye, fov, W, H)
    sx = sx.reshape(-1, 3)
    sy = sy.reshape(-1, 3)
    depth = depth.reshape(-1, 3)

    colour_buf = np.zeros((H, W, 3))
    depth_buf = np.full((H, W), np.inf)

    # pencahayaan
    sun_dir = np.array(view.get("sun", (-0.55, 0.72, 0.42)), dtype=np.float64)
    sun_dir /= np.linalg.norm(sun_dir)
    sun_col = np.array(view.get("sun_color", (1.0, 0.94, 0.86)), dtype=np.float64) * float(view.get("sun_i", 1.35))
    sky_col = np.array(view.get("sky", (0.62, 0.66, 0.74)), dtype=np.float64) * float(view.get("sky_i", 0.55))
    gnd_col = np.array(view.get("ground", (0.30, 0.26, 0.22)), dtype=np.float64) * float(view.get("sky_i", 0.55))
    view_dir = -basis[2]

    for i in range(len(sx)):
        x0, x1, x2 = sx[i]
        y0, y1, y2 = sy[i]
        z0, z1, z2 = depth[i]
        minx = max(int(np.floor(min(x0, x1, x2))), 0)
        maxx = min(int(np.ceil(max(x0, x1, x2))) + 1, W)
        miny = max(int(np.floor(min(y0, y1, y2))), 0)
        maxy = min(int(np.ceil(max(y0, y1, y2))) + 1, H)
        if minx >= maxx or miny >= maxy or min(z0, z1, z2) <= NEAR:
            continue
        xs = np.arange(minx, maxx) + 0.5
        ys = np.arange(miny, maxy) + 0.5
        px, py = np.meshgrid(xs, ys)

        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9:
            continue
        b0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / area
        b1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / area
        b2 = 1.0 - b0 - b1
        inside = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6)
        if not inside.any():
            continue

        inv = b0 / z0 + b1 / z1 + b2 / z2
        px_depth = np.where(inv > 1e-9, 1.0 / np.maximum(inv, 1e-9), np.inf)
        sub = depth_buf[miny:maxy, minx:maxx]
        hitmask = inside & (px_depth < sub)
        if not hitmask.any():
            continue

        w0 = (b0 / z0) / np.maximum(inv, 1e-9)
        w1 = (b1 / z1) / np.maximum(inv, 1e-9)
        w2 = (b2 / z2) / np.maximum(inv, 1e-9)

        n = (nrm[i][0][None, None, :] * w0[..., None]
             + nrm[i][1][None, None, :] * w1[..., None]
             + nrm[i][2][None, None, :] * w2[..., None])
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)

        uv_p = (uv[i][0][None, None, :] * w0[..., None]
                + uv[i][1][None, None, :] * w1[..., None]
                + uv[i][2][None, None, :] * w2[..., None])

        tex_id = int(mat[i, 0])
        if tex_id >= 0:
            img = textures[tex_id]
            th, tw = img.shape[:2]
            tu = np.mod(uv_p[..., 0], 1.0) * (tw - 1)
            tv = np.mod(uv_p[..., 1], 1.0) * (th - 1)
            x0i = np.clip(tu.astype(np.int64), 0, tw - 1)
            y0i = np.clip(tv.astype(np.int64), 0, th - 1)
            albedo = img[y0i, x0i] * np.asarray(mat[i, 3:6])[None, None, :]
        else:
            albedo = np.broadcast_to(mat[i, 3:6], (1, 1, 3))
        albedo = albedo ** 2.2  # sRGB → linear

        rough = float(mat[i, 1])
        metal = float(mat[i, 2])
        ndl = np.clip(n @ sun_dir, 0.0, None)[..., None]
        hemi = (0.5 + 0.5 * n[..., 1:2])
        ambient = gnd_col + (sky_col - gnd_col) * hemi
        h = sun_dir + view_dir
        h /= np.linalg.norm(h)
        spec = np.clip(n @ h, 0.0, None)[..., None] ** (2.0 / max(rough, 0.05) ** 2)
        spec *= (1.0 - rough) * (0.35 + 0.9 * metal)
        diffuse_col = albedo * (sun_col * ndl + ambient)
        spec_col = spec * sun_col * (0.25 + 0.85 * metal)
        shade = diffuse_col * (1.0 - 0.75 * metal) + spec_col

        sub[hitmask] = px_depth[hitmask]
        colour_buf[miny:maxy, minx:maxx][hitmask] = shade[hitmask]

    # lantai maya: sinar pesawat y = 0 untuk piksel kosong
    empty = ~np.isfinite(depth_buf)
    if empty.any():
        ys, xs = np.nonzero(empty)
        ndc_x = (xs + 0.5) / W * 2.0 - 1.0
        ndc_y = 1.0 - (ys + 0.5) / H * 2.0
        f = 1.0 / np.tan(np.radians(fov) / 2.0)
        aspect = W / H
        dirs = (basis[0][None, :] * (ndc_x * aspect / f)[:, None]
                + basis[1][None, :] * (ndc_y / f)[:, None]
                - basis[2][None, :])
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = -eye[1] / dirs[:, 1]
        valid = np.isfinite(t) & (t > 0)
        t = np.where(valid, t, 0.0)
        hit = eye[None, :] + dirs * t[:, None]
        grid = ((np.floor(hit[:, 0] / 0.25) + np.floor(hit[:, 2] / 0.25)) % 2.0)
        floor_col = np.stack([0.34, 0.32, 0.30])[None, :] * (0.82 + 0.18 * grid)[:, None]
        # bayang kontak lembut di bawah objek
        cx = hit[:, 0].mean() if len(hit) else 0.0
        dist = np.sqrt((hit[:, 0] - cx) ** 2 + (hit[:, 2]) ** 2)
        floor_col *= (0.55 + 0.45 * np.clip(dist / 3.0, 0.0, 1.0))[:, None]
        sky = np.stack([0.62, 0.66, 0.74])[None, :] * 0.9
        far = np.clip(1.0 - t / 14.0, 0.0, 1.0)[:, None]
        floor_col = floor_col * far + sky * (1.0 - far)
        colour_buf[empty] = np.where(valid[:, None], floor_col, sky)

    # ACES ringkas + gamma + downscale
    x = np.clip(colour_buf * 0.9, 0.0, None)
    x = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    srgb = np.clip(x, 0.0, 1.0) ** (1 / 2.2)
    img = Image.fromarray((srgb * 255).astype(np.uint8), "RGB")
    if ss > 1:
        img = img.resize((width, height), Image.LANCZOS)
    return img


VIEWS = {
    "hero": dict(eye=(-3.6, 2.15, 3.5), target=(0.1, 0.85, 0.0), fov=40),
    "front": dict(eye=(0.0, 1.35, 3.4), target=(0.0, 0.80, 0.0), fov=40),
    "end": dict(eye=(3.8, 1.55, 1.9), target=(0.2, 0.85, 0.0), fov=42),
    "top": dict(eye=(0.6, 2.6, 1.1), target=(0.0, 1.0, 0.0), fov=45),
    "close": dict(eye=(-1.25, 1.42, 1.05), target=(-0.9, 1.02, 0.35), fov=38),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("--out", required=True, help="fail output (satu pandangan) atau awalan")
    ap.add_argument("--view", default="hero")
    ap.add_argument("--size", default="960x600")
    ap.add_argument("--all", action="store_true", help="render semua pandangan")
    args = ap.parse_args()

    w, h = (int(v) for v in args.size.lower().split("x"))
    tri, nrm, uv, mat, textures = load_glb(Path(args.glb))
    print(f"{len(tri)} segi tiga, {len(textures)} tekstur")

    names = list(VIEWS) if args.all else [v.strip() for v in args.view.split(",")]
    out = Path(args.out)
    for name in names:
        img = render(tri, nrm, uv, mat, textures, VIEWS[name], w, h)
        path = out if len(names) == 1 else out.with_name(f"{out.stem}_{name}{out.suffix}")
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path)
        print(f"  {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
