"""Hotel3D Reception Counter PC Python modeling script.

Built strictly from `assets/counter_pc/reference_sheet.png`,
`component_manifest.json`, and `material_manifest.json`.
"""

from __future__ import annotations

from pathlib import Path
import trimesh

from foundry.components import button
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    revolved_solid,
    sculpted_cushion,
    sweep_tube,
)


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat) -> None:
    apply_material(mesh, mat)
    scene.add_geometry(mesh, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    tex_dir = Path(__file__).resolve().parent.parent / "textures"

    m_charcoal = registry.register(
        "matte_charcoal", preset="paint", base_color=(46, 48, 52, 255), roughness=0.62, metallic=0.12
    )
    m_bezel = registry.register(
        "bezel_black", preset="paint", base_color=(24, 25, 28, 255), roughness=0.42, metallic=0.08
    )
    m_screen = registry.register(
        "screen_display",
        preset="glass",
        albedo_path=tex_dir / "counter_pc_screen.jpg",
        max_dim=512,
        jpeg_quality=84,
        base_color=(255, 255, 255, 255),
        roughness=0.10,
        metallic=0.0,
    )
    m_alu = registry.register(
        "brushed_aluminum", preset="metal", base_color=(198, 202, 208, 255), roughness=0.28, metallic=0.90
    )
    m_key = registry.register(
        "keycap_dark", preset="paint", base_color=(34, 36, 40, 255), roughness=0.56, metallic=0.05
    )
    m_port = registry.register(
        "port_metal", preset="metal", base_color=(140, 146, 154, 255), roughness=0.30, metallic=0.85
    )
    m_rubber = registry.register(
        "rubber_black", preset="fabric", base_color=(22, 22, 24, 255), roughness=0.92, metallic=0.0
    )
    m_led = registry.register(
        "amber_led", preset="glass", base_color=(245, 184, 72, 255), roughness=0.15, metallic=0.0
    )

    scene = trimesh.Scene()

    # 1. Brushed aluminum stand base + 4 rubber pads
    _add(
        scene,
        "stand_base",
        apply_transform(beveled_box([0.23, 0.012, 0.16], bevel=0.004, segments=2), position=(0.0, 0.010, -0.06)),
        m_alu,
    )
    for sx, sz, tag in [(-0.095, -0.005, "fl"), (0.095, -0.005, "fr"), (-0.095, -0.115, "rl"), (0.095, -0.115, "rr")]:
        _add(
            scene,
            f"stand_pad_{tag}",
            apply_transform(beveled_box([0.028, 0.004, 0.020], bevel=0.001, segments=1), position=(sx, 0.002, sz)),
            m_rubber,
        )

    # 2. Angled brushed aluminum stand neck + rear VESA plate
    _add(
        scene,
        "stand_neck",
        apply_transform(
            beveled_box([0.072, 0.255, 0.016], bevel=0.005, segments=2),
            position=(0.0, 0.132, -0.105),
            rotation_deg=(14.0, 0.0, 0.0),
        ),
        m_alu,
    )
    _add(
        scene,
        "vesa_mount_plate",
        apply_transform(beveled_box([0.11, 0.11, 0.014], bevel=0.003, segments=2), position=(0.0, 0.255, -0.088)),
        m_charcoal,
    )

    # 3. Monitor body + recessed screen + 4 bezel strips
    _add(
        scene,
        "monitor_body",
        apply_transform(beveled_box([0.56, 0.33, 0.030], bevel=0.006, segments=2), position=(0.0, 0.270, -0.062)),
        m_charcoal,
    )
    _add(
        scene,
        "monitor_screen",
        apply_transform(beveled_box([0.532, 0.296, 0.004], bevel=0.0005, segments=1, uv_scale=1.9), position=(0.0, 0.274, -0.047)),
        m_screen,
    )
    _add(
        scene,
        "monitor_bezel_top",
        apply_transform(beveled_box([0.556, 0.014, 0.008], bevel=0.002, segments=1), position=(0.0, 0.427, -0.046)),
        m_bezel,
    )
    _add(
        scene,
        "monitor_bezel_bot",
        apply_transform(beveled_box([0.556, 0.022, 0.008], bevel=0.002, segments=1), position=(0.0, 0.117, -0.046)),
        m_bezel,
    )
    _add(
        scene,
        "monitor_bezel_left",
        apply_transform(beveled_box([0.014, 0.326, 0.008], bevel=0.002, segments=1), position=(-0.271, 0.270, -0.046)),
        m_bezel,
    )
    _add(
        scene,
        "monitor_bezel_right",
        apply_transform(beveled_box([0.014, 0.326, 0.008], bevel=0.002, segments=1), position=(0.271, 0.270, -0.046)),
        m_bezel,
    )

    # 4. Rear vent strip, I/O bay, ports & curved power cable
    _add(
        scene,
        "rear_vent_strip",
        apply_transform(beveled_box([0.38, 0.016, 0.006], bevel=0.001, segments=1), position=(0.0, 0.392, -0.078)),
        m_bezel,
    )
    _add(
        scene,
        "rear_io_bay",
        apply_transform(beveled_box([0.145, 0.036, 0.008], bevel=0.002, segments=1), position=(0.145, 0.165, -0.078)),
        m_bezel,
    )
    for idx, px in enumerate([0.095, 0.118, 0.141], start=1):
        _add(
            scene,
            f"io_port_usb_{idx}",
            apply_transform(beveled_box([0.014, 0.007, 0.006], bevel=0.001, segments=1), position=(px, 0.165, -0.081)),
            m_port,
        )
    _add(
        scene,
        "io_port_eth",
        apply_transform(beveled_box([0.018, 0.014, 0.006], bevel=0.001, segments=1), position=(0.168, 0.165, -0.081)),
        m_port,
    )

    cable_pts = [
        [0.198, 0.165, -0.082],
        [0.205, 0.115, -0.105],
        [0.212, 0.055, -0.128],
        [0.235, 0.012, -0.145],
        [0.275, 0.006, -0.165],
    ]
    _add(scene, "power_cable", sweep_tube(cable_pts, radius=0.0045, segments=10, cap_ends=True), m_rubber)

    # 5. Power LED & tactile button
    _add(
        scene,
        "power_led",
        apply_transform(beveled_box([0.008, 0.004, 0.004], bevel=0.0005, segments=1), position=(0.245, 0.116, -0.042)),
        m_led,
    )
    btn = button(radius=0.006, thickness=0.004, segments=12)
    _add(scene, "power_button", apply_transform(btn, position=(0.245, 0.105, -0.058), rotation_deg=(180.0, 0.0, 0.0)), m_bezel)

    # 6. Low-profile full keyboard with 3 keycap clusters
    kb_tilt = (5.0, 0.0, 0.0)
    _add(
        scene,
        "keyboard_chassis",
        apply_transform(beveled_box([0.42, 0.014, 0.135], bevel=0.003, segments=2), position=(-0.055, 0.009, 0.115), rotation_deg=kb_tilt),
        m_charcoal,
    )
    _add(
        scene,
        "kb_keys_main",
        apply_transform(beveled_box([0.255, 0.008, 0.108], bevel=0.002, segments=1), position=(-0.122, 0.019, 0.115), rotation_deg=kb_tilt),
        m_key,
    )
    _add(
        scene,
        "kb_keys_nav",
        apply_transform(beveled_box([0.052, 0.008, 0.108], bevel=0.002, segments=1), position=(0.038, 0.019, 0.115), rotation_deg=kb_tilt),
        m_key,
    )
    _add(
        scene,
        "kb_keys_numpad",
        apply_transform(beveled_box([0.072, 0.008, 0.108], bevel=0.002, segments=1), position=(0.108, 0.019, 0.115), rotation_deg=kb_tilt),
        m_key,
    )

    # 7. Contoured ergonomic mouse + scroll wheel
    mouse = sculpted_cushion([0.062, 0.034, 0.105], segments=(16, 10), roundness=0.45, pinch_seam=0.06, uv_scale=3.0)
    _add(scene, "mouse_body", apply_transform(mouse, position=(0.245, 0.017, 0.115)), m_charcoal)
    wheel = revolved_solid([(0.007, -0.003), (0.007, 0.003)], segments=14)
    _add(scene, "mouse_scroll_wheel", apply_transform(wheel, position=(0.245, 0.034, 0.088), rotation_deg=(0.0, 0.0, 90.0)), m_alu)

    return scene
