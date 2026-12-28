"""Hotel Bed Python model script (preserves approved hotel_bed_ref design,
fixes all inward-facing normals and degenerate triangles via upgraded mesh_ops).
"""

from __future__ import annotations

from pathlib import Path
import trimesh

from foundry.builder import build_from_spec
from foundry.materials import MaterialRegistry


def build_model(registry: MaterialRegistry) -> trimesh.Scene:
    spec_path = Path(__file__).resolve().parent.parent / "specs" / "hotel_bed_ref.json"
    out_dir = Path(__file__).resolve().parent.parent / "out" / "foundry_v2"
    scene, sub_reg, _ = build_from_spec(spec_path, out_dir=out_dir)
    # Copy texture records into caller's registry for unified budget reporting
    registry.materials.update(sub_reg.materials)
    registry.texture_records.update(sub_reg.texture_records)
    registry.loaded_images.update(sub_reg.loaded_images)
    return scene
