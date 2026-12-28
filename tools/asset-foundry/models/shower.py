"""High-fidelity Hotel Rain Shower Assembly Python modeling script.

Components:
- wall_flange_top / wall_flange_bot: chrome wall mount escutcheon plates
- riser_pipe: vertical stainless riser pipe curving forward into shower arm
- rain_head: wide slim square/rounded rain shower head
- rain_nozzle_plate: recessed dark silicone nozzle underside
- mixer_bar: horizontal thermostatic mixer body
- mixer_dial_l / mixer_dial_r: hot/cold rotary control knobs
- mixer_lever: front control lever handle
- hand_hose: swept flexible curved shower hose
- hand_wand: handheld shower wand docked on riser bracket
- glass_screen: frameless tempered glass splash panel
"""

from __future__ import annotations

import trimesh

from foundry.components import knob, lever_handle
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box, revolved_solid, sweep_tube


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat) -> None:
    apply_material(mesh, mat)
    scene.add_geometry(mesh, node_name=name, geom_name=name)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_chrome = registry.register(
        "shower_chrome", preset="metal", base_color=(214, 218, 224, 255), roughness=0.16, metallic=0.96
    )
    m_nozzle = registry.register(
        "nozzle_dark", preset="paint", base_color=(36, 38, 42, 255), roughness=0.72, metallic=0.05
    )
    m_glass = registry.register(
        "tempered_glass", preset="glass", base_color=(206, 228, 236, 95), roughness=0.06, metallic=0.0
    )

    scene = trimesh.Scene()

    # 1. Wall mount escutcheon flanges
    flange = revolved_solid([(0.032, 0.0), (0.032, 0.014), (0.022, 0.018)], segments=18)
    _add(scene, "wall_flange_top", apply_transform(flange, position=(0.0, 1.88, -0.34), rotation_deg=(90.0, 0.0, 0.0)), m_chrome)
    _add(scene, "wall_flange_bot", apply_transform(flange.copy(), position=(0.0, 1.05, -0.34), rotation_deg=(90.0, 0.0, 0.0)), m_chrome)

    # 2. Curved riser pipe & overhead shower arm
    pipe_pts = [
        [0.0, 1.05, -0.28],
        [0.0, 1.88, -0.28],
        [0.0, 2.02, -0.26],
        [0.0, 2.06, -0.18],
        [0.0, 2.06, -0.04],
        [0.0, 2.00, 0.02],
    ]
    _add(scene, "riser_pipe", sweep_tube(pipe_pts, radius=0.012, segments=14, cap_ends=True), m_chrome)

    # 3. Wide slim rain shower head + dark nozzle plate
    _add(
        scene,
        "rain_head",
        apply_transform(beveled_box([0.24, 0.016, 0.24], bevel=0.006, segments=2), position=(0.0, 1.99, 0.02)),
        m_chrome,
    )
    _add(
        scene,
        "rain_nozzle_plate",
        apply_transform(beveled_box([0.21, 0.006, 0.21], bevel=0.002, segments=1), position=(0.0, 1.980, 0.02)),
        m_nozzle,
    )

    # 4. Horizontal thermostatic mixer bar + rotary dials + lever handle
    _add(
        scene,
        "mixer_bar",
        apply_transform(beveled_box([0.26, 0.048, 0.056], bevel=0.016, segments=2), position=(0.0, 1.05, -0.28)),
        m_chrome,
    )
    dial = knob(radius=0.018, height=0.026, segments=14)
    _add(scene, "mixer_dial_l", apply_transform(dial, position=(-0.105, 1.05, -0.265), rotation_deg=(0.0, 0.0, 90.0)), m_chrome)
    _add(scene, "mixer_dial_r", apply_transform(dial.copy(), position=(0.105, 1.05, -0.265), rotation_deg=(0.0, 0.0, -90.0)), m_chrome)
    _add(
        scene,
        "mixer_lever",
        apply_transform(lever_handle(length=0.068, thickness=0.009, width=0.016), position=(0.0, 1.074, -0.27)),
        m_chrome,
    )

    # 5. Flexible curved hose + handheld wand
    hose_pts = [
        [0.08, 1.02, -0.27],
        [0.12, 0.80, -0.24],
        [0.16, 0.68, -0.20],
        [0.18, 0.88, -0.22],
        [0.14, 1.24, -0.25],
    ]
    _add(scene, "hand_hose", sweep_tube(hose_pts, radius=0.007, segments=10, cap_ends=True), m_chrome)
    _add(
        scene,
        "hand_wand",
        apply_transform(beveled_box([0.042, 0.21, 0.026], bevel=0.010, segments=2), position=(0.14, 1.33, -0.24), rotation_deg=(-12.0, 0.0, 0.0)),
        m_chrome,
    )

    # 6. Frameless tempered glass splash panel
    _add(
        scene,
        "glass_screen",
        apply_transform(beveled_box([0.012, 1.92, 0.72], bevel=0.002, segments=1), position=(0.44, 0.96, 0.02)),
        m_glass,
    )

    return scene
