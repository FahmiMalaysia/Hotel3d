"""PBR material presets, real texture compression & 600 KB budget enforcement."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image
import trimesh
from trimesh.visual.material import PBRMaterial

TEXTURE_BUDGET_BYTES = 600 * 1024  # Strict 600 KB combined unique texture payload per asset


MATERIAL_PRESETS: Dict[str, dict] = {
    "wood": {"baseColorFactor": [255, 255, 255, 255], "roughnessFactor": 0.48, "metallicFactor": 0.0},
    "fabric": {"baseColorFactor": [255, 255, 255, 255], "roughnessFactor": 0.88, "metallicFactor": 0.0},
    "mattress": {"baseColorFactor": [255, 255, 255, 255], "roughnessFactor": 0.86, "metallicFactor": 0.0},
    "bedding": {"baseColorFactor": [255, 255, 255, 255], "roughnessFactor": 0.90, "metallicFactor": 0.0},
    "ceramic": {"baseColorFactor": [245, 244, 240, 255], "roughnessFactor": 0.18, "metallicFactor": 0.0},
    "porcelain": {"baseColorFactor": [250, 250, 248, 255], "roughnessFactor": 0.12, "metallicFactor": 0.0},
    "metal": {"baseColorFactor": [196, 164, 98, 255], "roughnessFactor": 0.28, "metallicFactor": 0.92},
    "paint": {"baseColorFactor": [235, 232, 224, 255], "roughnessFactor": 0.65, "metallicFactor": 0.0},
    "plaster": {"baseColorFactor": [228, 222, 212, 255], "roughnessFactor": 0.92, "metallicFactor": 0.0},
    "glass": {"baseColorFactor": [210, 228, 235, 110], "roughnessFactor": 0.05, "metallicFactor": 0.0},
    "leather": {"baseColorFactor": [92, 62, 46, 255], "roughnessFactor": 0.42, "metallicFactor": 0.0},
}


@dataclass
class TextureRecord:
    name: str
    source_path: str
    output_path: str
    width: int
    height: int
    format: str
    size_bytes: int
    shared: bool = False


@dataclass
class MaterialRegistry:
    output_tex_dir: Path
    materials: Dict[str, PBRMaterial] = field(default_factory=dict)
    texture_records: Dict[str, TextureRecord] = field(default_factory=dict)
    loaded_images: Dict[str, Image.Image] = field(default_factory=dict)

    def register(
        self,
        name: str,
        preset: str = "fabric",
        albedo_path: Optional[Path] = None,
        max_dim: int = 512,
        jpeg_quality: int = 80,
        base_color: Optional[Tuple[int, int, int, int]] = None,
        roughness: Optional[float] = None,
        metallic: Optional[float] = None,
    ) -> PBRMaterial:
        if name in self.materials:
            return self.materials[name]

        defaults = MATERIAL_PRESETS.get(preset, MATERIAL_PRESETS["fabric"])
        bcf = list(base_color) if base_color is not None else list(defaults["baseColorFactor"])
        rf = float(roughness) if roughness is not None else float(defaults["roughnessFactor"])
        mf = float(metallic) if metallic is not None else float(defaults["metallicFactor"])

        base_tex_img: Optional[Image.Image] = None
        if albedo_path is not None and albedo_path.exists():
            src_key = str(albedo_path.resolve())
            if src_key in self.loaded_images:
                base_tex_img = self.loaded_images[src_key]
                if src_key in self.texture_records:
                    self.texture_records[src_key].shared = True
            else:
                self.output_tex_dir.mkdir(parents=True, exist_ok=True)
                img = Image.open(albedo_path).convert("RGB")
                if max(img.size) > max_dim:
                    img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

                out_name = f"{albedo_path.stem}_{max_dim}.jpg"
                out_path = self.output_tex_dir / out_name
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=jpeg_quality, optimize=True, progressive=True)
                raw = buf.getvalue()
                out_path.write_bytes(raw)

                compressed_img = Image.open(io.BytesIO(raw)).convert("RGB")
                compressed_img.info["foundry_name"] = out_name
                self.loaded_images[src_key] = compressed_img
                self.texture_records[src_key] = TextureRecord(
                    name=out_name,
                    source_path=str(albedo_path),
                    output_path=str(out_path),
                    width=compressed_img.width,
                    height=compressed_img.height,
                    format="JPEG",
                    size_bytes=len(raw),
                    shared=False,
                )
                base_tex_img = compressed_img

        mat = PBRMaterial(
            name=name,
            baseColorFactor=np.array(bcf, dtype=np.uint8),
            baseColorTexture=base_tex_img,
            roughnessFactor=rf,
            metallicFactor=mf,
        )
        self.materials[name] = mat
        return mat

    def total_texture_bytes(self) -> int:
        return sum(r.size_bytes for r in self.texture_records.values())

    def budget_report(self) -> dict:
        records = list(self.texture_records.values())
        total = sum(r.size_bytes for r in records)
        return {
            "budgetBytes": TEXTURE_BUDGET_BYTES,
            "budgetKB": round(TEXTURE_BUDGET_BYTES / 1024.0, 2),
            "totalBytes": total,
            "totalKB": round(total / 1024.0, 2),
            "withinBudget": total <= TEXTURE_BUDGET_BYTES,
            "uniqueTextureCount": len(records),
            "textures": [
                {
                    "name": r.name,
                    "format": r.format,
                    "width": r.width,
                    "height": r.height,
                    "sizeBytes": r.size_bytes,
                    "sizeKB": round(r.size_bytes / 1024.0, 2),
                    "shared": r.shared,
                    "outputPath": r.output_path,
                }
                for r in records
            ],
        }


def apply_material(mesh: trimesh.Trimesh, material: PBRMaterial) -> trimesh.Trimesh:
    """Attach a PBRMaterial while preserving existing UV coordinates."""
    uv = None
    if hasattr(mesh.visual, "uv") and mesh.visual.uv is not None:
        uv = np.asarray(mesh.visual.uv, dtype=np.float64)
    mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
    return mesh
