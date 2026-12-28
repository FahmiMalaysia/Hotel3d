"""High-fidelity Hotel Chair Python modeling script.

Components:
- legs() — 4 tapered walnut legs with aged brass ferrules (all outward normals)
- supporting_rails() — front/rear/side apron rails + side stretchers
- wooden_frame() — backrest uprights & top rail
- backrest_panel() — upholstered curved backrest insert
- seat_cushion() — sculpted plump upholstered seat cushion
- cushion_piping() — raised perimeter piping cord loop
- connection_details() — brass fastening corner brackets
"""

from __future__ import annotations

from pathlib import Path
import trimesh

from foundry.components import bracket, ferrule_leg, piping_loop
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    mirror_mesh,
    sculpted_cushion,
)


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat) -> None:
    apply_material(mesh, mat)
    scene.add_geometry(mesh, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    tex_dir = Path(__file__).resolve().parent.parent / "textures"
    m_wood = registry.register(
        "walnut_wood",
        preset="wood",
        albedo_path=tex_dir / "ref_walnut_wood.jpg",
        max_dim=512,
        jpeg_quality=80,
        roughness=0.44,
    )
    m_fabric = registry.register(
        "upholstery_fabric",
        preset="fabric",
        albedo_path=tex_dir / "headboard_fabric_albedo.jpg",
        max_dim=512,
        jpeg_quality=80,
        roughness=0.88,
    )
    m_brass = registry.register(
        "aged_brass", preset="metal", base_color=(198, 166, 102, 255), roughness=0.26, metallic=0.92
    )

    scene = trimesh.Scene()

    # 1. Four tapered legs with brass ferrules (rear legs aligned flush to backrest uprights!)
    for sx, sz, tag in [
        (-0.195, 0.185, "fl"),
        (0.195, 0.185, "fr"),
        (-0.195, -0.185, "rl"),
        (0.195, -0.185, "rr"),
    ]:
        shaft, ferr = ferrule_leg(height=0.415, top_radius=0.020, bot_radius=0.013, ferrule_height=0.055, segments=16)
        _add(scene, f"leg_{tag}_wood", apply_transform(shaft, position=(sx, 0.0, sz)), m_wood)
        _add(scene, f"leg_{tag}_ferrule", apply_transform(ferr, position=(sx, 0.0, sz)), m_brass)

    # 2. Supporting apron rails & side stretchers
    rail_f = beveled_box([0.39, 0.045, 0.026], bevel=0.005, segments=2, uv_scale=2.0)
    _add(scene, "apron_front", apply_transform(rail_f, position=(0.0, 0.398, 0.185)), m_wood)
    _add(scene, "apron_rear", apply_transform(rail_f.copy(), position=(0.0, 0.398, -0.185)), m_wood)

    rail_s = beveled_box([0.026, 0.045, 0.37], bevel=0.005, segments=2, uv_scale=2.0)
    _add(scene, "apron_left", apply_transform(rail_s, position=(-0.195, 0.398, 0.0)), m_wood)
    _add(scene, "apron_right", apply_transform(rail_s.copy(), position=(0.195, 0.398, 0.0)), m_wood)

    stretcher = beveled_box([0.018, 0.022, 0.37], bevel=0.004, segments=2, uv_scale=2.0)
    _add(scene, "stretcher_left", apply_transform(stretcher, position=(-0.195, 0.16, 0.0)), m_wood)
    _add(scene, "stretcher_right", apply_transform(stretcher.copy(), position=(0.195, 0.16, 0.0)), m_wood)

    # 3. Backrest uprights anchored directly onto rear leg tops at (y=0.415, z=-0.185) — zero protruding pegs!
    post = beveled_box([0.032, 0.455, 0.034], bevel=0.007, segments=2, uv_scale=2.0)
    _add(scene, "back_post_left", apply_transform(post, position=(-0.195, 0.638, -0.205), rotation_deg=(-5.0, 0.0, 0.0)), m_wood)
    _add(scene, "back_post_right", apply_transform(post.copy(), position=(0.195, 0.638, -0.205), rotation_deg=(-5.0, 0.0, 0.0)), m_wood)

    top_rail = beveled_box([0.422, 0.042, 0.036], bevel=0.008, segments=2, uv_scale=2.0)
    _add(scene, "back_top_rail", apply_transform(top_rail, position=(0.0, 0.858, -0.224), rotation_deg=(-5.0, 0.0, 0.0)), m_wood)

    # 4. Upholstered backrest insert cleanly framed between uprights & top rail
    back_pad = sculpted_cushion([0.365, 0.315, 0.056], segments=(16, 10), roundness=0.28, pinch_seam=0.08, uv_scale=1.8)
    _add(scene, "backrest_pad", apply_transform(back_pad, position=(0.0, 0.680, -0.204), rotation_deg=(-5.0, 0.0, 0.0)), m_fabric)

    # 5. Sculpted plump seat cushion
    seat = sculpted_cushion([0.46, 0.085, 0.44], segments=(18, 12), roundness=0.30, pinch_seam=0.10, uv_scale=1.8)
    _add(scene, "seat_cushion", apply_transform(seat, position=(0.0, 0.458, 0.005)), m_fabric)

    # 6. Cushion perimeter piping cord
    piping = piping_loop(width=0.455, depth=0.435, corner_radius=0.06, tube_radius=0.0055, y=0.478, segments=8)
    _add(scene, "seat_piping", apply_transform(piping, position=(0.0, 0.0, 0.005)), m_fabric)

    # 7. Brass fastening corner brackets underneath seat frame
    br = bracket(width=0.024, height=0.030, depth=0.032, thickness=0.004)
    _add(scene, "corner_bracket_fl", apply_transform(br, position=(-0.175, 0.382, 0.165)), m_brass)
    _add(scene, "corner_bracket_fr", apply_transform(mirror_mesh(br, "x"), position=(0.175, 0.382, 0.165)), m_brass)

    return scene
