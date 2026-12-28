"""Deterministic validator comparing an exported GLB + QA report against
`component_manifest.json` and `material_manifest.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List


def validate_against_manifests(
    report: dict,
    component_manifest_path: Path,
    material_manifest_path: Path,
) -> Dict[str, object]:
    comp_manifest = json.loads(component_manifest_path.read_text(encoding="utf-8"))
    mat_manifest = json.loads(material_manifest_path.read_text(encoding="utf-8"))

    qa = report["qa"]
    tex = report["textures"]
    part_names = {p["name"] for p in qa["parts"]}
    assigned_mats = set(qa["materials"])

    missing_components: List[str] = []
    unimplemented: List[str] = []
    for c in comp_manifest.get("components", []):
        cname = c["name"]
        if c.get("status") == "not_implemented":
            unimplemented.append(cname)
        elif cname not in part_names:
            missing_components.append(cname)

    declared_mats = set(mat_manifest.get("materials", {}).keys())
    unused_materials = sorted(declared_mats - assigned_mats)

    errors: List[str] = []
    if missing_components:
        errors.append(f"Missing components in GLB: {missing_components}")
    if qa["hasInvertedFaces"]:
        errors.append(f"Inverted faces detected: {qa['invertedParts']}")
    if qa["degenerateTriangles"] > 0:
        errors.append(f"Degenerate triangles: {qa['degenerateTriangles']}")
    if qa["nonManifoldEdges"] > 0:
        errors.append(f"Non-manifold edges: {qa['nonManifoldEdges']}")
    if qa["doubleSidedParts"]:
        errors.append(f"Unexpected DoubleSide materials: {qa['doubleSidedParts']}")
    if not qa["allPartsHaveUV"]:
        errors.append("One or more parts are missing UV coordinates")
    if not qa["groundedAtY0"]:
        errors.append("Model is not grounded at Y=0")
    if not tex["withinBudget"]:
        errors.append(f"Texture budget exceeded: {tex['totalKB']} KB > {tex['budgetKB']} KB")

    return {
        "asset": comp_manifest.get("asset"),
        "passed": len(errors) == 0,
        "errors": errors,
        "missingComponents": missing_components,
        "unimplementedComponents": unimplemented,
        "unusedMaterials": unused_materials,
        "componentCountManifest": len(comp_manifest.get("components", [])),
        "componentCountGLB": len(part_names),
        "textureKB": tex["totalKB"],
        "budgetKB": tex["budgetKB"],
    }
