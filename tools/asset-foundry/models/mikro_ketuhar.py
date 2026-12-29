"""Mikro Ketuhar — 20 litre countertop microwave, reference-driven rebuild (shop id `mikro_ketuhar`).

Reference sheet: `docs/ref/mikro_ketuhar_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/mikro_ketuhar/`.

Reference features reproduced (measured off the sheet):

* brushed stainless cabinet with softly broken vertical edges;
* large black door with a tinted window and a fine shielding mesh behind the glass;
* slim vertical chrome pull handle on the right edge of the door;
* black control column with a small LED window and a stack of membrane buttons;
* vented black rear panel, power cord leaving the lower right, four black feet;
* recessed dark base under the cabinet (bottom view).

Footprint is kept at 0.52 x 0.32 x 0.41 m, identical to the shipped model.
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box, planar_uv, revolved_solid, sweep_tube

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) -------------------------------------------------
CAB_W, CAB_H, CAB_D = 0.520, 0.305, 0.360
FOOT_H = 0.012
FRONT_Z = CAB_D / 2.0
DOOR_W, DOOR_H = 0.400, 0.272
PANEL_W = 0.086


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _box_uv(mesh, axis="y", scale=6.0):
    return planar_uv(mesh, axis=axis, scale=scale)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_steel = registry.register(
        "microwave_steel", preset="metal", albedo_path=TEX_DIR / "chrome_brushed.png",
        max_dim=256, jpeg_quality=84, roughness=0.34, metallic=0.86,
    )
    m_black = registry.register(
        "microwave_black_plastic", preset="paint", base_color=(34, 34, 36, 255), roughness=0.46,
    )
    m_glass = registry.register(
        "microwave_glass", preset="glass", base_color=(40, 43, 46, 255), roughness=0.10, metallic=0.20,
    )
    m_chrome = registry.register(
        "microwave_chrome", preset="metal", albedo_path=TEX_DIR / "chrome_satin.png",
        max_dim=192, jpeg_quality=82, roughness=0.24, metallic=0.94,
    )
    m_display = registry.register(
        "microwave_display", preset="glass", base_color=(18, 42, 34, 255), roughness=0.16, metallic=0.0,
    )

    scene = trimesh.Scene()
    body_mid = FOOT_H + CAB_H / 2.0

    # --- 1. cabinet -------------------------------------------------------------------
    cabinet = beveled_box([CAB_W, CAB_H, CAB_D], bevel=0.010, segments=3, uv_scale=2.6)
    cabinet = _box_uv(cabinet, "y", 2.6)
    _add(scene, "cabinet", cabinet, m_steel, (0.0, body_mid, 0.0))

    base_recess = beveled_box([CAB_W - 0.040, 0.010, CAB_D - 0.050], bevel=0.003, segments=2, uv_scale=6.0)
    _add(scene, "base_recess", base_recess, m_black, (0.0, FOOT_H + 0.002, 0.0))

    foot = revolved_solid(
        [(0.0, 0.0), (0.011, 0.0), (0.011, 0.006), (0.009, FOOT_H), (0.0, FOOT_H)],
        segments=18, uv_scale=12.0,
    )
    for i, (sx, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)), start=1):
        _add(scene, f"foot_{i}", foot.copy(), m_black,
             (sx * (CAB_W / 2.0 - 0.045), 0.0, sz * (CAB_D / 2.0 - 0.045)))

    # --- 2. door frame, glass, mesh ---------------------------------------------------
    door_cx = -0.045
    door_y = FOOT_H + CAB_H / 2.0

    rail_v = beveled_box([0.032, DOOR_H, 0.020], bevel=0.004, segments=3, uv_scale=6.0)
    _add(scene, "door_rail_left", rail_v, m_black,
         (door_cx - DOOR_W / 2.0 + 0.016, door_y, FRONT_Z + 0.008))
    _add(scene, "door_rail_right", rail_v.copy(), m_black,
         (door_cx + DOOR_W / 2.0 - 0.016, door_y, FRONT_Z + 0.008))

    rail_h = beveled_box([DOOR_W, 0.034, 0.020], bevel=0.004, segments=3, uv_scale=6.0)
    _add(scene, "door_rail_top", rail_h, m_black,
         (door_cx, door_y + DOOR_H / 2.0 - 0.017, FRONT_Z + 0.008))
    _add(scene, "door_rail_bottom", rail_h.copy(), m_black,
         (door_cx, door_y - DOOR_H / 2.0 + 0.017, FRONT_Z + 0.008))

    glass = beveled_box([DOOR_W - 0.062, DOOR_H - 0.066, 0.005], bevel=0.0015, segments=2, uv_scale=4.0)
    glass = _box_uv(glass, "y", 4.0)
    _add(scene, "door_glass", glass, m_glass, (door_cx, door_y, FRONT_Z + 0.013))

    bar_v = beveled_box([0.0022, DOOR_H - 0.070, 0.002], bevel=0.0005, segments=1, uv_scale=30.0)
    for i in range(11):
        _add(scene, f"door_mesh_v_{i + 1}", bar_v.copy(), m_black,
             (door_cx - 0.152 + i * 0.0304, door_y, FRONT_Z + 0.0158))

    bar_h = beveled_box([DOOR_W - 0.068, 0.0022, 0.002], bevel=0.0005, segments=1, uv_scale=30.0)
    for i in range(7):
        _add(scene, f"door_mesh_h_{i + 1}", bar_h.copy(), m_black,
             (door_cx, door_y - 0.096 + i * 0.032, FRONT_Z + 0.0158))

    handle = revolved_solid(
        [(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.196), (0.0068, 0.204), (0.0, 0.204)],
        segments=20, uv_scale=10.0,
    )
    _add(scene, "door_handle", handle, m_chrome,
         (door_cx + DOOR_W / 2.0 - 0.024, door_y - 0.102, FRONT_Z + 0.030))
    for i, dy in enumerate((-0.086, 0.086), start=1):
        stand = beveled_box([0.012, 0.012, 0.026], bevel=0.003, segments=2, uv_scale=14.0)
        _add(scene, f"handle_standoff_{i}", stand, m_chrome,
             (door_cx + DOOR_W / 2.0 - 0.024, door_y + dy, FRONT_Z + 0.018))

    # --- 3. control column -------------------------------------------------------------
    panel_cx = CAB_W / 2.0 - PANEL_W / 2.0
    column = beveled_box([PANEL_W, DOOR_H, 0.014], bevel=0.004, segments=3, uv_scale=8.0)
    _add(scene, "control_column", column, m_black, (panel_cx, door_y, FRONT_Z + 0.005))

    display = beveled_box([0.058, 0.018, 0.004], bevel=0.0015, segments=2, uv_scale=16.0)
    _add(scene, "control_display", display, m_display, (panel_cx, door_y + 0.098, FRONT_Z + 0.013))

    button = beveled_box([0.056, 0.015, 0.006], bevel=0.002, segments=2, uv_scale=18.0)
    for i in range(6):
        _add(scene, f"control_button_{i + 1}", button.copy(), m_black,
             (panel_cx, door_y + 0.062 - i * 0.026, FRONT_Z + 0.013))

    door_release = beveled_box([0.020, 0.052, 0.010], bevel=0.004, segments=3, uv_scale=14.0)
    _add(scene, "door_release", door_release, m_black, (panel_cx, door_y - 0.100, FRONT_Z + 0.011))

    # --- 4. rear panel, vents, cord -----------------------------------------------------
    rear = beveled_box([CAB_W - 0.030, CAB_H - 0.040, 0.010], bevel=0.003, segments=2, uv_scale=4.0)
    rear = _box_uv(rear, "y", 4.0)
    _add(scene, "rear_panel", rear, m_black, (0.0, body_mid, -FRONT_Z - 0.002))

    louvre = beveled_box([0.140, 0.008, 0.004], bevel=0.001, segments=2, uv_scale=16.0)
    for i in range(5):
        _add(scene, f"rear_louvre_{i + 1}", louvre.copy(), m_black,
             (0.0, body_mid + 0.120 - i * 0.020, -FRONT_Z - 0.008))

    cord_path = [
        [0.180, FOOT_H + 0.030, -FRONT_Z - 0.006],
        [0.212, FOOT_H + 0.006, -FRONT_Z - 0.018],
        [0.236, 0.006, -FRONT_Z + 0.006],
        [0.248, 0.005, -FRONT_Z + 0.044],
    ]
    _add(scene, "power_cord", sweep_tube(cord_path, radius=0.0040, segments=10, cap_ends=True, uv_scale=10.0),
         m_black)

    plug = beveled_box([0.030, 0.020, 0.044], bevel=0.006, segments=3, uv_scale=12.0)
    _add(scene, "cord_plug", plug, m_black, (0.238, 0.010, -FRONT_Z + 0.076))

    # --- 5. top seam and brand plate ----------------------------------------------------
    seam = beveled_box([CAB_W - 0.020, 0.0025, 0.004], bevel=0.0008, segments=1, uv_scale=20.0)
    _add(scene, "top_seam", seam, m_black, (0.0, FOOT_H + CAB_H - 0.004, FRONT_Z - 0.030))

    brand = beveled_box([0.058, 0.012, 0.002], bevel=0.0008, segments=2, uv_scale=20.0)
    _add(scene, "brand_plate", brand, m_chrome, (door_cx - 0.120, FOOT_H + CAB_H - 0.013, FRONT_Z + 0.001))

    return scene
