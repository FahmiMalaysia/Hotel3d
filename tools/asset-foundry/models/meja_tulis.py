"""Meja Bilik — two-drawer console desk, reference-driven rebuild (shop id `meja_tulis`).

Reference sheet: `docs/ref/meja_tulis_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/meja_tulis/`.

Reference features reproduced:

* mahogany top with a moulded lip that stands 4 mm proud of the apron all round;
* two drawer faces with brass bar pulls and brass keyhole escutcheons, set in a dark gap line;
* turned, tapered legs with a bead collar under the apron and brass ferrules at the floor;
* front, side and rear aprons, side stretcher rails and four corner blocks under the top.

Envelope kept from the shipped model so room placement and the chair pairing do not move:
1.26 m wide x 0.75 m tall x 0.64 m deep.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    lathe,
    planar_uv,
    revolved_solid,
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) -------------------------------------------------
W, D = 1.260, 0.640
TOP_Y = 0.750
TOP_T = 0.030
APRON_TOP = TOP_Y - TOP_T
APRON_H = 0.100
LEG_TOP = APRON_TOP - APRON_H + 0.008
LEG_INSET = 0.062
LEG_R_TOP, LEG_R_NECK, LEG_R_FOOT = 0.032, 0.021, 0.016
FERRULE_H = 0.046


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_mahog = registry.register(
        "desk_mahogany", preset="wood", albedo_path=TEX_DIR / "walnut_satin.png",
        max_dim=512, jpeg_quality=86, base_color=(238, 214, 198, 255), roughness=0.42, metallic=0.0,
    )
    m_leg = registry.register(
        "desk_leg_wood", preset="wood", albedo_path=TEX_DIR / "walnut_satin_vertical.png",
        max_dim=256, jpeg_quality=84, base_color=(228, 202, 186, 255), roughness=0.44, metallic=0.0,
    )
    m_inner = registry.register(
        "desk_inner_wood", preset="wood", albedo_path=TEX_DIR / "walnut_grain.png",
        max_dim=256, jpeg_quality=82, base_color=(166, 146, 134, 255), roughness=0.62, metallic=0.0,
    )
    m_brass = registry.register(
        "desk_brass", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.26, metallic=0.94,
    )
    m_gap = registry.register(
        "desk_gap_black", preset="paint", base_color=(24, 20, 18, 255), roughness=0.72, metallic=0.0,
    )

    scene = trimesh.Scene()

    # --- top + moulded lip -------------------------------------------------------
    top = beveled_box([W, TOP_T, D], bevel=0.0055, segments=3, uv_scale=1.0)
    planar_uv(top, axis="y", scale=1.1)
    _add(scene, "top", top, m_mahog, (0.0, TOP_Y - TOP_T / 2.0, 0.0))

    lip = beveled_box([W + 0.004, 0.0125, D + 0.004], bevel=0.0035, segments=2, uv_scale=1.2)
    _add(scene, "top_mould", lip, m_mahog, (0.0, APRON_TOP - 0.0045, 0.0))

    # --- aprons ------------------------------------------------------------------
    front_apron = beveled_box([W - 0.104, APRON_H, 0.024], bevel=0.0035, segments=2, uv_scale=1.4)
    planar_uv(front_apron, axis="z", scale=1.4)
    _add(scene, "apron_front", front_apron, m_mahog, (0.0, APRON_TOP - APRON_H / 2.0, D / 2.0 - 0.030))

    back_apron = beveled_box([W - 0.104, APRON_H, 0.024], bevel=0.0035, segments=2, uv_scale=1.4)
    _add(scene, "apron_back", back_apron, m_mahog, (0.0, APRON_TOP - APRON_H / 2.0, -(D / 2.0 - 0.030)))

    for tag, sx in (("left", -1.0), ("right", 1.0)):
        side = beveled_box([0.024, APRON_H, D - 0.068], bevel=0.0035, segments=2, uv_scale=1.4)
        _add(scene, f"apron_{tag}", side, m_mahog,
             (sx * (W / 2.0 - 0.030), APRON_TOP - APRON_H / 2.0, 0.0))

    # --- drawer stack: dark gap plate, two faces, brass pulls + escutcheons ------
    gap = beveled_box([1.060, APRON_H - 0.006, 0.006], bevel=0.0015, segments=1, uv_scale=2.0)
    _add(scene, "drawer_gap", gap, m_gap, (0.0, APRON_TOP - APRON_H / 2.0, D / 2.0 - 0.0285))

    face_w = (1.060 - 0.028) / 2.0
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        face = beveled_box([face_w, APRON_H - 0.014, 0.019], bevel=0.0030, segments=2, uv_scale=1.4)
        planar_uv(face, axis="z", scale=1.6)
        cx = sx * (face_w / 2.0 + 0.008)
        _add(scene, f"drawer_face_{tag}", face, m_mahog,
             (cx, APRON_TOP - APRON_H / 2.0, D / 2.0 - 0.020))

        pull = _bar_pull(0.150)
        _add(scene, f"drawer_pull_{tag}", pull, m_brass,
             (cx, APRON_TOP - APRON_H / 2.0 + 0.016, D / 2.0 - 0.008))

        esc = _escutcheon()
        _add(scene, f"drawer_keyhole_{tag}", esc, m_brass,
             (cx, APRON_TOP - APRON_H / 2.0 - 0.019, D / 2.0 - 0.0098))

        box = _drawer_box(face_w - 0.030, 0.086, 0.300)
        _add(scene, f"drawer_box_{tag}", box, m_inner,
             (cx, APRON_TOP - APRON_H / 2.0, D / 2.0 - 0.020 - 0.170))

    # --- legs and ferrules -------------------------------------------------------
    leg_profile = [
        (LEG_R_TOP, 0.0),
        (LEG_R_TOP, 0.036),
        (LEG_R_TOP - 0.004, 0.046),
        (LEG_R_NECK + 0.006, 0.058),
        (LEG_R_NECK, 0.088),
        (LEG_R_NECK + 0.0025, 0.104),
        (LEG_R_NECK, 0.124),
        (LEG_R_NECK + 0.009, LEG_TOP * 0.55),
        (LEG_R_TOP - 0.002, LEG_TOP * 0.86),
        (LEG_R_TOP, LEG_TOP),
    ]
    leg_positions = [
        (-(W / 2.0 - LEG_INSET), -(D / 2.0 - LEG_INSET)),
        (W / 2.0 - LEG_INSET, -(D / 2.0 - LEG_INSET)),
        (-(W / 2.0 - LEG_INSET), D / 2.0 - LEG_INSET),
        (W / 2.0 - LEG_INSET, D / 2.0 - LEG_INSET),
    ]
    for i, (lx, lz) in enumerate(leg_positions, start=1):
        leg = lathe(leg_profile, segments=18, uv_scale=3.2)
        _add(scene, f"leg_{i}", leg, m_leg, (lx, FERRULE_H - 0.006, lz))

        ferrule = lathe([(LEG_R_FOOT + 0.002, 0.0), (LEG_R_FOOT + 0.004, 0.004),
                         (LEG_R_TOP * 0.94, FERRULE_H - 0.004), (LEG_R_TOP * 0.94, FERRULE_H)], segments=18)
        _add(scene, f"ferrule_{i}", ferrule, m_brass, (lx, 0.0, lz))

    # --- side stretcher rails + corner blocks ------------------------------------
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        rail = beveled_box([0.022, 0.040, D - 0.180], bevel=0.0035, segments=2, uv_scale=1.6)
        _add(scene, f"side_rail_{tag}", rail, m_mahog,
             (sx * (W / 2.0 - 0.062), APRON_TOP - APRON_H - 0.014, 0.0))

    for i, (bx, bz) in enumerate(leg_positions, start=1):
        block = beveled_box([0.086, 0.030, 0.086], bevel=0.004, segments=1, uv_scale=2.0)
        ang = 45.0 if (bx * bz) > 0 else -45.0
        _add(scene, f"corner_block_{i}", block, m_inner,
             (bx * 0.86, APRON_TOP - 0.017, bz * 0.86), rotation_deg=(0.0, ang, 0.0))

    return scene


def _bar_pull(width: float) -> trimesh.Trimesh:
    """Brass bar pull standing on two turned standoffs."""
    half = width / 2.0
    bar = sweep_tube(
        [(-half, 0.0, 0.0), (-half * 0.7, 0.0, 0.008), (0.0, 0.0, 0.011),
         (half * 0.7, 0.0, 0.008), (half, 0.0, 0.0)],
        radius=0.0055, segments=10, cap_ends=True, uv_scale=8.0,
    )
    parts = [bar]
    for sx in (-1.0, 1.0):
        stand = revolved_solid([(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.004), (0.0038, 0.006), (0.0, 0.006)],
                               segments=10)
        parts.append(apply_transform(stand, position=(sx * half, 0.0, 0.0), rotation_deg=(90.0, 0.0, 0.0)))
    return trimesh.util.concatenate(parts)


def _escutcheon() -> trimesh.Trimesh:
    plate = revolved_solid([(0.0, 0.0), (0.0125, 0.0), (0.0125, 0.0022), (0.0, 0.0026)], segments=14)
    boss = revolved_solid([(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.0026), (0.0, 0.0030)], segments=12)
    return trimesh.util.concatenate([
        apply_transform(plate, rotation_deg=(90.0, 0.0, 0.0)),
        apply_transform(boss, position=(0.0, 0.0, 0.0026), rotation_deg=(90.0, 0.0, 0.0)),
    ])


def _drawer_box(w: float, h: float, depth: float) -> trimesh.Trimesh:
    shell = beveled_box([w, h, depth], bevel=0.002, segments=1, uv_scale=2.0)
    return shell


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)
