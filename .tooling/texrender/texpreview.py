"""Texture-mapped reference-comparison renderer (verification tool).

Verification tool for the workflow in `AGENTS.md` -> "MANDATORY VERIFICATION WORKFLOW" and
Stage 8 of `tools/asset-foundry/MODELING_STANDARD.md`. It is **not** part of the modeling
pipeline: geometry still comes from `foundry/` operators only.

Why it exists: `tools/asset-foundry/foundry/renderer.py` shades flat per-face colours and
cannot show whether a GLB's albedo texture / UVs / component placement are right. This
script rasterises the built GLB with a real z-buffer, samples each material's embedded
base-colour texture with UV repeat (exactly what three.js does), and can emit a
six-view sheet in the same 3-column x 2-row layout as the Stage-1 reference sheet so the
two images can be compared side by side.

Usage:
    python3 .tooling/texrender/texpreview.py chair                       # perspective
    python3 .tooling/texrender/texpreview.py --sheet chair                # 6-view sheet
    python3 .tooling/texrender/texpreview.py --glb path/file.glb --sheet  # explicit GLB
    python3 .tooling/texrender/texpreview.py --view top chair             # single ortho view
"""

from __future__ import annotations

import argparse
import io
import math
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
GLB_DIR = ROOT / "public/assets/models"
FOUNDRY_OUT = ROOT / "tools" / "asset-foundry" / "out"
BG = np.array([233, 232, 229], dtype=np.float64)

# layout of the Stage-1 reference sheet (3 columns x 2 rows)
SHEET_LAYOUT = (
    ("front", "rear", "left"),
    ("right", "top", "bottom"),
)

VIEW_VECTORS = {
    "front": (0.0, 0.0, 1.0),
    "rear": (0.0, 0.0, -1.0),
    "left": (-1.0, 0.0, 0.0),
    "right": (1.0, 0.0, 0.0),
    "top": (0.0, 1.0, 0.0),
    "bottom": (0.0, -1.0, 0.0),
}

LIGHT = np.array([0.42, 0.78, 0.46])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


# --------------------------------------------------------------------------- scene


def load_scene(glb: Path):
    scene = trimesh.load(glb, force="scene")
    geoms = []
    for name, geom in scene.geometry.items():
        if not hasattr(geom, "vertices") or len(geom.faces) == 0:
            continue
        try:
            transform = scene.graph.get(name)[0]
        except Exception:  # geometry not registered as a node
            transform = np.eye(4)
        geoms.append(geom.copy().apply_transform(transform))
    return geoms


def material_data(geom: trimesh.Trimesh) -> dict:
    mat = getattr(geom.visual, "material", None)
    tex = None
    base = np.array([0.72, 0.72, 0.74])
    rough, metal = 0.55, 0.0
    alpha = 1.0
    if mat is not None:
        for attr in ("image", "baseColorTexture"):
            cand = getattr(mat, attr, None)
            if isinstance(cand, Image.Image):
                tex = np.asarray(cand.convert("RGB"), dtype=np.float64) / 255.0
                break
            if isinstance(cand, (bytes, bytearray)):
                tex = np.asarray(Image.open(io.BytesIO(bytes(cand))).convert("RGB"),
                                 dtype=np.float64) / 255.0
                break
        bc = getattr(mat, "baseColorFactor", None)
        if bc is not None:
            arr = np.asarray(bc, dtype=np.float64).ravel()
            if arr.size >= 3:
                base = arr[:3] / 255.0 if arr[:3].max() > 1.5 else arr[:3]
        rough = float(getattr(mat, "roughnessFactor", rough) or rough)
        metal = float(getattr(mat, "metallicFactor", metal) or metal)
        bc_a = getattr(mat, "baseColorFactor", None)
        if bc_a is not None:
            arr = np.asarray(bc_a, dtype=np.float64).ravel()
            if arr.size >= 4:
                alpha = float(arr[3]) / 255.0 if arr[3] > 1.0 else float(arr[3])
    return {"tex": tex, "base": base, "rough": rough, "metal": metal, "alpha": alpha}


def look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    f = target - eye
    f /= np.linalg.norm(f)
    s = np.cross(f, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def camera(view: str, centre: np.ndarray, radius: float):
    """Return (view_matrix, scale) for an orthographic camera looking along `view`."""
    direction = np.array(VIEW_VECTORS[view], dtype=np.float64)
    if view in ("top", "bottom"):
        up = np.array([0.0, 0.0, -1.0 if view == "top" else 1.0])
    else:
        up = np.array([0.0, 1.0, 0.0])
    eye = centre + direction * (radius * 4.0 + 1.0)
    return look_at(eye, centre, up)


# --------------------------------------------------------------------------- raster


def rasterize(geoms, view: str, size: int, perspective: bool = False,
              margin: float = 1.14, focus=None) -> np.ndarray:
    all_v = np.vstack([g.vertices for g in geoms])
    lo, hi = all_v.min(axis=0), all_v.max(axis=0)
    centre = (lo + hi) / 2.0
    radius = float(np.linalg.norm(hi - lo) / 2.0) or 1.0
    if focus is not None:
        centre = np.asarray(focus[:3], dtype=np.float64)
        radius = float(focus[3])
        perspective = True

    if perspective:
        eye = centre + np.array([1.15, 0.72, 1.5]) * radius * 1.95
        view_m = look_at(eye, centre, np.array([0.0, 1.0, 0.0]))
        f = 1.0 / math.tan(math.radians(30.0) / 2.0)
        near, far = 0.01, 200.0
        proj = np.array([
            [f, 0, 0, 0],
            [0, f, 0, 0],
            [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
            [0, 0, -1, 0],
        ])
        w_fun = lambda w: w  # noqa: E731
    else:
        view_m = camera(view, centre, radius)
        # orthographic: fit projected extents into the frame
        vcam_all = (view_m @ np.hstack([all_v, np.ones((len(all_v), 1))]).T).T
        half_x = max(1e-4, float(np.abs(vcam_all[:, 0]).max()))
        half_y = max(1e-4, float(np.abs(vcam_all[:, 1]).max()))
        half = max(half_x, half_y) * margin
        zc = float(vcam_all[:, 2].mean())
        proj = np.array([
            [1.0 / half, 0, 0, 0],
            [0, 1.0 / half, 0, 0],
            [0, 0, -1.0 / (radius * 8.0), -zc / (radius * 8.0)],
            [0, 0, 0, 1],
        ])
        w_fun = lambda w: np.ones_like(w)  # noqa: E731

    view_dir = view_m[2, :3].copy()  # camera-space +Z points back at the camera
    colour = np.tile(BG, (size, size, 1))
    zbuf = np.full((size, size), np.inf)

    for geom in geoms:
        md = material_data(geom)
        v = geom.vertices
        vh = np.hstack([v, np.ones((len(v), 1))])
        vcam = (view_m @ vh.T).T
        clip = (proj @ vcam.T).T
        w = clip[:, 3].copy() if perspective else np.ones(len(v))
        w[np.abs(w) < 1e-9] = 1e-9
        ndc = clip[:, :3] / w[:, None]
        scr = np.empty((len(v), 2))
        scr[:, 0] = (ndc[:, 0] * 0.5 + 0.5) * size
        scr[:, 1] = (1.0 - (ndc[:, 1] * 0.5 + 0.5)) * size
        depth = -vcam[:, 2]

        uv = getattr(geom.visual, "uv", None)
        uv = np.asarray(uv, dtype=np.float64) if uv is not None and len(uv) == len(v) else None
        norms = geom.face_normals

        for fi, face in enumerate(geom.faces):
            tri = scr[face]
            if not np.all(np.isfinite(tri)):
                continue
            area = (tri[1, 0] - tri[0, 0]) * (tri[2, 1] - tri[0, 1]) - \
                   (tri[2, 0] - tri[0, 0]) * (tri[1, 1] - tri[0, 1])
            if area >= -1e-6:  # screen y is flipped -> front faces are clockwise
                continue
            n_i = norms[fi]
            diffuse = 0.42 + 0.58 * max(0.0, float(n_i @ LIGHT))
            half_v = LIGHT + view_dir
            half_v = half_v / (np.linalg.norm(half_v) or 1.0)
            spec = max(0.0, float(n_i @ half_v)) ** (8.0 + 40.0 * (1.0 - md["rough"]))
            if md["metal"] > 0.5:
                shade = 0.55 + 0.30 * max(0.0, float(n_i @ LIGHT)) + 0.55 * spec
            else:
                shade = diffuse + 0.25 * spec
            face_uv = uv[face] if uv is not None else None
            alpha = md.get("alpha", 1.0)

            minx = max(int(math.floor(tri[:, 0].min())), 0)
            maxx = min(int(math.ceil(tri[:, 0].max())), size - 1)
            miny = max(int(math.floor(tri[:, 1].min())), 0)
            maxy = min(int(math.ceil(tri[:, 1].max())), size - 1)
            if maxx < minx or maxy < miny:
                continue
            px, py = np.meshgrid(np.arange(minx, maxx + 1) + 0.5,
                                 np.arange(miny, maxy + 1) + 0.5)

            x0, y0 = tri[0]
            x1, y1 = tri[1]
            x2, y2 = tri[2]
            det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(det) < 1e-12:
                continue
            l0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / det
            l1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / det
            l2 = 1.0 - l0 - l1
            inside = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
            if not inside.any():
                continue

            z = l0 * depth[face[0]] + l1 * depth[face[1]] + l2 * depth[face[2]]
            sub = zbuf[miny:maxy + 1, minx:maxx + 1]
            take = inside & (z < sub)
            if not take.any():
                continue

            if face_uv is not None and md["tex"] is not None:
                u = l0 * face_uv[0, 0] + l1 * face_uv[1, 0] + l2 * face_uv[2, 0]
                vv = l0 * face_uv[0, 1] + l1 * face_uv[1, 1] + l2 * face_uv[2, 1]
                tex = md["tex"]
                th, tw = tex.shape[0], tex.shape[1]
                ti = np.mod(np.mod(u, 1.0) * (tw - 1), tw - 1).astype(np.int32)
                tj = np.mod(np.mod(1.0 - vv, 1.0) * (th - 1), th - 1).astype(np.int32)
                texel = tex[tj, ti]
            else:
                texel = np.broadcast_to(md["base"], px.shape + (3,))

            region = colour[miny:maxy + 1, minx:maxx + 1]
            shaded = np.clip(texel[take] * shade, 0.0, 1.0)
            if alpha < 0.85:  # glass: blend over what is behind, keep depth unwritten
                region[take] = region[take] * (1.0 - alpha) + shaded * alpha
            else:
                region[take] = shaded
                sub[take] = z[take]

    return np.clip(colour, 0.0, 1.0)


def render_sheet(glb: Path, out: Path, tile: int = 340) -> dict:
    geoms = load_scene(glb)
    sheet = np.tile(np.array([246.0, 245.0, 243.0]), (2 * tile, 3 * tile, 1))
    for row, views in enumerate(SHEET_LAYOUT):
        for col, view in enumerate(views):
            img = rasterize(geoms, view, tile)
            sheet[row * tile:(row + 1) * tile, col * tile:(col + 1) * tile] = img * 255.0
            # separator lines, same as the reference sheet
            sheet[row * tile:(row + 1) * tile, col * tile:col * tile + 2] = 255.0
            sheet[row * tile:row * tile + 2, col * tile:(col + 1) * tile] = 255.0
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet.astype(np.uint8)).save(out)
    return {"asset": glb.stem, "views": 6, "out": str(out)}


def render_one(glb: Path, out: Path, size: int = 640, view: str = "perspective",
               focus=None) -> dict:
    geoms = load_scene(glb)
    if view == "perspective" or focus is not None:
        img = rasterize(geoms, "front", size, perspective=True, focus=focus)
    else:
        img = rasterize(geoms, view, size)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((img * 255.0).astype(np.uint8)).save(out)
    return {"asset": glb.stem, "view": view, "out": str(out)}


def resolve_glb(asset: str) -> Path:
    for candidate in (
        FOUNDRY_OUT / asset / f"{asset}.glb",
        GLB_DIR / f"{asset}.glb",
        GLB_DIR / "shop" / f"{asset}.glb",
    ):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"no GLB found for '{asset}'")


def main() -> None:
    ap = argparse.ArgumentParser(description="Texture-mapped six-view comparison renderer")
    ap.add_argument("assets", nargs="*", help="asset ids (resolved from out/<id>, public/assets/models)")
    ap.add_argument("--glb", help="explicit GLB path")
    ap.add_argument("--sheet", action="store_true", help="render the 3x2 six-view sheet")
    ap.add_argument("--view", default="perspective",
                    help="perspective | front | rear | left | right | top | bottom")
    ap.add_argument("--out", default=None, help="output dir (default docs/pilot4/sixview or render)")
    ap.add_argument("--tag", default=None, help="output file suffix (used for close-ups)")
    ap.add_argument("--size", type=int, default=640)
    ap.add_argument("--focus", help="close-up framing as 'x,y,z,radius' (metres)")
    args = ap.parse_args()

    targets = [Path(args.glb)] if args.glb else [resolve_glb(a) for a in args.assets]
    for glb in targets:
        if args.sheet:
            out = Path(args.out or ROOT / "docs" / "pilot4" / "sixview") / f"{glb.stem}.png"
            print(render_sheet(glb, out, tile=args.size // 2))
        else:
            focus = None
            if args.focus:
                focus = [float(v) for v in args.focus.split(",")]
            suffix = args.tag or args.view
            out = Path(args.out or ROOT / "docs" / "pilot4" / "render") / f"{glb.stem}_{suffix}.png"
            print(render_one(glb, out, args.size, args.view, focus))


if __name__ == "__main__":
    main()
