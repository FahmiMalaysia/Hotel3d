"""Mesh & GLB inspection / QA audit utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import trimesh


def inspect_scene(scene: trimesh.Scene, glb_path: Optional[Path] = None) -> dict:
    total_verts = 0
    total_tris = 0
    non_manifold_edges = 0
    duplicate_verts = 0
    has_uv_count = 0
    materials: List[str] = []
    parts: List[dict] = []

    for name, geom in scene.geometry.items():
        if not isinstance(geom, trimesh.Trimesh):
            continue
        nv = len(geom.vertices)
        nf = len(geom.faces)
        total_verts += nv
        total_tris += nf

        # Duplicate vertices check
        rounded = np.round(geom.vertices, 5)
        uniq = len(np.unique(rounded, axis=0))
        dups = max(0, nv - uniq)
        duplicate_verts += dups

        # Non-manifold edges check (edges shared by != 2 faces)
        edges = geom.edges_sorted
        if len(edges) > 0:
            _, counts = np.unique(edges, axis=0, return_counts=True)
            nm = int(np.sum(counts > 2))
            non_manifold_edges += nm
        else:
            nm = 0

        has_uv = hasattr(geom.visual, "uv") and geom.visual.uv is not None and len(geom.visual.uv) == nv
        if has_uv:
            has_uv_count += 1

        mat_name = "default"
        if hasattr(geom.visual, "material") and geom.visual.material is not None:
            mat_name = getattr(geom.visual.material, "name", None) or "unnamed"
        if mat_name not in materials:
            materials.append(mat_name)

        b = geom.bounds
        dims = (b[1] - b[0]).tolist() if b is not None else [0, 0, 0]
        parts.append(
            {
                "name": name,
                "vertices": nv,
                "triangles": nf,
                "material": mat_name,
                "hasUV": has_uv,
                "watertight": bool(geom.is_watertight),
                "nonManifoldEdges": nm,
                "duplicateVerts": dups,
                "dimensionsM": [round(x, 4) for x in dims],
            }
        )

    bounds = scene.bounds
    dims = (bounds[1] - bounds[0]).tolist() if bounds is not None else [0, 0, 0]
    min_y = float(bounds[0][1]) if bounds is not None else 0.0

    glb_size = glb_path.stat().st_size if (glb_path is not None and glb_path.exists()) else 0

    return {
        "meshCount": len(parts),
        "totalVertices": total_verts,
        "totalTriangles": total_tris,
        "dimensionsM": [round(x, 4) for x in dims],
        "boundingBoxMin": [round(float(x), 4) for x in bounds[0]] if bounds is not None else [0, 0, 0],
        "boundingBoxMax": [round(float(x), 4) for x in bounds[1]] if bounds is not None else [0, 0, 0],
        "groundedAtY0": abs(min_y) < 0.01,
        "allPartsHaveUV": has_uv_count == len(parts) and len(parts) > 0,
        "nonManifoldEdges": non_manifold_edges,
        "duplicateVerts": duplicate_verts,
        "materials": materials,
        "glbSizeBytes": glb_size,
        "glbSizeKB": round(glb_size / 1024.0, 2),
        "parts": parts,
    }
