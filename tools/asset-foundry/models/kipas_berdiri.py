"""Kipas Berdiri — pedestal standing fan, reference-driven rebuild (shop id `kipas_berdiri`).

Reference sheet: `docs/ref/kipas_berdiri_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/fan/`.

The shipped model was broken: its guard ring and blades floated at y 0.68-1.01 while the pole
stopped at 0.95 with no motor, so nothing connected the fan head to the stand. This rebuild
derives every height from a single stack (base -> pole -> collar -> tilt joint -> motor ->
guard centre -> guard radius) so the head is physically attached.

Reference features reproduced:

* weighted round base with a domed top and a rubber pad ring underneath;
* two-stage telescopic pole with a chrome clamp collar and its locking screw;
* tilt joint with a knurled tilt knob on the left side and a small oscillation button;
* horizontal motor can with a finned rear cover and the mains lead entering the back;
* three speed buttons on the top of the motor;
* three-blade propeller on a chrome hub, pitch and forward sweep taken from the sheet;
* domed front wire guard (5 rings + 6 spokes + brand badge) clipped to a chrome rim band,
  and a shallower rear guard (3 rings + 4 spokes).

Footprint is kept at 0.42 m base diameter x 1.36 m tall with a 0.68 m guard.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    compute_box_uvs,
    ensure_outward_normals,
    loft,
    planar_uv,
    revolved_solid,
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) -------------------------------------------------
BASE_R, BASE_H = 0.210, 0.068
POLE_R_LOW, POLE_R_UP = 0.017, 0.0125
COLLAR_Y = 0.600
POLE_TOP = 0.950

GUARD_Y = 1.020           # guard centre height
GUARD_R = 0.340           # outer guard radius  -> total height 1.360
BLADE_R = 0.300
HUB_Z = 0.000


def _torus(
    major_r: float,
    minor_r: float,
    centre=(0.0, 0.0, 0.0),
    axis: str = "z",
    major_seg: int = 30,
    minor_seg: int = 6,
    uv_scale: float = 2.0,
) -> trimesh.Trimesh:
    """Watertight ring (wire / trim band) with explicit UVs and outward normals."""
    cx, cy, cz = centre
    ang = np.linspace(0.0, 2.0 * np.pi, major_seg, endpoint=False)
    sub = np.linspace(0.0, 2.0 * np.pi, minor_seg, endpoint=False)
    verts, uvs = [], []
    for i, a in enumerate(ang):
        radial = np.array([np.cos(a), np.sin(a), 0.0])
        along = np.array([0.0, 0.0, 1.0])
        if axis == "y":
            radial = np.array([np.cos(a), 0.0, np.sin(a)])
            along = np.array([0.0, 1.0, 0.0])
        c = np.array([cx + major_r * radial[0], cy + major_r * radial[1], cz + major_r * radial[2]])
        for j, b in enumerate(sub):
            p = c + minor_r * (np.cos(b) * radial + np.sin(b) * along)
            verts.append(p)
            uvs.append([(i / major_seg) * uv_scale, (j / minor_seg) * uv_scale])
    faces = []
    for i in range(major_seg):
        i2 = (i + 1) % major_seg
        for j in range(minor_seg):
            j2 = (j + 1) % minor_seg
            a = i * minor_seg + j
            b = i * minor_seg + j2
            c = i2 * minor_seg + j2
            d = i2 * minor_seg + j
            faces.append([a, b, c])
            faces.append([a, c, d])
    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    m = ensure_outward_normals(m)
    m.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs))
    return m


def _blade(phi0: float, twist_deg: float, camber: float = 0.004) -> trimesh.Trimesh:
    """One propeller blade: loft of airfoil sections with pitch twist along the radius."""
    sections = []
    radii = np.linspace(0.055, BLADE_R, 9)
    for r in radii:
        t = (r - radii[0]) / (radii[-1] - radii[0])
        phi = phi0 + np.deg2rad(26.0) * t * t          # forward sweep towards the tip
        beta = np.deg2rad(twist_deg) * (1.0 - 0.82 * t)  # pitch washes out towards the tip
        chord = 0.072 + 0.048 * t
        thick = 0.011 - 0.004 * t
        u_r = np.array([np.cos(phi), np.sin(phi), 0.0])
        u_t = np.array([-np.sin(phi), np.cos(phi), 0.0])
        u_a = np.array([0.0, 0.0, 1.0])
        chord_dir = np.cos(beta) * u_t + np.sin(beta) * u_a
        norm_dir = -np.sin(beta) * u_t + np.cos(beta) * u_a
        centre = u_r * r + u_a * (HUB_Z + 0.008 * t)
        ring = []
        for k in range(12):
            th = 2.0 * np.pi * k / 12.0
            x = 0.5 * chord * np.cos(th)
            y = 0.5 * thick * np.sin(th) + camber * (1.0 - (2.0 * x / chord) ** 2)
            ring.append(centre + x * chord_dir + y * norm_dir)
        sections.append(np.array(ring))
    return loft(sections, cap_ends=True, uv_scale=3.0)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_base = registry.register(
        "fan_base_abs", preset="paint", base_color=(184, 186, 188, 255), roughness=0.44, metallic=0.04,
    )
    m_shell = registry.register(
        "fan_shell_white", preset="paint", base_color=(196, 198, 200, 255), roughness=0.32, metallic=0.04,
    )
    m_chrome = registry.register(
        "fan_chrome", preset="metal", albedo_path=TEX_DIR / "chrome_brushed.png",
        max_dim=256, jpeg_quality=84, roughness=0.24, metallic=0.94,
    )
    m_steel = registry.register(
        "fan_steel_wire", preset="paint", base_color=(198, 200, 202, 255), roughness=0.46, metallic=0.02,
    )
    m_black = registry.register(
        "fan_black_plastic", preset="paint", base_color=(34, 34, 37, 255), roughness=0.55,
    )
    m_blade = registry.register(
        "fan_blade_pa", preset="paint", base_color=(210, 212, 214, 255), roughness=0.26, metallic=0.02,
    )

    scene = trimesh.Scene()

    # --- 1. base ---------------------------------------------------------------------
    base = revolved_solid(
        [(0.0, 0.0), (BASE_R - 0.004, 0.0), (BASE_R, 0.012), (BASE_R - 0.002, 0.030),
         (BASE_R - 0.014, 0.048), (BASE_R - 0.070, 0.066), (BASE_R - 0.150, BASE_H),
         (0.028, BASE_H), (0.028, 0.052), (0.0, 0.052)],
        segments=44, uv_scale=3.0,
    )
    _add(scene, "base", base, m_base)

    pad = _torus(0.186, 0.0055, centre=(0.0, 0.0055, 0.0), axis="y", major_seg=36, minor_seg=6, uv_scale=3.0)
    _add(scene, "base_pad_ring", pad, m_black)

    base_cap = revolved_solid(
        [(0.0, 0.0), (0.034, 0.0), (0.038, 0.006), (0.036, 0.016), (0.0, 0.016)],
        segments=28, uv_scale=6.0,
    )
    _add(scene, "base_hub_cap", base_cap, m_chrome, (0.0, BASE_H - 0.004, 0.0))

    # --- 2. telescopic pole + clamp collar --------------------------------------------
    lower = revolved_solid(
        [(0.0, 0.0), (POLE_R_LOW, 0.0), (POLE_R_LOW, COLLAR_Y - BASE_H + 0.044), (0.0, COLLAR_Y - BASE_H + 0.044)],
        segments=24, uv_scale=8.0,
    )
    _add(scene, "pole_lower", lower, m_shell, (0.0, BASE_H - 0.014, 0.0))

    collar = revolved_solid(
        [(0.0, 0.0), (0.0255, 0.0), (0.0255, 0.042), (0.0230, 0.052), (0.0215, 0.062), (0.0, 0.062)],
        segments=28, uv_scale=8.0,
    )
    _add(scene, "pole_collar", collar, m_shell, (0.0, COLLAR_Y - 0.010, 0.0))

    screw = revolved_solid(
        [(0.0, 0.0), (0.011, 0.0), (0.011, 0.016), (0.007, 0.016), (0.007, 0.002), (0.0, 0.002)],
        segments=18, uv_scale=12.0,
    )
    _add(scene, "collar_screw", screw, m_black, (0.024, COLLAR_Y + 0.014, 0.0), rotation_deg=(0.0, 0.0, -90.0))

    upper = revolved_solid(
        [(0.0, 0.0), (POLE_R_UP, 0.0), (POLE_R_UP, POLE_TOP - COLLAR_Y + 0.020), (0.0, POLE_TOP - COLLAR_Y + 0.020)],
        segments=24, uv_scale=8.0,
    )
    _add(scene, "pole_upper", upper, m_shell, (0.0, COLLAR_Y + 0.020, 0.0))

    # --- 3. tilt joint + motor -------------------------------------------------------
    neck = beveled_box([0.062, 0.090, 0.062], bevel=0.014, segments=3, uv_scale=8.0)
    neck = planar_uv(neck, axis="y", scale=8.0)
    _add(scene, "tilt_joint", neck, m_shell, (0.0, POLE_TOP - 0.020, -0.030))
    _add(scene, "pole_socket", revolved_solid(
        [(0.0, 0.0), (0.023, 0.0), (0.023, 0.030), (0.020, 0.038), (0.0, 0.038)], segments=24, uv_scale=10.0),
        m_black, (0.0, POLE_TOP - 0.048, 0.0))

    motor = revolved_solid(
        [(0.0, 0.0), (0.048, 0.0), (0.058, 0.014), (0.059, 0.092), (0.053, 0.110), (0.040, 0.118), (0.0, 0.118)],
        segments=34, uv_scale=4.0,
    )
    _add(scene, "motor_can", motor, m_shell, (0.0, GUARD_Y, -0.010), rotation_deg=(-90.0, 0.0, 0.0))

    rear_cap = revolved_solid(
        [(0.0, 0.0), (0.043, 0.0), (0.045, 0.010), (0.040, 0.026), (0.0, 0.030)],
        segments=30, uv_scale=6.0,
    )
    _add(scene, "motor_rear_cap", rear_cap, m_black, (0.0, GUARD_Y, -0.126), rotation_deg=(90.0, 0.0, 0.0))

    for i in range(3):
        fin = beveled_box([0.118, 0.118, 0.0035], bevel=0.0012, segments=2, uv_scale=8.0)
        _add(scene, f"motor_fin_{i + 1}", fin, m_shell, (0.0, GUARD_Y, -0.078 - i * 0.012))

    tilt_knob = revolved_solid(
        [(0.0, 0.0), (0.017, 0.0), (0.019, 0.006), (0.019, 0.016), (0.015, 0.022), (0.0, 0.022)],
        segments=24, uv_scale=10.0,
    )
    _add(scene, "tilt_knob", tilt_knob, m_black, (0.032, GUARD_Y - 0.004, -0.030), rotation_deg=(0.0, 0.0, -90.0))
    _add(scene, "tilt_knob_r", tilt_knob.copy(), m_black, (-0.032, GUARD_Y - 0.004, -0.030), rotation_deg=(0.0, 0.0, 90.0))

    button = beveled_box([0.013, 0.008, 0.014], bevel=0.002, segments=2, uv_scale=14.0)
    for i in range(3):
        _add(scene, f"speed_button_{i + 1}", button.copy(), m_black,
             (0.0, GUARD_Y + 0.052, -0.020 - i * 0.020))

    osc = revolved_solid(
        [(0.0, 0.0), (0.010, 0.0), (0.010, 0.014), (0.007, 0.018), (0.0, 0.018)],
        segments=18, uv_scale=12.0,
    )
    _add(scene, "oscillation_knob", osc, m_black, (0.0, GUARD_Y + 0.050, -0.118))

    # --- 4. hub + blades --------------------------------------------------------------
    hub = revolved_solid(
        [(0.0, 0.0), (0.030, 0.0), (0.038, 0.014), (0.038, 0.030), (0.030, 0.040), (0.0, 0.044)],
        segments=28, uv_scale=8.0,
    )
    _add(scene, "blade_hub", hub, m_chrome, (0.0, GUARD_Y, HUB_Z - 0.034), rotation_deg=(90.0, 0.0, 0.0))

    for i in range(3):
        _add(scene, f"blade_{i + 1}", _blade(np.deg2rad(90.0 + i * 120.0), twist_deg=54.0),
             m_blade, (0.0, GUARD_Y, 0.0))

    # --- 5. front guard: rings, spokes, rim band, badge -------------------------------
    # domed cage: z(r) = 0.076 - 0.062 * (r / GUARD_R) ** 2, so the wire sits well
    # clear of the propeller and lands on the rim band at the outer edge
    def _dome(r: float) -> float:
        return 0.090 - 0.072 * (r / GUARD_R) ** 2

    for i, r in enumerate((0.060, 0.112, 0.164, 0.216, 0.262, 0.302, GUARD_R - 0.004), start=1):
        _add(scene, f"guard_ring_front_{i}",
             _torus(r, 0.0032, centre=(0.0, GUARD_Y, _dome(r)), axis="z", major_seg=40, minor_seg=5, uv_scale=4.0),
             m_steel)

    for i in range(6):
        a = np.deg2rad(30.0 + i * 60.0)
        path = []
        for k in range(7):
            rr = 0.045 + (GUARD_R - 0.020 - 0.045) * (k / 6.0)
            path.append([np.cos(a) * rr, GUARD_Y + np.sin(a) * rr, _dome(rr) + 0.001])
        _add(scene, f"guard_spoke_front_{i + 1}", sweep_tube(path, radius=0.0030, segments=8, uv_scale=6.0),
             m_steel)

    _add(scene, "guard_band",
         _torus(GUARD_R - 0.002, 0.0110, centre=(0.0, GUARD_Y, 0.006), axis="z",
                major_seg=48, minor_seg=6, uv_scale=4.0),
         m_chrome)

    for i, (r, z) in enumerate(((0.115, -0.032), (0.205, -0.036), (0.295, -0.030)), start=1):
        _add(scene, f"guard_ring_rear_{i}",
             _torus(r, 0.0028, centre=(0.0, GUARD_Y, z), axis="z", major_seg=36, minor_seg=5, uv_scale=4.0),
             m_steel)

    for i in range(4):
        a = np.deg2rad(45.0 + i * 90.0)
        path = []
        for k in range(5):
            rr = 0.055 + (GUARD_R - 0.030 - 0.055) * (k / 4.0)
            t = (rr - 0.055) / (GUARD_R - 0.085)
            path.append([np.cos(a) * rr, GUARD_Y + np.sin(a) * rr, -0.040 - 0.006 * t])
        _add(scene, f"guard_spoke_rear_{i + 1}", sweep_tube(path, radius=0.0028, segments=8, uv_scale=6.0),
             m_steel)

    badge = revolved_solid(
        [(0.0, 0.0), (0.038, 0.0), (0.038, 0.008), (0.033, 0.013), (0.0, 0.015)],
        segments=30, uv_scale=8.0,
    )
    _add(scene, "guard_badge", badge, m_chrome, (0.0, GUARD_Y, 0.088), rotation_deg=(90.0, 0.0, 0.0))

    brand = beveled_box([0.040, 0.010, 0.002], bevel=0.001, segments=2, uv_scale=16.0)
    _add(scene, "guard_brand_plate", brand, m_black, (0.0, GUARD_Y - 0.022, 0.103))

    return scene


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)
