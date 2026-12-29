"""Gambar Hiasan Dinding — framed landscape print, reference-driven rebuild (shop id `lukisan_dinding`).

Reference sheet: `docs/ref/lukisan_dinding_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/lukisan_dinding/`.

Reference features reproduced (measured off the sheet):

* landscape print, 86 x 66 cm overall, in a dark walnut frame with a stepped moulding;
* cream linen mount between the print and the frame, with a narrow gold slip;
* kraft backing board, two D-rings and a hanging wire that sags between them;
* eight black retaining clips round the back and four frame screws;
* the frame stands 4.2 cm off the wall (side and top cells of the sheet).

The artwork itself is a texture (`textures/room/art_landscape.png`, derived from the
AI-generated source scan by `textures/room/prepare_textures.py`), not geometry.

The model is built with its bottom edge on Y = 0 and its back at Z = 0 so the game can hang
it on a wall at any height, exactly like the shipped model.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    planar_uv,
    revolved_solid,
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) -------------------------------------------------
W, H = 0.860, 0.662
RAIL_W = 0.048
RAIL_D = 0.030
LIP_W = 0.024
LIP_D = 0.008
BACK_Z = 0.006
FRONT_Z = BACK_Z + RAIL_D + LIP_D          # 0.044
PRINT_W, PRINT_H = 0.600, 0.420


def _fit_uv(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Map the mesh UVs onto 0..1 across its own bounds (single-tile artwork texture)."""
    verts = np.asarray(mesh.vertices)
    lo, hi = verts.min(axis=0), verts.max(axis=0)
    ext = np.maximum(hi - lo, 1e-6)
    norm = (verts - lo) / ext
    mesh.visual = trimesh.visual.TextureVisuals(uv=norm[:, [0, 1]])
    return mesh


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_walnut = registry.register(
        "painting_walnut_frame", preset="wood", albedo_path=TEX_DIR / "walnut_satin.png",
        max_dim=256, jpeg_quality=86, roughness=0.48, metallic=0.0,
    )
    m_gold = registry.register(
        "painting_gold_slip", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=128, jpeg_quality=84, roughness=0.36, metallic=0.86,
    )
    m_mount = registry.register(
        "painting_linen_mount", preset="fabric", albedo_path=TEX_DIR / "linen_cream.png",
        max_dim=256, jpeg_quality=86, roughness=0.94, metallic=0.0,
    )
    m_art = registry.register(
        "painting_landscape_print", preset="paint", albedo_path=TEX_DIR / "art_landscape.png",
        max_dim=384, jpeg_quality=90, roughness=0.62, metallic=0.0,
    )
    m_backing = registry.register(
        "painting_kraft_backing", preset="paint", base_color=(176, 138, 96, 255), roughness=0.92,
    )
    m_steel = registry.register(
        "painting_hardware", preset="metal", albedo_path=TEX_DIR / "chrome_satin.png",
        max_dim=128, jpeg_quality=80, roughness=0.34, metallic=0.92,
    )
    m_clip = registry.register(
        "painting_clip_black", preset="paint", base_color=(28, 28, 30, 255), roughness=0.60,
    )

    scene = trimesh.Scene()
    mid_z = BACK_Z + RAIL_D / 2.0
    side_h = H - 2 * RAIL_W

    # --- 1. outer rails (mitred corners) ----------------------------------------------
    top = beveled_box([W, RAIL_W, RAIL_D], bevel=0.003, segments=3, uv_scale=6.0)
    top = planar_uv(top, axis="y", scale=6.0)
    _add(scene, "frame_rail_top", top, m_walnut, (0.0, H - RAIL_W / 2.0, mid_z))
    _add(scene, "frame_rail_bottom", top.copy(), m_walnut, (0.0, RAIL_W / 2.0, mid_z))

    side = beveled_box([RAIL_W, side_h, RAIL_D], bevel=0.003, segments=3, uv_scale=6.0)
    side = planar_uv(side, axis="x", scale=6.0)
    _add(scene, "frame_rail_left", side, m_walnut, (-(W / 2.0 - RAIL_W / 2.0), H / 2.0, mid_z))
    _add(scene, "frame_rail_right", side.copy(), m_walnut, (W / 2.0 - RAIL_W / 2.0, H / 2.0, mid_z))

    # --- 2. stepped front lip -----------------------------------------------------------
    lip_z = FRONT_Z - LIP_D / 2.0
    lip_top = beveled_box([W - 2 * (RAIL_W - LIP_W), LIP_W, LIP_D], bevel=0.002, segments=2, uv_scale=8.0)
    _add(scene, "frame_lip_top", lip_top, m_walnut, (0.0, H - LIP_W / 2.0, lip_z))
    _add(scene, "frame_lip_bottom", lip_top.copy(), m_walnut, (0.0, LIP_W / 2.0, lip_z))

    lip_side = beveled_box([LIP_W, H - 2 * LIP_W, LIP_D], bevel=0.002, segments=2, uv_scale=8.0)
    _add(scene, "frame_lip_left", lip_side, m_walnut, (-(W / 2.0 - LIP_W / 2.0), H / 2.0, lip_z))
    _add(scene, "frame_lip_right", lip_side.copy(), m_walnut, (W / 2.0 - LIP_W / 2.0, H / 2.0, lip_z))

    # --- 3. gold slip ---------------------------------------------------------------
    slip_z = BACK_Z + RAIL_D - 0.006
    slip_top = beveled_box([W - 2 * RAIL_W + 0.006, 0.008, 0.006], bevel=0.001, segments=2, uv_scale=12.0)
    _add(scene, "slip_top", slip_top, m_gold, (0.0, H - RAIL_W + 0.002, slip_z))
    _add(scene, "slip_bottom", slip_top.copy(), m_gold, (0.0, RAIL_W - 0.002, slip_z))

    slip_side = beveled_box([0.008, side_h + 0.004, 0.006], bevel=0.001, segments=2, uv_scale=12.0)
    _add(scene, "slip_left", slip_side, m_gold, (-(W / 2.0 - RAIL_W + 0.002), H / 2.0, slip_z))
    _add(scene, "slip_right", slip_side.copy(), m_gold, (W / 2.0 - RAIL_W + 0.002, H / 2.0, slip_z))

    # --- 4. mount board and print ------------------------------------------------------
    mount = beveled_box([W - 2 * RAIL_W, side_h, 0.006], bevel=0.0012, segments=2, uv_scale=3.0)
    mount = planar_uv(mount, axis="z", scale=9.0)
    _add(scene, "mount_board", mount, m_mount, (0.0, H / 2.0, BACK_Z + 0.014))

    print_panel = beveled_box([PRINT_W, PRINT_H, 0.0016], bevel=0.0005, segments=2, uv_scale=1.0)
    print_panel = _fit_uv(print_panel)
    _add(scene, "artwork_print", print_panel, m_art, (0.0, H / 2.0, BACK_Z + 0.0185))

    backing = beveled_box([W - 2 * RAIL_W - 0.004, side_h - 0.004, 0.005], bevel=0.0012, segments=2, uv_scale=3.0)
    backing = planar_uv(backing, axis="z", scale=3.0)
    _add(scene, "backing_board", backing, m_backing, (0.0, H / 2.0, BACK_Z + 0.0025))

    # --- 5. hanging hardware -----------------------------------------------------------
    ring = revolved_solid(
        [(0.0155, 0.0), (0.0185, 0.0), (0.0185, 0.0022), (0.0155, 0.0022), (0.0155, 0.0)],
        segments=20, uv_scale=20.0,
    )
    eye_r = (0.0155 + 0.0185) / 2.0
    eye_x = W / 2.0 - 0.120
    for i, sx in enumerate((-1.0, 1.0), start=1):
        _add(scene, f"hanging_dring_{i}", ring.copy(), m_steel,
             (sx * eye_x, H - 0.135, BACK_Z - 0.001), rotation_deg=(90.0, 0.0, 0.0))

    wire_path = [
        [-eye_x, H - 0.135, BACK_Z + 0.001],
        [-eye_x * 0.55, H - 0.185, BACK_Z + 0.001],
        [0.0, H - 0.196, BACK_Z + 0.001],
        [eye_x * 0.55, H - 0.185, BACK_Z + 0.001],
        [eye_x, H - 0.135, BACK_Z + 0.001],
    ]
    _add(scene, "hanging_wire", sweep_tube(wire_path, radius=0.0012, segments=8, cap_ends=True, uv_scale=20.0),
         m_steel)

    clip = beveled_box([0.030, 0.026, 0.004], bevel=0.0015, segments=2, uv_scale=14.0)
    for i in range(4):
        y = RAIL_W + 0.012 + i * (side_h - 0.024) / 3.0
        for j, sx in enumerate((-1.0, 1.0), start=1):
            _add(scene, f"retaining_clip_{i * 2 + j}", clip.copy(), m_clip,
                 (sx * (W / 2.0 - RAIL_W - 0.010), y, BACK_Z + 0.001))

    screw = revolved_solid(
        [(0.0, 0.0), (0.0045, 0.0), (0.0045, 0.0018), (0.0032, 0.0030), (0.0, 0.0030)],
        segments=14, uv_scale=24.0,
    )
    for i, (sx, sy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1)), start=1):
        _add(scene, f"frame_screw_{i}", screw.copy(), m_steel,
             (sx * (W / 2.0 - RAIL_W / 2.0), H / 2.0 + sy * (H / 2.0 - RAIL_W / 2.0), BACK_Z - 0.001),
             rotation_deg=(-90.0, 0.0, 0.0))

    return scene
