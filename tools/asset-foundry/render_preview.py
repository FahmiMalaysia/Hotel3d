"""Local offline preview renderer for Asset Foundry models.

A tiny numpy z-buffer rasteriser so models can be *looked at* (via an image
read) before ever pushing to GitHub Actions. No OpenGL / Blender needed.

Usage:
    python3 tools/asset-foundry/render_preview.py <model.glb|model.obj> <out.png>
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

SKY_TOP = np.array([0.92, 0.94, 0.97])
SKY_BOT = np.array([0.80, 0.84, 0.90])


def _as_scene(path: Path) -> trimesh.Scene:
    loaded = trimesh.load(path, force="scene", process=False)
    if isinstance(loaded, trimesh.Trimesh):
        scene = trimesh.Scene()
        scene.add_geometry(loaded, geom_name=path.stem, node_name=path.stem)
        return scene
    return loaded


def _geom_rgb(geom: trimesh.Trimesh) -> np.ndarray:
    """Best-effort flat base colour for a geometry."""
    mat = getattr(geom.visual, "material", None)
    for attr in ("baseColorFactor", "diffuse", "ambient"):
        val = getattr(mat, attr, None)
        if val is not None:
            arr = np.array(val, dtype=np.float64).ravel()[:3]
            if arr.size == 3:
                if arr.max() > 1.0:
                    arr = arr / 255.0
                return np.clip(arr, 0, 1)
    fc = getattr(geom.visual, "face_colors", None)
    if fc is not None and len(fc) == len(geom.faces):
        return fc[:, :3].mean(axis=0) / 255.0
    return np.array([0.72, 0.72, 0.75])


def _face_colors(scene: trimesh.Scene) -> np.ndarray:
    """Collect one RGB colour per triangle, in scene-graph order."""
    out = []
    for node in scene.graph.nodes_geometry:
        _, geom_name = scene.graph[node]
        geom = scene.geometry[geom_name]
        out.append(np.tile(_geom_rgb(geom), (len(geom.faces), 1)))
    return np.concatenate(out, axis=0)


def _merge(scene: trimesh.Scene):
    verts, faces = [], []
    offset = 0
    for node in scene.graph.nodes_geometry:
        transform, geom_name = scene.graph[node]
        geom = scene.geometry[geom_name]
        v = trimesh.transformations.transform_points(geom.vertices.copy(), transform)
        verts.append(v)
        faces.append(geom.faces.copy() + offset)
        offset += len(v)
    return np.concatenate(verts), np.concatenate(faces)


def _camera(verts, azimuth_deg, elevation_deg, target, frame_size, size_px):
    """Orthographic camera basis."""
    az = np.radians(azimuth_deg)
    el = np.radians(elevation_deg)
    forward = np.array(
        [np.sin(az) * np.cos(el), np.sin(el), -np.cos(az) * np.cos(el)]
    )
    forward /= np.linalg.norm(forward)
    up = np.array([0.0, 1.0, 0.0])
    right = np.cross(up, -forward)
    right /= np.linalg.norm(right)
    true_up = np.cross(-forward, right)
    eye = np.asarray(target, dtype=float) - forward * 6.0
    rel = verts - eye
    xs = rel @ right
    ys = rel @ true_up
    zs = rel @ forward
    scale = float(size_px) / float(frame_size)
    return xs * scale, ys * scale, zs * scale, forward


def _rasterize(sx, sy, sz, faces, colors, size, back_cull=False):
    img = np.zeros((size, size, 3), dtype=np.float64)
    depth = np.full((size, size), np.inf)
    light_dir = np.array([-0.42, 0.62, -0.66])
    light_dir /= np.linalg.norm(light_dir)
    fill_dir = np.array([0.70, 0.10, -0.55])
    fill_dir /= np.linalg.norm(fill_dir)

    v0 = np.stack([sx[faces[:, 0]], sy[faces[:, 0]], sz[faces[:, 0]]], axis=1)
    v1 = np.stack([sx[faces[:, 1]], sy[faces[:, 1]], sz[faces[:, 1]]], axis=1)
    v2 = np.stack([sx[faces[:, 2]], sy[faces[:, 2]], sz[faces[:, 2]]], axis=1)
    # the camera basis is left-handed, so flip to get outward normals
    normal = -np.cross(v1 - v0, v2 - v0)
    nlen = np.linalg.norm(normal, axis=1)
    keep = nlen > 1e-12
    normal = normal[keep] / nlen[keep][:, None]
    v0, v1, v2 = v0[keep], v1[keep], v2[keep]
    fcol = colors[keep]

    # Lambert two-light + slight rim, all in view space
    # two-sided clay shading: key light from upper-left + a frontal headlamp,
    # so surface curvature (nose, lips, brows) always reads clearly
    key = np.abs(normal @ light_dir)
    headlamp = np.clip(normal @ np.array([0.0, 0.0, -1.0]), 0, 1)
    fill = np.abs(normal @ fill_dir)
    shade = (0.10 + 0.62 * key + 0.34 * headlamp + 0.10 * fill)[:, None]
    rgb = np.clip(fcol * shade, 0, 1) ** (1.0 / 1.6)

    half = size / 2.0
    px0 = v0[:, 0] + half
    py0 = half - v0[:, 1]
    px1 = v1[:, 0] + half
    py1 = half - v1[:, 1]
    px2 = v2[:, 0] + half
    py2 = half - v2[:, 1]

    xmin = np.maximum(np.floor(np.minimum(np.minimum(px0, px1), px2)).astype(int), 0)
    xmax = np.minimum(np.ceil(np.maximum(np.maximum(px0, px1), px2)).astype(int), size - 1)
    ymin = np.maximum(np.floor(np.minimum(np.minimum(py0, py1), py2)).astype(int), 0)
    ymax = np.minimum(np.ceil(np.maximum(np.maximum(py0, py1), py2)).astype(int), size - 1)

    denom = (py1 - py2) * (px0 - px2) + (px2 - px1) * (py0 - py2)
    valid = (np.abs(denom) > 1e-9) & (xmax >= xmin) & (ymax >= ymin)

    for i in np.nonzero(valid)[0]:
        d = denom[i]
        xs = np.arange(xmin[i], xmax[i] + 1) + 0.5
        ys = np.arange(ymin[i], ymax[i] + 1) + 0.5
        if len(xs) == 0 or len(ys) == 0:
            continue
        gx, gy = np.meshgrid(xs, ys)
        w0 = ((py1[i] - py2[i]) * (gx - px2[i]) + (px2[i] - px1[i]) * (gy - py2[i])) / d
        w1 = ((py2[i] - py0[i]) * (gx - px2[i]) + (px0[i] - px2[i]) * (gy - py2[i])) / d
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -0.0001) & (w1 >= -0.0001) & (w2 >= -0.0001)
        if not inside.any():
            continue
        z = w0 * v0[i, 2] + w1 * v1[i, 2] + w2 * v2[i, 2]
        yi = gy[inside].astype(int)
        xi = gx[inside].astype(int)
        zi = z[inside]
        zb = depth[yi, xi]
        closer = zi < zb
        if not closer.any():
            continue
        yi, xi, zi = yi[closer], xi[closer], zi[closer]
        depth[yi, xi] = zi
        img[yi, xi] = rgb[i]

    covered = np.isfinite(depth)
    return img, covered


def _background(size):
    t = np.linspace(0, 1, size)[:, None]
    bg = SKY_TOP[None, :] * (1 - t) + SKY_BOT[None, :] * t
    return np.repeat(bg[:, None, :], size, axis=1)


def render(path: Path, out: Path, size: int = 620) -> None:
    scene = _as_scene(path)
    colors = _face_colors(scene)
    verts, faces = _merge(scene)
    lo, hi = verts.min(0), verts.max(0)
    centre = (lo + hi) / 2.0
    height = hi[1] - lo[1]
    depth = hi[2] - lo[2]
    eye_y = lo[1] + height * 0.916
    band = np.abs(verts[:, 1] - eye_y) < height * 0.02
    face_z = verts[band][:, 2].max() if band.any() else hi[2]
    head_centre = np.array([centre[0], eye_y + height * 0.012, face_z - depth * 0.16])

    views = [
        ("FRONT", 0.0, 2.0, centre, height * 1.10),
        ("THREE-QUARTER", 32.0, 6.0, centre, height * 1.10),
        ("SIDE", 90.0, 2.0, centre, height * 1.10),
        ("PORTRAIT", 0.0, 1.0, head_centre, height * 0.235),
    ]

    tiles = []
    for label, az, el, target, frame in views:
        sx, sy, sz, _ = _camera(verts, az, el, target, frame, size)
        img, cov = _rasterize(sx, sy, sz, faces, colors, size)
        bg = _background(size)
        tile = np.where(cov[:, :, None], img, bg)
        tiles.append(tile)

    grid = np.concatenate(
        [np.concatenate(tiles[0:2], axis=1), np.concatenate(tiles[2:4], axis=1)], axis=0
    )
    # thin separators
    for gx in (size,):
        grid[:, gx - 1 : gx + 1] = 0.55
    grid[size - 1 : size + 1, :] = 0.55
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(grid, 0, 1) * 255).astype(np.uint8)).save(out)
    print(f"[render] {path.name} -> {out}  verts={len(verts)} tris={len(faces)}")


if __name__ == "__main__":
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    render(src, dst)
