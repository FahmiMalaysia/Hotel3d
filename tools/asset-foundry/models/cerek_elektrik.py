"""Cerek Elektrik — cordless electric kettle, reference-driven rebuild (shop id `cerek_elektrik`).

Reference sheet: `docs/ref/cerek_elektrik_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/cerek_elektrik/`.

Reference features reproduced (measured off the sheet):

* brushed stainless body with a white lower shell, softly tapering in towards the lid;
* flat white power base with six locating slots underneath and a centred connector;
* hinged stainless lid with a black knob;
* conical spout with a filter lip, splayed forward-left from the shoulder;
* chunky black D-handle with a translucent water-level window behind it;
* amber illuminated rocker switch at the bottom of the handle;
* cord leaving the base towards the back.

Footprint is kept close to the shipped model (0.22 x 0.268 x 0.211 m).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    loft,
    planar_uv,
    revolved_solid,
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) -------------------------------------------------
BASE_R, BASE_H = 0.0925, 0.012
SHELL_TOP = 0.082
BODY_TOP = 0.226
BODY_R = 0.0775
HANDLE_X = 0.074


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_steel = registry.register(
        "kettle_steel", preset="metal", albedo_path=TEX_DIR / "chrome_brushed.png",
        max_dim=256, jpeg_quality=84, roughness=0.30, metallic=0.90,
    )
    m_white = registry.register(
        "kettle_white_plastic", preset="paint", base_color=(238, 238, 234, 255), roughness=0.36, metallic=0.02,
    )
    m_black = registry.register(
        "kettle_black_plastic", preset="paint", base_color=(32, 32, 34, 255), roughness=0.48,
    )
    m_window = registry.register(
        "kettle_water_window", preset="glass", base_color=(196, 214, 218, 255), roughness=0.14, metallic=0.0,
    )
    m_switch = registry.register(
        "kettle_switch_amber", preset="glass", base_color=(246, 168, 62, 255), roughness=0.22, metallic=0.0,
    )

    scene = trimesh.Scene()

    # --- 1. power base ---------------------------------------------------------------
    base = revolved_solid(
        [(0.0, 0.0), (BASE_R - 0.004, 0.0), (BASE_R, 0.004), (BASE_R, 0.009),
         (BASE_R - 0.005, BASE_H), (0.055, BASE_H), (0.050, BASE_H - 0.004), (0.0, BASE_H - 0.004)],
        segments=48, uv_scale=4.0,
    )
    _add(scene, "power_base", base, m_white)

    connector = revolved_solid(
        [(0.0, 0.0), (0.021, 0.0), (0.021, 0.006), (0.016, 0.010), (0.0, 0.010)],
        segments=28, uv_scale=10.0,
    )
    _add(scene, "base_connector", connector, m_black, (0.0, BASE_H - 0.011, 0.0))

    for i in range(6):
        a = np.deg2rad(30.0 + i * 60.0)
        slot = beveled_box([0.030, 0.003, 0.010], bevel=0.001, segments=2, uv_scale=12.0)
        _add(scene, f"base_slot_{i + 1}", slot, m_black,
             (np.cos(a) * 0.058, 0.0015, np.sin(a) * 0.058), rotation_deg=(0.0, -np.rad2deg(a), 0.0))

    cord_path = [
        [0.0, 0.005, -0.070],
        [0.0, 0.004, -0.105],
        [0.012, 0.004, -0.132],
        [0.040, 0.004, -0.150],
    ]
    _add(scene, "power_cord", sweep_tube(cord_path, radius=0.0034, segments=10, cap_ends=True, uv_scale=10.0),
         m_black)

    # --- 2. lower shell and body ------------------------------------------------------
    shell = revolved_solid(
        [(0.0, 0.0), (BODY_R - 0.002, 0.0), (BODY_R, 0.008), (BODY_R, SHELL_TOP - 0.006),
         (BODY_R - 0.002, SHELL_TOP), (0.0, SHELL_TOP)],
        segments=48, uv_scale=4.0,
    )
    _add(scene, "lower_shell", shell, m_white, (0.0, BASE_H, 0.0))

    body_h = BODY_TOP - SHELL_TOP
    body = revolved_solid(
        [(0.0, 0.0), (BODY_R - 0.002, 0.0), (BODY_R + 0.0008, 0.026), (BODY_R, 0.078),
         (BODY_R - 0.009, body_h - 0.034), (BODY_R - 0.013, body_h - 0.010),
         (BODY_R - 0.015, body_h), (BODY_R - 0.021, body_h), (0.0, body_h - 0.006)],
        segments=56, uv_scale=4.0,
    )
    _add(scene, "body", body, m_steel, (0.0, SHELL_TOP, 0.0))

    rim = revolved_solid(
        [(0.0, 0.0), (BODY_R - 0.013, 0.0), (BODY_R - 0.012, 0.004), (BODY_R - 0.016, 0.006), (0.0, 0.006)],
        segments=48, uv_scale=10.0,
    )
    _add(scene, "body_rim", rim, m_steel, (0.0, BODY_TOP - 0.004, 0.0))

    # --- 3. lid and knob ---------------------------------------------------------------
    lid = revolved_solid(
        [(0.0, 0.0), (BODY_R - 0.016, 0.0), (BODY_R - 0.018, 0.006), (BODY_R - 0.030, 0.016),
         (BODY_R - 0.050, 0.021), (0.0, 0.022)],
        segments=48, uv_scale=6.0,
    )
    _add(scene, "lid", lid, m_steel, (0.0, BODY_TOP, 0.0))

    knob = revolved_solid(
        [(0.0, 0.0), (0.014, 0.0), (0.015, 0.006), (0.013, 0.013), (0.0, 0.015)],
        segments=28, uv_scale=12.0,
    )
    _add(scene, "lid_knob", knob, m_black, (0.0, BODY_TOP + 0.020, 0.0))

    hinge = beveled_box([0.030, 0.008, 0.012], bevel=0.002, segments=2, uv_scale=12.0)
    _add(scene, "lid_hinge", hinge, m_steel, (0.0, BODY_TOP + 0.002, -BODY_R + 0.020))

    # --- 4. spout ----------------------------------------------------------------------
    spout_path = [
        [0.060, BODY_TOP - 0.062, 0.0],
        [0.072, BODY_TOP - 0.048, 0.0],
        [0.081, BODY_TOP - 0.030, 0.0],
        [0.086, BODY_TOP - 0.016, 0.0],
    ]
    _add(scene, "spout", sweep_tube(spout_path, radius=[0.026, 0.021, 0.015, 0.011], segments=16, uv_scale=8.0),
         m_steel)
    lip = revolved_solid(
        [(0.0, 0.0), (0.012, 0.0), (0.012, 0.004), (0.009, 0.007), (0.0, 0.007)],
        segments=18, uv_scale=12.0,
    )
    _add(scene, "spout_lip", lip, m_black, (0.086, BODY_TOP - 0.016, 0.0))

    # --- 5. handle, water window, switch -----------------------------------------------
    handle_path = [
        [-(BODY_R - 0.006), 0.150, 0.0],
        [-(HANDLE_X + 0.030), 0.150, 0.0],
        [-(HANDLE_X + 0.042), 0.120, 0.0],
        [-(HANDLE_X + 0.042), 0.055, 0.0],
        [-(HANDLE_X + 0.028), 0.030, 0.0],
        [-(BODY_R - 0.004), 0.030, 0.0],
    ]
    _add(scene, "handle", sweep_tube(handle_path, radius=[0.011, 0.012, 0.013, 0.013, 0.012, 0.011],
                                    segments=14, uv_scale=8.0), m_black)

    for i, y in enumerate((0.030, 0.150), start=1):
        pad = beveled_box([0.014, 0.024, 0.030], bevel=0.004, segments=3, uv_scale=14.0)
        _add(scene, f"handle_pad_{i}", pad, m_black, (-(BODY_R - 0.002), y, 0.0))

    window = beveled_box([0.006, 0.062, 0.030], bevel=0.002, segments=2, uv_scale=14.0)
    _add(scene, "water_window", window, m_window, (-(BODY_R - 0.004), 0.118, 0.0))

    for i, y in enumerate((0.098, 0.140), start=1):
        mark = beveled_box([0.004, 0.003, 0.020], bevel=0.0008, segments=2, uv_scale=20.0)
        _add(scene, f"level_mark_{i}", mark, m_white, (-(BODY_R - 0.006), y, 0.0))

    switch_body = beveled_box([0.014, 0.020, 0.012], bevel=0.002, segments=2, uv_scale=16.0)
    _add(scene, "switch_body", switch_body, m_black, (-(BODY_R - 0.002), 0.058, 0.020))

    rocker = beveled_box([0.008, 0.010, 0.008], bevel=0.002, segments=2, uv_scale=18.0)
    _add(scene, "switch_rocker", rocker, m_switch, (-(BODY_R + 0.004), 0.058, 0.020))

    # --- 6. filter behind the spout ----------------------------------------------------
    filt = beveled_box([0.004, 0.030, 0.030], bevel=0.001, segments=2, uv_scale=16.0)
    _add(scene, "spout_filter", filt, m_black, (BODY_R - 0.014, BODY_TOP - 0.040, 0.0))

    return scene
