"""Rak Barang — four-bay open storage shelf, reference-driven rebuild (shop id `rak_kayu`).

Reference sheet: `docs/ref/rak_kayu_sixview.png` (generated for this asset; no user photo
exists, so the six-view sheet is the working authority and is recorded as such).
Analysis / manifests / review: `docs/pilot4/refs/rak_kayu/`.

Reference features reproduced:

* four dark walnut corner posts with black square caps, four open bays;
* thick oak shelf slabs, a matching oak top cap and a base slab over the plinth;
* cream back panel with four walnut battens and eight visible screw heads;
* front plinth rail and four black floor feet.

Envelope kept from the shipped model: 0.84 m wide x 1.50 m tall x 0.40 m deep.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

from foundry.materials import MaterialRegistry, apply_material
from foundry.mesh_ops import (
    apply_transform,
    beveled_box,
    planar_uv,
    revolved_solid,
)

TEX_DIR = Path(__file__).resolve().parent.parent / "textures" / "room"

# --- measured dimensions (metres) -------------------------------------------------
W, H, D = 0.840, 1.500, 0.400
POST = 0.046
POST_X = W / 2.0 - POST / 2.0
POST_Z = D / 2.0 - POST / 2.0
SHELF_W = W - 2.0 * POST + 0.012
SHELF_D = D - 2.0 * POST + 0.032
SHELF_T = 0.028
SHELF_Y = [0.090, 0.440, 0.800, 1.160, 1.474]
BACK_Z = -POST_Z - 0.006


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    m_walnut = registry.register(
        "shelf_walnut", preset="wood", albedo_path=TEX_DIR / "walnut_satin_vertical.png",
        max_dim=256, jpeg_quality=84, base_color=(178, 150, 132, 255), roughness=0.46, metallic=0.0,
    )
    m_oak = registry.register(
        "shelf_oak", preset="wood", albedo_path=TEX_DIR / "oak_veneer.png",
        max_dim=384, jpeg_quality=86, base_color=(236, 222, 206, 255), roughness=0.44, metallic=0.0,
    )
    m_back = registry.register(
        "shelf_back_cream", preset="paint", albedo_path=TEX_DIR / "linen_cream.png",
        max_dim=256, jpeg_quality=82, base_color=(235, 228, 212, 255), roughness=0.74, metallic=0.0,
    )
    m_black = registry.register(
        "shelf_black_cap", preset="paint", base_color=(30, 30, 32, 255), roughness=0.70, metallic=0.0,
    )
    m_screw = registry.register(
        "shelf_screw", preset="metal", albedo_path=TEX_DIR / "brass_satin.png",
        max_dim=128, jpeg_quality=80, roughness=0.36, metallic=0.82,
    )

    scene = trimesh.Scene()

    # --- posts + caps + feet -----------------------------------------------------
    corners = [(-1.0, 1.0), (1.0, 1.0), (-1.0, -1.0), (1.0, -1.0)]
    for i, (sx, sz) in enumerate(corners, start=1):
        x, z = sx * POST_X, sz * POST_Z
        post = beveled_box([POST, H, POST], bevel=0.0035, segments=2, uv_scale=6.0)
        planar_uv(post, axis="y", scale=3.0)
        _add(scene, f"post_{i}", post, m_walnut, (x, H / 2.0, z))

        cap = beveled_box([POST + 0.004, 0.016, POST + 0.004], bevel=0.0025, segments=2, uv_scale=8.0)
        _add(scene, f"post_cap_{i}", cap, m_black, (x, H - 0.006, z))

        foot = beveled_box([POST - 0.006, 0.018, POST - 0.006], bevel=0.0025, segments=2, uv_scale=8.0)
        _add(scene, f"foot_{i}", foot, m_black, (x, 0.009, z))

    # --- shelf slabs + top cap ---------------------------------------------------
    for i, y in enumerate(SHELF_Y, start=1):
        slab = beveled_box([SHELF_W, SHELF_T, SHELF_D], bevel=0.0035, segments=2, uv_scale=1.8)
        planar_uv(slab, axis="y", scale=1.4)
        name = "base_slab" if i == 1 else ("top_cap" if i == len(SHELF_Y) else f"shelf_{i - 1}")
        _add(scene, name, slab, m_oak, (0.0, y + SHELF_T / 2.0, 0.0))

    # --- back panel, battens, screws --------------------------------------------
    panel = beveled_box([W - 2.0 * POST + 0.020, H - 0.090, 0.010], bevel=0.0025, segments=1, uv_scale=1.2)
    planar_uv(panel, axis="z", scale=0.9)
    _add(scene, "back_panel", panel, m_back, (0.0, (H - 0.060) / 2.0 + 0.030, BACK_Z + 0.005))

    screw_mesh = revolved_solid([(0.0, 0.0), (0.0055, 0.0), (0.0055, 0.0022), (0.0, 0.0028)], segments=12)
    screws = []
    for i, y in enumerate((0.215, 0.575, 0.935, 1.295), start=1):
        batten = beveled_box([W - 2.0 * POST - 0.004, 0.030, 0.013], bevel=0.0025, segments=2, uv_scale=3.0)
        _add(scene, f"back_batten_{i}", batten, m_walnut, (0.0, y, BACK_Z - 0.0035))
        for sx in (-1.0, 1.0):
            screws.append(apply_transform(screw_mesh.copy(), position=(sx * (POST_X - 0.037), y, BACK_Z - 0.0110),
                                          rotation_deg=(-90.0, 0.0, 0.0)))
    _add(scene, "batten_screws", trimesh.util.concatenate(screws), m_screw)

    # --- plinth rail -------------------------------------------------------------
    plinth = beveled_box([SHELF_W, 0.052, 0.018], bevel=0.0030, segments=2, uv_scale=2.0)
    _add(scene, "plinth_rail", plinth, m_walnut, (0.0, 0.036, POST_Z - 0.010))

    return scene


def _add(scene, name, mesh, mat, position=(0.0, 0.0, 0.0), rotation_deg=(0.0, 0.0, 0.0)) -> None:
    placed = apply_transform(mesh, position=position, rotation_deg=rotation_deg)
    apply_material(placed, mat)
    scene.add_geometry(placed, node_name=name, geom_name=name)
