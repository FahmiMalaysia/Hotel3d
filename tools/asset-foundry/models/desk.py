"""Meja Tulis — hotel writing desk (reference-driven rebuild).

Reference sheet: `docs/ref/meja_sixview.png`
Analysis/manifests: `docs/pilot4/refs/desk/`

Six-view reading that drives this model:
* one continuous walnut top with a moulded under-lip, not a bare box;
* apron band under the top, split by a centre stile into TWO shallow drawer fronts;
* each drawer front carries TWO brass bar pulls with one keyhole escutcheon between them;
* legs are turned — a square-ish top block, a collar/bead under the apron, then a taper into
  a brass foot cap;
* brass corner blocks close the four apron corners and the underside is plain.

Built only with existing Asset Foundry operators per `tools/asset-foundry/MODELING_STANDARD.md`.
"""

from __future__ import annotations

from pathlib import Path

import trimesh

from foundry.components import bracket
from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import apply_transform, beveled_box, mirror_mesh, revolved_solid

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- reference dimensions (metres) -------------------------------------------
TOP_W, TOP_D, TOP_T = 1.20, 0.60, 0.032
TOP_Y = 0.75                      # top surface height
LEG_X, LEG_Z = 0.535, 0.245       # leg centres, inset from the top edge
APRON_H = 0.100
APRON_T = 0.020
DRAWER_W, DRAWER_H = 0.466, 0.078
DRAWER_REVEAL = 0.004


def _add(scene, name, mesh, mat, position, rotation_deg=(0.0, 0.0, 0.0)):
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)


def _pull() -> trimesh.Trimesh:
    """Brass bar pull with two standoff posts, extending along X."""
    bar = beveled_box([0.100, 0.012, 0.013], bevel=0.004, segments=3, uv_scale=10.0)
    bar = apply_transform(bar, position=(0.0, 0.012, 0.012))
    posts = []
    for sx in (-0.038, 0.038):
        post = revolved_solid([(0.0, 0.0), (0.0042, 0.0), (0.0042, 0.012), (0.0, 0.012)],
                             segments=12, uv_scale=12.0)
        posts.append(apply_transform(post, position=(sx, 0.0, 0.006)))
    return trimesh.util.concatenate([bar, *posts])


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_wood = registry.register(
        "walnut_wood", preset="wood", albedo_path=TEX_DIR / "walnut_satin.png",
        max_dim=512, jpeg_quality=84, roughness=0.42,
    )
    m_brass = registry.register(
        "brass_ferrule", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=256, jpeg_quality=84, roughness=0.30, metallic=0.90,
    )
    m_rubber = registry.register(
        "glide_rubber", preset="fabric", base_color=(24, 24, 26, 255), roughness=0.95,
    )

    scene = trimesh.Scene()

    # --- 1. top slab + moulded under-lip ------------------------------------
    top = beveled_box([TOP_W, TOP_T, TOP_D], bevel=0.006, segments=4, uv_scale=1.2)
    _add(scene, "top_slab", top, m_wood, (0.0, TOP_Y - TOP_T / 2.0, 0.0))

    lip = beveled_box([TOP_W - 0.036, 0.020, TOP_D - 0.036], bevel=0.005, segments=3, uv_scale=1.2)
    _add(scene, "top_underlip", lip, m_wood, (0.0, TOP_Y - TOP_T - 0.008, 0.0))

    # --- 2. apron band ------------------------------------------------------
    apron_top = TOP_Y - TOP_T - 0.018
    apron_y = apron_top - APRON_H / 2.0
    apron_front = beveled_box([2 * LEG_X - 0.010, APRON_H, APRON_T], bevel=0.004, segments=3, uv_scale=1.6)
    _add(scene, "apron_front", apron_front, m_wood, (0.0, apron_y, LEG_Z))
    _add(scene, "apron_back", apron_front.copy(), m_wood, (0.0, apron_y, -LEG_Z))

    apron_side = beveled_box([APRON_T, APRON_H, 2 * LEG_Z - 0.010], bevel=0.004, segments=3, uv_scale=1.6)
    _add(scene, "apron_left", apron_side, m_wood, (-LEG_X, apron_y, 0.0))
    _add(scene, "apron_right", apron_side.copy(), m_wood, (LEG_X, apron_y, 0.0))

    # centre stile splitting the two drawer fronts
    stile = beveled_box([0.018, APRON_H, APRON_T + 0.004], bevel=0.003, segments=2, uv_scale=1.6)
    _add(scene, "drawer_stile", stile, m_wood, (0.0, apron_y, LEG_Z))

    # --- 3. two flush drawer fronts with 4 mm reveals ------------------------
    drawer_y = apron_y
    drawer_z = LEG_Z + APRON_T / 2.0 - 0.0030
    for sx, tag in ((-1.0, "left"), (1.0, "right")):
        face = beveled_box([DRAWER_W, DRAWER_H, 0.016], bevel=0.003, segments=3, uv_scale=2.4)
        _add(scene, f"drawer_{tag}_front", face, m_wood,
             (sx * (DRAWER_W / 2.0 + 0.018), drawer_y, drawer_z))

        # two brass bar pulls per drawer, plus the keyhole escutcheon between them
        for px, pull_tag in ((-0.118, "outer"), (0.118, "inner")):
            _add(scene, f"pull_{tag}_{pull_tag}", _pull(), m_brass,
                 (sx * (DRAWER_W / 2.0 + 0.018) + px, drawer_y - 0.012, drawer_z + 0.014))

        escutcheon = revolved_solid(
            [(0.0, 0.0), (0.011, 0.0), (0.011, 0.0022), (0.0085, 0.0040), (0.0032, 0.0046), (0.0, 0.0046)],
            segments=20, uv_scale=14.0,
        )
        _add(scene, f"escutcheon_{tag}", escutcheon, m_brass,
             (sx * (DRAWER_W / 2.0 + 0.018), drawer_y - 0.012, drawer_z + 0.0025),
             rotation_deg=(90.0, 0.0, 0.0))

    # --- 4. turned legs with brass caps -------------------------------------
    leg_h = apron_top - APRON_H
    leg_profile = [
        (0.0, 0.0), (0.0145, 0.0), (0.0158, 0.048), (0.0186, 0.30),
        (0.0216, leg_h - 0.080), (0.0242, leg_h - 0.044), (0.0212, leg_h - 0.030),
        (0.0224, leg_h - 0.014), (0.0246, leg_h), (0.0, leg_h),
    ]
    cap_profile = [
        (0.0, 0.0), (0.0148, 0.0), (0.0158, 0.004), (0.0168, 0.040), (0.0160, 0.046), (0.0, 0.046),
    ]
    glide_profile = [(0.0, 0.0), (0.0130, 0.0), (0.0130, 0.0032), (0.0098, 0.0054), (0.0, 0.0058)]
    for sx, tag_x in ((-1.0, "left"), (1.0, "right")):
        for sz, tag_z in ((1.0, "front"), (-1.0, "rear")):
            pos = (sx * LEG_X, 0.0, sz * LEG_Z)
            leg = revolved_solid(leg_profile, segments=24, uv_scale=1.6)
            _add(scene, f"leg_{tag_z}_{tag_x}", leg, m_wood, pos)
            cap = revolved_solid(cap_profile, segments=24, uv_scale=4.0)
            _add(scene, f"cap_{tag_z}_{tag_x}", cap, m_brass, pos)
            glide = revolved_solid(glide_profile, segments=18, uv_scale=8.0)
            _add(scene, f"glide_{tag_z}_{tag_x}", glide, m_rubber, (pos[0], -0.0058, pos[2]))

    # --- 5. brass corner blocks under the apron -----------------------------
    block = bracket(width=0.034, height=0.046, depth=0.046, thickness=0.006)
    for sx, tag_x in ((-1.0, "left"), (1.0, "right")):
        for sz, tag_z in ((1.0, "front"), (-1.0, "rear")):
            pos = (sx * (LEG_X - 0.056), apron_y - APRON_H / 2.0 - 0.044, sz * (LEG_Z - 0.048))
            mesh = block if sx * sz > 0 else mirror_mesh(block, "x")
            _add(scene, f"corner_block_{tag_z}_{tag_x}", mesh, m_brass, pos)

    return scene
