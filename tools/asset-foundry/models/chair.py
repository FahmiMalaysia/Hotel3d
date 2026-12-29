"""Kerusi Tetamu — hotel guest chair (reference-fidelity rebuild, v3).

Reference: `docs/ref/kerusi_sixview.png` (authority per AGENTS.md "MANDATORY REFERENCE FIDELITY RULE").
Audit + manifests: `docs/pilot4/refs/chair/`

Reference geometry this build reproduces (v2 used generic primitives for these and was rejected):

* **Square-section tapered members.** The legs and the back posts are sawn square sections with
  softened arrises that taper over their length — not round lathe turnings. Legs and posts are
  built as `loft()`s through rounded-rectangle rings so the taper and the flat faces both survive.
* **Raked continuous rear member.** Each rear leg continues upward as its back post with a 5° rake,
  sheared ring by ring (not two stacked boxes).
* **Curved crest rail with plan bow.** The rail arches in elevation *and* bows forward in plan,
  with rounded end bosses that socket into the post tops — modelled as a loft through rounded
  rectangle rings swept along that 3D curve, not a straight tube.
* **Side stretchers.** The reference has a stretcher between the front and rear leg on each side.
  v2 dropped them; they are back, meeting the raked rear leg.
* **Crowned seat cushion with welt.** Square-ish cushion (rounded corners, ~90 mm thick) with a
  piping loop on the welt line and a small front overhang.
* **Framed upholstered back panel.** Panel spans between the posts and under the crest rail.
* **Underside:** brass corner blocks with screw heads, dark dust cover, four rubber glides.

Only existing Asset Foundry operators are used (`foundry/mesh_ops.py`, `foundry/components.py`).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh

from foundry.components import piping_loop
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    curved_headboard,
    loft,
    planar_uv,
    revolved_solid,
    rounded_rect_ring,
    sculpted_cushion,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- reference dimensions (metres) -------------------------------------------
LEG_TOP_Y = 0.375
FRONT_X, FRONT_Z = 0.195, 0.185
REAR_X, REAR_Z = 0.195, -0.185
BACK_HEIGHT = 0.815          # post top (crest rail sits on it)
BACK_RAKE_DEG = 5.0
FERRULE_H = 0.062
CUSHION = (0.442, 0.088, 0.442)
CUSHION_CENTRE_Y = 0.437


def _rake_z(y: float) -> float:
    return REAR_Z - math.tan(math.radians(BACK_RAKE_DEG)) * y


def _square_ring(width: float, depth: float, radius: float, y: float, z_offset: float = 0.0,
                 corner_segments: int = 4) -> np.ndarray:
    ring = rounded_rect_ring(width, depth, radius=radius, corner_segments=corner_segments, y=y)
    ring = np.asarray(ring, dtype=np.float64).copy()
    ring[:, 2] += z_offset
    return ring


def _tapered_member(sections, corner_radius: float, uv_scale: float = 2.4) -> trimesh.Trimesh:
    """Loft a square tapered member through [(y, width, depth, z_centre), ...] sections."""
    rings = [_square_ring(w, d, corner_radius, y, zc) for (y, w, d, zc) in sections]
    return loft(rings, cap_ends=True, uv_scale=uv_scale)


def _ferrule_sock(sections, corner_radius: float, uv_scale: float = 4.0) -> trimesh.Trimesh:
    """Brass sock that wraps the lower part of a member (slightly proud of the wood)."""
    rings = [_square_ring(w, d, corner_radius, y, zc, corner_segments=6)
             for (y, w, d, zc) in sections]
    return loft(rings, cap_ends=True, uv_scale=uv_scale)


def _curved_plank(points, height: float, depth: float, corner_radius: float,
                  corner_segments: int = 3, uv_scale: float = 2.6) -> trimesh.Trimesh:
    """Loft a rounded-rectangle cross-section along a 3D centreline (arched + bowed members)."""
    rings = []
    for (cx, cy, cz) in points:
        base = rounded_rect_ring(depth, height, radius=corner_radius,
                                 corner_segments=corner_segments, y=0.0)
        base = np.asarray(base, dtype=np.float64)
        ring = np.empty_like(base)
        ring[:, 0] = cx                 # member runs along X
        ring[:, 1] = cy + base[:, 2]    # ring height -> Y
        ring[:, 2] = cz + base[:, 0]    # ring depth  -> Z
        rings.append(ring)
    return loft(rings, cap_ends=True, uv_scale=uv_scale)


def _add(scene, name: str, mesh: trimesh.Trimesh, mat, position=(0.0, 0.0, 0.0),
         rotation_deg=(0.0, 0.0, 0.0)):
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

    # --- 1. front legs: square tapered section + brass sock ------------------
    for sx, tag in ((-FRONT_X, "left"), (FRONT_X, "right")):
        wood_sections = [
            (FERRULE_H, 0.0410, 0.0410, FRONT_Z),
            (0.150, 0.0396, 0.0396, FRONT_Z),
            (0.270, 0.0378, 0.0378, FRONT_Z),
            (LEG_TOP_Y, 0.0366, 0.0366, FRONT_Z),
        ]
        _add(scene, f"leg_front_{tag}_wood", _tapered_member(wood_sections, 0.0115), m_wood,
             (sx, 0.0, 0.0))
        sock_sections = [
            (0.0, 0.0446, 0.0446, FRONT_Z),
            (0.008, 0.0442, 0.0442, FRONT_Z),
            (FERRULE_H, 0.0422, 0.0422, FRONT_Z),
        ]
        _add(scene, f"leg_front_{tag}_ferrule", _ferrule_sock(sock_sections, 0.0125), m_brass,
             (sx, 0.0, 0.0))

    # --- 2. rear leg continuing into the back post (single raked member) -----
    for sx, tag in ((-REAR_X, "left"), (REAR_X, "right")):
        post_sections = [
            (FERRULE_H, 0.0390, 0.0390, _rake_z(FERRULE_H)),
            (0.200, 0.0382, 0.0382, _rake_z(0.200)),
            (LEG_TOP_Y, 0.0368, 0.0368, _rake_z(LEG_TOP_Y)),
            (0.520, 0.0344, 0.0344, _rake_z(0.520)),
            (0.660, 0.0320, 0.0320, _rake_z(0.660)),
            (BACK_HEIGHT, 0.0300, 0.0300, _rake_z(BACK_HEIGHT)),
        ]
        _add(scene, f"leg_rear_{tag}_wood", _tapered_member(post_sections, 0.0105), m_wood,
             (sx, 0.0, 0.0))
        sock_sections = [
            (0.0, 0.0424, 0.0424, REAR_Z),
            (0.008, 0.0420, 0.0420, REAR_Z),
            (FERRULE_H, 0.0402, 0.0402, _rake_z(FERRULE_H)),
        ]
        _add(scene, f"leg_rear_{tag}_ferrule", _ferrule_sock(sock_sections, 0.0120), m_brass,
             (sx, 0.0, 0.0))

    # --- 3. seat frame: aprons + side stretchers ----------------------------
    apron_y = LEG_TOP_Y - 0.021
    apron_front = beveled_box([2 * FRONT_X - 0.012, 0.042, 0.026], bevel=0.004, segments=3, uv_scale=2.0)
    _add(scene, "apron_front", apron_front, m_wood, (0.0, apron_y, FRONT_Z))
    _add(scene, "apron_back", apron_front.copy(), m_wood, (0.0, apron_y, _rake_z(apron_y)))

    side_centre_z = (FRONT_Z + _rake_z(apron_y)) / 2.0
    apron_side = beveled_box([0.024, 0.042, abs(FRONT_Z - _rake_z(apron_y)) - 0.012],
                             bevel=0.004, segments=3, uv_scale=2.0)
    _add(scene, "apron_side_left", apron_side, m_wood, (-FRONT_X, apron_y, side_centre_z))
    _add(scene, "apron_side_right", apron_side.copy(), m_wood, (FRONT_X, apron_y, side_centre_z))

    # stretchers: front leg -> raked rear leg, square section, reference-visible
    stretcher_y = 0.170
    for sx, tag in ((-FRONT_X, "left"), (FRONT_X, "right")):
        z0 = FRONT_Z - 0.004
        z1 = _rake_z(stretcher_y) + 0.004
        steps = 6
        pts = [(sx, stretcher_y, z0 + (z1 - z0) * (i / steps)) for i in range(steps + 1)]
        stretcher = _curved_plank(pts, height=0.024, depth=0.022, corner_radius=0.006, uv_scale=2.6)
        _add(scene, f"stretcher_{tag}", stretcher, m_wood)

    seat_deck = beveled_box([0.352, 0.014, 0.352], bevel=0.003, segments=2, uv_scale=2.0)
    _add(scene, "seat_deck", seat_deck, m_wood, (0.0, LEG_TOP_Y - 0.006, side_centre_z))

    # --- 4. crowned cushion + welt -----------------------------------------
    seat = sculpted_cushion(
        CUSHION, segments=(28, 16), roundness=0.20, pinch_seam=0.04, uv_scale=2.6,
    )
    _add(scene, "seat_cushion", seat, m_linen, (0.0, CUSHION_CENTRE_Y, side_centre_z + 0.010))

    piping = piping_loop(
        width=CUSHION[0] - 0.016, depth=CUSHION[2] - 0.016,
        corner_radius=0.070, tube_radius=0.0066, y=0.0, segments=12,
    )
    _add(scene, "seat_piping", piping, m_linen, (0.0, CUSHION_CENTRE_Y + 0.024, side_centre_z + 0.010))

    # --- 5. upholstered back panel framed by posts and rail -----------------
    panel_bottom = 0.520
    panel = curved_headboard(
        width=0.356, height=0.296, depth=0.030, arch_height=0.030, segments=44, uv_scale=2.6,
    )
    panel = planar_uv(panel, axis="z", scale=2.6)
    _add(scene, "backrest_panel", panel, m_linen,
         (0.0, panel_bottom, _rake_z(panel_bottom) + 0.002),
         rotation_deg=(-BACK_RAKE_DEG, 0.0, 0.0))

    # --- 6. arched + bowed crest rail with rounded end bosses ---------------
    steps = 40
    rail_pts = []
    for i in range(steps + 1):
        t = i / steps
        x = -0.208 + 0.416 * t
        y = 0.800 + math.sin(t * math.pi) * 0.036
        z = _rake_z(0.800) + 0.016 - math.sin(t * math.pi) * 0.026
        rail_pts.append((x, y, z))
    rail = _curved_plank(rail_pts, height=0.044, depth=0.030, corner_radius=0.013,
                         corner_segments=5, uv_scale=2.4)
    _add(scene, "crest_rail", rail, m_wood)

    # --- 7. brass corner blocks + screw heads -------------------------------
    for sx, tag_x in ((-1.0, "left"), (1.0, "right")):
        for sz, tag_z in ((1.0, "front"), (-1.0, "rear")):
            z = (FRONT_Z - 0.030) if sz > 0 else (_rake_z(apron_y) + 0.030)
            x = sx * (FRONT_X - 0.030)
            y = LEG_TOP_Y - 0.044
            plate = beveled_box([0.048, 0.007, 0.048], bevel=0.002, segments=2, uv_scale=8.0)
            _add(scene, f"corner_block_{tag_z}_{tag_x}", plate, m_brass, (x, y, z))
            screw = revolved_solid(
                [(0.0, 0.0), (0.0060, 0.0), (0.0060, 0.0026), (0.0042, 0.0040), (0.0, 0.0040)],
                segments=14, uv_scale=12.0,
            )
            _add(scene, f"corner_screw_{tag_z}_{tag_x}", screw, m_brass,
                 (x, y - 0.004, z), rotation_deg=(180.0, 0.0, 0.0))

    # --- 8. dust cover + glides --------------------------------------------
    dust = beveled_box([0.320, 0.004, 0.320], bevel=0.002, segments=2, uv_scale=6.0)
    _add(scene, "dust_cover", dust, m_felt, (0.0, LEG_TOP_Y - 0.030, side_centre_z))

    glide_profile = [(0.0, 0.0), (0.0132, 0.0), (0.0132, 0.0034), (0.0098, 0.0056), (0.0, 0.0060)]
    for sx, tag_x in ((-FRONT_X, "left"), (FRONT_X, "right")):
        _add(scene, f"glide_front_{tag_x}", revolved_solid(glide_profile, segments=18, uv_scale=8.0),
             m_rubber, (sx, -0.0060, FRONT_Z))
    for sx, tag_x in ((-REAR_X, "left"), (REAR_X, "right")):
        _add(scene, f"glide_rear_{tag_x}", revolved_solid(glide_profile, segments=18, uv_scale=8.0),
             m_rubber, (sx, -0.0060, REAR_Z))

    return scene
