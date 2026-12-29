"""Almari Baju — hotel bedroom wardrobe, reference-driven rebuild (shop id `almari_baju`).

Reference sheet: `docs/ref/almari_baju_sixview.png` (generated for this asset; the user supplied no
product photo, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/wardrobe/`.

Reference features reproduced (measured off the sheet):

* flush two-door wardrobe, 1.20 x 2.00 x 0.58 m carcass, 2.07 m overall with the cornice;
* shallow moulded cornice overhanging the carcass on all four sides;
* recessed plinth at the base with four levelling glides underneath;
* two full-height doors with a 3 mm shadow gap and a 22 mm bevelled slab;
* slim vertical brushed-brass bar handles near the centre stiles at 1.10 m;
* small brass keyhole escutcheon under the left handle;
* rear panel with two groups of three ventilation slots near the top;
* shallow shaker-framed door outline (a 14 mm reveal routed round each door).

Footprint is kept identical to the shipped model (1.26 x 2.07 x 0.62 m) so every in-game
placement box and collision volume stays valid.
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    planar_uv,
    revolved_solid,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) ------------------------------------------------
CARCASS_W, CARCASS_H, CARCASS_D = 1.200, 2.000, 0.580
PANEL = 0.020                      # carcass board
PLINTH_H, PLINTH_SETBACK = 0.070, 0.030
CORNICE_H, CORNICE_OVER = 0.045, 0.025
DOOR_T = 0.022
DOOR_GAP = 0.004
DOOR_H = 1.900
DOOR_INSET_BOTTOM = 0.030
HANDLE_Y = 1.100
FRONT_Z = CARCASS_D / 2.0          # +0.290


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_walnut = registry.register(
        "walnut_veneer", preset="wood", albedo_path=TEX_DIR / "walnut_satin.png",
        max_dim=512, jpeg_quality=84, roughness=0.42,
    )
    m_walnut_trim = registry.register(
        "walnut_cornice", preset="wood", albedo_path=TEX_DIR / "walnut_grain.png",
        max_dim=256, jpeg_quality=84, roughness=0.46,
    )
    m_brass = registry.register(
        "brass_hardware", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.26, metallic=0.92,
    )
    m_glide = registry.register(
        "nylon_glide", preset="paint", base_color=(38, 35, 32, 255), roughness=0.70,
    )
    m_vent = registry.register(
        "vent_void", preset="paint", base_color=(24, 21, 19, 255), roughness=0.85,
    )

    scene = trimesh.Scene()
    plinth_top = PLINTH_H

    # --- 1. carcass: two sides, top, deck and back panel ---------------------------
    side = beveled_box([PANEL, CARCASS_H - plinth_top, CARCASS_D], bevel=0.002, segments=2, uv_scale=2.0)
    side = planar_uv(side, axis="x", scale=2.0)
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        _add(scene, f"carcass_side_{tag}", side.copy(), m_walnut,
             (sx * (CARCASS_W / 2.0 - PANEL / 2.0), plinth_top + (CARCASS_H - plinth_top) / 2.0, 0.0))

    # the top board stops 25 mm behind the door line: the overlay doors cover the
    # carcase front edge, so a full-depth board would pass through them
    top_panel = beveled_box([CARCASS_W - 2 * PANEL, PANEL, CARCASS_D - 0.056], bevel=0.002, segments=2, uv_scale=2.4)
    top_panel = planar_uv(top_panel, axis="y", scale=2.4)
    _add(scene, "carcass_top", top_panel, m_walnut,
         (0.0, CARCASS_H - PANEL / 2.0, -0.018))

    deck = beveled_box([CARCASS_W - 2 * PANEL, PANEL, CARCASS_D - 0.030], bevel=0.002, segments=2, uv_scale=2.4)
    deck = planar_uv(deck, axis="y", scale=2.4)
    _add(scene, "carcass_deck", deck, m_walnut, (0.0, plinth_top + PANEL / 2.0, 0.015))

    back = beveled_box([CARCASS_W - 2 * PANEL, CARCASS_H - plinth_top - 2 * PANEL, 0.008],
                       bevel=0.0015, segments=2, uv_scale=2.2)
    back = planar_uv(back, axis="z", scale=2.2)
    _add(scene, "back_panel", back, m_walnut,
         (0.0, plinth_top + (CARCASS_H - plinth_top) / 2.0, -CARCASS_D / 2.0 + 0.012))

    # rear ventilation: two groups of three slots near the top (reference back view)
    slot = beveled_box([0.085, 0.008, 0.006], bevel=0.0012, segments=2, uv_scale=8.0)
    for grp, gx in ((1, -0.210), (2, 0.210)):
        for i in range(3):
            _add(scene, f"vent_slot_{grp}_{i + 1}", slot.copy(), m_vent,
                 (gx, CARCASS_H - 0.075 - i * 0.020, -CARCASS_D / 2.0 + 0.006))

    # --- 2. recessed plinth frame + levelling glides --------------------------------
    plinth_front = beveled_box([CARCASS_W - 2 * PLINTH_SETBACK, PLINTH_H, PANEL], bevel=0.002, segments=2, uv_scale=3.0)
    plinth_front = planar_uv(plinth_front, axis="x", scale=3.0)
    _add(scene, "plinth_front", plinth_front, m_walnut_trim,
         (0.0, PLINTH_H / 2.0, FRONT_Z - PLINTH_SETBACK - PANEL / 2.0))

    plinth_side = beveled_box([PANEL, PLINTH_H, CARCASS_D - 2 * PLINTH_SETBACK], bevel=0.002, segments=2, uv_scale=3.0)
    plinth_side = planar_uv(plinth_side, axis="z", scale=3.0)
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        _add(scene, f"plinth_side_{tag}", plinth_side.copy(), m_walnut_trim,
             (sx * (CARCASS_W / 2.0 - PLINTH_SETBACK - PANEL / 2.0), PLINTH_H / 2.0, 0.0))

    plinth_back = beveled_box([CARCASS_W - 2 * PLINTH_SETBACK, PLINTH_H, PANEL], bevel=0.002, segments=2, uv_scale=3.0)
    plinth_back = planar_uv(plinth_back, axis="x", scale=3.0)
    _add(scene, "plinth_back", plinth_back, m_walnut_trim,
         (0.0, PLINTH_H / 2.0, -FRONT_Z + PLINTH_SETBACK + PANEL / 2.0))

    glide = revolved_solid(
        [(0.0, 0.0), (0.016, 0.0), (0.016, 0.012), (0.013, 0.015), (0.0, 0.015)],
        segments=20, uv_scale=10.0,
    )
    for i, (sx, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)), start=1):
        _add(scene, f"levelling_glide_{i}", glide.copy(), m_glide,
             (sx * (CARCASS_W / 2.0 - 0.070), 0.0, sz * (CARCASS_D / 2.0 - 0.065)))

    # --- 3. cornice ----------------------------------------------------------------
    cornice = beveled_box([CARCASS_W + 2 * CORNICE_OVER, CORNICE_H, CARCASS_D + 2 * CORNICE_OVER],
                          bevel=0.006, segments=3, uv_scale=2.2)
    cornice = planar_uv(cornice, axis="x", scale=2.2)
    _add(scene, "cornice", cornice, m_walnut_trim, (0.0, CARCASS_H + CORNICE_H / 2.0, 0.0))

    cornice_cap = beveled_box([CARCASS_W + CORNICE_OVER, 0.012, CARCASS_D + CORNICE_OVER],
                              bevel=0.004, segments=3, uv_scale=3.0)
    cornice_cap = planar_uv(cornice_cap, axis="y", scale=3.0)
    _add(scene, "cornice_cap", cornice_cap, m_walnut_trim, (0.0, CARCASS_H + CORNICE_H + 0.006, 0.0))

    # --- 4. doors, shadow gap, routed reveal, handles, escutcheon -------------------
    door_w = (CARCASS_W - 2 * PANEL - DOOR_GAP) / 2.0
    door_y = plinth_top + DOOR_INSET_BOTTOM + DOOR_H / 2.0
    door_z = FRONT_Z - DOOR_T / 2.0 + 0.001

    door_slab = beveled_box([door_w, DOOR_H, DOOR_T], bevel=0.0035, segments=3, uv_scale=2.2)
    door_slab = planar_uv(door_slab, axis="z", scale=2.2)
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        _add(scene, f"door_{tag}", door_slab.copy(), m_walnut,
             (sx * (door_w / 2.0 + DOOR_GAP / 2.0), door_y, door_z))

    # shaker reveal: a shallow routed band 14 mm inside each door edge
    reveal_w = door_w - 0.048
    reveal_h = DOOR_H - 0.048
    band_t = 0.0055
    reveal_h_top = beveled_box([reveal_w, band_t, 0.0035], bevel=0.001, segments=2, uv_scale=6.0)
    reveal_v = beveled_box([band_t, reveal_h, 0.0035], bevel=0.001, segments=2, uv_scale=6.0)
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        cx = sx * (door_w / 2.0 + DOOR_GAP / 2.0)
        face_z = door_z + DOOR_T / 2.0 - 0.0015
        for i, dy in enumerate((-reveal_h / 2.0, reveal_h / 2.0), start=1):
            _add(scene, f"door_{tag}_reveal_h{i}", reveal_h_top.copy(), m_vent, (cx, door_y + dy, face_z))
        for i, dx in enumerate((-reveal_w / 2.0, reveal_w / 2.0), start=1):
            _add(scene, f"door_{tag}_reveal_v{i}", reveal_v.copy(), m_vent, (cx + dx, door_y, face_z))

    # brushed-brass vertical bar handles, 240 mm, near the centre stiles
    bar = revolved_solid(
        [(0.0, 0.0), (0.0075, 0.0), (0.0075, 0.240), (0.0068, 0.244), (0.0, 0.244)],
        segments=20, uv_scale=8.0,
    )
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        cx = sx * (door_w / 2.0 + DOOR_GAP / 2.0)
        hx = cx - sx * (door_w / 2.0 - 0.055)
        _add(scene, f"handle_{tag}", bar.copy(), m_brass, (hx, HANDLE_Y - 0.122, door_z + DOOR_T / 2.0 + 0.020))
        for i, dy in enumerate((-0.108, 0.108), start=1):
            stand = revolved_solid(
                [(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.022), (0.0, 0.022)],
                segments=16, uv_scale=10.0,
            )
            _add(scene, f"handle_{tag}_standoff_{i}", stand, m_brass,
                 (hx, HANDLE_Y + dy, door_z + DOOR_T / 2.0), rotation_deg=(90.0, 0.0, 0.0))

    escutcheon = revolved_solid(
        [(0.0, 0.0), (0.011, 0.0), (0.011, 0.003), (0.008, 0.005), (0.0, 0.005)],
        segments=24, uv_scale=14.0,
    )
    _add(scene, "keyhole_escutcheon", escutcheon, m_brass,
         (-(door_w / 2.0 + DOOR_GAP / 2.0) + (door_w / 2.0 - 0.055), HANDLE_Y - 0.190,
          door_z + DOOR_T / 2.0), rotation_deg=(90.0, 0.0, 0.0))

    return scene
