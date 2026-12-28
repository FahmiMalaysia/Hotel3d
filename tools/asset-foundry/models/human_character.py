"""Detailed Human Receptionist Inspection Dummy Python modeling script.

Standing 1.76m tall in neutral A-pose, designed to sit beside the Hotel3D
reception counter as a temporary inspection dummy (`SHOW_INSPECTION_DUMMY`).

Anatomical regions:
- Head & face: sculpted skull, brow ridge, eye sockets, eyeballs, nose bridge/tip/wings,
  upper & lower lips, jaw/chin, left & right ears, layered short hair volume.
- Torso & attire: neck, clavicle/shoulders, lofted navy blazer torso, white shirt collar,
  burgundy tie, waist & pelvis.
- Arms & articulated hands: tapered upper arms, elbows, forearms, wrists, palms,
  and 5 individual fingers per hand (thumb + 4 fingers).
- Legs & footwear: tapered thighs, knees, calves, ankles, and tailored leather dress shoes.
"""

from __future__ import annotations

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    circle_ring,
    loft,
    revolved_solid,
    sculpted_cushion,
    sweep_tube,
)


def _add(scene: trimesh.Scene, name: str, mesh: trimesh.Trimesh, mat) -> None:
    # Ensure smooth organic shading normals across every sculpted surface
    try:
        mesh.fix_normals()
        _ = mesh.vertex_normals
    except Exception:
        pass
    apply_material(mesh, mat)
    scene.add_geometry(mesh, node_name=name, geom_name=name)


def _oval_ring(rx: float, rz: float, y: float, z_off: float = 0.0, segs: int = 18) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * np.pi, segs, endpoint=False)
    return np.stack([np.cos(ang) * rx, np.full(segs, y), np.sin(ang) * rz + z_off], axis=1)


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_skin = registry.register(
        "skin_warm", preset="paint", base_color=(214, 172, 142, 255), roughness=0.68, metallic=0.0
    )
    m_hair = registry.register(
        "hair_dark", preset="fabric", base_color=(32, 26, 22, 255), roughness=0.72, metallic=0.05
    )
    m_eye_white = registry.register(
        "eye_sclera", preset="ceramic", base_color=(242, 240, 236, 255), roughness=0.12, metallic=0.0
    )
    m_eye_iris = registry.register(
        "eye_iris", preset="glass", base_color=(48, 34, 24, 255), roughness=0.08, metallic=0.0
    )
    m_lip = registry.register(
        "lips_natural", preset="paint", base_color=(178, 118, 108, 255), roughness=0.52, metallic=0.0
    )
    m_blazer = registry.register(
        "navy_blazer", preset="fabric", base_color=(34, 48, 74, 255), roughness=0.82, metallic=0.0
    )
    m_shirt = registry.register(
        "white_shirt", preset="fabric", base_color=(242, 242, 240, 255), roughness=0.80, metallic=0.0
    )
    m_tie = registry.register(
        "burgundy_tie", preset="fabric", base_color=(118, 34, 44, 255), roughness=0.65, metallic=0.0
    )
    m_trousers = registry.register(
        "charcoal_trousers", preset="fabric", base_color=(46, 50, 56, 255), roughness=0.84, metallic=0.0
    )
    m_shoes = registry.register(
        "leather_shoes", preset="leather", base_color=(36, 26, 20, 255), roughness=0.36, metallic=0.05
    )

    scene = trimesh.Scene()

    # 1. Shoes (separate detailed footwear resting at Y=0)
    for sx, tag in [(-0.095, "l"), (0.095, "r")]:
        shoe = sculpted_cushion([0.095, 0.068, 0.255], segments=(16, 10), roundness=0.36, pinch_seam=0.06)
        _add(scene, f"shoe_{tag}", apply_transform(shoe, position=(sx, 0.034, 0.048)), m_shoes)
        heel = beveled_box([0.072, 0.022, 0.075], bevel=0.005, segments=1)
        _add(scene, f"shoe_heel_{tag}", apply_transform(heel, position=(sx, 0.011, -0.048)), m_shoes)

    # 2. Legs (lofted thighs -> knees -> calves -> ankles)
    for sx, tag in [(-0.095, "l"), (0.095, "r")]:
        leg_rings = [
            _oval_ring(0.042, 0.046, 0.065),
            _oval_ring(0.056, 0.062, 0.260),
            _oval_ring(0.058, 0.062, 0.455),  # knee
            _oval_ring(0.078, 0.082, 0.680),
            _oval_ring(0.088, 0.090, 0.860),  # upper thigh
        ]
        leg = loft(leg_rings, cap_ends=True, uv_scale=2.0)
        _add(scene, f"leg_{tag}", apply_transform(leg, position=(sx, 0.0, 0.0)), m_trousers)

    # 3. Pelvis, leather belt & lofted tailored blazer torso
    m_belt = registry.register(
        "leather_belt", preset="leather", base_color=(32, 24, 18, 255), roughness=0.35, metallic=0.08
    )
    m_brass = registry.register(
        "brass_buckle", preset="metal", base_color=(196, 162, 88, 255), roughness=0.28, metallic=0.85
    )

    pelvis = loft(
        [
            _oval_ring(0.162, 0.102, 0.845),
            _oval_ring(0.164, 0.104, 0.945),
            _oval_ring(0.156, 0.098, 1.020),
        ],
        cap_ends=True,
    )
    _add(scene, "pelvis_trousers", pelvis, m_trousers)

    # Belt & buckle covering torso-to-pelvis seam cleanly
    belt = loft([_oval_ring(0.162, 0.104, 0.985), _oval_ring(0.162, 0.104, 1.025)], cap_ends=True)
    _add(scene, "waist_belt", belt, m_belt)
    buckle = beveled_box([0.044, 0.036, 0.016], bevel=0.004, segments=1)
    _add(scene, "belt_buckle", apply_transform(buckle, position=(0.0, 1.005, 0.108)), m_brass)

    torso = loft(
        [
            _oval_ring(0.160, 0.104, 0.995),
            _oval_ring(0.155, 0.102, 1.095),  # waist
            _oval_ring(0.186, 0.120, 1.255),  # ribcage
            _oval_ring(0.214, 0.118, 1.388),  # tailored shoulders
            _oval_ring(0.118, 0.086, 1.442),  # clavicle base
        ],
        cap_ends=True,
        uv_scale=1.6,
    )
    _add(scene, "blazer_torso", torso, m_blazer)

    # White shirt V-front & burgundy tie with knot
    shirt = sculpted_cushion([0.088, 0.22, 0.026], segments=(12, 8), roundness=0.22)
    _add(scene, "shirt_front", apply_transform(shirt, position=(0.0, 1.32, 0.115)), m_shirt)
    tie_knot = sculpted_cushion([0.028, 0.026, 0.018], segments=(8, 6), roundness=0.4)
    _add(scene, "tie_knot", apply_transform(tie_knot, position=(0.0, 1.415, 0.128)), m_tie)
    tie = loft(
        [
            _oval_ring(0.020, 0.007, 1.16, z_off=0.132, segs=10),
            _oval_ring(0.014, 0.007, 1.33, z_off=0.132, segs=10),
            _oval_ring(0.012, 0.009, 1.405, z_off=0.128, segs=10),
        ],
        cap_ends=True,
    )
    _add(scene, "neck_tie", tie, m_tie)

    # Shirt collar ring
    collar = revolved_solid([(0.068, 1.425), (0.072, 1.455), (0.060, 1.462)], segments=20)
    _add(scene, "shirt_collar", collar, m_shirt)

    # 4. Neck
    neck = loft(
        [
            circle_ring(0.058, 18, 1.440),
            circle_ring(0.052, 18, 1.500),
            circle_ring(0.054, 18, 1.545),
        ],
        cap_ends=True,
    )
    _add(scene, "neck", neck, m_skin)

    # 5. Sculpted Head & 3D Facial Anatomy (high-segment smooth contours)
    head = loft(
        [
            _oval_ring(0.036, 0.044, 1.526, z_off=0.022, segs=32),  # tapered chin
            _oval_ring(0.062, 0.076, 1.555, z_off=0.014, segs=32),  # jawline
            _oval_ring(0.078, 0.090, 1.595, z_off=0.008, segs=32),  # cheeks
            _oval_ring(0.083, 0.095, 1.635, z_off=0.002, segs=32),  # cheekbones / eyes
            _oval_ring(0.084, 0.097, 1.678, z_off=-0.002, segs=32), # brow / forehead
            _oval_ring(0.075, 0.088, 1.722, z_off=-0.006, segs=32), # upper skull
            _oval_ring(0.038, 0.046, 1.754, z_off=-0.008, segs=32), # crown
        ],
        cap_ends=True,
        uv_scale=2.5,
    )
    _add(scene, "head_skull", head, m_skin)

    # Separate dark sculpted eyebrows (replacing flat skin brow bar)
    for sx, tag in [(-0.029, "l"), (0.029, "r")]:
        eb = sweep_tube(
            [
                [sx - 0.016, 1.653, 0.084],
                [sx, 1.658, 0.089],
                [sx + 0.016, 1.654, 0.084],
            ],
            radius=[0.0042, 0.0052, 0.0038],
            segments=8,
        )
        _add(scene, f"eyebrow_{tag}", eb, m_hair)

    # Eyes (closer, natural iris size & upper eyelids)
    for sx, tag in [(-0.028, "l"), (0.028, "r")]:
        eye = sculpted_cushion([0.024, 0.020, 0.020], segments=(12, 8), roundness=0.85)
        _add(scene, f"eyeball_{tag}", apply_transform(eye, position=(sx, 1.632, 0.082)), m_eye_white)
        iris = sculpted_cushion([0.013, 0.013, 0.008], segments=(10, 6), roundness=0.85)
        _add(scene, f"iris_{tag}", apply_transform(iris, position=(sx, 1.632, 0.092)), m_eye_iris)
        lid = sculpted_cushion([0.027, 0.007, 0.015], segments=(10, 6), roundness=0.5)
        _add(scene, f"eyelid_upper_{tag}", apply_transform(lid, position=(sx, 1.642, 0.085)), m_skin)

    # Nose (softer, natural bridge & tip)
    nose_bridge = sweep_tube([[0.0, 1.642, 0.087], [0.0, 1.616, 0.100], [0.0, 1.599, 0.106]], radius=[0.008, 0.009, 0.011], segments=10)
    _add(scene, "nose_bridge_tip", nose_bridge, m_skin)
    for sx, tag in [(-0.010, "l"), (0.010, "r")]:
        wing = sculpted_cushion([0.011, 0.010, 0.013], segments=(8, 6), roundness=0.6)
        _add(scene, f"nose_wing_{tag}", apply_transform(wing, position=(sx, 1.597, 0.097)), m_skin)

    # Soft natural lips (closer together, gentle curve)
    u_lip = sculpted_cushion([0.040, 0.009, 0.014], segments=(12, 6), roundness=0.65)
    _add(scene, "lip_upper", apply_transform(u_lip, position=(0.0, 1.572, 0.089)), m_lip)
    l_lip = sculpted_cushion([0.036, 0.009, 0.014], segments=(12, 6), roundness=0.65)
    _add(scene, "lip_lower", apply_transform(l_lip, position=(0.0, 1.564, 0.088)), m_lip)

    # Ears
    for sx, tag in [(-0.086, "l"), (0.086, "r")]:
        ear = sculpted_cushion([0.016, 0.052, 0.028], segments=(10, 8), roundness=0.5)
        _add(scene, f"ear_{tag}", apply_transform(ear, position=(sx, 1.622, 0.002)), m_skin)

    # Natural fitted short hair volume (full coverage — zero bald crown poke-through)
    hair_top = sculpted_cushion([0.186, 0.122, 0.214], segments=(24, 16), roundness=0.82)
    _add(scene, "hair_crown", apply_transform(hair_top, position=(0.0, 1.724, -0.008)), m_hair)
    hair_fringe = sculpted_cushion([0.156, 0.042, 0.058], segments=(16, 10), roundness=0.70)
    _add(scene, "hair_fringe", apply_transform(hair_fringe, position=(0.0, 1.694, 0.074)), m_hair)
    hair_back = sculpted_cushion([0.178, 0.145, 0.098], segments=(18, 12), roundness=0.68)
    _add(scene, "hair_back", apply_transform(hair_back, position=(0.0, 1.646, -0.070)), m_hair)
    for sx, tag in [(-0.080, "l"), (0.080, "r")]:
        side_hair = sculpted_cushion([0.024, 0.088, 0.076], segments=(12, 8), roundness=0.62)
        _add(scene, f"hair_side_{tag}", apply_transform(side_hair, position=(sx, 1.664, 0.016)), m_hair)

    # 6. Arms, smoothly tucked tailored blazer shoulders & Articulated 5-Finger Hands (A-pose)
    for side, tag in [(-1.0, "l"), (1.0, "r")]:
        sh_cap = sculpted_cushion([0.082, 0.068, 0.092], segments=(16, 12), roundness=0.85)
        _add(scene, f"shoulder_cap_{tag}", apply_transform(sh_cap, position=(side * 0.178, 1.374, 0.0)), m_blazer)
        arm_pts = [
            [side * 0.196, 1.370, 0.0],
            [side * 0.242, 1.240, -0.010],
            [side * 0.275, 1.115, 0.0],   # elbow
            [side * 0.300, 0.960, 0.018], # wrist
        ]
        arm = sweep_tube(arm_pts, radius=[0.052, 0.046, 0.040, 0.032], segments=14, cap_ends=True)
        _add(scene, f"arm_sleeve_{tag}", arm, m_blazer)

        palm = sculpted_cushion([0.042, 0.072, 0.068], segments=(10, 8), roundness=0.35)
        px, py, pz = side * 0.306, 0.915, 0.022
        _add(scene, f"hand_palm_{tag}", apply_transform(palm, position=(px, py, pz)), m_skin)

        # 4 individual fingers
        for fi, fz in enumerate([-0.022, -0.008, 0.007, 0.021]):
            flen = [0.052, 0.060, 0.056, 0.044][fi]
            f_pts = [[px, py - 0.032, pz + fz], [px + side * 0.006, py - 0.032 - flen * 0.55, pz + fz], [px + side * 0.002, py - 0.032 - flen, pz + fz]]
            _add(scene, f"finger_{tag}_{fi}", sweep_tube(f_pts, radius=[0.0075, 0.0065, 0.0052], segments=8), m_skin)

        # Thumb
        t_pts = [[px, py - 0.010, pz + 0.032], [px + side * 0.008, py - 0.038, pz + 0.048], [px + side * 0.004, py - 0.056, pz + 0.054]]
        _add(scene, f"thumb_{tag}", sweep_tube(t_pts, radius=[0.0088, 0.0075, 0.0062], segments=8), m_skin)

    return scene
