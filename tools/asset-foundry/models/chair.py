"""Kerusi Tetamu — hotel guest chair (reference-driven rebuild, v4).

Reference: `docs/ref/kerusi_sixview.png` — the ORIGINAL reference image has authority
(AGENTS.md "MANDATORY REFERENCE FIDELITY RULE" §1, "NEAR-REFERENCE REPRODUCTION STANDARD").
Audit / manifests / review log: `docs/pilot4/refs/chair/`.

What the reference actually shows (re-read during the independent review of v3):

* **Round, straight-tapered legs and posts.** v3 read the members as sawn square sections; the
  reference shows smooth cylindrical shading with a single vertical highlight, rounded post tops
  and a brass sock that is a plain cylinder. Rebuilt with circular loft sections.
* **Compound splay.** Every leg leans outboard towards the floor *and* front legs lean forward /
  rear legs lean backward. v3 legs were vertical, which is why the front silhouette was too narrow
  at the feet.
* **Continuous rear leg → back post**, raked back roughly 10° above the seat.
* **Crest rail is a separate bowed arc that passes BEHIND the posts and protrudes past them**,
  with rounded ends; its centre bows backwards (v3 bowed it forward, an invention). The rail
  arches up in elevation and the domed post tops rise just above its ends.
* **Plain upholstered seat slab** with a soft rounded edge and a shallow welt at the bottom; the
  reference has no piping cord on the top edge (v3 added one).
* **Framed back panel** between the posts, arched top following the rail.
* **Side stretchers** front leg → rear leg, slim turned rails.
* **Underside:** four brass corner plates with screw heads over a dark dust cover; the brass
  ferrules are the only feet (no separate glides in the reference — removed in v4).

Only existing Asset Foundry operators are used (`foundry/mesh_ops.py`, `foundry/components.py`).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh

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
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- reference dimensions (metres), measured off `docs/ref/kerusi_sixview.png` ---------
SEAT_Y = 0.400               # top of the seat frame (apron top face)
CUSHION = (0.462, 0.080, 0.424)
LEG_TOP_X, LEG_BOT_X = 0.176, 0.212
FRONT_TOP_Z, FRONT_BOT_Z = 0.150, 0.180
REAR_TOP_Z, REAR_BOT_Z = -0.170, -0.200
FERRULE_H = 0.058
POST_TOP_Y = 0.786
RAIL_Y_END, RAIL_Y_MID = 0.772, 0.798
RAIL_Z_END, RAIL_Z_MID = -0.244, -0.274
RAIL_HALF = 0.212
APRON_H, APRON_T = 0.042, 0.024


def _add(scene, name: str, mesh: trimesh.Trimesh, mat, position=(0.0, 0.0, 0.0),
         rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _circle_ring(radius: float, y: float, cx: float, cz: float, segments: int = 22) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, segments, endpoint=False)
    ring = np.empty((segments, 3), dtype=np.float64)
    ring[:, 0] = cx + radius * np.cos(ang)
    ring[:, 1] = y
    ring[:, 2] = cz + radius * np.sin(ang)
    return ring


def _round_member(sections, segments: int = 22, uv_scale: float = 3.0) -> trimesh.Trimesh:
    """Loft a circular tapered member through [(y, radius, cx, cz), ...]."""
    rings = [_circle_ring(r, y, cx, cz, segments) for (y, r, cx, cz) in sections]
    return loft(rings, cap_ends=True, uv_scale=uv_scale)


def _dome_tip(cx: float, cz: float, y_top: float, radius: float, steps: int = 4):
    """Rings that close a post with a rounded (domed) top."""
    rings = []
    for i in range(1, steps + 1):
        a = (i / steps) * (math.pi / 2.0)
        rings.append((y_top + radius * 0.55 * math.sin(a), radius * math.cos(a), cx, cz))
    return rings


def _curved_rail(points, height: float, depth: float, corner_radius: float,
                 corner_segments: int = 4, uv_scale: float = 3.2) -> trimesh.Trimesh:
    """Loft an oval cross-section along a 3D arc that runs in X (arched + bowed)."""
    rings = []
    for (cx, cy, cz) in points:
        base = np.asarray(rounded_rect_ring(depth, height, radius=corner_radius,
                                           corner_segments=corner_segments, y=0.0))
        ring = np.empty_like(base)
        ring[:, 0] = cx                 # member runs along X
        ring[:, 1] = cy + base[:, 2]    # section height -> Y
        ring[:, 2] = cz + base[:, 0]    # section depth  -> Z
        rings.append(ring)
    return loft(rings, cap_ends=True, uv_scale=uv_scale)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_wood = registry.register(
        "walnut_wood", preset="wood", albedo_path=TEX_DIR / "walnut_satin.png",
        max_dim=512, jpeg_quality=84, roughness=0.44,
    )
    m_linen = registry.register(
        "linen_upholstery", preset="fabric", albedo_path=TEX_DIR / "linen_weave.png",
        max_dim=512, jpeg_quality=84, base_color=(250, 244, 236, 255), roughness=0.92,
    )
    m_brass = registry.register(
        "brass_ferrule", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.30, metallic=0.90,
    )
    m_felt = registry.register(
        "dust_cover_felt", preset="fabric", base_color=(32, 30, 28, 255), roughness=0.98,
    )

    scene = trimesh.Scene()

    # --- 1. front legs: round, splayed outboard + forward, brass cylinder sock -----
    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        sections = [
            (FERRULE_H, 0.0102, sx * LEG_BOT_X, FRONT_BOT_Z),
            (0.140, 0.0114, sx * (LEG_BOT_X - 0.012), FRONT_BOT_Z - 0.010),
            (0.250, 0.0129, sx * (LEG_BOT_X - 0.022), FRONT_BOT_Z - 0.020),
            (0.340, 0.0144, sx * (LEG_BOT_X - 0.029), FRONT_BOT_Z - 0.027),
            (SEAT_Y, 0.0154, sx * LEG_TOP_X, FRONT_TOP_Z),
        ]
        _add(scene, f"leg_front_{tag}_wood", _round_member(sections), m_wood)
        sock = revolved_solid(
            [(0.0, 0.0), (0.0132, 0.0), (0.0132, FERRULE_H - 0.004),
             (0.0122, FERRULE_H), (0.0102, FERRULE_H), (0.0, FERRULE_H)],
            segments=24, uv_scale=6.0,
        )
        _add(scene, f"leg_front_{tag}_ferrule", sock, m_brass,
             (sx * LEG_BOT_X, 0.0, FRONT_BOT_Z))

    # --- 2. rear leg -> raked back post (one continuous member, domed top) ---------
    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        sections = [
            (FERRULE_H, 0.0106, sx * LEG_BOT_X, REAR_BOT_Z),
            (0.140, 0.0118, sx * (LEG_BOT_X - 0.012), REAR_BOT_Z + 0.010),
            (0.250, 0.0132, sx * (LEG_BOT_X - 0.022), REAR_BOT_Z + 0.020),
            (0.340, 0.0146, sx * (LEG_BOT_X - 0.029), REAR_BOT_Z + 0.027),
            (SEAT_Y, 0.0154, sx * LEG_TOP_X, REAR_TOP_Z),
            (0.500, 0.0146, sx * 0.167, -0.183),
            (0.620, 0.0136, sx * 0.164, -0.199),
            (0.720, 0.0128, sx * 0.162, -0.212),
            (0.780, 0.0123, sx * 0.160, -0.221),
        ]
        sections += _dome_tip(sx * 0.160, -0.2225, 0.780, 0.0123)
        _add(scene, f"leg_rear_{tag}_wood", _round_member(sections), m_wood)
        sock = revolved_solid(
            [(0.0, 0.0), (0.0136, 0.0), (0.0136, FERRULE_H - 0.004),
             (0.0126, FERRULE_H), (0.0106, FERRULE_H), (0.0, FERRULE_H)],
            segments=24, uv_scale=6.0,
        )
        _add(scene, f"leg_rear_{tag}_ferrule", sock, m_brass, (sx * LEG_BOT_X, 0.0, REAR_BOT_Z))

    # --- 3. seat frame: aprons + deck + side stretchers ---------------------------
    apron_top = SEAT_Y
    apron_cy = apron_top - APRON_H / 2.0
    front_apron_z = FRONT_TOP_Z - 0.0135 - APRON_T / 2.0 + 0.004
    rear_apron_z = REAR_TOP_Z + 0.0135 + APRON_T / 2.0 - 0.004
    apron_len = 2 * (LEG_TOP_X - 0.014)
    front_apron = beveled_box([apron_len, APRON_H, APRON_T], bevel=0.004, segments=3, uv_scale=2.2)
    _add(scene, "apron_front", front_apron, m_wood, (0.0, apron_cy, front_apron_z))
    _add(scene, "apron_back", front_apron.copy(), m_wood, (0.0, apron_cy, rear_apron_z))

    # side rails run leg centre to leg centre so their tenons enter both legs
    side_len = abs(FRONT_TOP_Z - REAR_TOP_Z)
    side_apron = beveled_box([APRON_T, APRON_H, side_len], bevel=0.004, segments=3, uv_scale=2.2)
    side_apron_z = (FRONT_TOP_Z + REAR_TOP_Z) / 2.0
    _add(scene, "apron_side_left", side_apron, m_wood, (-LEG_TOP_X, apron_cy, side_apron_z))
    _add(scene, "apron_side_right", side_apron.copy(), m_wood, (LEG_TOP_X, apron_cy, side_apron_z))

    # deck fills the frame exactly so it is genuinely supported on all four aprons
    deck_w = 2 * (LEG_TOP_X - APRON_T / 2.0) + 0.001
    deck_d = abs(front_apron_z - rear_apron_z) - APRON_T - 0.0006
    deck = beveled_box([deck_w, 0.010, deck_d], bevel=0.002, segments=2, uv_scale=2.2)
    _add(scene, "seat_deck", deck, m_wood, (0.0, apron_cy, side_apron_z))

    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        # stretcher butts into both legs at their local centres at this height
        z0 = 0.1673 - 0.0110
        z1 = -0.1873 + 0.0110
        steps = 8
        path = [[sx * 0.1873, 0.170, z0 + (z1 - z0) * (i / steps)] for i in range(steps + 1)]
        _add(scene, f"stretcher_{tag}", sweep_tube(path, radius=0.0105, segments=14, cap_ends=True, uv_scale=3.0), m_wood)

    # --- 4. plain upholstered seat slab (no top piping in the reference) ----------
    seat = sculpted_cushion(CUSHION, segments=(30, 14), roundness=0.17, pinch_seam=0.06, uv_scale=2.6)
    _add(scene, "seat_cushion", seat, m_linen, (0.0, SEAT_Y + CUSHION[1] / 2.0, side_apron_z + 0.012))

    # --- 5. framed upholstered back panel ----------------------------------------
    panel_base = 0.492
    panel = curved_headboard(width=0.300, height=0.278, depth=0.026, arch_height=0.024,
                             segments=46, uv_scale=2.8)
    panel = planar_uv(panel, axis="z", scale=2.8)
    _add(scene, "backrest_panel", panel, m_linen, (0.0, panel_base, -0.196),
         rotation_deg=(-6.0, 0.0, 0.0))

    # --- 6. crest rail: arc bowed BACKWARDS, ends protruding past the posts ------
    steps = 44
    rail_pts = []
    for i in range(steps + 1):
        t = i / steps
        x = -RAIL_HALF + (2 * RAIL_HALF) * t
        y = RAIL_Y_END + (RAIL_Y_MID - RAIL_Y_END) * math.sin(t * math.pi)
        z = RAIL_Z_END + (RAIL_Z_MID - RAIL_Z_END) * math.sin(t * math.pi)
        rail_pts.append((x, y, z))
    rail = _curved_rail(rail_pts, height=0.030, depth=0.024, corner_radius=0.010)
    _add(scene, "crest_rail", rail, m_wood)

    # --- 7. brass corner plates + screw heads ------------------------------------
    plate = beveled_box([0.046, 0.006, 0.046], bevel=0.0018, segments=2, uv_scale=9.0)
    screw_profile = [(0.0, 0.0), (0.0058, 0.0), (0.0058, 0.0024), (0.0040, 0.0038), (0.0, 0.0038)]
    dust_y_top = apron_cy - 0.005 - 0.004
    for sx, tag_x in ((-1.0, "left"), (1.0, "right")):
        for sz, tag_z in ((1.0, "front"), (-1.0, "rear")):
            x = sx * (deck_w / 2.0 - 0.030)
            z = side_apron_z + sz * (deck_d / 2.0 - 0.030)
            _add(scene, f"corner_block_{tag_z}_{tag_x}", plate, m_brass, (x, dust_y_top + 0.001, z))
            _add(scene, f"corner_screw_{tag_z}_{tag_x}",
                 revolved_solid(screw_profile, segments=14, uv_scale=12.0), m_brass,
                 (x, dust_y_top - 0.002, z), rotation_deg=(180.0, 0.0, 0.0))

    # --- 8. dust cover ------------------------------------------------------------
    dust = beveled_box([deck_w - 0.010, 0.004, deck_d - 0.010], bevel=0.0015, segments=2, uv_scale=6.0)
    _add(scene, "dust_cover", dust, m_felt, (0.0, dust_y_top, side_apron_z))

    return scene
