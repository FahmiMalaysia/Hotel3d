"""Mesh & GLB inspection / QA audit utilities with face-orientation diagnostics."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import trimesh


def diagnose_mesh_orientation(geom: trimesh.Trimesh) -> dict:
    """Analyze triangle winding, face orientation, degenerate tris, and boundaries."""
    nv = len(geom.vertices)
    nf = len(geom.faces)
    if nf == 0:
        return {
            "watertight": False,
            "windingConsistent": True,
            "signedVolume": None,
            "degenerateTriangles": 0,
            "nonManifoldEdges": 0,
            "openBoundaryEdges": 0,
            "frontFacingPct": 100.0,
            "inwardFacingPct": 0.0,
            "orientationStatus": "ok",
            "doubleSided": False,
        }

    # Degenerate triangles
    areas = geom.area_faces
    valid_mask = areas > 1e-10
    degen = int(np.sum(~valid_mask))

    # Edge topology
    edges = geom.edges_sorted
    if len(edges) > 0:
        _, counts = np.unique(edges, axis=0, return_counts=True)
        nm = int(np.sum(counts > 2))
        open_e = int(np.sum(counts == 1))
    else:
        nm, open_e = 0, 0

    wt = bool(geom.is_watertight)
    wc = bool(geom.is_winding_consistent)
    signed_vol: Optional[float] = float(geom.volume) if wt else None

    # Face orientation vs centroid (weighted by face area)
    centers = geom.triangles_center
    normals = geom.face_normals
    vecs = centers - geom.centroid
    dots = np.sum(vecs * normals, axis=1)
    valid_areas = areas[valid_mask]
    total_area = float(np.sum(valid_areas)) if len(valid_areas) > 0 else 0.0

    if total_area > 1e-12:
        inward_area = float(np.sum(valid_areas[dots[valid_mask] < -1e-6]))
        inward_pct = 100.0 * inward_area / total_area
    else:
        inward_pct = 0.0
    front_pct = round(max(0.0, 100.0 - inward_pct), 2)
    inward_pct = round(inward_pct, 2)

    mat = getattr(geom.visual, "material", None)
    double_sided = bool(getattr(mat, "doubleSided", False))

    # Determine status
    if wt and signed_vol is not None and signed_vol < -1e-9:
        status = "inverted"
    elif not wt and inward_pct > 65.0:
        status = "inverted"
    elif not wc or nm > 0:
        status = "warning"
    else:
        status = "ok"

    return {
        "watertight": wt,
        "windingConsistent": wc,
        "signedVolume": round(signed_vol, 6) if signed_vol is not None else None,
        "degenerateTriangles": degen,
        "nonManifoldEdges": nm,
        "openBoundaryEdges": open_e,
        "frontFacingPct": front_pct,
        "inwardFacingPct": inward_pct,
        "orientationStatus": status,
        "doubleSided": double_sided,
    }


def inspect_scene(scene: trimesh.Scene, glb_path: Optional[Path] = None) -> dict:
    total_verts = 0
    total_tris = 0
    non_manifold_edges = 0
    open_boundary_edges = 0
    degenerate_tris = 0
    duplicate_verts = 0
    has_uv_count = 0
    inverted_parts: List[str] = []
    double_sided_parts: List[str] = []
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

        diag = diagnose_mesh_orientation(geom)
        non_manifold_edges += diag["nonManifoldEdges"]
        open_boundary_edges += diag["openBoundaryEdges"]
        degenerate_tris += diag["degenerateTriangles"]
        if diag["orientationStatus"] == "inverted":
            inverted_parts.append(name)
        if diag["doubleSided"]:
            double_sided_parts.append(name)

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
                "duplicateVerts": dups,
                "dimensionsM": [round(x, 4) for x in dims],
                **diag,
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
        "openBoundaryEdges": open_boundary_edges,
        "degenerateTriangles": degenerate_tris,
        "duplicateVerts": duplicate_verts,
        "invertedParts": inverted_parts,
        "hasInvertedFaces": len(inverted_parts) > 0,
        "doubleSidedParts": double_sided_parts,
        "materials": materials,
        "glbSizeBytes": glb_size,
        "glbSizeKB": round(glb_size / 1024.0, 2),
        "parts": parts,
    }
