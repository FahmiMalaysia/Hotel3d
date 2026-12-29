"""Sinki Vaniti — hotel bathroom vanity unit (reference-driven rebuild).

Reference sheet: `docs/ref/sinki_sixview.png`
Analysis/manifests: `docs/pilot4/refs/sink/`

Six-view reading that drives this model:
* dark walnut cabinet with VERTICAL grain, two wide drawer fronts, long brass bar pull centred
  on each front, recessed plinth under the carcass;
* one white quartz countertop with a 30 mm front overhang and a 90 mm splash upstand at the back;
* round white ceramic vessel basin sitting on the top, offset to the left, chrome drain in the
  middle of the basin and an overflow slot in its wall;
* tall slim chrome gooseneck faucet behind-right of the basin with a lever handle;
* fixing screws in the back panel and mounting blocks under the plinth.

Built only with existing Asset Foundry operators per `tools/asset-foundry/MODELING_STANDARD.md`.
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.components import curved_spout, drain_ring, lever_handle
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box, planar_uv, revolved_solid

TEX_DIR = Path(__file__).resolve().parent.parent / "textures"

# --- reference dimensions (metres) -------------------------------------------
CAB_W, CAB_D = 0.66, 0.44
CAB_BOTTOM, CAB_TOP = 0.10, 0.80
TOP_T = 0.045
TOP_Y = CAB_TOP + TOP_T                 # 0.845 countertop surface
TOP_W, TOP_D = 0.72, 0.50
UPSTAND_H = 0.090
BASIN_R, BASIN_H = 0.190, 0.132
BASIN_X, BASIN_Z = -0.045, 0.020
FAUCET_X, FAUCET_Z = 0.165, -0.150


def _add(scene, name, mesh, mat, position, rotation_deg=(0.0, 0.0, 0.0)):
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _bar_pull(length: float = 0.34) -> trimesh.Trimesh:
    bar = beveled_box([length, 0.013, 0.014], bevel=0.004, segments=3, uv_scale=8.0)
    bar = apply_transform(bar, position=(0.0, 0.0, 0.020))
    posts = []
    for sx in (-length / 2.0 + 0.03, length / 2.0 - 0.03):
        post = revolved_solid([(0.0, 0.0), (0.0045, 0.0), (0.0045, 0.020), (0.0, 0.020)],
                             segments=12, uv_scale=10.0)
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

    scene = trimesh.Scene()

    # --- 1. carcass, sides, back panel --------------------------------------
    cab_h = CAB_TOP - CAB_BOTTOM
    cab_y = CAB_BOTTOM + cab_h / 2.0
    carcass = beveled_box([CAB_W, cab_h, CAB_D], bevel=0.005, segments=3, uv_scale=2.0)
    carcass = planar_uv(carcass, axis="z", scale=2.0)
    _add(scene, "cabinet_carcass", carcass, m_wood, (0.0, cab_y, 0.0))

    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        side = beveled_box([0.018, cab_h - 0.006, CAB_D - 0.010], bevel=0.003, segments=2, uv_scale=2.0)
        _add(scene, f"cabinet_side_{tag}", side, m_wood, (sx * (CAB_W / 2.0 - 0.009), cab_y, 0.0))

    back = beveled_box([CAB_W - 0.020, cab_h - 0.010, 0.016], bevel=0.003, segments=2, uv_scale=2.0)
    back = planar_uv(back, axis="z", scale=2.0)
    _add(scene, "back_panel", back, m_wood, (0.0, cab_y, -CAB_D / 2.0 + 0.009))

    # --- 2. recessed plinth --------------------------------------------------
    plinth = beveled_box([CAB_W - 0.060, CAB_BOTTOM, CAB_D - 0.060], bevel=0.004, segments=2, uv_scale=2.0)
    _add(scene, "plinth", plinth, m_wood, (0.0, CAB_BOTTOM / 2.0, 0.0))

    # --- 3. two drawer fronts with reveals + centred bar pulls --------------
    drawer_gap = 0.006
    drawer_h = (cab_h - 0.030 - drawer_gap) / 2.0
    front_z = CAB_D / 2.0 - 0.006
    for i, (yc, tag) in enumerate((
        (CAB_TOP - 0.018 - drawer_h / 2.0, "top"),
        (CAB_TOP - 0.018 - drawer_h - drawer_gap - drawer_h / 2.0, "bottom"),
    )):
        face = beveled_box([CAB_W - 0.036, drawer_h, 0.018], bevel=0.003, segments=3, uv_scale=2.2)
        face = planar_uv(face, axis="z", scale=2.2)
        _add(scene, f"drawer_{tag}_front", face, m_wood, (0.0, yc, front_z))
        _add(scene, f"pull_{tag}", _bar_pull(0.340), m_chrome, (0.0, yc, front_z + 0.006))

    # --- 4. countertop + splash upstand -------------------------------------
    counter = beveled_box([TOP_W, TOP_T, TOP_D], bevel=0.005, segments=4, uv_scale=1.6)
    _add(scene, "countertop", counter, m_quartz, (0.0, CAB_TOP + TOP_T / 2.0, 0.0))

    upstand = beveled_box([TOP_W, UPSTAND_H, 0.020], bevel=0.003, segments=3, uv_scale=2.4)
    _add(scene, "splash_upstand", upstand, m_quartz,
         (0.0, TOP_Y + UPSTAND_H / 2.0, -TOP_D / 2.0 + 0.010))

    # --- 5. vessel basin (hollow revolved solid) + rim ----------------------
    # vessel bowl: narrow foot, walls flaring out to the rim (reference silhouette)
    bowl_profile = [
        (0.0, 0.0), (BASIN_R * 0.560, 0.0), (BASIN_R * 0.610, 0.008),
        (BASIN_R * 0.760, 0.030), (BASIN_R * 0.900, 0.062), (BASIN_R * 0.975, 0.098),
        (BASIN_R * 1.000, BASIN_H), (BASIN_R * 0.940, BASIN_H),
        (BASIN_R * 0.918, 0.096), (BASIN_R * 0.856, 0.058),
        (BASIN_R * 0.700, 0.026), (BASIN_R * 0.500, 0.014), (0.0, 0.011),
    ]
    bowl = revolved_solid(bowl_profile, segments=48, uv_scale=3.2)
    _add(scene, "basin", bowl, m_ceramic, (BASIN_X, TOP_Y, BASIN_Z))

    rim = revolved_solid(
        [(BASIN_R * 0.995, 0.0), (BASIN_R * 1.012, 0.005), (BASIN_R * 0.998, 0.011),
         (BASIN_R * 0.930, 0.011), (BASIN_R * 0.924, 0.0)],
        segments=48, uv_scale=6.0,
    )
    _add(scene, "basin_rim", rim, m_ceramic, (BASIN_X, TOP_Y + BASIN_H - 0.005, BASIN_Z))

    _add(scene, "drain_flange", drain_ring(outer_radius=0.030, inner_radius=0.019, height=0.006, segments=28),
         m_chrome, (BASIN_X, TOP_Y + 0.008, BASIN_Z))

    overflow = beveled_box([0.030, 0.010, 0.004], bevel=0.0015, segments=2, uv_scale=10.0)
    _add(scene, "overflow_slot", overflow, m_chrome,
         (BASIN_X, TOP_Y + BASIN_H - 0.034, BASIN_Z + BASIN_R * 0.86))

    # --- 6. gooseneck faucet ------------------------------------------------
    flange = revolved_solid(
        [(0.0, 0.0), (0.032, 0.0), (0.032, 0.010), (0.026, 0.014), (0.014, 0.016), (0.0, 0.016)],
        segments=28, uv_scale=6.0,
    )
    _add(scene, "faucet_flange", flange, m_chrome, (FAUCET_X, TOP_Y, FAUCET_Z))

    riser = revolved_solid(
        [(0.0, 0.0), (0.0150, 0.0), (0.0150, 0.055), (0.0132, 0.058), (0.0, 0.058)],
        segments=24, uv_scale=4.0,
    )
    _add(scene, "faucet_riser", riser, m_chrome, (FAUCET_X, TOP_Y + 0.014, FAUCET_Z))

    spout = curved_spout(height=0.250, reach=0.150, radius=0.0130, segments=22, arc_steps=18)
    _add(scene, "faucet_spout", spout, m_chrome, (FAUCET_X, TOP_Y + 0.052, FAUCET_Z))

    handle = lever_handle(length=0.058, thickness=0.009, width=0.014)
    _add(scene, "faucet_lever", handle, m_chrome, (FAUCET_X, TOP_Y + 0.086, FAUCET_Z),
         rotation_deg=(0.0, 90.0, 0.0))

    # --- 7. fixing screws + mounting blocks ---------------------------------
    screw_profile = [(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.0022), (0.0040, 0.0034), (0.0, 0.0034)]
    for i, (sx, sy) in enumerate(((-0.26, 0.66), (0.26, 0.66), (-0.26, 0.24), (0.26, 0.24)), start=1):
        screw = revolved_solid(screw_profile, segments=14, uv_scale=12.0)
        _add(scene, f"screw_back_{i}", screw, m_chrome,
             (sx, sy, -CAB_D / 2.0 - 0.0008))

    for i, (sx, sz) in enumerate(((-0.26, 0.16), (0.26, 0.16)), start=1):
        block = beveled_box([0.070, 0.045, 0.070], bevel=0.004, segments=2, uv_scale=4.0)
        _add(scene, f"mounting_block_{i}", block, m_wood, (sx, 0.024, sz))

    return scene
