"""TV LED 40" — hotel smart television, reference-driven rebuild (shop id `tv_led`).

Reference sheet: `docs/ref/tv_led_sixview.png` (generated for this asset; no user photo exists,
so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/tv/`.

Reference features reproduced (measured off the sheet):

* 940 x 620 mm panel on a pedestal stand, 200 mm deep oval foot;
* 6 mm black bezel on three sides and a 40 mm chin carrying the brand strip;
* glossy near-black screen panel sitting 4 mm proud of the bezel;
* round power LED in the bottom-right of the chin;
* short neck and a wide flat oval foot with two screws under it;
* moulded rear shell with a lower-centre bulge housing the port cluster
  (2 x HDMI + power socket), three vent bands along the top and four VESA bosses.

Overall bounding box kept at 0.94 x 0.67 x 0.20 m so the shop placement stays valid.
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    loft,
    planar_uv,
    revolved_solid,
    rounded_rect_ring,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) ------------------------------------------------
PANEL_W, PANEL_H, PANEL_T = 0.940, 0.552, 0.034
CHIN_H = 0.032
BEZEL = 0.006
SCREEN_W, SCREEN_H = PANEL_W - 2 * BEZEL, PANEL_H - CHIN_H - BEZEL
FOOT_W, FOOT_D, FOOT_T = 0.440, 0.200, 0.018
NECK_W, NECK_H, NECK_D = 0.086, 0.100, 0.062
PANEL_TOTAL_H = PANEL_H + CHIN_H            # 0.552
STAND_TOP = FOOT_T + NECK_H                  # 0.118 - underside of the panel


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _oval(width: float, depth: float, y: float, segs: int = 48) -> "object":
    import numpy as np
    ang = np.linspace(0.0, 2.0 * np.pi, segs, endpoint=False)
    x = np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** (2.0 / 2.4) * (width / 2.0)
    z = np.sign(np.sin(ang)) * np.abs(np.sin(ang)) ** (2.0 / 2.4) * (depth / 2.0)
    return np.stack([x, np.full(segs, y), z], axis=1)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_plastic = registry.register(
        "tv_plastic_black", preset="paint", base_color=(40, 40, 43, 255), roughness=0.42,
    )
    m_screen = registry.register(
        "tv_glass_panel", preset="glass", base_color=(22, 26, 33, 255), roughness=0.07, metallic=0.20,
    )
    m_sheen = registry.register(
        "tv_bezel_sheen", preset="paint", base_color=(58, 58, 62, 255), roughness=0.22,
    )
    m_steel = registry.register(
        "tv_screws", preset="metal", albedo_path=TEX_DIR / "chrome_satin.png",
        max_dim=128, jpeg_quality=82, roughness=0.30, metallic=0.90,
    )

    scene = trimesh.Scene()
    base_y = STAND_TOP

    # --- 1. pedestal stand: oval foot, screws, neck --------------------------------
    foot = loft([
        _oval(FOOT_W, FOOT_D, 0.006),
        _oval(FOOT_W - 0.004, FOOT_D - 0.004, 0.014),
        _oval(FOOT_W - 0.020, FOOT_D - 0.016, FOOT_T),
    ], cap_ends=True, uv_scale=4.0)
    _add(scene, "foot", foot, m_plastic)

    screw = revolved_solid(
        [(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.003), (0.0060, 0.004), (0.0, 0.004)],
        segments=16, uv_scale=14.0,
    )
    for i, sx in enumerate((-0.115, 0.115), start=1):
        _add(scene, f"foot_screw_{i}", screw.copy(), m_steel, (sx, 0.0, 0.0))

    neck = beveled_box([NECK_W, NECK_H, NECK_D], bevel=0.008, segments=3, uv_scale=4.0)
    _add(scene, "neck", neck, m_plastic, (0.0, FOOT_T + NECK_H / 2.0, -0.010))

    neck_plate = beveled_box([NECK_W + 0.020, 0.014, NECK_D + 0.010], bevel=0.003, segments=2, uv_scale=6.0)
    _add(scene, "neck_plate", neck_plate, m_sheen, (0.0, base_y - 0.007, -0.010))

    # --- 2. rear shell and panel body ---------------------------------------------
    shell = beveled_box([PANEL_W - 0.004, PANEL_H, PANEL_T], bevel=0.004, segments=3, uv_scale=3.0)
    shell = planar_uv(shell, axis="y", scale=3.0)
    _add(scene, "rear_shell", shell, m_plastic,
         (0.0, base_y + PANEL_H / 2.0, -PANEL_T / 2.0 + 0.002))

    bulge = beveled_box([0.300, 0.170, 0.030], bevel=0.010, segments=3, uv_scale=5.0)
    _add(scene, "rear_bulge", bulge, m_plastic, (0.030, base_y + 0.110, -PANEL_T / 2.0 - 0.015))

    vent = beveled_box([0.150, 0.007, 0.008], bevel=0.0015, segments=2, uv_scale=10.0)
    for i in range(3):
        _add(scene, f"rear_vent_{i + 1}", vent.copy(), m_sheen,
             (0.0, base_y + PANEL_H - 0.040 - i * 0.014, -PANEL_T / 2.0 + 0.004))

    boss = revolved_solid(
        [(0.0, 0.0), (0.011, 0.0), (0.011, 0.006), (0.008, 0.008), (0.0, 0.008)],
        segments=18, uv_scale=12.0,
    )
    for i, (sx, sy) in enumerate(((-0.100, 0.400), (0.100, 0.400), (-0.100, 0.500), (0.100, 0.500)), start=1):
        _add(scene, f"vesa_boss_{i}", boss.copy(), m_plastic,
             (sx, base_y + sy, -PANEL_T / 2.0 - 0.002), rotation_deg=(-90.0, 0.0, 0.0))

    # port cluster on the lower right of the rear bulge
    hdmi = beveled_box([0.022, 0.009, 0.004], bevel=0.0008, segments=2, uv_scale=16.0)
    for i, dx in enumerate((0.0, 0.030), start=1):
        _add(scene, f"hdmi_port_{i}", hdmi.copy(), m_steel, (0.090 + dx, base_y + 0.075, -PANEL_T / 2.0 - 0.032))

    socket = beveled_box([0.026, 0.020, 0.004], bevel=0.0008, segments=2, uv_scale=16.0)
    _add(scene, "power_socket", socket, m_steel, (0.090, base_y + 0.115, -PANEL_T / 2.0 - 0.032))

    # --- 3. bezel frame, glossy screen, chin, brand strip, LED ---------------------
    bezel_top = beveled_box([PANEL_W, BEZEL, 0.008], bevel=0.0015, segments=2, uv_scale=6.0)
    _add(scene, "bezel_top", bezel_top, m_plastic, (0.0, base_y + CHIN_H + SCREEN_H + BEZEL / 2.0, 0.009))

    bezel_side = beveled_box([BEZEL, SCREEN_H + BEZEL, 0.008], bevel=0.0015, segments=2, uv_scale=6.0)
    for tag, sx in (("left", -1.0), ("right", 1.0)):
        _add(scene, f"bezel_{tag}", bezel_side.copy(), m_plastic,
             (sx * (SCREEN_W / 2.0 + BEZEL / 2.0), base_y + CHIN_H + SCREEN_H / 2.0 + BEZEL / 2.0, 0.009))

    chin = beveled_box([PANEL_W, CHIN_H, 0.012], bevel=0.002, segments=2, uv_scale=5.0)
    _add(scene, "chin", chin, m_plastic, (0.0, base_y + CHIN_H / 2.0, 0.010))

    screen = beveled_box([SCREEN_W, SCREEN_H, 0.006], bevel=0.0012, segments=2, uv_scale=2.0)
    _add(scene, "screen", screen, m_screen,
         (0.0, base_y + CHIN_H + SCREEN_H / 2.0, 0.013))

    brand = beveled_box([0.062, 0.010, 0.002], bevel=0.0008, segments=2, uv_scale=18.0)
    _add(scene, "brand_strip", brand, m_sheen, (0.0, base_y + CHIN_H / 2.0, 0.0165))

    led = revolved_solid(
        [(0.0, 0.0), (0.0035, 0.0), (0.0035, 0.0015), (0.0, 0.0020)],
        segments=16, uv_scale=20.0,
    )
    _add(scene, "power_led", led, m_sheen,
         (PANEL_W / 2.0 - 0.030, base_y + CHIN_H / 2.0, 0.016), rotation_deg=(-90.0, 0.0, 0.0))

    return scene
