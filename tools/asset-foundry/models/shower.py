"""Set Shower Hujan — exposed-pipe rain shower set (reference-driven rebuild).

Reference sheet: `docs/ref/shower_sixview.png`
Analysis/manifests: `docs/pilot4/refs/shower/`

Six-view reading that drives this model (the previous build was a bare glass slab with a
floating arm — none of the reference layout was reproduced):
* frameless glass screen with a slim chrome channel on BOTH vertical edges and a top rail;
* one vertical riser dead centre, held 70 mm off the wall by two escutcheon standoffs;
* curved arm sweeping forward to a wide Ø 250 mm rain head with a perforated dark nozzle face;
* thermostatic mixer bar low on the riser with TWO round dials, escutcheons behind them and a
  centre diverter lever;
* hand wand docked on a cradle left of the riser with a flexible hose looping down to the mixer.

Built only with existing Asset Foundry operators per `tools/asset-foundry/MODELING_STANDARD.md`.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh

from foundry.components import lever_handle
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box, planar_uv, revolved_solid, sweep_tube

TEX_DIR = Path(__file__).resolve().parent.parent / "textures"

# --- reference dimensions (metres) -------------------------------------------
WALL_Z = -0.075              # wall plane the set is fixed to
GLASS_W, GLASS_H, GLASS_T = 0.880, 1.950, 0.008
RISER_Z = -0.030             # riser centre, 45 mm off the glass
RISER_R = 0.013
RISER_BOTTOM, RISER_TOP = 0.180, 1.920
HEAD_Y = 1.965
HEAD_R = 0.125
MIXER_Y = 0.900
MIXER_X = 0.120


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)):
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _disc(r: float, h: float, segments: int = 28) -> trimesh.Trimesh:
    return revolved_solid(
        [(0.0, 0.0), (r, 0.0), (r, h * 0.75), (r * 0.86, h), (0.0, h)],
        segments=segments, uv_scale=6.0,
    )


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_chrome = registry.register(
        "chrome_fitting", preset="metal", albedo_path=TEX_DIR / "room" / "chrome_satin.png",
        max_dim=256, jpeg_quality=84, base_color=(210, 214, 218, 255), roughness=0.22, metallic=0.95,
    )
    m_nozzle = registry.register(
        "nozzle_silicone", preset="fabric", albedo_path=TEX_DIR / "pilot" / "grille_perf.png",
        max_dim=256, jpeg_quality=82, base_color=(70, 72, 76, 255), roughness=0.55,
    )
    m_glass = registry.register(
        "screen_glass", preset="glass", base_color=(206, 224, 230, 110), roughness=0.05,
    )

    scene = trimesh.Scene()

    # --- 1. glass screen + channels + top rail -------------------------------
    glass = beveled_box([GLASS_W, GLASS_H, GLASS_T], bevel=0.0012, segments=1, uv_scale=1.0)
    _add(scene, "glass_panel", glass, m_glass, (0.0, GLASS_H / 2.0 + 0.020, WALL_Z))

    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        channel = beveled_box([0.030, GLASS_H + 0.010, 0.034], bevel=0.004, segments=2, uv_scale=5.0)
        _add(scene, f"glass_channel_{tag}", channel, m_chrome,
             (sx * (GLASS_W / 2.0 + 0.012), GLASS_H / 2.0 + 0.020, WALL_Z))

    top_rail = beveled_box([GLASS_W + 0.060, 0.022, 0.034], bevel=0.004, segments=2, uv_scale=5.0)
    _add(scene, "glass_top_rail", top_rail, m_chrome, (0.0, GLASS_H + 0.030, WALL_Z))

    # --- 2. riser pipe + escutcheon standoffs --------------------------------
    riser = revolved_solid(
        [(0.0, 0.0), (RISER_R, 0.0), (RISER_R, RISER_TOP - RISER_BOTTOM), (0.0, RISER_TOP - RISER_BOTTOM)],
        segments=26, uv_scale=3.0,
    )
    _add(scene, "riser_pipe", riser, m_chrome, (0.0, RISER_BOTTOM, RISER_Z))

    cap = _disc(RISER_R * 1.15, 0.012, 20)
    _add(scene, "riser_cap_top", cap, m_chrome, (0.0, RISER_TOP - 0.004, RISER_Z))

    for y, tag in ((0.360, "bottom"), (1.760, "top")):
        escutcheon = _disc(0.036, 0.014, 30)
        _add(scene, f"escutcheon_{tag}", escutcheon, m_chrome, (0.0, y, WALL_Z + 0.008))

        standoff_len = abs(RISER_Z - (WALL_Z + 0.008))
        standoff = revolved_solid(
            [(0.0, 0.0), (0.017, 0.0), (0.017, standoff_len * 0.6), (0.0135, standoff_len), (0.0, standoff_len)],
            segments=20, uv_scale=6.0,
        )
        _add(scene, f"standoff_{tag}", standoff, m_chrome, (0.0, y - 0.007, WALL_Z + 0.008),
             rotation_deg=(90.0, 0.0, 0.0))

    # --- 3. curved shower arm + rain head ------------------------------------
    arm_pts = [
        [0.0, RISER_TOP - 0.010, RISER_Z],
        [0.0, HEAD_Y - 0.012, RISER_Z],
        [0.0, HEAD_Y - 0.004, RISER_Z + 0.075],
        [0.0, HEAD_Y - 0.006, RISER_Z + 0.170],
        [0.0, HEAD_Y - 0.020, RISER_Z + 0.240],
        [0.0, HEAD_Y - 0.042, RISER_Z + 0.275],
    ]
    arm = sweep_tube(arm_pts, radius=0.0115, segments=18, cap_ends=True, uv_scale=4.0)
    _add(scene, "shower_arm", arm, m_chrome)

    head_x, head_z = 0.0, RISER_Z + 0.290
    connector = _disc(0.020, 0.030, 20)
    _add(scene, "head_connector", connector, m_chrome, (head_x, HEAD_Y - 0.070, head_z))

    head_profile = [
        (0.0, 0.0), (HEAD_R * 0.62, 0.0), (HEAD_R * 0.88, 0.006), (HEAD_R * 0.98, 0.020),
        (HEAD_R, 0.032), (HEAD_R * 0.985, 0.040), (HEAD_R * 0.80, 0.046),
        (HEAD_R * 0.55, 0.052), (0.0, 0.056),
    ]
    head = revolved_solid(head_profile, segments=56, uv_scale=3.2)
    _add(scene, "rain_head", head, m_chrome, (head_x, HEAD_Y - 0.056, head_z))

    nozzle = revolved_solid(
        [(0.0, 0.0), (HEAD_R * 0.86, 0.0), (HEAD_R * 0.87, 0.004), (HEAD_R * 0.84, 0.006), (0.0, 0.006)],
        segments=56, uv_scale=9.0,
    )
    nozzle = planar_uv(nozzle, axis="y", scale=9.0)
    _add(scene, "rain_nozzle_plate", nozzle, m_nozzle, (head_x, HEAD_Y - 0.060, head_z))

    # --- 4. thermostatic mixer bar, dials, diverter --------------------------
    mixer = revolved_solid(
        [(0.0, 0.0), (0.017, 0.0), (0.017, 0.050), (0.0215, 0.058), (0.0215, 0.215),
         (0.017, 0.223), (0.017, 0.250), (0.0, 0.250)],
        segments=26, uv_scale=4.0,
    )
    _add(scene, "mixer_body", mixer, m_chrome, (0.0, MIXER_Y, RISER_Z),
         rotation_deg=(0.0, 0.0, 90.0))

    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        # mixer leg back to the wall + dial escutcheon
        leg = revolved_solid(
            [(0.0, 0.0), (0.0155, 0.0), (0.0155, 0.030), (0.0, 0.030)],
            segments=20, uv_scale=6.0,
        )
        _add(scene, f"mixer_leg_{tag}", leg, m_chrome,
             (sx * MIXER_X, MIXER_Y, RISER_Z + 0.012), rotation_deg=(90.0, 0.0, 0.0))

        dial = revolved_solid(
            [(0.0, 0.0), (0.031, 0.0), (0.032, 0.018), (0.027, 0.026), (0.016, 0.030), (0.0, 0.030)],
            segments=36, uv_scale=6.0,
        )
        _add(scene, f"dial_{tag}", dial, m_chrome, (sx * MIXER_X, MIXER_Y, RISER_Z + 0.045),
             rotation_deg=(90.0, 0.0, 0.0))

    lever = lever_handle(length=0.052, thickness=0.008, width=0.012)
    _add(scene, "diverter_lever", lever, m_chrome, (0.0, MIXER_Y, RISER_Z + 0.028),
         rotation_deg=(-90.0, 0.0, 0.0))

    # --- 5. hand wand on a cradle + hose loop -------------------------------
    cradle = beveled_box([0.030, 0.052, 0.040], bevel=0.005, segments=2, uv_scale=6.0)
    _add(scene, "wand_cradle", cradle, m_chrome, (-0.045, 1.360, RISER_Z + 0.010))

    wand = revolved_solid(
        [(0.0, 0.0), (0.014, 0.0), (0.0165, 0.030), (0.026, 0.086), (0.026, 0.140),
         (0.020, 0.176), (0.012, 0.190), (0.0, 0.192)],
        segments=28, uv_scale=4.5,
    )
    _add(scene, "hand_wand", wand, m_chrome, (-0.052, 1.360, RISER_Z + 0.020),
         rotation_deg=(-8.0, 0.0, 0.0))

    wand_face = revolved_solid(
        [(0.0, 0.0), (0.0245, 0.0), (0.0245, 0.004), (0.020, 0.007), (0.0, 0.007)],
        segments=28, uv_scale=10.0,
    )
    wand_face = planar_uv(wand_face, axis="y", scale=10.0)
    _add(scene, "wand_face", wand_face, m_nozzle, (-0.052, 1.548, RISER_Z + 0.060))

    hose_pts = [
        [-0.052, 1.372, RISER_Z + 0.030],
        [-0.105, 1.310, RISER_Z + 0.070],
        [-0.155, 1.150, RISER_Z + 0.085],
        [-0.160, 0.960, RISER_Z + 0.075],
        [-0.135, 0.870, RISER_Z + 0.040],
        [-0.080, 0.828, RISER_Z + 0.006],
        [-0.030, 0.822, RISER_Z - 0.004],
    ]
    hose = sweep_tube(hose_pts, radius=0.0075, segments=14, cap_ends=True, uv_scale=8.0)
    _add(scene, "hose", hose, m_chrome)

    return scene
