"""Deterministic validator comparing an exported GLB + QA report against
`component_manifest.json` and `material_manifest.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from .spatial import RELATIONSHIP_KINDS

SPATIAL_CHECK_TYPES = (
    "outlet_over_opening",
    "within_opening",
    "rests_on",
    "supported_by",
    "ground_contact",
    "above_plane",
    "clearance",
    "axis_aligned",
)


def validate_spatial_manifest(comp_manifest: dict) -> Dict[str, object]:
    """Validate the spatial-integrity blocks of a component manifest.

    Structural (schema-level) problems are errors; missing spatial documentation
    is reported as a coverage error so that a manifest can never silently skip
    the spatial-relationship requirement.
    """
    errors: List[str] = []
    warnings: List[str] = []
    components = comp_manifest.get("components", [])
    names = {c.get("name") for c in components}
    with_spatial = 0
    relationship_count = 0

    for c in components:
        cname = c.get("name")
        spatial = c.get("spatial") or {}
        rels = spatial.get("relationships", [])
        if rels:
            with_spatial += 1
        for rel in rels:
            relationship_count += 1
            kind = rel.get("kind")
            target = rel.get("target")
            if kind not in RELATIONSHIP_KINDS:
                errors.append(f"{cname}: unknown spatial relationship kind '{kind}'")
            if not target:
                errors.append(f"{cname}: spatial relationship '{kind}' has no target")
            elif target == cname:
                errors.append(f"{cname}: spatial relationship '{kind}' targets itself")
            elif target not in names:
                errors.append(f"{cname}: spatial relationship '{kind}' targets unknown component '{target}'")
        if spatial.get("envelope") and not spatial.get("envelopeReason"):
            errors.append(f"{cname}: declares itself a construction envelope without an envelopeReason")
        orientation = spatial.get("orientation")
        if orientation is not None:
            axis = str(orientation.get("longAxis", "")).lower()
            if axis and axis not in ("x", "y", "z"):
                errors.append(f"{cname}: orientation.longAxis must be x/y/z, got '{axis}'")

    for check in comp_manifest.get("spatialChecks", []):
        ctype = check.get("type")
        cid = check.get("id", "<unnamed>")
        if ctype not in SPATIAL_CHECK_TYPES:
            errors.append(f"spatialChecks[{cid}]: unknown type '{ctype}'")
        for field in ("part", "target"):
            ref = check.get(field)
            if ref and ref not in names:
                errors.append(f"spatialChecks[{cid}]: {field} '{ref}' is not declared in components")
        for ref in check.get("parts", []) or []:
            if ref not in names:
                errors.append(f"spatialChecks[{cid}]: part '{ref}' is not declared in components")

    for entry in comp_manifest.get("intentionalIntersections", []):
        pair = entry.get("parts", [])
        if len(pair) != 2:
            errors.append("intentionalIntersections entries must list exactly two parts")
        for ref in pair:
            if ref not in names:
                errors.append(f"intentionalIntersections: unknown component '{ref}'")
        if not entry.get("reason"):
            warnings.append(f"intentionalIntersections {pair}: no reference-based reason recorded")

    if not relationship_count:
        errors.append(
            "No spatial relationships declared: every manifest must document support, attachment, "
            "contact and clearance relationships (AGENTS.md spatial integrity rules)"
        )
    elif with_spatial < max(1, len(components) // 3):
        warnings.append(
            f"Only {with_spatial}/{len(components)} components declare spatial relationships"
        )

    return {
        "passed": not errors,
        "errors": errors,
        "warnings": warnings,
        "relationshipCount": relationship_count,
        "componentsWithSpatial": with_spatial,
        "componentCount": len(components),
        "spatialCheckCount": len(comp_manifest.get("spatialChecks", [])),
    }


def validate_against_manifests(
    report: dict,
    component_manifest_path: Path,
    material_manifest_path: Path,
) -> Dict[str, object]:
    comp_manifest = json.loads(component_manifest_path.read_text(encoding="utf-8"))
    mat_manifest = json.loads(material_manifest_path.read_text(encoding="utf-8"))
    spatial_manifest = validate_spatial_manifest(comp_manifest)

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
    errors.extend(spatial_manifest["errors"])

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
        "spatial": spatial_manifest,
        "spatialErrors": spatial_manifest["errors"],
        "spatialWarnings": spatial_manifest["warnings"],
    }
