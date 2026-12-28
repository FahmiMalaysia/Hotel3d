"""Headless multi-view software renderer (numpy + Pillow) for AI visual inspection.

Produces real perspective, front, side, rear, wireframe, and material-preview
PNG renders directly from a `trimesh.Scene` — zero GPU required.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw
import trimesh


def _look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    f = target - eye
    f = f / (np.linalg.norm(f) + 1e-12)
    r = np.cross(f, up)
    r = r / (np.linalg.norm(r) + 1e-12)
    u = np.cross(r, f)
    return np.stack([r, u, -f], axis=0)  # rows: right, up, -forward


def _sample_material_color(geom: trimesh.Trimesh) -> np.ndarray:
    mat = getattr(geom.visual, "material", None)
    if mat is not None:
        tex = getattr(mat, "baseColorTexture", None)
        if tex is not None:
            arr = np.asarray(tex.convert("RGB"), dtype=np.float32)
            return arr.mean(axis=(0, 1))
        bcf = getattr(mat, "baseColorFactor", None)
        if bcf is not None:
            return np.asarray(bcf[:3], dtype=np.float32)
    return np.array([180.0, 175.0, 168.0], dtype=np.float32)


def render_view(
    scene: trimesh.Scene,
    eye: np.ndarray,
    target: np.ndarray,
    width: int = 640,
    height: int = 480,
    wireframe: bool = False,
    backface_cull: bool = True,
    face_orientation_debug: bool = False,
    bg_color: Tuple[int, int, int] = (238, 235, 228),
    title: str = "",
) -> Image.Image:
    R = _look_at(eye, target, np.array([0.0, 1.0, 0.0]))
    fov_deg = 42.0
    focal = (height / 2.0) / np.tan(np.deg2rad(fov_deg) / 2.0)
    light_dir = np.array([0.55, 0.78, 0.45])
    light_dir = light_dir / np.linalg.norm(light_dir)

    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    tris_to_draw: List[Tuple[float, List[Tuple[float, float]], Tuple[int, int, int], Tuple[int, int, int]]] = []

    for name, geom in scene.geometry.items():
        if not isinstance(geom, trimesh.Trimesh):
            continue
        base_rgb = _sample_material_color(geom)
        verts = np.asarray(geom.vertices, dtype=np.float64)
        faces = np.asarray(geom.faces, dtype=np.int32)
        fnorms = np.asarray(geom.face_normals, dtype=np.float64)
        fcenters = np.asarray(geom.triangles_center, dtype=np.float64)

        # Transform to camera space
        v_cam = (verts - eye) @ R.T
        # Perspective project
        z_neg = -v_cam[:, 2]
        valid_v = z_neg > 0.1
        z_safe = np.where(valid_v, z_neg, 0.1)
        px = width / 2.0 + (v_cam[:, 0] / z_safe) * focal
        py = height / 2.0 - (v_cam[:, 1] / z_safe) * focal

        for fi in range(len(faces)):
            i0, i1, i2 = faces[fi]
            if not (valid_v[i0] and valid_v[i1] and valid_v[i2]):
                continue
            n = fnorms[fi]
            view_vec = eye - fcenters[fi]
            is_front = float(np.dot(n, view_vec)) >= 0.0

            if backface_cull and not wireframe and not face_orientation_debug and not is_front:
                continue

            depth = float((z_neg[i0] + z_neg[i1] + z_neg[i2]) / 3.0)
            ndotl = max(0.0, float(np.dot(n if is_front else -n, light_dir)))
            hemi = 0.48 + 0.18 * float(n[1] if is_front else -n[1])
            shade = np.clip(hemi + 0.56 * ndotl, 0.18, 1.05)

            if face_orientation_debug:
                dbg_rgb = np.array([34.0, 178.0, 162.0]) if is_front else np.array([228.0, 58.0, 58.0])
                col = tuple(int(np.clip(c * shade, 0, 255)) for c in dbg_rgb)
            else:
                col = tuple(int(np.clip(c * shade, 0, 255)) for c in base_rgb)
            edge_col = (35, 42, 48) if wireframe else col
            pts = [(float(px[i0]), float(py[i0])), (float(px[i1]), float(py[i1])), (float(px[i2]), float(py[i2]))]
            tris_to_draw.append((depth, pts, col, edge_col))

    # Painter's algorithm (far to near)
    tris_to_draw.sort(key=lambda t: t[0], reverse=True)
    if wireframe:
        for _, pts, _, edge_col in tris_to_draw:
            draw.polygon(pts, fill=(244, 242, 238), outline=edge_col)
    else:
        for _, pts, col, _ in tris_to_draw:
            draw.polygon(pts, fill=col)

    if title:
        draw.rectangle([8, 8, 180, 32], fill=(24, 24, 27))
        draw.text((16, 14), title, fill=(250, 250, 249))
    return img


def render_all_views(scene: trimesh.Scene, out_dir: Path) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    bounds = scene.bounds
    center = (bounds[0] + bounds[1]) / 2.0
    dims = bounds[1] - bounds[0]
    dist = float(np.linalg.norm(dims)) * 1.48

    views = {
        "perspective": (center + np.array([dist * 0.72, dist * 0.52, dist * 0.78]), False, False, "Perspective"),
        "front": (center + np.array([0.0, dims[1] * 0.12, dist]), False, False, "Front"),
        "side": (center + np.array([dist, dims[1] * 0.12, 0.0]), False, False, "Side"),
        "rear": (center + np.array([0.0, dims[1] * 0.18, -dist]), False, False, "Rear"),
        "top": (center + np.array([0.01, dist * 1.15, 0.01]), False, False, "Top"),
        "wireframe": (center + np.array([dist * 0.72, dist * 0.52, dist * 0.78]), True, False, "Wireframe"),
        "orientation_debug": (center + np.array([dist * 0.72, dist * 0.52, dist * 0.78]), False, True, "Face Orientation"),
    }

    paths: Dict[str, str] = {}
    for name, (eye, wf, dbg, label) in views.items():
        img = render_view(scene, eye=eye, target=center, wireframe=wf, face_orientation_debug=dbg, title=label)
        p = out_dir / f"{name}.png"
        img.save(p)
        paths[name] = str(p)
    return paths
