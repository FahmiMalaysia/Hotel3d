"""Katil Bujang — hotel single bed (90 x 195 cm), reference-driven rebuild.

Reference sheet: `docs/ref/katil_bujang_sixview.png` (generated for this asset; no user photo was
supplied, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/bed_single/`.

Reference features reproduced (measured off the sheet):

* dark walnut frame: square tapered legs with brass socks, low foot rail, slim side rails;
* tall upholstered headboard with THREE horizontal linen channels between two walnut posts;
* crisp white duvet folded back at the head end, two stacked white pillows;
* mattress sitting inside the frame with a visible 20 cm side;
* underside: dark felt dust cover with five pale timber bed slats (bottom view).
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
RAIL_TOP = 0.340
RAIL_BOTTOM = 0.250   # reference rail is a slim band under the mattress
MATTRESS = (0.900, 0.200, 1.880)
MATTRESS_Y = RAIL_TOP
FRAME_X = 0.465
FRAME_Z = 0.955
LEG_SIZE = (0.046, 0.040)
SOCK_H = 0.070
HEADBOARD_TOP = 0.950
POST_SIZE = 0.048
CHANNELS = 4
CHANNEL_GAP = 0.012


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _tapered_leg(bottom: float, top: float, y0: float, y1: float) -> trimesh.Trimesh:
    """Square tapered leg built as a loft of rounded rectangles."""
    import numpy as np

    from foundry.mesh_ops import loft, rounded_rect_ring

    rings = []
    steps = 6
    for i in range(steps + 1):
        t = i / steps
        size = bottom + (top - bottom) * t
        y = y0 + (y1 - y0) * t
        ring = np.asarray(rounded_rect_ring(size, size, radius=size * 0.16, corner_segments=3, y=y))
        rings.append(ring)
    return loft(rings, cap_ends=True, uv_scale=2.6)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_wood = registry.register(
        "walnut_bed_frame", preset="wood", albedo_path=TEX_DIR / "walnut_grain.png",
        max_dim=512, jpeg_quality=84, roughness=0.46,
    )
    m_linen = registry.register(
        "headboard_linen", preset="fabric", albedo_path=TEX_DIR / "linen_cream.png",
        max_dim=256, jpeg_quality=86, base_color=(255, 255, 255, 255), roughness=0.92,
    )
    m_white = registry.register(
        "bed_white_linen", preset="bedding", albedo_path=TEX_DIR / "bedding_white.png",
        max_dim=512, jpeg_quality=86, base_color=(255, 255, 255, 255), roughness=0.95,
    )
    m_brass = registry.register(
        "brass_sock", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.30, metallic=0.90,
    )
    m_pine = registry.register(
        "pine_slat", preset="wood", base_color=(214, 186, 148, 255), roughness=0.72,
    )
    m_felt = registry.register(
        "underfelt", preset="fabric", base_color=(36, 33, 30, 255), roughness=0.98,
    )

    scene = trimesh.Scene()

    # --- 1. legs + brass socks -----------------------------------------------------
    leg_h = RAIL_TOP - SOCK_H
    for lx, tag_x in ((-FRAME_X, "left"), (FRAME_X, "right")):
        for lz, tag_z in ((FRAME_Z, "foot"), (-FRAME_Z, "head")):
            _add(scene, f"leg_{tag_z}_{tag_x}_wood", _tapered_leg(0.042, LEG_SIZE[0], SOCK_H, RAIL_TOP),
                 m_wood, (lx, 0.0, lz))
            sock = revolved_solid(
                [(0.0, 0.0), (0.0250, 0.0), (0.0250, SOCK_H - 0.006), (0.0235, SOCK_H), (0.0, SOCK_H)],
                segments=24, uv_scale=6.0,
            )
            _add(scene, f"leg_{tag_z}_{tag_x}_sock", sock, m_brass, (lx, 0.0, lz))

    # --- 2. frame rails ------------------------------------------------------------
    rail_h = RAIL_TOP - RAIL_BOTTOM
    rail_cy = RAIL_BOTTOM + rail_h / 2.0
    side_rail = beveled_box([0.030, rail_h, 2 * FRAME_Z - 0.030], bevel=0.004, segments=3, uv_scale=2.4)
    side_rail = planar_uv(side_rail, axis="x", scale=2.4)
    _add(scene, "side_rail_left", side_rail, m_wood, (-FRAME_X, rail_cy, 0.0))
    _add(scene, "side_rail_right", side_rail.copy(), m_wood, (FRAME_X, rail_cy, 0.0))

    foot_rail = beveled_box([2 * FRAME_X - 0.030, 0.180, 0.030], bevel=0.004, segments=3, uv_scale=2.4)
    foot_rail = planar_uv(foot_rail, axis="z", scale=2.4)
    _add(scene, "foot_rail", foot_rail, m_wood, (0.0, RAIL_TOP - 0.090, FRAME_Z))

    # --- 3. upholstered headboard: two posts + three linen channels ----------------
    post = beveled_box([POST_SIZE, HEADBOARD_TOP - RAIL_TOP, POST_SIZE], bevel=0.004, segments=3, uv_scale=2.6)
    _add(scene, "headboard_post_left", post, m_wood, (-FRAME_X, (RAIL_TOP + HEADBOARD_TOP) / 2.0, -FRAME_Z))
    _add(scene, "headboard_post_right", post.copy(), m_wood, (FRAME_X, (RAIL_TOP + HEADBOARD_TOP) / 2.0, -FRAME_Z))

    inner_top = HEADBOARD_TOP - 0.012
    inner_bottom = RAIL_TOP + 0.030
    total_h = inner_top - inner_bottom
    ch_h = (total_h - CHANNEL_GAP * (CHANNELS - 1)) / CHANNELS
    for i in range(CHANNELS):
        y0 = inner_bottom + i * (ch_h + CHANNEL_GAP)
        cushion = sculpted_cushion(
            (2 * FRAME_X - 0.020, ch_h, 0.058), segments=(26, 10),
            roundness=0.26, pinch_seam=0.0, uv_scale=6.0,
        )
        _add(scene, f"headboard_channel_{i + 1}", cushion, m_linen,
             (0.0, y0 + ch_h / 2.0, -FRAME_Z + 0.010))

    # --- 4. mattress, duvet, pillows ----------------------------------------------
    mattress = sculpted_cushion(MATTRESS, segments=(30, 14), roundness=0.14, pinch_seam=0.0, uv_scale=4.0)
    _add(scene, "mattress", mattress, m_white, (0.0, MATTRESS_Y + MATTRESS[1] / 2.0, 0.0))

    duvet = draped_duvet(width=0.884, length=1.440, thickness=0.062, drop=0.150, fold_depth=0.012,
                         segments=(26, 24), uv_scale=5.0, flare=0.02)
    _add(scene, "duvet", duvet, m_white, (0.0, MATTRESS_Y + MATTRESS[1] + 0.004, 0.185))

    pillow_a = sculpted_cushion((0.600, 0.165, 0.360), segments=(28, 14), roundness=0.55, uv_scale=6.0)
    _add(scene, "pillow_1", pillow_a, m_white,
         (0.0, MATTRESS_Y + MATTRESS[1] + 0.062, -0.660), rotation_deg=(-6.0, 0.0, 0.0))
    pillow_b = sculpted_cushion((0.545, 0.150, 0.325), segments=(28, 14), roundness=0.56, uv_scale=6.0)
    _add(scene, "pillow_2", pillow_b, m_white,
         (0.0, MATTRESS_Y + MATTRESS[1] + 0.150, -0.690), rotation_deg=(-10.0, 0.0, 0.0))

    # --- 5. bed slats + felt under-cover -------------------------------------------
    felt = beveled_box([2 * FRAME_X - 0.070, 0.004, 2 * FRAME_Z - 0.090], bevel=0.0015, segments=2, uv_scale=6.0)
    _add(scene, "dust_cover", felt, m_felt, (0.0, 0.332, 0.0))

    # slat cleats screwed to the inside of each side rail (slats never touch the rail face)
    cleat = beveled_box([0.035, 0.035, 2 * FRAME_Z - 0.120], bevel=0.003, segments=2, uv_scale=4.0)
    cleat = planar_uv(cleat, axis="z", scale=4.0)
    _add(scene, "slat_cleat_left", cleat, m_wood, (-(FRAME_X - 0.0175), 0.3025, 0.0))
    _add(scene, "slat_cleat_right", cleat.copy(), m_wood, ((FRAME_X - 0.0175), 0.3025, 0.0))

    slat = beveled_box([2 * FRAME_X - 0.062, 0.020, 0.090], bevel=0.002, segments=2, uv_scale=3.0)
    for i in range(5):
        z = -0.760 + i * 0.380
        _add(scene, f"bed_slat_{i + 1}", slat.copy(), m_pine, (0.0, 0.320, z))

    return scene
