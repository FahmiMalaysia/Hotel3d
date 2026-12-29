"""Peti Sejuk Mini — hotel minibar refrigerator, reference-driven rebuild (shop id `peti_sejuk_mini`).

Reference sheet: `docs/ref/peti_sejuk_mini_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/fridge/`.

Reference features reproduced (measured off the sheet):

* 500 x 850 x 520 mm matte dark-grey cabinet with softly rounded vertical edges;
* full-height door with a visible magnetic gasket seam and a slim brushed-steel bar handle
  on the right edge at mid height;
* small recessed badge on the upper left of the door;
* four short black feet lifting the cabinet 15 mm off the floor;
* rear: black compressor housing, finned condenser grid, drain cup and the power cord
  leaving the lower right;
* shallow raised rim on the top panel, flat underside with the four feet (bottom view).

Footprint is kept at 0.50 x 0.865 x 0.571 m, identical to the shipped model.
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

# --- measured dimensions (metres) ------------------------------------------------
CAB_W, CAB_H, CAB_D = 0.500, 0.850, 0.520
FOOT_H = 0.015
DOOR_T = 0.030
FRONT_Z = CAB_D / 2.0
HANDLE_Y = 0.500


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_body = registry.register(
        "fridge_enamel_grey", preset="paint", base_color=(112, 114, 118, 255), roughness=0.38, metallic=0.10,
    )
    m_door = registry.register(
        "fridge_door_grey", preset="paint", base_color=(120, 122, 126, 255), roughness=0.34, metallic=0.10,
    )
    m_steel = registry.register(
        "fridge_steel", preset="metal", albedo_path=TEX_DIR / "chrome_brushed.png",
        max_dim=256, jpeg_quality=84, roughness=0.28, metallic=0.92,
    )
    m_black = registry.register(
        "fridge_black_plastic", preset="paint", base_color=(46, 46, 49, 255), roughness=0.55,
    )
    m_gasket = registry.register(
        "fridge_gasket", preset="paint", base_color=(40, 40, 42, 255), roughness=0.78,
    )
    scene = trimesh.Scene()
    body_h = CAB_H - FOOT_H

    # --- 1. cabinet shell, rounded verticals --------------------------------------
    body = beveled_box([CAB_W, body_h, CAB_D], bevel=0.012, segments=4, uv_scale=2.4)
    body = planar_uv(body, axis="y", scale=2.4)
    _add(scene, "cabinet_body", body, m_body, (0.0, FOOT_H + body_h / 2.0, 0.0))

    # shallow raised rim on the top panel
    top_rim = beveled_box([CAB_W - 0.020, 0.012, CAB_D - 0.020], bevel=0.004, segments=3, uv_scale=4.0)
    top_rim = planar_uv(top_rim, axis="y", scale=4.0)
    _add(scene, "top_panel_rim", top_rim, m_body, (0.0, CAB_H - 0.004, 0.0))

    # --- 2. door, gasket seam, handle, badge --------------------------------------
    door = beveled_box([CAB_W - 0.020, body_h - 0.014, DOOR_T], bevel=0.008, segments=4, uv_scale=2.6)
    door = planar_uv(door, axis="y", scale=2.6)
    _add(scene, "door", door, m_door,
         (0.0, FOOT_H + body_h / 2.0 + 0.004, FRONT_Z - DOOR_T / 2.0 + 0.002))

    gasket = beveled_box([CAB_W - 0.048, body_h - 0.040, 0.006], bevel=0.002, segments=2, uv_scale=4.0)
    gasket = planar_uv(gasket, axis="z", scale=4.0)
    _add(scene, "door_gasket", gasket, m_gasket,
         (0.0, FOOT_H + body_h / 2.0 + 0.004, FRONT_Z - DOOR_T + 0.002))

    handle = revolved_solid(
        [(0.0, 0.0), (0.0105, 0.0), (0.0105, 0.290), (0.0092, 0.296), (0.0, 0.296)],
        segments=22, uv_scale=8.0,
    )
    _add(scene, "handle_bar", handle, m_steel, (CAB_W / 2.0 - 0.055, HANDLE_Y - 0.148, FRONT_Z + 0.030))
    for i, dy in enumerate((-0.120, 0.120), start=1):
        stand = beveled_box([0.018, 0.016, 0.030], bevel=0.003, segments=2, uv_scale=10.0)
        _add(scene, f"handle_standoff_{i}", stand, m_steel,
             (CAB_W / 2.0 - 0.055, HANDLE_Y + dy, FRONT_Z + 0.015))

    badge = beveled_box([0.070, 0.018, 0.003], bevel=0.001, segments=2, uv_scale=14.0)
    _add(scene, "door_badge", badge, m_steel, (-CAB_W / 2.0 + 0.085, CAB_H - 0.090, FRONT_Z + 0.002))

    hinge = beveled_box([0.016, 0.070, 0.016], bevel=0.003, segments=2, uv_scale=10.0)
    for i, y in enumerate((FOOT_H + 0.060, CAB_H - 0.075), start=1):
        _add(scene, f"door_hinge_{i}", hinge.copy(), m_black, (-CAB_W / 2.0 + 0.004, y, FRONT_Z - 0.020))

    # --- 3. feet --------------------------------------------------------------------
    foot = revolved_solid(
        [(0.0, 0.0), (0.024, 0.0), (0.024, 0.011), (0.020, FOOT_H), (0.0, FOOT_H)],
        segments=20, uv_scale=10.0,
    )
    for i, (sx, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)), start=1):
        _add(scene, f"foot_{i}", foot.copy(), m_black,
             (sx * (CAB_W / 2.0 - 0.050), 0.0, sz * (CAB_D / 2.0 - 0.050)))

    # --- 4. rear: flush service panel, louvre grille, drain, cord -------------------
    rear_face = -CAB_D / 2.0

    service = beveled_box([0.430, 0.520, 0.008], bevel=0.003, segments=3, uv_scale=3.0)
    service = planar_uv(service, axis="y", scale=3.0)
    _add(scene, "rear_service_panel", service, m_black, (0.0, FOOT_H + 0.290, rear_face - 0.004))

    louvre = beveled_box([0.330, 0.014, 0.006], bevel=0.0015, segments=2, uv_scale=8.0)
    for i in range(8):
        _add(scene, f"rear_louvre_{i + 1}", louvre.copy(), m_black,
             (0.0, FOOT_H + 0.120 + i * 0.030, rear_face - 0.011))

    drain = revolved_solid(
        [(0.0, 0.0), (0.026, 0.0), (0.026, 0.014), (0.020, 0.018), (0.0, 0.018)],
        segments=20, uv_scale=10.0,
    )
    _add(scene, "drain_cup", drain, m_black,
         (0.120, FOOT_H + 0.040, rear_face - 0.010), rotation_deg=(90.0, 0.0, 0.0))

    # the cord runs down the rear panel and lies along the floor towards the right,
    # so it never adds depth to the placement box
    cord_path = [
        [0.170, FOOT_H + 0.095, rear_face - 0.014],
        [0.205, FOOT_H + 0.070, rear_face - 0.026],
        [0.232, FOOT_H + 0.030, rear_face - 0.030],
        [0.246, 0.020, rear_face - 0.014],
    ]
    _add(scene, "power_cord", sweep_tube(cord_path, radius=0.0040, segments=10, cap_ends=True, uv_scale=10.0),
         m_black)

    plug = beveled_box([0.026, 0.020, 0.040], bevel=0.006, segments=3, uv_scale=12.0)
    _add(scene, "cord_plug", plug, m_black, (0.250, 0.010, rear_face + 0.012))

    bolt = beveled_box([0.024, 0.024, 0.006], bevel=0.004, segments=3, uv_scale=14.0)
    for i, (dx, dy) in enumerate(((-0.185, 0.535), (0.185, 0.535), (-0.185, 0.075), (0.185, 0.075)), start=1):
        _add(scene, f"rear_bolt_{i}", bolt.copy(), m_steel, (dx, FOOT_H + dy, rear_face - 0.010))

    return scene
