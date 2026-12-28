"""High-fidelity Hotel Bathroom Sink Python modeling script.

Components:
- vanity_cabinet() — walnut vanity body, countertop slab, recessed drawer fronts, brass bar handles
- ceramic_basin() — solidified porcelain basin with smooth rolled rim
- drain_and_overflow() — metallic drain flange, dark drain recess, overflow bezel ring
- faucet_assembly() — chrome/brass faucet base collar, curved gooseneck spout, hot/cold lever handles
- mounting_and_plumbing() — L-shaped mounting brackets & P-trap drain pipe underneath
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import trimesh

from foundry.components import bracket, curved_spout, drain_ring, lever_handle
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    lathe,
    revolved_solid,
    solidify_shell,
    sweep_tube,
)


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat) -> None:
    apply_material(mesh, mat)
    scene.add_geometry(mesh, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    tex_dir = Path(__file__).resolve().parent.parent / "textures"
    m_ceramic = registry.register(
        "porcelain_basin", preset="porcelain", base_color=(248, 247, 244, 255), roughness=0.10, metallic=0.0
    )
    m_chrome = registry.register(
        "brushed_chrome", preset="metal", base_color=(212, 216, 222, 255), roughness=0.18, metallic=0.95
    )
    m_dark_drain = registry.register(
        "drain_interior", preset="metal", base_color=(28, 30, 34, 255), roughness=0.55, metallic=0.40
    )
    m_walnut = registry.register(
        "vanity_walnut",
        preset="wood",
        albedo_path=tex_dir / "ref_walnut_wood.jpg",
        max_dim=512,
        jpeg_quality=80,
        roughness=0.44,
    )
    m_brass = registry.register(
        "aged_brass", preset="metal", base_color=(198, 166, 102, 255), roughness=0.26, metallic=0.92
    )

    scene = trimesh.Scene()

    # 1. Vanity pedestal/cabinet base
    cabinet = beveled_box([0.62, 0.42, 0.46], bevel=0.014, segments=2, uv_scale=1.6)
    _add(scene, "vanity_cabinet", apply_transform(cabinet, position=(0.0, 0.48, -0.01)), m_walnut)

    # Drawer front with chamfered edge & brass bar handle
    drawer = beveled_box([0.56, 0.17, 0.022], bevel=0.006, segments=2, uv_scale=1.8)
    _add(scene, "vanity_drawer_top", apply_transform(drawer, position=(0.0, 0.56, 0.228)), m_walnut)
    _add(scene, "vanity_drawer_bot", apply_transform(drawer.copy(), position=(0.0, 0.36, 0.228)), m_walnut)

    handle_pts = [[-0.08, 0.0, 0.0], [-0.08, 0.0, 0.028], [0.08, 0.0, 0.028], [0.08, 0.0, 0.0]]
    h_bar = sweep_tube(handle_pts, radius=0.0055, segments=10, cap_ends=True)
    _add(scene, "drawer_handle_top", apply_transform(h_bar, position=(0.0, 0.56, 0.238)), m_brass)
    _add(scene, "drawer_handle_bot", apply_transform(h_bar.copy(), position=(0.0, 0.36, 0.238)), m_brass)

    # Countertop slab
    counter = beveled_box([0.66, 0.045, 0.50], bevel=0.010, segments=2, uv_scale=1.5)
    _add(scene, "countertop_slab", apply_transform(counter, position=(0.0, 0.71, 0.0)), m_ceramic)

    # 2. Solidified porcelain vessel basin (shifted forward to z=0.04 so rear faucet clears rim cleanly!)
    basin_profile = [
        (0.105, 0.0),
        (0.140, 0.02),
        (0.178, 0.065),
        (0.192, 0.12),
        (0.198, 0.155),
    ]
    basin_shell = lathe(basin_profile, segments=32, uv_scale=2.0, cap_ends=False)
    basin = solidify_shell(basin_shell, thickness=0.015, radial_axis="y", uv_scale=2.0)
    _add(scene, "ceramic_basin", apply_transform(basin, position=(0.0, 0.73, 0.04)), m_ceramic)

    # Basin flat inner bottom disc
    basin_floor = revolved_solid([(0.110, 0.0), (0.110, 0.012)], segments=28)
    _add(scene, "basin_floor", apply_transform(basin_floor, position=(0.0, 0.732, 0.04)), m_ceramic)

    # 3. Drain flange ring + dark recessed drain + overflow bezel
    d_ring = drain_ring(outer_radius=0.030, inner_radius=0.020, height=0.006, segments=22)
    _add(scene, "drain_flange", apply_transform(d_ring, position=(0.0, 0.744, 0.04)), m_chrome)
    d_hole = revolved_solid([(0.020, 0.0), (0.020, 0.004)], segments=18)
    _add(scene, "drain_opening", apply_transform(d_hole, position=(0.0, 0.743, 0.04)), m_dark_drain)

    overflow = drain_ring(outer_radius=0.013, inner_radius=0.0085, height=0.004, segments=16)
    overflow = apply_transform(overflow, position=(0.0, 0.842, -0.128), rotation_deg=(76.0, 0.0, 0.0))
    _add(scene, "overflow_bezel", overflow, m_chrome)

    # 4. Faucet assembly mounted on countertop BEHIND basin rim (rim rear = 0.04 - 0.198 = -0.158, faucet at -0.198!)
    f_base = revolved_solid([(0.026, 0.0), (0.026, 0.014), (0.019, 0.022), (0.018, 0.095)], segments=20)
    _add(scene, "faucet_body", apply_transform(f_base, position=(0.0, 0.732, -0.198)), m_chrome)

    spout = curved_spout(height=0.17, reach=0.165, radius=0.010, segments=16, arc_steps=14)
    _add(scene, "faucet_spout", apply_transform(spout, position=(0.0, 0.822, -0.198)), m_chrome)

    # Hot & cold lever handles clearly behind basin rim
    lever_l = lever_handle(length=0.062, thickness=0.008, width=0.014)
    _add(scene, "faucet_handle_hot", apply_transform(lever_l, position=(-0.095, 0.732, -0.198), rotation_deg=(0.0, -25.0, 0.0)), m_chrome)
    lever_r = lever_handle(length=0.062, thickness=0.008, width=0.014)
    _add(scene, "faucet_handle_cold", apply_transform(lever_r, position=(0.095, 0.732, -0.198), rotation_deg=(0.0, 25.0, 0.0)), m_chrome)

    # 5. Mounting brackets & under-basin P-trap pipe
    br_l = bracket(width=0.036, height=0.08, depth=0.09, thickness=0.008)
    _add(scene, "mount_bracket_left", apply_transform(br_l, position=(-0.22, 0.19, -0.20)), m_chrome)
    br_r = bracket(width=0.036, height=0.08, depth=0.09, thickness=0.008)
    _add(scene, "mount_bracket_right", apply_transform(br_r, position=(0.22, 0.19, -0.20)), m_chrome)

    ptrap_pts = [
        [0.0, 0.27, 0.02],
        [0.0, 0.14, 0.02],
        [0.0, 0.09, -0.02],
        [0.0, 0.09, -0.09],
        [0.0, 0.16, -0.12],
        [0.0, 0.16, -0.24],
    ]
    ptrap = sweep_tube(ptrap_pts, radius=0.018, segments=12, cap_ends=True)
    _add(scene, "ptrap_pipe", ptrap, m_chrome)

    # Legs / floor plinth
    plinth = beveled_box([0.54, 0.27, 0.38], bevel=0.010, segments=2, uv_scale=1.6)
    _add(scene, "vanity_plinth", apply_transform(plinth, position=(0.0, 0.135, -0.02)), m_walnut)

    return scene
