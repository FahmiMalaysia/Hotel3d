"""Sinki Vaniti — hotel bathroom vanity unit (reference-driven rebuild, v4).

Reference: `docs/ref/sinki_sixview.png` (authority: AGENTS.md reference-fidelity rules).
Audit / manifests / review log: `docs/pilot4/refs/sink/`.

Re-read of the reference during the independent review of v3 (which had over-corrected):

* the front is **frameless in effect**: two wide drawer fronts with thin reveals and only a
  narrow cabinet-edge stile — not a 30 mm face frame (v3);
* countertop is a **thin 22 mm quartz slab** with a slight front overhang, plus a low back
  upstand (65 mm);
* the **vessel basin is large**: Ø 0.335 m, 0.128 m high, essentially centred (29 mm left), and
  spaced off the countertop by its own narrow foot;
* the **faucet stands to the RIGHT of the basin**, its gooseneck arcs up and reaches back across
  toward −X so that the outlet hangs ~46 mm above the rim **inside the basin opening** — a
  spatial relationship that is now machine-verified (`spatialChecks.outlet_over_opening`);
* the unit shows a **recessed plinth** in the front view and, from below, a light plywood bottom
  with four brass corner brackets and screw heads (v3 had a plain plinth and no brackets);
* two brass bar pulls, each ~0.264 m, sitting on the upper third of its drawer front.

Only existing Asset Foundry operators are used (`foundry/mesh_ops.py`, `foundry/components.py`).
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.components import curved_spout, drain_ring, lever_handle
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box, planar_uv, revolved_solid

TEX_DIR = Path(__file__).resolve().parent.parent / "textures"

# --- reference dimensions (metres), measured off `docs/ref/sinki_sixview.png` ---------
CAB_W, CAB_D = 0.660, 0.440
CAB_BOTTOM, CAB_TOP = 0.075, 0.800
TOP_T = 0.022
TOP_Y = CAB_TOP + TOP_T
TOP_W, TOP_D = 0.674, 0.470
UPSTAND_H, UPSTAND_T = 0.065, 0.020
BASIN_R, BASIN_H = 0.1675, 0.128
BASIN_X, BASIN_Z = -0.030, 0.010
FAUCET_X, FAUCET_Z = 0.183, -0.175
SPOUT_H, SPOUT_REACH = 0.277, 0.160
SPOUT_YAW_DEG = -55.0    # reaches back over the bowl: -X and +Z in the reference
PLINTH_H = 0.075  # full rebate to the carcass underside (reference shadow line)


def _add(scene, name, mesh, mat, position, rotation_deg=(0.0, 0.0, 0.0)):
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _bar_pull(length: float = 0.264) -> trimesh.Trimesh:
    """Slim flat brass bar standing on two Ø11 mm posts, as in the reference."""
    bar = beveled_box([length, 0.012, 0.009], bevel=0.003, segments=3, uv_scale=8.0)
    bar = apply_transform(bar, position=(0.0, 0.0, 0.021))
    posts = []
    for sx in (-length / 2.0 + 0.028, length / 2.0 - 0.028):
        post = revolved_solid(
            [(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.021), (0.0, 0.021)],
            segments=14, uv_scale=10.0,
        )
        post = apply_transform(post, rotation_deg=(90.0, 0.0, 0.0), position=(sx, 0.0, 0.0))
        posts.append(post)
    return trimesh.util.concatenate([bar, *posts])


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_wood = registry.register(
        "walnut_wood_v", preset="wood", albedo_path=TEX_DIR / "room" / "walnut_satin_vertical.png",
        max_dim=512, jpeg_quality=84, roughness=0.42,
    )
    m_quartz = registry.register(
        "quartz_top", preset="plaster", albedo_path=TEX_DIR / "room" / "quartz_fine.png",
        max_dim=512, jpeg_quality=86, roughness=0.18,
    )
    m_ceramic = registry.register(
        "ceramic_basin", preset="porcelain", albedo_path=TEX_DIR / "ref_cream_ceramic.jpg",
        max_dim=384, jpeg_quality=84, base_color=(252, 251, 248, 255), roughness=0.10,
    )
    m_chrome = registry.register(
        "chrome_fitting", preset="metal", albedo_path=TEX_DIR / "room" / "chrome_satin.png",
        max_dim=256, jpeg_quality=84, base_color=(206, 210, 214, 255), roughness=0.22, metallic=0.95,
    )
    m_brass = registry.register(
        "brass_pull", preset="metal", albedo_path=TEX_DIR / "room" / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.28, metallic=0.92,
    )
    m_ply = registry.register(
        "plywood_bottom", preset="wood", base_color=(214, 190, 158, 255), roughness=0.72,
    )

    scene = trimesh.Scene()
    cab_h = CAB_TOP - CAB_BOTTOM
    cab_y = CAB_BOTTOM + cab_h / 2.0

    # --- 1. hollow carcase: two sides, back and top boards (18 mm) -------------------
    # The reference underside shows an open case with a plywood bottom and brass corner
    # brackets, so the carcase is modelled as boards rather than a solid block.
    board = 0.018
    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        side = beveled_box([board, cab_h, CAB_D], bevel=0.003, segments=2, uv_scale=2.0)
        side = planar_uv(side, axis="x", scale=1.4)
        _add(scene, f"carcass_side_{tag}", side, m_wood, (sx * (CAB_W / 2.0 - board / 2.0), cab_y, 0.0))

    carcass_back = beveled_box([CAB_W - 2 * board, cab_h, board], bevel=0.003, segments=2, uv_scale=2.0)
    carcass_back = planar_uv(carcass_back, axis="z", scale=1.4)
    _add(scene, "carcass_back", carcass_back, m_wood, (0.0, cab_y, -CAB_D / 2.0 + board / 2.0))

    carcass_top = beveled_box([CAB_W - 2 * board, board, CAB_D], bevel=0.003, segments=2, uv_scale=2.0)
    _add(scene, "carcass_top", carcass_top, m_wood, (0.0, CAB_TOP - board / 2.0, 0.0))

    # --- 2. recessed plinth (front shadow line) + light plywood bottom -------------
    # the reference plinth is a recessed board set (a shadow line), not a solid block:
    # modelled as four boards so the underside void is real and the brackets live inside it
    inset, board = 0.020, 0.018
    plinth_front = beveled_box([CAB_W - 2 * inset, PLINTH_H, board], bevel=0.003, segments=2, uv_scale=2.0)
    _add(scene, "plinth_front", plinth_front, m_wood, (0.0, PLINTH_H / 2.0, CAB_D / 2.0 - inset - board / 2.0))
    plinth_back = beveled_box([CAB_W - 2 * inset, PLINTH_H, board], bevel=0.003, segments=2, uv_scale=2.0)
    _add(scene, "plinth_back", plinth_back, m_wood, (0.0, PLINTH_H / 2.0, -CAB_D / 2.0 + inset + board / 2.0))
    plinth_side = beveled_box([board, PLINTH_H, CAB_D - 2 * inset], bevel=0.003, segments=2, uv_scale=2.0)
    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        _add(scene, f"plinth_side_{tag}", plinth_side, m_wood,
             (sx * (CAB_W / 2.0 - inset - board / 2.0), PLINTH_H / 2.0, 0.0))

    bottom = beveled_box([CAB_W - 2 * board, 0.012, CAB_D - 2 * inset - 2 * board],
                         bevel=0.002, segments=2, uv_scale=3.0)
    bottom_y = PLINTH_H + 0.006   # board sits directly on the plinth rebate
    _add(scene, "bottom_panel", bottom, m_ply, (0.0, bottom_y, 0.0))

    # brass corner brackets + screws under the bottom panel (reference underside view)
    bracket_profile = beveled_box([0.040, 0.010, 0.040], bevel=0.002, segments=2, uv_scale=9.0)
    screw_profile = [(0.0, 0.0), (0.0056, 0.0), (0.0056, 0.0024), (0.0039, 0.0038), (0.0, 0.0038)]
    for i, (sx, sz) in enumerate(
        ((-1, -1), (1, -1), (-1, 1), (1, 1)), start=1
    ):
        bx = sx * (CAB_W / 2.0 - 0.070)
        bz = sz * (CAB_D / 2.0 - 0.060)
        _add(scene, f"bottom_bracket_{i}", bracket_profile, m_brass, (bx, bottom_y - 0.005, bz))
        _add(scene, f"bottom_bracket_screw_{i}",
             revolved_solid(screw_profile, segments=14, uv_scale=12.0), m_brass,
             (bx, bottom_y - 0.012, bz), rotation_deg=(180.0, 0.0, 0.0))

    # --- 3. drawer fronts with thin reveals (frameless front, as in the reference) --
    # The reference front is nothing but two drawer fronts inside the case edges: the
    # thin shadow lines are the reveals against the side boards, not a face frame.
    frame_z = CAB_D / 2.0 - 0.004

    gap = 0.004
    open_top = CAB_TOP - board - 0.003       # case top board + reveal
    open_bottom = CAB_BOTTOM + 0.003
    inner_h = open_top - open_bottom
    drawer_h = (inner_h - gap) / 2.0
    drawer_w = CAB_W - 2 * board - 0.008
    front_z = frame_z - 0.004     # inset 4 mm: reads as a real reveal, not a painted line
    for tag, yc in (
        ("top", open_top - drawer_h / 2.0),
        ("bottom", open_bottom + drawer_h / 2.0),
    ):
        face = beveled_box([drawer_w, drawer_h, 0.018], bevel=0.003, segments=3, uv_scale=1.4)
        face = planar_uv(face, axis="z", scale=1.4)
        _add(scene, f"drawer_{tag}_front", face, m_wood, (0.0, yc, front_z))
        pull_y = yc + drawer_h * 0.16
        _add(scene, f"pull_{tag}", _bar_pull(), m_brass, (0.0, pull_y, front_z + 0.007))

    # --- 4. countertop + splash upstand --------------------------------------------
    counter = beveled_box([TOP_W, TOP_T, TOP_D], bevel=0.004, segments=4, uv_scale=1.6)
    _add(scene, "countertop", counter, m_quartz, (0.0, CAB_TOP + TOP_T / 2.0, 0.006))

    upstand = beveled_box([TOP_W, UPSTAND_H, UPSTAND_T], bevel=0.003, segments=3, uv_scale=2.4)
    _add(scene, "splash_upstand", upstand, m_quartz,
         (0.0, TOP_Y + UPSTAND_H / 2.0, -TOP_D / 2.0 + UPSTAND_T / 2.0 + 0.006))

    # --- 5. vessel basin (flared walls, rolled rim) + drain + overflow -------------
    bowl_profile = [
        (0.0, 0.0), (BASIN_R * 0.560, 0.0), (BASIN_R * 0.610, 0.008),
        (BASIN_R * 0.780, 0.030), (BASIN_R * 0.880, 0.060), (BASIN_R * 0.940, 0.095),
        (BASIN_R * 0.985, BASIN_H), (BASIN_R * 0.925, BASIN_H),
        (BASIN_R * 0.900, 0.098), (BASIN_R * 0.840, 0.062),
        (BASIN_R * 0.740, 0.028), (BASIN_R * 0.560, 0.014), (0.0, 0.011),
    ]
    bowl = revolved_solid(bowl_profile, segments=56, uv_scale=3.2)
    _add(scene, "basin", bowl, m_ceramic, (BASIN_X, TOP_Y, BASIN_Z))

    rim = revolved_solid(
        [(BASIN_R * 0.988, 0.0), (BASIN_R * 1.006, 0.005), (BASIN_R * 0.992, 0.011),
         (BASIN_R * 0.922, 0.011), (BASIN_R * 0.916, 0.0)],
        segments=56, uv_scale=6.0,
    )
    _add(scene, "basin_rim", rim, m_ceramic, (BASIN_X, TOP_Y + BASIN_H - 0.005, BASIN_Z))

    _add(scene, "drain_flange", drain_ring(outer_radius=0.028, inner_radius=0.017, height=0.005, segments=32),
         m_chrome, (BASIN_X, TOP_Y + 0.007, BASIN_Z))

    overflow = beveled_box([0.032, 0.010, 0.004], bevel=0.0015, segments=2, uv_scale=10.0)
    _add(scene, "overflow_slot", overflow, m_chrome,
         (BASIN_X, TOP_Y + BASIN_H - 0.032, BASIN_Z + BASIN_R * 0.84))

    # --- 6. gooseneck faucet: body right of the basin, spout reaching back over it --
    flange = revolved_solid(
        [(0.0, 0.0), (0.032, 0.0), (0.032, 0.010), (0.026, 0.014), (0.014, 0.016), (0.0, 0.016)],
        segments=32, uv_scale=6.0,
    )
    _add(scene, "faucet_flange", flange, m_chrome, (FAUCET_X, TOP_Y, FAUCET_Z))

    riser = revolved_solid(
        [(0.0, 0.0), (0.0150, 0.0), (0.0150, 0.055), (0.0132, 0.058), (0.0, 0.058)],
        segments=28, uv_scale=4.0,
    )
    _add(scene, "faucet_riser", riser, m_chrome, (FAUCET_X, TOP_Y + 0.014, FAUCET_Z))

    # curved_spout sweeps +Z; yaw it so the outlet hangs diagonally over the bowl interior
    spout = curved_spout(height=SPOUT_H, reach=SPOUT_REACH, radius=0.0130, segments=28, arc_steps=26)
    _add(scene, "faucet_spout", spout, m_chrome,
         (FAUCET_X, TOP_Y + 0.050, FAUCET_Z), rotation_deg=(0.0, SPOUT_YAW_DEG, 0.0))

    # reference: the lever sits low on the body, below the gooseneck's springing point,
    # pointing away from the arc so it cannot foul the spout
    lever_body = revolved_solid(
        [(0.0, 0.0), (0.0140, 0.0), (0.0145, 0.016), (0.0120, 0.024), (0.0, 0.026)],
        segments=28, uv_scale=6.0,
    )
    _add(scene, "faucet_lever_base", lever_body, m_chrome, (FAUCET_X, TOP_Y + 0.023, FAUCET_Z),
         rotation_deg=(90.0, 0.0, 0.0))
    handle = lever_handle(length=0.062, thickness=0.009, width=0.013)
    _add(scene, "faucet_lever", handle, m_chrome, (FAUCET_X + 0.012, TOP_Y + 0.021, FAUCET_Z + 0.004),
         rotation_deg=(0.0, 90.0, 0.0))

    # --- 7. wall-fixing screws in the back panel -----------------------------------
    screw_profile = [(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.0022), (0.0040, 0.0034), (0.0, 0.0034)]
    for i, (sx, sy) in enumerate(((-0.26, 0.66), (0.26, 0.66), (-0.26, 0.24), (0.26, 0.24)), start=1):
        _add(scene, f"screw_back_{i}", revolved_solid(screw_profile, segments=14, uv_scale=12.0),
             m_chrome, (sx, sy, -CAB_D / 2.0 - 0.0008))

    return scene
