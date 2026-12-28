"""COMPLETE REPLACEMENT Table Lamp Python modeling script.

Built from scratch from the original reference — zero leftover old parts.
Every thin shell (lampshade) is genuinely solidified with outward exterior
and inward interior faces — never relies on DoubleSide.

Components:
- felt_pad() — dark anti-scratch bottom pad
- base_rim() — brushed champagne brass foot ring
- ceramic_body() — sculptural cream ceramic vase body (watertight revolved_solid)
- brass_neck() — stepped brass collar & stem
- socket_and_switch() — bulb socket + rotary switch knob
- harp_and_bulb() — wire harp frame + warm frosted bulb
- linen_drum_shade() — solidified drum lampshade with real thickness
- shade_rims() — rolled top & bottom brass trim rings
- top_finial() — turned champagne brass top finial
"""

from __future__ import annotations

from pathlib import Path
import trimesh

from foundry.components import harp_frame, knob
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    lathe,
    revolved_solid,
    solidify_shell,
)


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat) -> None:
    apply_material(mesh, mat)
    scene.add_geometry(mesh, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    tex_dir = Path(__file__).resolve().parent.parent / "textures"
    m_ceramic = registry.register(
        "cream_ceramic",
        preset="ceramic",
        albedo_path=tex_dir / "ref_cream_ceramic.jpg",
        max_dim=512,
        jpeg_quality=82,
        roughness=0.22,
    )
    m_linen = registry.register(
        "linen_shade",
        preset="fabric",
        albedo_path=tex_dir / "linen_bedding_albedo.jpg",
        max_dim=512,
        jpeg_quality=80,
        roughness=0.92,
    )
    m_brass = registry.register(
        "champagne_brass", preset="metal", base_color=(208, 178, 118, 255), roughness=0.24, metallic=0.92
    )
    m_felt = registry.register(
        "dark_felt", preset="fabric", base_color=(36, 34, 32, 255), roughness=0.98, metallic=0.0
    )
    m_bulb = registry.register(
        "frosted_bulb", preset="glass", base_color=(255, 244, 214, 255), roughness=0.18, metallic=0.0
    )

    scene = trimesh.Scene()

    # 1. Anti-scratch dark felt base pad
    felt = revolved_solid([(0.088, 0.0), (0.088, 0.004)], segments=28)
    _add(scene, "felt_pad", felt, m_felt)

    # 2. Brushed champagne brass foot rim
    base_rim = revolved_solid(
        [
            (0.094, 0.004),
            (0.096, 0.010),
            (0.092, 0.018),
            (0.082, 0.024),
        ],
        segments=28,
        uv_scale=4.0,
    )
    _add(scene, "base_rim", base_rim, m_brass)

    # 3. Sculptural cream ceramic vase body (closed watertight solid)
    body = revolved_solid(
        [
            (0.078, 0.022),
            (0.095, 0.055),
            (0.112, 0.105),
            (0.116, 0.155),
            (0.104, 0.210),
            (0.078, 0.255),
            (0.048, 0.285),
            (0.040, 0.300),
        ],
        segments=30,
        uv_scale=2.2,
    )
    _add(scene, "ceramic_body", body, m_ceramic)

    # 4. Stepped brass collar & stem
    neck = revolved_solid(
        [
            (0.043, 0.298),
            (0.046, 0.308),
            (0.032, 0.318),
            (0.015, 0.324),
            (0.015, 0.375),
            (0.022, 0.380),
        ],
        segments=24,
        uv_scale=4.0,
    )
    _add(scene, "brass_neck", neck, m_brass)

    # 5. Bulb socket & rotary switch knob
    socket = revolved_solid([(0.021, 0.378), (0.021, 0.432), (0.018, 0.436)], segments=20)
    _add(scene, "bulb_socket", socket, m_brass)

    sw_knob = knob(radius=0.0085, height=0.022, segments=12)
    _add(scene, "rotary_switch", apply_transform(sw_knob, position=(0.020, 0.402, 0.0), rotation_deg=(0.0, 0.0, -90.0)), m_brass)

    # 6. Wire harp frame + frosted glass bulb
    harp = harp_frame(height=0.20, width=0.13, tube_radius=0.0032)
    _add(scene, "wire_harp", apply_transform(harp, position=(0.0, 0.378, 0.0)), m_brass)

    bulb = revolved_solid(
        [
            (0.012, 0.432),
            (0.022, 0.448),
            (0.031, 0.470),
            (0.030, 0.492),
            (0.018, 0.506),
            (0.005, 0.512),
        ],
        segments=18,
    )
    _add(scene, "frosted_bulb", bulb, m_bulb)

    # 7. Solidified linen drum lampshade (TRUE wall thickness, NO DoubleSide)
    shade_shell = lathe(
        [
            (0.175, 0.365),
            (0.168, 0.465),
            (0.160, 0.565),
        ],
        segments=32,
        uv_scale=2.0,
        cap_ends=False,
    )
    shade = solidify_shell(shade_shell, thickness=0.007, radial_axis="y", uv_scale=2.0)
    _add(scene, "linen_drum_shade", shade, m_linen)

    # 8. Rolled brass trim rings on top & bottom shade rims
    bot_trim = lathe([(0.178, 0.362), (0.178, 0.370)], segments=32, cap_ends=False)
    _add(scene, "shade_trim_bottom", solidify_shell(bot_trim, thickness=0.006, radial_axis="y"), m_brass)
    top_trim = lathe([(0.163, 0.560), (0.163, 0.568)], segments=32, cap_ends=False)
    _add(scene, "shade_trim_top", solidify_shell(top_trim, thickness=0.006, radial_axis="y"), m_brass)

    # 9. Turned champagne brass top finial
    finial = knob(radius=0.013, height=0.032, segments=16)
    _add(scene, "top_finial", apply_transform(finial, position=(0.0, 0.576, 0.0)), m_brass)

    return scene
