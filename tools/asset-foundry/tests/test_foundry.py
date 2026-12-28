"""Automated tests for Hotel3D Asset Foundry v2."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import trimesh

FOUNDRY_ROOT = Path(__file__).resolve().parent.parent
if str(FOUNDRY_ROOT) not in sys.path:
    sys.path.insert(0, str(FOUNDRY_ROOT))

from foundry.components import curved_spout, drain_ring, ferrule_leg, harp_frame, knob, lever_handle, piping_loop
from foundry.inspector import diagnose_mesh_orientation, inspect_scene
from foundry.mesh_ops import (
    beveled_box,
    ensure_outward_normals,
    extrude_profile,
    lathe,
    loft,
    mirror_mesh,
    revolved_solid,
    rounded_rect_ring,
    sculpted_cushion,
    solidify_shell,
    sweep_tube,
)


def test_detect_inverted_closed_mesh():
    box = trimesh.creation.box(extents=[1.0, 1.0, 1.0])
    assert diagnose_mesh_orientation(box)["orientationStatus"] == "ok"
    inv = box.copy()
    inv.invert()
    diag = diagnose_mesh_orientation(inv)
    assert diag["orientationStatus"] == "inverted", f"Expected inverted, got {diag}"
    assert diag["signedVolume"] < 0
    fixed = ensure_outward_normals(inv)
    assert diagnose_mesh_orientation(fixed)["orientationStatus"] == "ok"
    assert fixed.volume > 0


def test_detect_inverted_open_mesh():
    shell = sculpted_cushion([0.5, 0.2, 0.4], segments=(12, 8), roundness=0.4)
    assert diagnose_mesh_orientation(shell)["orientationStatus"] == "ok"
    inv = shell.copy()
    inv.invert()
    diag = diagnose_mesh_orientation(inv)
    assert diag["orientationStatus"] == "inverted", f"Expected inverted open mesh, got {diag}"
    fixed = ensure_outward_normals(inv, prefer_centroid=True)
    assert diagnose_mesh_orientation(fixed)["orientationStatus"] == "ok"


def test_new_geometry_operators():
    ops = [
        ("beveled_box", beveled_box([0.4, 0.2, 0.3], bevel=0.02, segments=2)),
        ("revolved_solid", revolved_solid([(0.1, 0.0), (0.15, 0.2), (0.08, 0.4)], segments=16)),
        ("solidify_shell", solidify_shell(lathe([(0.15, 0.0), (0.18, 0.25)], segments=16, cap_ends=False), thickness=0.01)),
        ("loft", loft([rounded_rect_ring(0.4, 0.3, 0.04, y=0.0), rounded_rect_ring(0.3, 0.2, 0.04, y=0.3)])),
        ("extrude_profile", extrude_profile([(-0.1, -0.1), (0.1, -0.1), (0.15, 0.0), (0.0, 0.12), (-0.1, 0.05)], height=0.2)),
        ("sweep_tube", sweep_tube([[0, 0, 0], [0, 0.2, 0], [0.1, 0.3, 0.1], [0.2, 0.2, 0.1]], radius=0.015)),
        ("sculpted_cushion", sculpted_cushion([0.5, 0.15, 0.4], segments=(12, 8), roundness=0.3)),
        ("mirror_mesh", mirror_mesh(revolved_solid([(0.05, 0.0), (0.03, 0.2)], segments=12), axis="x")),
        ("curved_spout", curved_spout()),
        ("drain_ring", drain_ring()),
        ("knob", knob()),
        ("lever_handle", lever_handle()),
        ("piping_loop", piping_loop(0.4, 0.4)),
        ("harp_frame", harp_frame()),
    ]
    for name, m in ops:
        diag = diagnose_mesh_orientation(m)
        assert diag["orientationStatus"] != "inverted", f"{name} is inverted: {diag}"
        assert diag["degenerateTriangles"] == 0, f"{name} has degenerate tris: {diag}"
        assert diag["nonManifoldEdges"] == 0, f"{name} has non-manifold edges: {diag}"
        assert hasattr(m.visual, "uv") and m.visual.uv is not None, f"{name} missing UVs"

    shaft, ferr = ferrule_leg()
    assert diagnose_mesh_orientation(shaft)["orientationStatus"] == "ok"
    assert diagnose_mesh_orientation(ferr)["orientationStatus"] == "ok"


def test_final_four_glbs():
    out_dir = FOUNDRY_ROOT / "out" / "foundry_v2"
    for name in ["hotel_bed_ref", "sink", "chair", "table_lamp"]:
        glb = out_dir / f"{name}.glb"
        assert glb.exists(), f"Missing GLB: {glb}"
        scene = trimesh.load(str(glb), force="scene")
        qa = inspect_scene(scene, glb_path=glb)
        assert not qa["hasInvertedFaces"], f"{name} has inverted faces: {qa['invertedParts']}"
        assert qa["degenerateTriangles"] == 0, f"{name} has degenerate triangles"
        assert qa["nonManifoldEdges"] == 0, f"{name} has non-manifold edges"
        assert len(qa["doubleSidedParts"]) == 0, f"{name} uses DoubleSide: {qa['doubleSidedParts']}"
        assert qa["allPartsHaveUV"], f"{name} missing UVs"
        assert qa["groundedAtY0"], f"{name} not grounded at Y=0"

        rep_path = out_dir / f"{name}_report.json"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["textures"]["withinBudget"], f"{name} exceeds 600 KB texture budget"


if __name__ == "__main__":
    test_detect_inverted_closed_mesh()
    test_detect_inverted_open_mesh()
    test_new_geometry_operators()
    test_final_four_glbs()
    print("ALL ASSET FOUNDRY TESTS PASSED (4/4 test suites)")
