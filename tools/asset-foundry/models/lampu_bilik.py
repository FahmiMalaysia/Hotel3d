"""Lampu Bilik — hotel bedside table lamp, reference-driven rebuild.

Reference sheet: `docs/ref/lampu_bilik_sixview.png` (generated for this asset; the user supplied no
original photo, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/lamp/`.

Reference features reproduced (measured off the sheet):

* brushed-brass base disc with a dark felt pad and four small rubber feet underneath;
* knurled brass collar at the foot of the column;
* slim brass column that tapers upward to a turned ball joint;
* off-white linen drum shade with brass trim rings top and bottom;
* three brass spider arms and an inner ring carrying the shade (visible in the top view);
* braided cord leaving the base and lying on the floor.

Only existing Asset Foundry operators are used (`foundry/mesh_ops.py`, `foundry/components.py`).
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    loft,
    planar_uv,
    revolved_solid,
    lathe,
    solidify_shell,
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) ------------------------------------------------
FOOT_H = 0.004
PAD_H = 0.003
BASE_R, BASE_H = 0.065, 0.022
BASE_Y = FOOT_H + PAD_H
COLLAR_R, COLLAR_H = 0.023, 0.030
COLUMN_Y0 = BASE_Y + BASE_H + COLLAR_H          # 0.059
COLUMN_Y1 = 0.388   # column carries the shade spider at the top of the drum
COLUMN_R0, COLUMN_R1 = 0.0175, 0.0082
BALL_R, BALL_Y = 0.0150, 0.404
SHADE_Y0, SHADE_Y1 = 0.238, 0.432
SHADE_R0, SHADE_R1 = 0.132, 0.086
SHADE_T = 0.004
SPIDER_Y = 0.406
SPIDER_R = 0.088


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _ring_band(inner_r: float, outer_r: float, y0: float, y1: float, segments: int = 48,
               uv_scale: float = 6.0) -> trimesh.Trimesh:
    """Cylindrical brass trim sleeve (annulus with real wall, no axial cap discs).

    `lathe` caps a profile that has a non-zero start radius by fanning a disc to the
    axis, which would block the shade opening; a solidified open cylinder gives the
    same visual band as a genuine hollow annulus.
    """
    sleeve = lathe([(outer_r, y0), (outer_r, y1)], segments=segments, uv_scale=uv_scale, cap_ends=False)
    return solidify_shell(sleeve, thickness=max(0.0008, outer_r - inner_r), radial_axis="y", uv_scale=uv_scale)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_brass = registry.register(
        "brass_brushed", preset="metal", albedo_path=TEX_DIR / "brass_brushed.png",
        max_dim=256, jpeg_quality=84, roughness=0.34, metallic=0.90,
    )
    m_linen = registry.register(
        "lampshade_linen", preset="fabric", albedo_path=TEX_DIR / "linen_cream.png",
        max_dim=256, jpeg_quality=84, base_color=(246, 240, 230, 255), roughness=0.94,
    )
    m_felt = registry.register(
        "base_felt_pad", preset="fabric", base_color=(30, 28, 26, 255), roughness=0.98,
    )
    m_rubber = registry.register(
        "foot_rubber", preset="fabric", base_color=(22, 22, 24, 255), roughness=0.95,
    )
    m_cord = registry.register(
        "cord_braid", preset="fabric", albedo_path=TEX_DIR / "linen_taupe.png",
        max_dim=128, jpeg_quality=82, base_color=(150, 132, 112, 255), roughness=0.92,
    )

    scene = trimesh.Scene()

    # --- 1. base: disc + felt pad + four rubber feet --------------------------------
    base = revolved_solid(
        [(0.0, 0.0), (BASE_R - 0.004, 0.0), (BASE_R, 0.003), (BASE_R, BASE_H - 0.004),
         (BASE_R - 0.004, BASE_H), (0.0, BASE_H)],
        segments=56, uv_scale=5.0,
    )
    _add(scene, "base_disc", base, m_brass, (0.0, BASE_Y, 0.0))

    pad = revolved_solid(
        [(0.0, 0.0), (BASE_R - 0.0015, 0.0), (BASE_R - 0.0015, PAD_H), (0.0, PAD_H)],
        segments=48, uv_scale=5.0,
    )
    _add(scene, "base_felt_pad", pad, m_felt, (0.0, FOOT_H, 0.0))

    foot_profile = [(0.0, 0.0), (0.0060, 0.0), (0.0060, FOOT_H), (0.0, FOOT_H)]
    for i, (sx, sz) in enumerate(((0.040, 0.040), (-0.040, 0.040), (-0.040, -0.040), (0.040, -0.040)), start=1):
        _add(scene, f"base_foot_{i}", revolved_solid(foot_profile, segments=16, uv_scale=12.0),
             m_rubber, (sx, 0.0, sz))

    # --- 2. knurled collar + tapered column + ball joint ---------------------------
    collar = revolved_solid(
        [(0.0, 0.0), (COLLAR_R, 0.0), (COLLAR_R, 0.004), (COLLAR_R - 0.0015, 0.006),
         (COLLAR_R, 0.008), (COLLAR_R, COLLAR_H - 0.004), (COLLAR_R - 0.003, COLLAR_H), (0.0, COLLAR_H)],
        segments=40, uv_scale=8.0,
    )
    _add(scene, "knurled_collar", collar, m_brass, (0.0, BASE_Y + BASE_H, 0.0))

    rings = []
    steps = 12
    for i in range(steps + 1):
        t = i / steps
        y = COLUMN_Y0 + (COLUMN_Y1 - COLUMN_Y0) * t
        r = COLUMN_R0 + (COLUMN_R1 - COLUMN_R0) * (t ** 0.85)
        ang = [j * 2.0 * 3.141592653589793 / 32 for j in range(32)]
        import numpy as np

        ring = np.array([[r * np.cos(a), y, r * np.sin(a)] for a in ang])
        rings.append(ring)
    _add(scene, "column", loft(rings, cap_ends=True, uv_scale=6.0), m_brass)

    ball = revolved_solid(
        [(0.0, 0.0), (BALL_R * 0.55, 0.002), (BALL_R * 0.92, 0.008), (BALL_R, 0.015),
         (BALL_R * 0.92, 0.022), (BALL_R * 0.55, 0.028), (0.0, BALL_Y - COLUMN_Y1)],
        segments=32, uv_scale=10.0,
    )
    _add(scene, "ball_joint", ball, m_brass, (0.0, COLUMN_Y1, 0.0))

    # --- 3. three-arm spider that carries the shade --------------------------------
    spider_ring = _ring_band(SPIDER_R - 0.006, SPIDER_R, 0.0, 0.004, segments=48, uv_scale=10.0)
    _add(scene, "spider_ring", spider_ring, m_brass, (0.0, SPIDER_Y, 0.0))
    import math

    for i in range(3):
        ang = math.radians(30.0 + 120.0 * i)
        arm = beveled_box([SPIDER_R - 0.004, 0.004, 0.008], bevel=0.0012, segments=2, uv_scale=10.0)
        # move the bar out along +X first, then spin it about the column axis so all
        # three arms radiate from the ball joint and meet the inner ring
        arm = apply_transform(arm, position=((SPIDER_R - 0.004) / 2.0, 0.0, 0.0))
        arm = apply_transform(arm, rotation_deg=(0.0, math.degrees(ang), 0.0))
        _add(scene, f"spider_arm_{i + 1}", arm, m_brass, (0.0, SPIDER_Y + 0.002, 0.0))

    # --- 4. linen drum shade with brass trim rings ---------------------------------
    # open cone surface first, then real wall thickness so the shade is a hollow
    # drum that reads correctly from above and below without any DoubleSide material
    shade_surface = lathe([(SHADE_R0, SHADE_Y0), (SHADE_R1, SHADE_Y1)],
                          segments=64, uv_scale=4.0, cap_ends=False)
    shade = solidify_shell(shade_surface, thickness=SHADE_T, radial_axis="y", uv_scale=4.0)
    _add(scene, "shade", shade, m_linen)

    _add(scene, "shade_trim_bottom", _ring_band(SHADE_R0 - 0.006, SHADE_R0 + 0.002, -0.005, 0.004),
         m_brass, (0.0, SHADE_Y0, 0.0))
    _add(scene, "shade_trim_top", _ring_band(SHADE_R1 - 0.006, SHADE_R1 + 0.002, -0.004, 0.004),
         m_brass, (0.0, SHADE_Y1, 0.0))

    # --- 5. braided cord leaving the base -----------------------------------------
    cord_path = [
        [0.0, BASE_Y + BASE_H * 0.55, -BASE_R + 0.010],
        [0.0, BASE_Y + BASE_H * 0.35, -BASE_R - 0.024],
        [0.012, 0.020, -BASE_R - 0.062],
        [0.026, 0.0075, -BASE_R - 0.098],
        [0.012, 0.0055, -BASE_R - 0.130],
        [-0.004, 0.0055, -BASE_R - 0.158],
        [0.000, 0.0055, -BASE_R - 0.246],
    ]
    _add(scene, "cord", sweep_tube(cord_path, radius=0.0038, segments=10, cap_ends=True, uv_scale=12.0),
         m_cord)

    return scene
