"""Structured JSON asset specification builder (AI-controllable modeling API)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import trimesh

from .materials import MaterialRegistry, apply_material
from .mesh_ops import (
    apply_transform,
    beveled_box,
    curved_headboard,
    draped_duvet,
    lathe,
    mirror_mesh,
    sculpted_cushion,
)


def _build_component(comp: dict) -> trimesh.Trimesh:
    op = comp["op"]
    uv_scale = float(comp.get("uv_scale", 1.0))

    if op == "beveled_box":
        mesh = beveled_box(
            size=comp["size"],
            bevel=float(comp.get("bevel", 0.015)),
            segments=int(comp.get("segments", 3)),
            uv_scale=uv_scale,
        )
    elif op == "lathe":
        mesh = lathe(
            profile=comp["profile"],
            segments=int(comp.get("segments", 24)),
            uv_scale=uv_scale,
        )
    elif op == "sculpted_cushion":
        mesh = sculpted_cushion(
            size=comp["size"],
            segments=tuple(comp.get("segments", [18, 12])),
            roundness=float(comp.get("roundness", 0.35)),
            pinch_seam=float(comp.get("pinch_seam", 0.0)),
            uv_scale=uv_scale,
        )
    elif op == "draped_duvet":
        mesh = draped_duvet(
            width=float(comp["width"]),
            length=float(comp["length"]),
            thickness=float(comp.get("thickness", 0.06)),
            drop=float(comp.get("drop", 0.24)),
            fold_depth=float(comp.get("fold_depth", 0.022)),
            segments=tuple(comp.get("segments", [24, 22])),
            uv_scale=uv_scale,
        )
    elif op == "curved_headboard":
        mesh = curved_headboard(
            width=float(comp["width"]),
            height=float(comp["height"]),
            depth=float(comp["depth"]),
            arch_height=float(comp.get("arch_height", 0.09)),
            segments=int(comp.get("segments", 20)),
            uv_scale=uv_scale,
        )
    else:
        raise ValueError(f"Unsupported modeling op: {op!r}")

    mesh = apply_transform(
        mesh,
        position=comp.get("position", (0.0, 0.0, 0.0)),
        rotation_deg=comp.get("rotation_deg", (0.0, 0.0, 0.0)),
        scale=comp.get("scale", (1.0, 1.0, 1.0)),
    )
    return mesh


def build_from_spec(
    spec_path: Path,
    out_dir: Path,
) -> Tuple[trimesh.Scene, MaterialRegistry, dict]:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base_dir = spec_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    registry = MaterialRegistry(output_tex_dir=out_dir / "textures")

    # 1. Register materials & compress textures
    for mat_name, mdef in spec.get("materials", {}).items():
        albedo_rel = mdef.get("albedo")
        albedo_path = (base_dir / albedo_rel).resolve() if albedo_rel else None
        bc = tuple(mdef["baseColor"]) if "baseColor" in mdef else None
        registry.register(
            name=mat_name,
            preset=mdef.get("preset", "fabric"),
            albedo_path=albedo_path,
            max_dim=int(mdef.get("max_dim", 512)),
            jpeg_quality=int(mdef.get("jpeg_quality", 80)),
            base_color=bc,
            roughness=mdef.get("roughness"),
            metallic=mdef.get("metallic"),
        )

    # 2. Construct geometry components & hierarchy
    scene = trimesh.Scene()
    nodes: Dict[str, trimesh.Trimesh] = {}

    for comp in spec.get("components", []):
        name = comp["name"]
        mat_name = comp["material"]
        mat = registry.materials[mat_name]
        mesh = _build_component(comp)
        apply_material(mesh, mat)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
        nodes[name] = mesh

        # Optional mirror copies — cumulative so ["x", "z"] produces all 4 quadrants
        mirrors = comp.get("mirror", [])
        if isinstance(mirrors, str):
            mirrors = [mirrors]
        variants = [(name, mesh)]
        for axis in mirrors:
            new_variants = []
            for v_name, v_mesh in variants:
                m_mesh = mirror_mesh(v_mesh, axis=axis)
                apply_material(m_mesh, mat)
                m_name = f"{v_name}_mirror_{axis}"
                scene.add_geometry(m_mesh, node_name=m_name, geom_name=m_name)
                nodes[m_name] = m_mesh
                new_variants.append((m_name, m_mesh))
            variants.extend(new_variants)

    # 3. Optional origin grounding (align bottom-center to Y=0)
    if spec.get("ground_to_y0", True):
        bounds = scene.bounds
        if bounds is not None:
            min_y = float(bounds[0][1])
            if abs(min_y) > 1e-6:
                shift = trimesh.transformations.translation_matrix([0.0, -min_y, 0.0])
                scene.apply_transform(shift)

    return scene, registry, spec
