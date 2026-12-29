"""Aircond Unit — split-system indoor wall unit, reference-driven rebuild (shop id
`aircond_unit`, also shipped as the in-room `public/assets/models/aircond.glb`).

Reference sheet: `docs/ref/aircond_unit_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/aircond_unit/`.

The sheet shows a 0.88 m wide, 0.28 m tall, 0.21 m deep indoor unit: a body whose front face
tapers back at the top, twin sets of angled horizontal louvres over a full-width outlet flap,
a dark LED display at the right end with three touch keys, a slim alu badge at the left, a fine
intake grille across the top, two steel wall brackets on the rear plate, a cable clamp, a piped
section and a drain hose out of the lower left.

Placement contract (unchanged from the shipped model, which the game hangs on the room wall at
y = 2.38): the origin sits at the *bottom centre* of the unit, X centred, Y from 0 to 0.28 and
Z from -0.095 (rear plate against the wall) to +0.117 (front face).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    ensure_outward_normals,
    loft,
    planar_uv,
    revolved_solid,
    sweep_tube,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"
PILOT_TEX = Path(__file__).resolve().parent.parent / "textures" / "pilot"

# --- measured dimensions (metres) -------------------------------------------------
W = 0.880
H = 0.280
BACK_Z = -0.095
FRONT_Z = 0.117

# body sections: (z, width, height, corner radius, centre y)
SECTIONS = [
    (BACK_Z, 0.880, 0.280, 0.030, 0.140),
    (-0.020, 0.882, 0.282, 0.034, 0.140),
    (0.045, 0.878, 0.278, 0.036, 0.140),
    (0.090, 0.858, 0.256, 0.038, 0.137),
    (0.112, 0.826, 0.216, 0.034, 0.131),
    (FRONT_Z, 0.800, 0.200, 0.030, 0.130),
]


def _ring_xy(width: float, height: float, radius: float, cy: float, z: float, seg: int = 5):
    """Rounded rectangle in the X/Y plane at depth `z` (counter-clockwise)."""
    hw, hh = width / 2.0, height / 2.0
    r = min(radius, hw - 1e-4, hh - 1e-4)
    corners = [
        (hw - r, cy + hh - r, 0.0),
        (-hw + r, cy + hh - r, 90.0),
        (-hw + r, cy - hh + r, 180.0),
        (hw - r, cy - hh + r, 270.0),
    ]
    pts = []
    for cx, cyy, a0 in corners:
        for i in range(seg + 1):
            a = np.radians(a0 + 90.0 * i / seg)
            pts.append([cx + r * np.cos(a), cyy + r * np.sin(a), z])
    return np.array(pts)


def _top_at(z: float) -> float:
    """Top surface height of the lofted body at depth `z`."""
    zs = [s[0] for s in SECTIONS]
    tops = [s[4] + s[2] / 2.0 for s in SECTIONS]
    return float(np.interp(z, zs, tops))


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_body = registry.register(
        "ac_abs_white", preset="paint", albedo_path=PILOT_TEX / "abs_plastic_white.png",
        max_dim=256, jpeg_quality=84, base_color=(246, 246, 243, 255), roughness=0.34, metallic=0.0,
    )
    m_shell = registry.register(
        "ac_abs_shell", preset="paint", albedo_path=PILOT_TEX / "abs_plastic_white.png",
        max_dim=256, jpeg_quality=84, base_color=(233, 234, 231, 255), roughness=0.44, metallic=0.0,
    )
    m_dark = registry.register(
        "ac_dark_plastic", preset="paint", base_color=(30, 32, 34, 255), roughness=0.52, metallic=0.0,
    )
    m_flap = registry.register(
        "ac_flap_white", preset="paint", albedo_path=PILOT_TEX / "abs_plastic_white.png",
        max_dim=256, jpeg_quality=84, base_color=(250, 250, 248, 255), roughness=0.28, metallic=0.0,
    )
    m_display = registry.register(
        "ac_display_glass", preset="glass", base_color=(16, 34, 30, 255), roughness=0.08, metallic=0.0,
    )
    m_display_face = registry.register(
        "ac_display_face", preset="glass", base_color=(34, 214, 168, 255), roughness=0.14, metallic=0.0,
    )
    m_alu = registry.register(
        "ac_alu_badge", preset="metal", albedo_path=PILOT_TEX / "brushed_alu.png",
        max_dim=256, jpeg_quality=84, roughness=0.30, metallic=0.88,
    )
    m_steel = registry.register(
        "ac_steel", preset="metal", albedo_path=TEX_DIR / "chrome_satin.png",
        max_dim=192, jpeg_quality=82, roughness=0.28, metallic=0.92,
    )
    m_hose = registry.register(
        "ac_hose_white", preset="paint", base_color=(228, 228, 224, 255), roughness=0.62, metallic=0.0,
    )
    m_rubber = registry.register(
        "ac_rubber", preset="paint", base_color=(26, 26, 28, 255), roughness=0.86, metallic=0.0,
    )

    scene = trimesh.Scene()

    # --- main body: loft through rounded sections, front face tapering back ------
    rings = [_ring_xy(w, h, r, cy, z) for (z, w, h, r, cy) in SECTIONS]
    body = loft(rings, cap_ends=True, uv_scale=6.0)
    ensure_outward_normals(body)
    planar_uv(body, axis="z", scale=3.0)
    _add(scene, "body", body, m_body)

    # --- top intake grille: slats that follow the curved top surface -------------
    slats = []
    for i in range(12):
        z = -0.070 + i * 0.0109
        y = _top_at(z) - 0.0014
        slat = beveled_box([0.740, 0.0040, 0.0042], bevel=0.0006, segments=1, uv_scale=18.0)
        slats.append(apply_transform(slat, position=(0.0, y, z)))
    grille = trimesh.util.concatenate(slats)
    _add(scene, "intake_grille", grille, m_dark)

    intake_lip = beveled_box([0.762, 0.0055, 0.0090], bevel=0.0015, segments=2, uv_scale=14.0)
    _add(scene, "intake_lip", intake_lip, m_shell, (0.0, _top_at(-0.0765) - 0.0012, -0.0765))
    intake_edge = beveled_box([0.762, 0.0055, 0.0080], bevel=0.0015, segments=2, uv_scale=14.0)
    _add(scene, "intake_edge", intake_edge, m_shell, (0.0, _top_at(0.0530) - 0.0012, 0.0530))

    # --- front face furniture (flat cap plane at FRONT_Z) ------------------------
    louver_frame = beveled_box([0.580, 0.078, 0.004], bevel=0.0015, segments=1, uv_scale=12.0)
    _add(scene, "louver_frame", louver_frame, m_dark, (-0.045, 0.1965, FRONT_Z + 0.0006))

    for tag, x0, x1 in (("left", -0.325, -0.020), ("right", 0.020, 0.235)):
        sx = (x1 - x0) / 2.0
        cx = (x0 + x1) / 2.0
        slat = beveled_box([x1 - x0, 0.0072, 0.0102], bevel=0.0012, segments=1, uv_scale=10.0)
        bars = []
        for i in range(4):
            y = 0.1695 + i * 0.0175
            bars.append(apply_transform(slat.copy(), position=(0.0, y, 0.0), rotation_deg=(-26.0, 0.0, 0.0)))
        grp = trimesh.util.concatenate(bars)
        _add(scene, f"louver_{tag}", grp, m_flap, (cx, 0.0, FRONT_Z + 0.0038))
        del sx

    louver_divider = beveled_box([0.011, 0.072, 0.004], bevel=0.0010, segments=1, uv_scale=12.0)
    _add(scene, "louver_divider", louver_divider, m_shell, (-0.045, 0.1965, FRONT_Z + 0.0016))

    # outlet mouth + flap
    outlet_mouth = beveled_box([0.772, 0.046, 0.004], bevel=0.001, segments=1, uv_scale=12.0)
    _add(scene, "outlet_mouth", outlet_mouth, m_dark, (0.0, 0.0575, FRONT_Z + 0.0006))

    hinge = beveled_box([0.790, 0.0085, 0.0090], bevel=0.0012, segments=1, uv_scale=14.0)
    _add(scene, "outlet_hinge", hinge, m_shell, (0.0, 0.0855, FRONT_Z + 0.0042))

    flap = beveled_box([0.784, 0.0500, 0.0105], bevel=0.0022, segments=2, uv_scale=8.0)
    _add(scene, "outlet_flap", flap, m_flap, (0.0, 0.0600, FRONT_Z + 0.0078), rotation_deg=(12.0, 0.0, 0.0))

    tray_lip = beveled_box([0.804, 0.0105, 0.0080], bevel=0.0018, segments=2, uv_scale=12.0)
    _add(scene, "tray_lip", tray_lip, m_shell, (0.0, 0.0075, FRONT_Z - 0.0030))

    # display + touch keys + badge
    disp_frame = beveled_box([0.086, 0.046, 0.0028], bevel=0.0014, segments=2, uv_scale=12.0)
    _add(scene, "display_panel", disp_frame, m_display, (0.312, 0.172, FRONT_Z + 0.0006))

    disp_face = beveled_box([0.058, 0.022, 0.0016], bevel=0.0006, segments=1, uv_scale=14.0)
    _add(scene, "display_face", disp_face, m_display_face, (0.312, 0.178, FRONT_Z + 0.0018))

    keys = []
    for i in range(3):
        key = beveled_box([0.0105, 0.0042, 0.0016], bevel=0.0005, segments=1, uv_scale=20.0)
        keys.append(apply_transform(key, position=(0.288 + i * 0.024, 0.1560, FRONT_Z + 0.0014)))
    _add(scene, "display_keys", trimesh.util.concatenate(keys), m_flap)

    badge = beveled_box([0.098, 0.0135, 0.0028], bevel=0.0008, segments=1, uv_scale=16.0)
    _add(scene, "brand_badge", badge, m_alu, (-0.302, 0.1450, FRONT_Z + 0.0016))

    # --- rear plate, brackets, pipework ----------------------------------------
    rear = beveled_box([0.856, 0.252, 0.010], bevel=0.003, segments=2, uv_scale=4.0)
    _add(scene, "rear_plate", rear, m_shell, (0.0, 0.140, BACK_Z + 0.0050))

    rear_recess = beveled_box([0.300, 0.104, 0.006], bevel=0.002, segments=1, uv_scale=8.0)
    _add(scene, "rear_recess", rear_recess, m_body, (-0.050, 0.160, BACK_Z + 0.0098))

    for tag, sx in (("l", -1.0), ("r", 1.0)):
        plate = beveled_box([0.058, 0.212, 0.0055], bevel=0.0015, segments=1, uv_scale=12.0)
        hook = beveled_box([0.058, 0.026, 0.0140], bevel=0.0018, segments=1, uv_scale=12.0)
        bracket = trimesh.util.concatenate([
            apply_transform(plate, position=(0.0, 0.0, 0.0)),
            apply_transform(hook, position=(0.0, 0.106, -0.0092)),
        ])
        _add(scene, f"wall_bracket_{tag}", bracket, m_steel, (sx * 0.286, 0.140, BACK_Z + 0.0018))

    screws = []
    for sx in (-1.0, 1.0):
        for sy in (0.058, 0.222):
            head = revolved_solid([(0.0, 0.0), (0.0062, 0.0), (0.0062, 0.0028), (0.0, 0.0034)], segments=12)
            screws.append(apply_transform(head, position=(sx * 0.286, sy, BACK_Z + 0.0040), rotation_deg=(90.0, 0.0, 0.0)))
    _add(scene, "bracket_screws", trimesh.util.concatenate(screws), m_steel)

    clamp = beveled_box([0.034, 0.020, 0.013], bevel=0.0025, segments=1, uv_scale=14.0)
    _add(scene, "cable_clamp", clamp, m_dark, (0.105, 0.034, BACK_Z + 0.0090))

    duct = beveled_box([0.110, 0.030, 0.020], bevel=0.0035, segments=2, uv_scale=10.0)
    _add(scene, "pipe_duct", duct, m_shell, (0.190, 0.030, BACK_Z + 0.0075))

    stub = revolved_solid([(0.0, 0.0), (0.0112, 0.0), (0.0112, 0.038), (0.0, 0.040)], segments=14)
    _add(scene, "drain_stub", stub, m_hose, (-0.352, 0.040, BACK_Z + 0.0020), rotation_deg=(-90.0, 0.0, 0.0))

    hose_path = [
        (-0.352, 0.038, -0.070),
        (-0.372, 0.032, -0.076),
        (-0.398, 0.024, -0.072),
        (-0.414, 0.019, -0.060),
        (-0.420, 0.016, -0.045),
    ]
    hose = sweep_tube(hose_path, radius=0.0088, segments=14, cap_ends=True, uv_scale=10.0)
    _add(scene, "drain_hose", hose, m_hose)

    cap = beveled_box([0.048, 0.026, 0.0055], bevel=0.0012, segments=1, uv_scale=14.0)
    _add(scene, "pipe_cover", cap, m_shell, (0.358, 0.030, BACK_Z + 0.0068))

    return scene


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)
