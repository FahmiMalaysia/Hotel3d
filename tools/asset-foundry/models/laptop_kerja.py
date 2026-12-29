"""Laptop Kerja — 14 inch aluminium business laptop, reference-driven rebuild (shop id `laptop_kerja`).

Reference sheet: `docs/ref/laptop_kerja_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/laptop_kerja/`.

Reference features reproduced (measured off the sheet):

* sandblasted silver aluminium chassis and lid, lid open about 100 degrees;
* black chiclet keyboard in a shallow well, wide centred trackpad;
* dark glossy display inside a slim black bezel, small camera dot at the top;
* hinge barrel with two chrome caps and a vent slot along the rear edge;
* side ports (USB-C pair, HDMI, headphone jack, USB-A) recessed into the sides;
* four rubber feet and a fan intake grille underneath.

The shipped model was a closed-ish slab 0.34 x 0.144 x 0.349; this rebuild opens the lid, so
the model is 0.335 x 0.245 x 0.330 and still fits the small placement box.
"""

from __future__ import annotations

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    join_meshes,
    loft,
    planar_uv,
    revolved_solid,
    rounded_rect_ring,
    sweep_tube,
)

# --- measured dimensions (metres) -------------------------------------------------
BASE_W, BASE_D, BASE_T = 0.335, 0.232, 0.016
LID_T = 0.008
OPEN_DEG = 100.0
HINGE_Z = -BASE_D / 2.0
SCREEN_W, SCREEN_H = 0.300, 0.186


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_alu = registry.register(
        "laptop_aluminium", preset="metal", base_color=(206, 208, 210, 255), roughness=0.34, metallic=0.62,
    )
    m_black = registry.register(
        "laptop_black_plastic", preset="paint", base_color=(28, 28, 30, 255), roughness=0.52,
    )
    m_key = registry.register(
        "laptop_keycaps", preset="paint", base_color=(44, 44, 48, 255), roughness=0.60,
    )
    m_screen = registry.register(
        "laptop_display", preset="glass", base_color=(16, 18, 22, 255), roughness=0.06, metallic=0.25,
    )
    m_chrome = registry.register(
        "laptop_hinge_chrome", preset="metal", base_color=(178, 180, 184, 255), roughness=0.30, metallic=0.90,
    )
    m_rubber = registry.register(
        "laptop_rubber", preset="paint", base_color=(24, 24, 26, 255), roughness=0.85,
    )

    scene = trimesh.Scene()

    # --- 1. chassis: rounded slab, slightly tapered to the front ----------------------
    rings = [
        rounded_rect_ring(BASE_W - 0.006, BASE_D - 0.006, radius=0.010, corner_segments=5, y=0.0),
        rounded_rect_ring(BASE_W, BASE_D, radius=0.011, corner_segments=5, y=BASE_T * 0.55),
        rounded_rect_ring(BASE_W - 0.004, BASE_D - 0.004, radius=0.010, corner_segments=5, y=BASE_T),
    ]
    chassis = loft(rings, cap_ends=True, uv_scale=4.0)
    _add(scene, "chassis", chassis, m_alu, (0.0, 0.0, 0.0))

    deck_well = beveled_box([0.300, 0.0025, 0.104], bevel=0.0012, segments=2, uv_scale=10.0)
    _add(scene, "keyboard_well", deck_well, m_alu, (0.0, BASE_T - 0.0018, -0.048))

    # --- 2. keycaps (one joined component), spacebar, trackpad ------------------------
    keys = []
    key_w, key_d = 0.0170, 0.0130
    for row in range(5):
        for col in range(14):
            cap = beveled_box([key_w, 0.0038, key_d], bevel=0.0012, segments=2, uv_scale=20.0)
            cap = apply_transform(
                cap,
                position=(-0.1365 + col * 0.0210, BASE_T + 0.0016, -0.086 + row * 0.0190),
            )
            keys.append(cap)
    _add(scene, "keycaps", join_meshes(keys), m_key)

    spacebar = beveled_box([0.096, 0.0038, 0.0130], bevel=0.0012, segments=2, uv_scale=20.0)
    _add(scene, "spacebar", spacebar, m_key, (0.0, BASE_T + 0.0016, 0.010))

    trackpad_gap = beveled_box([0.106, 0.0010, 0.066], bevel=0.0004, segments=2, uv_scale=12.0)
    _add(scene, "trackpad_gap", trackpad_gap, m_black, (0.0, BASE_T + 0.0001, 0.068))

    trackpad = beveled_box([0.102, 0.0012, 0.062], bevel=0.0006, segments=2, uv_scale=12.0)
    _add(scene, "trackpad", trackpad, m_alu, (0.0, BASE_T + 0.0005, 0.068))

    # --- 3. hinge, lid, bezel, screen --------------------------------------------------
    hinge_barrel = revolved_solid(
        [(0.0, 0.0), (0.0068, 0.0), (0.0068, 0.300), (0.0050, 0.305), (0.0, 0.305)],
        segments=20, uv_scale=8.0,
    )
    _add(scene, "hinge_barrel", hinge_barrel, m_chrome, (-0.1525, BASE_T - 0.002, HINGE_Z + 0.004),
         rotation_deg=(0.0, 0.0, -90.0))

    # lid assembly is built flat in a frame whose hinge line is the local origin, then
    # tipped open by one transform; the screen faces DOWN when flat, which is why it ends
    # up facing the user once the lid rotates up and back.
    lid_rings = [
        rounded_rect_ring(BASE_W - 0.004, BASE_D - 0.004, radius=0.010, corner_segments=5, y=-LID_T),
        rounded_rect_ring(BASE_W, BASE_D, radius=0.011, corner_segments=5, y=0.0),
    ]
    lid = loft(lid_rings, cap_ends=True, uv_scale=4.0)
    lid = apply_transform(lid, position=(0.0, 0.0, BASE_D / 2.0))

    bezel = beveled_box([SCREEN_W + 0.020, 0.004, SCREEN_H + 0.026], bevel=0.0015, segments=2, uv_scale=8.0)
    bezel = apply_transform(bezel, position=(0.0, -LID_T - 0.002, BASE_D / 2.0))

    screen = beveled_box([SCREEN_W, 0.0025, SCREEN_H], bevel=0.0008, segments=2, uv_scale=6.0)
    screen = planar_uv(screen, axis="z", scale=6.0)
    screen = apply_transform(screen, position=(0.0, -LID_T - 0.0045, BASE_D / 2.0))

    camera = revolved_solid(
        [(0.0, 0.0), (0.0018, 0.0), (0.0018, 0.0012), (0.0, 0.0012)], segments=12, uv_scale=30.0,
    )
    camera = apply_transform(camera, position=(0.0, -LID_T - 0.0055, BASE_D / 2.0 + SCREEN_H / 2.0 + 0.008),
                             rotation_deg=(90.0, 0.0, 0.0))

    for name, mesh, mat in (
        ("lid", lid, m_alu),
        ("screen_bezel", bezel, m_black),
        ("screen", screen, m_screen),
        ("camera_dot", camera, m_black),
    ):
        _add(scene, name, mesh, mat, (0.0, BASE_T, HINGE_Z), rotation_deg=(-OPEN_DEG, 0.0, 0.0))

    # --- 4. feet, ports, vents ---------------------------------------------------------
    foot = revolved_solid(
        [(0.0, 0.0), (0.0075, 0.0), (0.0075, 0.0015), (0.0055, 0.0022), (0.0, 0.0022)],
        segments=16, uv_scale=20.0,
    )
    for i, (sx, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)), start=1):
        _add(scene, f"foot_{i}", foot.copy(), m_rubber,
             (sx * (BASE_W / 2.0 - 0.030), 0.0, sz * (BASE_D / 2.0 - 0.030)))

    port_c = beveled_box([0.0035, 0.0055, 0.0110], bevel=0.0008, segments=2, uv_scale=24.0)
    for i, z in enumerate((-0.060, -0.040), start=1):
        _add(scene, f"port_usbc_{i}", port_c.copy(), m_chrome, (-BASE_W / 2.0 + 0.001, 0.0075, z))
    _add(scene, "port_jack", beveled_box([0.0035, 0.0035, 0.0035], bevel=0.0008, segments=2, uv_scale=24.0),
         m_black, (-BASE_W / 2.0 + 0.001, 0.0075, -0.088))

    _add(scene, "port_hdmi", beveled_box([0.0035, 0.0045, 0.0150], bevel=0.0008, segments=2, uv_scale=24.0),
         m_chrome, (BASE_W / 2.0 - 0.001, 0.0075, -0.020))
    _add(scene, "port_usba", beveled_box([0.0035, 0.0038, 0.0130], bevel=0.0008, segments=2, uv_scale=24.0),
         m_chrome, (BASE_W / 2.0 - 0.001, 0.0075, 0.020))

    vent = beveled_box([0.0060, 0.0018, 0.0020], bevel=0.0004, segments=1, uv_scale=30.0)
    vent_ring = []
    for i in range(9):
        v = beveled_box([0.0060, 0.0018, 0.0020], bevel=0.0004, segments=1, uv_scale=30.0)
        vent_ring.append(apply_transform(v, position=(-0.060 + i * 0.015, BASE_T - 0.0015, HINGE_Z + 0.004)))
    _add(scene, "rear_vents", join_meshes(vent_ring), m_black)

    underside_vent = beveled_box([0.150, 0.0016, 0.020], bevel=0.0006, segments=1, uv_scale=20.0)
    _add(scene, "underside_vent", underside_vent, m_black, (0.0, 0.0006, 0.030))

    brand = beveled_box([0.032, 0.0008, 0.008], bevel=0.0003, segments=1, uv_scale=30.0)
    _add(scene, "deck_brand", brand, m_chrome, (0.0, BASE_T + 0.0002, 0.112))

    return scene
