"""High-fidelity Split Indoor Air Conditioner Unit Python modeling script.

Components:
- back_chassis: wall-mount rear housing & side endcaps
- front_panel: gently curved front fascia panel with beveled edges
- panel_seam_strip: recessed horizontal seam line separating front & lower casing
- outlet_recess: dark recessed lower airflow cavity (never a flat painted box)
- louver_upper / louver_lower: angled directional airflow vane blades
- display_panel: dark glossy temperature display bezel
- status_led: subtle emerald active indicator LED
- wall_bracket_l / wall_bracket_r: rear steel mounting brackets
"""

from __future__ import annotations

import trimesh

from foundry.components import bracket
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat) -> None:
    apply_material(mesh, mat)
    scene.add_geometry(mesh, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_shell = registry.register(
        "ac_matte_white", preset="ceramic", base_color=(240, 242, 244, 255), roughness=0.28, metallic=0.04
    )
    m_dark = registry.register(
        "ac_outlet_dark", preset="paint", base_color=(26, 28, 32, 255), roughness=0.65, metallic=0.10
    )
    m_display = registry.register(
        "ac_display_glass", preset="glass", base_color=(18, 24, 30, 255), roughness=0.08, metallic=0.0
    )
    m_led = registry.register(
        "ac_status_led", preset="glass", base_color=(52, 211, 153, 255), roughness=0.12, metallic=0.0
    )
    m_metal = registry.register(
        "ac_bracket_steel", preset="metal", base_color=(160, 166, 174, 255), roughness=0.35, metallic=0.88
    )

    scene = trimesh.Scene()

    # 1. Rear wall-mounted chassis
    _add(
        scene,
        "back_chassis",
        apply_transform(beveled_box([0.88, 0.28, 0.16], bevel=0.022, segments=3), position=(0.0, 0.14, 0.0)),
        m_shell,
    )
    # 2. Curved front fascia panel
    _add(
        scene,
        "front_panel",
        apply_transform(beveled_box([0.86, 0.18, 0.055], bevel=0.020, segments=3), position=(0.0, 0.185, 0.082), rotation_deg=(6.0, 0.0, 0.0)),
        m_shell,
    )
    # 3. Horizontal panel seam recess
    _add(
        scene,
        "panel_seam_strip",
        apply_transform(beveled_box([0.84, 0.008, 0.010], bevel=0.001, segments=1), position=(0.0, 0.095, 0.086)),
        m_dark,
    )
    # 4. Recessed lower airflow outlet cavity
    _add(
        scene,
        "outlet_recess",
        apply_transform(beveled_box([0.78, 0.052, 0.045], bevel=0.004, segments=1), position=(0.0, 0.052, 0.072)),
        m_dark,
    )
    # 5. Two angled directional airflow louver blades
    _add(
        scene,
        "louver_upper",
        apply_transform(beveled_box([0.76, 0.018, 0.036], bevel=0.003, segments=1), position=(0.0, 0.062, 0.086), rotation_deg=(28.0, 0.0, 0.0)),
        m_shell,
    )
    _add(
        scene,
        "louver_lower",
        apply_transform(beveled_box([0.76, 0.014, 0.032], bevel=0.002, segments=1), position=(0.0, 0.038, 0.088), rotation_deg=(36.0, 0.0, 0.0)),
        m_shell,
    )
    # 6. Temperature display panel & active LED
    _add(
        scene,
        "display_panel",
        apply_transform(beveled_box([0.095, 0.032, 0.008], bevel=0.002, segments=1), position=(0.30, 0.145, 0.106), rotation_deg=(6.0, 0.0, 0.0)),
        m_display,
    )
    _add(
        scene,
        "status_led",
        apply_transform(beveled_box([0.010, 0.010, 0.006], bevel=0.001, segments=1), position=(0.335, 0.145, 0.109), rotation_deg=(6.0, 0.0, 0.0)),
        m_led,
    )
    # 7. Rear mounting brackets
    br_l = bracket(width=0.032, height=0.14, depth=0.04, thickness=0.006)
    _add(scene, "wall_bracket_l", apply_transform(br_l, position=(-0.28, 0.07, -0.075)), m_metal)
    _add(scene, "wall_bracket_r", apply_transform(br_l.copy(), position=(0.28, 0.07, -0.075)), m_metal)

    return scene
