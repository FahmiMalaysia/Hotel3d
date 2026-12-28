"""High-fidelity Boutique Hotel Lobby Sofa Python modeling script.

Components:
- legs: 4 tapered walnut legs with aged brass ferrules
- base_frame: beveled walnut plinth & side rail frame
- backrest_shell: sculpted upholstered rear backrest body
- armrest_left / armrest_right: rounded upholstered armrests
- seat_cushion_l / c / r: 3 plush sculpted seat cushions
- seat_piping_l / c / r: raised perimeter upholstery piping cords
- back_cushion_l / c / r: 3 plush angled backrest cushions
- throw_pillow_l / r: 2 cozy corner accent pillows
"""

from __future__ import annotations

from pathlib import Path
import trimesh

from foundry.components import ferrule_leg, piping_loop
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box, sculpted_cushion


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat) -> None:
    apply_material(mesh, mat)
    scene.add_geometry(mesh, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    tex_dir = Path(__file__).resolve().parent.parent / "textures"
    m_wood = registry.register(
        "sofa_walnut",
        preset="wood",
        albedo_path=tex_dir / "ref_walnut_wood.jpg",
        max_dim=512,
        jpeg_quality=80,
        roughness=0.44,
    )
    m_fabric = registry.register(
        "sofa_upholstery",
        preset="fabric",
        albedo_path=tex_dir / "headboard_fabric_albedo.jpg",
        max_dim=512,
        jpeg_quality=80,
        roughness=0.90,
    )
    m_pillow = registry.register(
        "sofa_accent_linen",
        preset="fabric",
        albedo_path=tex_dir / "linen_bedding_albedo.jpg",
        max_dim=512,
        jpeg_quality=80,
        base_color=(218, 206, 188, 255),
        roughness=0.92,
    )
    m_brass = registry.register(
        "aged_brass", preset="metal", base_color=(198, 166, 102, 255), roughness=0.26, metallic=0.92
    )

    scene = trimesh.Scene()

    # 1. 4 tapered walnut legs with brass ferrules
    for sx, sz, tag in [(-0.92, 0.34, "fl"), (0.92, 0.34, "fr"), (-0.92, -0.32, "rl"), (0.92, -0.32, "rr")]:
        shaft, ferr = ferrule_leg(height=0.16, top_radius=0.026, bot_radius=0.017, ferrule_height=0.042, segments=16)
        _add(scene, f"leg_{tag}_wood", apply_transform(shaft, position=(sx, 0.0, sz)), m_wood)
        _add(scene, f"leg_{tag}_ferrule", apply_transform(ferr, position=(sx, 0.0, sz)), m_brass)

    # 2. Walnut base plinth frame
    _add(
        scene,
        "base_frame",
        apply_transform(beveled_box([2.06, 0.14, 0.84], bevel=0.018, segments=2, uv_scale=1.2), position=(0.0, 0.22, 0.0)),
        m_wood,
    )

    # 3. Rear backrest shell
    _add(
        scene,
        "backrest_shell",
        apply_transform(beveled_box([2.08, 0.56, 0.18], bevel=0.040, segments=3, uv_scale=1.2), position=(0.0, 0.56, -0.34)),
        m_fabric,
    )

    # 4. Rounded armrests
    for sx, tag in [(-0.96, "left"), (0.96, "right")]:
        _add(
            scene,
            f"armrest_{tag}",
            apply_transform(beveled_box([0.16, 0.38, 0.82], bevel=0.045, segments=3, uv_scale=1.3), position=(sx, 0.46, 0.0)),
            m_fabric,
        )

    # 5. 3 plump sculpted seat cushions with piping cord
    for cx, tag in [(-0.58, "l"), (0.0, "c"), (0.58, "r")]:
        c = sculpted_cushion([0.56, 0.15, 0.66], segments=(16, 10), roundness=0.28, pinch_seam=0.08, uv_scale=1.6)
        _add(scene, f"seat_cushion_{tag}", apply_transform(c, position=(cx, 0.355, 0.06)), m_fabric)
        pip = piping_loop(width=0.55, depth=0.65, corner_radius=0.06, tube_radius=0.006, y=0.405, segments=8)
        _add(scene, f"seat_piping_{tag}", apply_transform(pip, position=(cx, 0.0, 0.06)), m_fabric)

    # 6. 3 plush angled backrest cushions
    for cx, tag in [(-0.58, "l"), (0.0, "c"), (0.58, "r")]:
        bc = sculpted_cushion([0.56, 0.40, 0.16], segments=(16, 10), roundness=0.32, pinch_seam=0.08, uv_scale=1.6)
        _add(scene, f"back_cushion_{tag}", apply_transform(bc, position=(cx, 0.61, -0.18), rotation_deg=(-12.0, 0.0, 0.0)), m_fabric)

    # 7. 2 cozy accent throw pillows
    for sx, rz, tag in [(-0.76, -14.0, "l"), (0.76, 14.0, "r")]:
        p = sculpted_cushion([0.34, 0.32, 0.11], segments=(14, 8), roundness=0.42, pinch_seam=0.14, uv_scale=2.0)
        _add(scene, f"throw_pillow_{tag}", apply_transform(p, position=(sx, 0.56, 0.02), rotation_deg=(-10.0, 18.0 if sx < 0 else -18.0, rz)), m_pillow)

    return scene
