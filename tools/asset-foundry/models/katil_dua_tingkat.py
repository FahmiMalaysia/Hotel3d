"""Katil Dua Tingkat — hotel bunk bed (90 x 195 cm per level), reference-driven rebuild.

Reference sheet: `docs/ref/katil_dua_tingkat_sixview.png` (generated for this asset; no user photo
was supplied, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/bed_bunk/`.

Reference features reproduced (measured off the sheet):

* four square walnut posts with brass socks carrying both decks;
* solid walnut side and end rails on both levels (the lower deck sits ~0.30 m off the floor);
* two mattresses with white duvets and one pillow each;
* top-bunk guard rails: two horizontal rails per long side running post to post;
* low walnut end boards above the top mattress at the head and foot;
* straight ladder on the right-hand side with two stiles and three flat rungs;
* pale timber slats under each mattress (visible in the bottom view).
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    draped_duvet,
    planar_uv,
    revolved_solid,
    sculpted_cushion,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) ------------------------------------------------
POST = 0.062
POST_X, POST_Z = 0.470, 0.975
POST_TOP = 1.780
SOCK_H = 0.050
LOWER_RAIL_TOP = 0.420
UPPER_RAIL_TOP = 1.340
RAIL_H = 0.130
MATTRESS = (0.900, 0.180, 1.870)
GUARD_LOW_Y, GUARD_HIGH_Y = 1.600, 1.720
LADDER_X = 0.505


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_wood = registry.register(
        "walnut_bunk_frame", preset="wood", albedo_path=TEX_DIR / "walnut_grain.png",
        max_dim=512, jpeg_quality=84, roughness=0.46,
    )
    m_white = registry.register(
        "bunk_bedding", preset="bedding", albedo_path=TEX_DIR / "bedding_white.png",
        max_dim=512, jpeg_quality=86, base_color=(255, 255, 255, 255), roughness=0.95,
    )
    m_brass = registry.register(
        "brass_sock", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.30, metallic=0.90,
    )
    m_pine = registry.register(
        "pine_slat", preset="wood", base_color=(214, 186, 148, 255), roughness=0.72,
    )

    scene = trimesh.Scene()

    # --- 1. posts + brass socks ----------------------------------------------------
    post_mesh = beveled_box([POST, POST_TOP, POST], bevel=0.005, segments=3, uv_scale=2.4)
    post_mesh = planar_uv(post_mesh, axis="y", scale=2.4)
    sock = revolved_solid(
        [(0.0, 0.0), (0.0345, 0.0), (0.0345, SOCK_H - 0.006), (0.0325, SOCK_H), (0.0, SOCK_H)],
        segments=24, uv_scale=6.0,
    )
    for sx, tag_x in ((-1.0, "left"), (1.0, "right")):
        for sz, tag_z in ((1.0, "foot"), (-1.0, "head")):
            x, z = sx * POST_X, sz * POST_Z
            _add(scene, f"post_{tag_z}_{tag_x}", post_mesh.copy(), m_wood,
                 (x, SOCK_H + (POST_TOP - SOCK_H) / 2.0, z))
            _add(scene, f"post_{tag_z}_{tag_x}_sock", sock.copy(), m_brass, (x, 0.0, z))

    # --- 2. decks: rails, mattresses, bedding --------------------------------------
    for level, top, tag in ((1, LOWER_RAIL_TOP, "lower"), (2, UPPER_RAIL_TOP, "upper")):
        rail_cy = top - RAIL_H / 2.0
        side = beveled_box([0.034, RAIL_H, 2 * POST_Z - POST], bevel=0.004, segments=3, uv_scale=2.4)
        side = planar_uv(side, axis="x", scale=2.4)
        _add(scene, f"{tag}_side_rail_left", side, m_wood, (-POST_X, rail_cy, 0.0))
        _add(scene, f"{tag}_side_rail_right", side.copy(), m_wood, (POST_X, rail_cy, 0.0))

        end = beveled_box([2 * POST_X - POST, RAIL_H, 0.034], bevel=0.004, segments=3, uv_scale=2.4)
        end = planar_uv(end, axis="z", scale=2.4)
        _add(scene, f"{tag}_end_rail_foot", end, m_wood, (0.0, rail_cy, POST_Z - POST / 2.0))
        _add(scene, f"{tag}_end_rail_head", end.copy(), m_wood, (0.0, rail_cy, -POST_Z + POST / 2.0))

        mattress = sculpted_cushion(MATTRESS, segments=(30, 14), roundness=0.14, uv_scale=4.0)
        _add(scene, f"{tag}_mattress", mattress, m_white, (0.0, top + MATTRESS[1] / 2.0, 0.0))

        duvet = draped_duvet(width=0.862, length=1.340, thickness=0.050, drop=0.185, fold_depth=0.018,
                             segments=(26, 24), uv_scale=5.0, flare=0.02)
        _add(scene, f"{tag}_duvet", duvet, m_white, (0.0, top + MATTRESS[1] + 0.004, 0.240))

        pillow = sculpted_cushion((0.580, 0.160, 0.345), segments=(28, 14), roundness=0.55, uv_scale=6.0)
        _add(scene, f"{tag}_pillow", pillow, m_white,
             (0.0, top + MATTRESS[1] + 0.060, -0.660), rotation_deg=(-6.0, 0.0, 0.0))

        slat = beveled_box([2 * POST_X - 0.024, 0.020, 0.085], bevel=0.002, segments=2, uv_scale=3.0)
        for i in range(4):
            _add(scene, f"{tag}_slat_{i + 1}", slat.copy(), m_pine,
                 (0.0, top - 0.014, -0.700 + i * 0.470))

    # --- 3. top-bunk guard rails and end boards ------------------------------------
    for sx, tag_x in ((-1.0, "left"), (1.0, "right")):
        for yc, tag_y in ((GUARD_LOW_Y, "lower"), (GUARD_HIGH_Y, "upper")):
            rail = beveled_box([0.030, 0.036, 2 * POST_Z - POST], bevel=0.004, segments=3, uv_scale=2.6)
            rail = planar_uv(rail, axis="z", scale=2.6)
            _add(scene, f"guard_rail_{tag_y}_{tag_x}", rail, m_wood,
                 (sx * (POST_X - 0.006), yc, 0.0))

    board_w = 2 * POST_X - POST
    for sz, tag_z in ((1.0, "foot"), (-1.0, "head")):
        board = beveled_box([board_w, 0.180, 0.028], bevel=0.004, segments=3, uv_scale=2.6)
        board = planar_uv(board, axis="z", scale=2.6)
        # the end board sits in the post plane, clear of the mattress end
        _add(scene, f"top_end_board_{tag_z}", board, m_wood,
             (0.0, UPPER_RAIL_TOP + 0.090, sz * (POST_Z - 0.016)))

    # --- 4. ladder on the right-hand side ------------------------------------------
    stile_h = UPPER_RAIL_TOP + 0.120
    stile = beveled_box([0.032, stile_h - 0.080, 0.045], bevel=0.004, segments=3, uv_scale=3.0)
    for sz, tag_z in ((1.0, "front"), (-1.0, "rear")):
        _add(scene, f"ladder_stile_{tag_z}", stile, m_wood,
             (LADDER_X, 0.080 + (stile_h - 0.080) / 2.0, sz * 0.220))
    rung = beveled_box([0.030, 0.028, 0.440], bevel=0.004, segments=3, uv_scale=3.0)
    for i, y in enumerate((0.320, 0.700, 1.080), start=1):
        _add(scene, f"ladder_rung_{i}", rung.copy(), m_wood, (LADDER_X, y, 0.0))

    return scene
