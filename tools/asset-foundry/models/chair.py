"""Kerusi Tetamu — hotel guest chair (reference-driven rebuild).

Reference sheet: `docs/ref/kerusi_sixview.png`
Analysis/manifests: `docs/pilot4/refs/chair/`

Six-view reading that drives this model:
* rear legs and back posts are ONE continuous raked member (5°), not two stacked boxes;
* the crest rail is arched (peaks +40 mm at centre) between the post tops;
* the upholstered back panel is framed by the posts and the crest rail;
* the seat cushion is a crowned block with a welt/piping perimeter that overhangs the frame;
* brass socks cover the lower ~62 mm of every leg; brass corner blocks and a dark dust cover
  close the underside.

Built only with existing Asset Foundry operators (`foundry/mesh_ops.py`,
`foundry/components.py`) per `tools/asset-foundry/MODELING_STANDARD.md`.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh

from foundry.components import bracket, ferrule_leg, piping_loop
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    curved_headboard,
    mirror_mesh,
    planar_uv,
    revolved_solid,
    sculpted_cushion,
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- reference dimensions (metres) -------------------------------------------
LEG_TOP_Y = 0.375          # top of front legs / underside of seat frame
FRONT_X, FRONT_Z = 0.195, 0.185
REAR_X, REAR_Z = 0.195, -0.185
BACK_HEIGHT = 0.830
BACK_RAKE_DEG = 5.0
CUSHION_CENTRE_Y = 0.446
CUSHION = (0.470, 0.108, 0.455)


def _rake_z(y: float) -> float:
    """Z centre of the raked rear member at height y."""
    return REAR_Z - math.tan(math.radians(BACK_RAKE_DEG)) * y


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat, position, rotation_deg=(0.0, 0.0, 0.0)):
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_wood = registry.register(
        "walnut_wood", preset="wood", albedo_path=TEX_DIR / "walnut_satin.png",
        max_dim=512, jpeg_quality=84, roughness=0.44,
    )
    m_linen = registry.register(
        "linen_upholstery", preset="fabric", albedo_path=TEX_DIR / "linen_weave.png",
        max_dim=512, jpeg_quality=84, base_color=(252, 246, 238, 255), roughness=0.90,
    )
    m_brass = registry.register(
        "brass_ferrule", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.30, metallic=0.90,
    )
    m_felt = registry.register(
        "dust_cover_felt", preset="fabric", base_color=(32, 30, 28, 255), roughness=0.98,
    )
    m_rubber = registry.register(
        "glide_rubber", preset="fabric", base_color=(24, 24, 26, 255), roughness=0.95,
    )

    scene = trimesh.Scene()

    # --- 1. front legs: straight taper + brass sock ---------------------------
    for sx, tag in ((-FRONT_X, "left"), (FRONT_X, "right")):
        shaft, ferrule = ferrule_leg(
            height=LEG_TOP_Y, top_radius=0.0225, bot_radius=0.0138,
            ferrule_height=0.062, segments=24,
        )
        _add(scene, f"leg_front_{tag}_wood", shaft, m_wood, (sx, 0.0, FRONT_Z))
        _add(scene, f"leg_front_{tag}_ferrule", ferrule, m_brass, (sx, 0.0, FRONT_Z))

    # --- 2. rear legs + back posts as one raked turned member ------------------
    rear_profile = [
        (0.0, 0.0), (0.0138, 0.0), (0.0152, 0.058), (0.0176, 0.22),
        (0.0205, 0.352), (0.0198, 0.43), (0.0182, 0.60), (0.0172, 0.74),
        (0.0162, 0.845), (0.0100, BACK_HEIGHT), (0.0, BACK_HEIGHT),
    ]
    rear_ferrule_profile = [
        (0.0, 0.0), (0.0126, 0.0), (0.0138, 0.005), (0.0152, 0.058),
        (0.0146, 0.062), (0.0, 0.062),
    ]
    for sx, tag in ((-REAR_X, "left"), (REAR_X, "right")):
        rear_member = revolved_solid(rear_profile, segments=24, uv_scale=1.9)
        _add(scene, f"leg_rear_{tag}_wood", rear_member, m_wood,
             (sx, 0.0, REAR_Z), rotation_deg=(-BACK_RAKE_DEG, 0.0, 0.0))
        rear_ferrule = revolved_solid(rear_ferrule_profile, segments=24, uv_scale=3.0)
        _add(scene, f"leg_rear_{tag}_ferrule", rear_ferrule, m_brass,
             (sx, 0.0, REAR_Z), rotation_deg=(-BACK_RAKE_DEG, 0.0, 0.0))

    # --- 3. seat frame: front / back / side aprons ----------------------------
    apron_y = LEG_TOP_Y - 0.021
    apron_front = beveled_box([2 * FRONT_X - 0.030, 0.042, 0.026], bevel=0.005, segments=3, uv_scale=2.0)
    _add(scene, "apron_front", apron_front, m_wood, (0.0, apron_y, FRONT_Z))
    _add(scene, "apron_back", apron_front.copy(), m_wood, (0.0, apron_y, _rake_z(apron_y)))

    apron_z_centre = (FRONT_Z + _rake_z(apron_y)) / 2.0
    apron_len = abs(FRONT_Z - _rake_z(apron_y)) - 0.026
    apron_side = beveled_box([0.024, 0.042, apron_len], bevel=0.005, segments=3, uv_scale=2.0)
    _add(scene, "apron_side_left", apron_side, m_wood, (-FRONT_X, apron_y, apron_z_centre))
    _add(scene, "apron_side_right", apron_side.copy(), m_wood, (FRONT_X, apron_y, apron_z_centre))

    seat_deck = beveled_box([0.404, 0.016, 0.404], bevel=0.004, segments=2, uv_scale=2.0)
    _add(scene, "seat_deck", seat_deck, m_wood, (0.0, LEG_TOP_Y + 0.008, apron_z_centre))

    # --- 4. crowned seat cushion + welt piping -------------------------------
    seat = sculpted_cushion(
        CUSHION, segments=(26, 16), roundness=0.17, pinch_seam=0.03, uv_scale=2.6,
    )
    _add(scene, "seat_cushion", seat, m_linen, (0.0, CUSHION_CENTRE_Y, apron_z_centre + 0.004))

    piping = piping_loop(
        width=CUSHION[0] - 0.018, depth=CUSHION[2] - 0.018,
        corner_radius=0.076, tube_radius=0.0068, y=0.0, segments=12,
    )
    _add(scene, "seat_piping", piping, m_linen, (0.0, CUSHION_CENTRE_Y + 0.030, apron_z_centre + 0.004))

    # --- 5. upholstered back panel framed by the posts ------------------------
    panel_bottom = 0.525
    panel = curved_headboard(
        width=0.345, height=0.300, depth=0.032, arch_height=0.010, segments=30, uv_scale=2.6,
    )
    panel = planar_uv(panel, axis="z", scale=2.6)
    panel_z = _rake_z(panel_bottom) + 0.003
    _add(scene, "backrest_panel", panel, m_linen,
         (0.0, panel_bottom, panel_z), rotation_deg=(-BACK_RAKE_DEG, 0.0, 0.0))

    # --- 6. arched crest rail between the post tops --------------------------
    steps = 14
    crest_pts = []
    for i in range(steps + 1):
        t = i / steps
        x = -0.219 + t * 0.438
        y = 0.812 + math.sin(t * math.pi) * 0.046
        z = _rake_z(0.805) - 0.002
        crest_pts.append([x, y, z])
    crest = sweep_tube(crest_pts, radius=0.0235, segments=22, cap_ends=True, uv_scale=2.4)
    _add(scene, "crest_rail", crest, m_wood, (0.0, 0.0, 0.0))

    # --- 7. brass corner blocks under the seat frame -------------------------
    block = bracket(width=0.030, height=0.040, depth=0.040, thickness=0.005)
    rear_inner_z = _rake_z(apron_y) + 0.024
    front_inner_z = FRONT_Z - 0.024
    for sx, tag_x in ((-1, "left"), (1, "right")):
        for sz, tag_z in ((1, "front"), (-1, "rear")):
            z = front_inner_z if sz > 0 else rear_inner_z
            pos = (sx * (FRONT_X - 0.022), LEG_TOP_Y - 0.046, z)
            mesh = block if sx * sz > 0 else mirror_mesh(block, "x")
            _add(scene, f"corner_block_{tag_z}_{tag_x}", mesh, m_brass, pos)

    # --- 8. dust cover + rubber glides --------------------------------------
    dust = beveled_box([0.330, 0.004, 0.330], bevel=0.002, segments=2, uv_scale=6.0)
    _add(scene, "dust_cover", dust, m_felt, (0.0, LEG_TOP_Y - 0.034, apron_z_centre))

    glide_profile = [(0.0, 0.0), (0.0122, 0.0), (0.0122, 0.0035), (0.0090, 0.0058), (0.0, 0.0062)]
    for sx, tag_x in ((-FRONT_X, "left"), (FRONT_X, "right")):
        glide = revolved_solid(glide_profile, segments=18, uv_scale=8.0)
        _add(scene, f"glide_front_{tag_x}", glide, m_rubber, (sx, -0.0062, FRONT_Z))
    for sx, tag_x in ((-REAR_X, "left"), (REAR_X, "right")):
        glide = revolved_solid(glide_profile, segments=18, uv_scale=8.0)
        _add(scene, f"glide_rear_{tag_x}", glide, m_rubber, (sx, -0.0062, REAR_Z))

    return scene
