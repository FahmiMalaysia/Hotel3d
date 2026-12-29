"""Kerusi — walnut and linen side chair, reference-driven rebuild (shop id `kerusi_kayu`).

Reference sheet: `docs/ref/kerusi_kayu_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/kerusi_kayu/`.

Reference features reproduced:

* solid walnut frame with an upholstered linen seat pad and a curved upholstered back panel;
* two continuous rear posts that rake back and carry the curved top rail;
* tapered front legs with brass ferrules at the floor;
* four seat aprons, three stretcher rails, four corner blocks and a black dust cover under
  the seat (visible in the sheet's bottom cell).

Envelope kept from the shipped model: 0.46 m wide x 0.88 m tall x 0.47 m deep, seat height
0.48 m so it still tucks under `meja_tulis`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    ensure_outward_normals,
    lathe,
    loft,
    planar_uv,
    revolved_solid,
    remove_degenerate_faces,
    sculpted_cushion,
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) -------------------------------------------------
W = 0.460
D = 0.470
SEAT_W, SEAT_D = 0.440, 0.420
FRAME_TOP = 0.435
FRAME_T = 0.042
CUSHION_T = 0.050
SEAT_Z_FRONT, SEAT_Z_BACK = 0.205, -0.205
BACK_TOP = 0.880
BACK_Z = -0.228
LEG_X = 0.196


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_walnut = registry.register(
        "chair_walnut", preset="wood", albedo_path=TEX_DIR / "walnut_satin.png",
        max_dim=512, jpeg_quality=86, base_color=(196, 168, 150, 255), roughness=0.44, metallic=0.0,
    )
    m_walnut_v = registry.register(
        "chair_walnut_leg", preset="wood", albedo_path=TEX_DIR / "walnut_satin_vertical.png",
        max_dim=256, jpeg_quality=84, base_color=(190, 162, 144, 255), roughness=0.46, metallic=0.0,
    )
    m_linen = registry.register(
        "chair_linen", preset="fabric", albedo_path=TEX_DIR / "linen_taupe.png",
        max_dim=256, jpeg_quality=84, base_color=(214, 200, 184, 255), roughness=0.90, metallic=0.0,
    )
    m_brass = registry.register(
        "chair_brass", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=192, jpeg_quality=82, roughness=0.26, metallic=0.94,
    )
    m_dust = registry.register(
        "chair_dust_black", preset="paint", base_color=(28, 28, 30, 255), roughness=0.88, metallic=0.0,
    )

    scene = trimesh.Scene()

    # --- seat frame + cushion ----------------------------------------------------
    frame = beveled_box([SEAT_W, FRAME_T, SEAT_D], bevel=0.006, segments=2, uv_scale=2.0)
    planar_uv(frame, axis="y", scale=1.0)
    _add(scene, "seat_frame", frame, m_walnut, (0.0, FRAME_TOP - FRAME_T / 2.0, 0.0))

    cushion = remove_degenerate_faces(
        sculpted_cushion([SEAT_W - 0.008, CUSHION_T, SEAT_D - 0.010],
                         segments=(18, 12), roundness=0.34, uv_scale=2.2),
        min_area=1e-8,
    )
    _add(scene, "seat_cushion", cushion, m_linen, (0.0, FRAME_TOP + CUSHION_T / 2.0 - 0.004, 0.0))

    dust = beveled_box([SEAT_W - 0.030, 0.004, SEAT_D - 0.030], bevel=0.0015, segments=1, uv_scale=2.0)
    _add(scene, "dust_cover", dust, m_dust, (0.0, FRAME_TOP - FRAME_T - 0.001, 0.0))

    # --- aprons ------------------------------------------------------------------
    apron_h = 0.072
    apron_y = FRAME_TOP - FRAME_T - apron_h / 2.0 + 0.002
    for tag, zz in (("front", SEAT_Z_FRONT - 0.026), ("back", SEAT_Z_BACK + 0.026)):
        apron = beveled_box([SEAT_W - 0.060, apron_h, 0.022], bevel=0.003, segments=2, uv_scale=2.0)
        _add(scene, f"apron_{tag}", apron, m_walnut, (0.0, apron_y, zz))
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        apron = beveled_box([0.022, apron_h, SEAT_D - 0.084], bevel=0.003, segments=2, uv_scale=2.0)
        _add(scene, f"apron_{tag}", apron, m_walnut, (sx * (SEAT_W / 2.0 - 0.026), apron_y, 0.0))

    # --- front legs with brass ferrules -----------------------------------------
    leg_profile = [
        (0.0235, 0.0), (0.0235, 0.040), (0.0205, 0.052), (0.0185, 0.090),
        (0.0170, 0.180), (0.0185, 0.300), (0.0215, FRAME_TOP - FRAME_T - 0.010),
        (0.0235, FRAME_TOP - FRAME_T + 0.006),
    ]
    for tag, sx in (("l", -1.0), ("r", 1.0)):
        leg = lathe(leg_profile, segments=16, uv_scale=3.6)
        _add(scene, f"leg_front_{tag}", leg, m_walnut_v, (sx * LEG_X, 0.0, SEAT_Z_FRONT - 0.024))

        ferrule = lathe([(0.0164, 0.0), (0.0176, 0.004), (0.0228, 0.042), (0.0228, 0.050)], segments=16)
        _add(scene, f"ferrule_front_{tag}", ferrule, m_brass, (sx * LEG_X, 0.0, SEAT_Z_FRONT - 0.024))

    # --- rear posts (continuous, raked) -----------------------------------------
    for tag, sx in (("l", -1.0), ("r", 1.0)):
        x = sx * LEG_X
        post = sweep_tube(
            [(x, 0.0, SEAT_Z_BACK + 0.006),
             (x, 0.150, SEAT_Z_BACK - 0.001),
             (x, 0.330, SEAT_Z_BACK - 0.009),
             (x, 0.520, SEAT_Z_BACK - 0.014),
             (x, 0.700, SEAT_Z_BACK - 0.018),
             (x, BACK_TOP - 0.030, BACK_Z + 0.004),
             (x, BACK_TOP, BACK_Z + 0.008)],
            radius=[0.0245, 0.0232, 0.0215, 0.0198, 0.0186, 0.0175, 0.0168],
            segments=14, cap_ends=True, uv_scale=4.0,
        )
        _add(scene, f"post_rear_{tag}", post, m_walnut_v)

        ferrule = lathe([(0.0170, 0.0), (0.0182, 0.004), (0.0246, 0.042), (0.0246, 0.050)], segments=16)
        _add(scene, f"ferrule_rear_{tag}", ferrule, m_brass, (sx * LEG_X, 0.0, SEAT_Z_BACK + 0.006))

    # --- back panel: two curved faces around a frame ----------------------------
    panel_z = BACK_Z + 0.030
    panel = remove_degenerate_faces(
        sculpted_cushion([0.372, 0.290, 0.056], segments=(20, 14), roundness=0.34, uv_scale=2.4),
        min_area=1e-8,
    )
    _add(scene, "back_panel", panel, m_linen, (0.0, 0.690, panel_z))

    top_rail = sweep_tube(
        [(-0.196, BACK_TOP - 0.006, BACK_Z + 0.010),
         (-0.110, BACK_TOP + 0.002, BACK_Z + 0.004),
         (0.0, BACK_TOP + 0.004, BACK_Z + 0.001),
         (0.110, BACK_TOP + 0.002, BACK_Z + 0.004),
         (0.196, BACK_TOP - 0.006, BACK_Z + 0.010)],
        radius=0.0165, segments=14, cap_ends=True, uv_scale=6.0,
    )
    _add(scene, "top_rail", top_rail, m_walnut)

    lower_rail = beveled_box([0.372, 0.028, 0.036], bevel=0.004, segments=2, uv_scale=2.4)
    _add(scene, "back_lower_rail", lower_rail, m_walnut, (0.0, 0.548, panel_z + 0.002))

    # --- stretchers + corner blocks ----------------------------------------------
    stretch_y = 0.150
    for tag, zz in (("front", SEAT_Z_FRONT - 0.024), ("back", SEAT_Z_BACK + 0.006)):
        rail = beveled_box([SEAT_W - 0.060, 0.024, 0.020], bevel=0.003, segments=2, uv_scale=2.2)
        _add(scene, f"stretcher_{tag}", rail, m_walnut, (0.0, stretch_y, zz))
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        rail = beveled_box([0.020, 0.024, SEAT_D - 0.078], bevel=0.003, segments=2, uv_scale=2.2)
        _add(scene, f"stretcher_{tag}", rail, m_walnut, (sx * (SEAT_W / 2.0 - 0.024), stretch_y, 0.0))

    corners = [
        (-1.0, 1.0), (1.0, 1.0), (-1.0, -1.0), (1.0, -1.0),
    ]
    for i, (sx, sz) in enumerate(corners, start=1):
        block = beveled_box([0.078, 0.026, 0.078], bevel=0.0035, segments=1, uv_scale=2.4)
        ang = 45.0 if (sx * sz) > 0 else -45.0
        _add(scene, f"corner_block_{i}", block, m_walnut,
             (sx * (SEAT_W / 2.0 - 0.052), FRAME_TOP - FRAME_T - 0.014, sz * (SEAT_D / 2.0 - 0.052)),
             rotation_deg=(0.0, ang, 0.0))

    return scene


def _back_panel(width: float, height: float, depth: float) -> trimesh.Trimesh:
    """Barrel-curved upholstered panel: lofted horizontal arcs (front bulge, flat back)."""
    rings = []
    n = 24
    for k in range(6):
        t = k / 5.0
        y = -height / 2.0 + height * t
        taper = 1.0 - 0.10 * (2.0 * t - 1.0) ** 2
        pts = []
        for i in range(n):
            u = i / (n - 1)
            x = (width / 2.0) * taper * (2.0 * u - 1.0)
            z = depth / 2.0 - depth * 0.38 * (1.0 - (2.0 * u - 1.0) ** 2)
            pts.append([x, y, z])
        for i in range(n - 2, 0, -1):
            u = i / (n - 1)
            x = (width / 2.0) * taper * (2.0 * u - 1.0)
            z = -depth / 2.0 + depth * 0.12 * (1.0 - (2.0 * u - 1.0) ** 2)
            pts.append([x, y, z])
        rings.append(np.array(pts))
    panel = loft(rings, cap_ends=True, uv_scale=2.6)
    ensure_outward_normals(panel)
    return panel


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)
