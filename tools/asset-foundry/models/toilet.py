"""Toilet — hotel bathroom close-coupled WC, reference-driven rebuild.

Reference sheet: `docs/ref/toilet_sixview.png` (generated for this asset; the user supplied no
original photo, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/toilet/`.

Reference features reproduced (measured off the sheet):

* glossy white vitreous-china pan with a rounded D-shaped rim on a smoothly tapering pedestal
  shroud (the whole body is one continuous superellipse loft, not stacked cylinders);
* slim closed seat and lid (soft-close look) resting on the rim, with a chrome hinge barrel;
* compact rectangular cistern bolted to the back of the pan with a bevelled china lid;
* chrome dual-flush button set into the cistern lid;
* chrome inlet valve elbow at the back left and chrome side waste connector at the back right;
* underside: three moulded china ribs and the outlet spigot (bottom view).
"""

from __future__ import annotations

import numpy as np
import trimesh

from pathlib import Path

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    loft,
    revolved_solid,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) ------------------------------------------------
PAN_RIM_Y = 0.400
PAN_Z = -0.045          # china body is set back so the pedestal sits under the bowl
SEAT_TOP = 0.436
PAN_W, PAN_D = 0.370, 0.655   # rim deck reaches back under the cistern          # rim footprint (D-shaped, wide at the front)
BASE_W, BASE_D = 0.250, 0.340
CISTERN_W, CISTERN_H, CISTERN_D = 0.390, 0.330, 0.175
CISTERN_Y0 = 0.404   # cistern beds on the rim deck; only the china waist shows
CISTERN_Z = -0.279


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _pan_ring(width: float, depth: float, y: float, n: float = 2.7, segs: int = 56,
              back_squash: float = 0.92, z_off: float = 0.0) -> np.ndarray:
    """Superellipse ring: rounded-rectangle (D) plan, front rounder than the back."""
    ang = np.linspace(0.0, 2.0 * np.pi, segs, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    ex = np.sign(ca) * np.abs(ca) ** (2.0 / n) * (width / 2.0)
    ez = np.sign(sa) * np.abs(sa) ** (2.0 / n) * (depth / 2.0)
    ez = np.where(ez < 0.0, ez * back_squash, ez) + z_off
    return np.stack([ex, np.full(segs, y), ez], axis=1)


def _ease(t: float) -> float:
    """Smooth 0..1 easing used for the pan silhouette (curved, no visible steps)."""
    return 0.5 - 0.5 * np.cos(np.pi * float(t))


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_china = registry.register(
        "vitreous_china", preset="porcelain", albedo_path=TEX_DIR / "ceramic_glaze.png",
        max_dim=256, jpeg_quality=86, base_color=(255, 255, 255, 255), roughness=0.08,
    )
    m_seat = registry.register(
        "seat_polypropylene", preset="ceramic", albedo_path=TEX_DIR / "ceramic_glaze.png",
        max_dim=128, jpeg_quality=84, base_color=(255, 255, 255, 255), roughness=0.30,
    )
    m_chrome = registry.register(
        "chrome_fittings", preset="metal", albedo_path=TEX_DIR / "chrome_satin.png",
        max_dim=256, jpeg_quality=84, base_color=(206, 210, 214, 255), roughness=0.18, metallic=0.95,
    )

    scene = trimesh.Scene()

    # --- 1. one continuous pan body on a pedestal shroud ---------------------------
    # monotone cubic (PCHIP) silhouette: a real WC foot, a slight waist, then a flare
    # into the rim. Piecewise eases left visible creases, hence the spline.
    from scipy.interpolate import PchipInterpolator

    control_y = [0.000, 0.022, 0.070, 0.130, 0.200, 0.270, 0.330, 0.372, PAN_RIM_Y]
    control_w = [0.286, 0.282, 0.258, 0.256, 0.284, 0.322, 0.352, 0.366, PAN_W]
    control_d = [0.470, 0.462, 0.430, 0.436, 0.470, 0.520, 0.570, 0.610, PAN_D]
    fw = PchipInterpolator(control_y, control_w)
    fd = PchipInterpolator(control_y, control_d)
    rings = []
    steps = 40
    for i in range(steps + 1):
        y = PAN_RIM_Y * (i / steps) ** 1.02
        rings.append(_pan_ring(float(fw(min(y, PAN_RIM_Y))), float(fd(min(y, PAN_RIM_Y))), y, z_off=PAN_Z))
    _add(scene, "pan_body", loft(rings, cap_ends=True, uv_scale=2.6), m_china)

    rim = loft([
        _pan_ring(PAN_W, PAN_D, PAN_RIM_Y - 0.012, z_off=PAN_Z),
        _pan_ring(PAN_W + 0.006, PAN_D + 0.008, PAN_RIM_Y - 0.005, z_off=PAN_Z),
        _pan_ring(PAN_W + 0.006, PAN_D + 0.008, PAN_RIM_Y, z_off=PAN_Z),
    ], cap_ends=True, uv_scale=5.0)
    _add(scene, "rim_band", rim, m_china)

    # --- 2. closed seat + lid ------------------------------------------------------
    SEAT_D, SEAT_Z = 0.480, 0.030   # seat sits forward of the hinge line, clear of the cistern
    seat = loft([
        _pan_ring(PAN_W + 0.004, SEAT_D, PAN_RIM_Y, z_off=SEAT_Z),
        _pan_ring(PAN_W + 0.002, SEAT_D - 0.002, SEAT_TOP - 0.014, z_off=SEAT_Z),
        _pan_ring(PAN_W - 0.004, SEAT_D - 0.010, SEAT_TOP - 0.008, z_off=SEAT_Z),
    ], cap_ends=True, uv_scale=5.0)
    _add(scene, "seat_ring", seat, m_seat)

    lid = loft([
        _pan_ring(PAN_W - 0.006, SEAT_D - 0.012, SEAT_TOP - 0.012, z_off=SEAT_Z),
        _pan_ring(PAN_W - 0.001, SEAT_D - 0.003, SEAT_TOP - 0.005, z_off=SEAT_Z),
        _pan_ring(PAN_W - 0.012, SEAT_D - 0.022, SEAT_TOP, z_off=SEAT_Z),
    ], cap_ends=True, uv_scale=5.0)
    _add(scene, "seat_lid", lid, m_seat)

    hinge = revolved_solid(
        [(0.0, 0.0), (0.013, 0.0), (0.013, 0.075), (0.010, 0.078), (0.0, 0.078)],
        segments=24, uv_scale=8.0,
    )
    _add(scene, "seat_hinge", hinge, m_chrome,
         (-0.062, SEAT_TOP - 0.020, -0.168), rotation_deg=(0.0, 0.0, 90.0))

    # --- 3. cistern, lid and dual-flush button -------------------------------------
    cistern = beveled_box([CISTERN_W, CISTERN_H, CISTERN_D], bevel=0.010, segments=4, uv_scale=2.6)
    _add(scene, "cistern", cistern, m_china, (0.0, CISTERN_Y0 + CISTERN_H / 2.0, CISTERN_Z))

    cistern_lid = beveled_box([CISTERN_W + 0.008, 0.022, CISTERN_D + 0.008], bevel=0.006, segments=4,
                              uv_scale=5.0)
    _add(scene, "cistern_lid", cistern_lid, m_china, (0.0, CISTERN_Y0 + CISTERN_H + 0.009, CISTERN_Z))

    button = revolved_solid(
        [(0.0, 0.0), (0.030, 0.0), (0.030, 0.005), (0.026, 0.009), (0.0, 0.009)],
        segments=32, uv_scale=10.0,
    )
    _add(scene, "flush_button", button, m_chrome,
         (0.0, CISTERN_Y0 + CISTERN_H + 0.019, CISTERN_Z - 0.012))

    # cistern-to-pan joint (bolted china waist, closes the visual gap)
    waist = beveled_box([0.215, 0.048, 0.052], bevel=0.008, segments=3, uv_scale=4.0)
    # the waist starts inside the pan rim so the cistern is genuinely carried by the pan
    _add(scene, "cistern_waist", waist, m_china, (0.0, CISTERN_Y0 - 0.022, CISTERN_Z + 0.0625))

    # --- 4. chrome inlet valve + side waste connector -------------------------------
    inlet = revolved_solid(
        [(0.0, 0.0), (0.0170, 0.0), (0.0170, 0.086), (0.0205, 0.090), (0.0, 0.090)],
        segments=24, uv_scale=8.0,
    )
    _add(scene, "inlet_valve", inlet, m_chrome,
         (-CISTERN_W / 2.0 + 0.040, CISTERN_Y0 - 0.058, CISTERN_Z - 0.012))

    waste = revolved_solid(
        [(0.0, 0.0), (0.0270, 0.0), (0.0270, 0.014), (0.0320, 0.018), (0.0320, 0.044),
         (0.0270, 0.048), (0.0, 0.048)],
        segments=28, uv_scale=8.0,
    )
    _add(scene, "waste_connector", waste, m_chrome,
         (PAN_W / 2.0 - 0.010, 0.275, -0.075), rotation_deg=(0.0, 0.0, -90.0))

    # --- 5. underside moulded ribs + outlet spigot ---------------------------------
    rib = beveled_box([0.024, 0.018, BASE_D - 0.060], bevel=0.004, segments=2, uv_scale=6.0)
    for i, x in enumerate((-0.068, 0.0, 0.068), start=1):
        _add(scene, f"under_rib_{i}", rib.copy(), m_china, (x, 0.012, 0.014))

    outlet = revolved_solid(
        [(0.0, 0.0), (0.050, 0.0), (0.050, 0.026), (0.044, 0.030), (0.0, 0.030)],
        segments=28, uv_scale=6.0,
    )
    _add(scene, "outlet_spigot", outlet, m_china, (0.0, 0.000, -0.080))

    return scene
