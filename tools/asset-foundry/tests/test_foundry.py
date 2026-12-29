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

from foundry.compare import compare_sheets, silhouette
from foundry.components import curved_spout, drain_ring, ferrule_leg, harp_frame, knob, lever_handle, piping_loop
from foundry.inspector import diagnose_mesh_orientation, inspect_scene
from foundry.manifest_validator import validate_spatial_manifest
from foundry.review import run_review
from foundry.spatial import analyse_spatial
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




# --------------------------------------------------------------------------- #
# spatial integrity, comparison and independent review
# --------------------------------------------------------------------------- #
def _box(name, size, translation, material=None):
    mesh = trimesh.creation.box(extents=size)
    mesh.apply_translation(translation)
    return mesh


def _spatial_scene(boxes):
    scene = trimesh.Scene()
    for name, mesh in boxes:
        scene.add_geometry(mesh.copy(), node_name=name, geom_name=name)
    return scene


def test_spatial_detects_floating_and_gap():
    seat = _box("seat", [0.50, 0.04, 0.50], [0.0, 0.40, 0.0])
    legs = _box("legs", [0.44, 0.38, 0.44], [0.0, 0.19, 0.0])
    orphan = _box("orphan", [0.06, 0.06, 0.06], [0.0, 1.20, 0.0])

    manifest = {
        "asset": "spatial_test",
        "components": [
            {"name": "legs", "level": "A", "material": "m", "technique": "box", "status": "built",
             "spatial": {"relationships": [{"kind": "connected_to", "target": "seat"}]}},
            {"name": "seat", "level": "A", "material": "m", "technique": "box", "status": "built"},
            {"name": "orphan", "level": "B", "material": "m", "technique": "box", "status": "built"},
        ],
        "spatialChecks": [{"id": "feet", "type": "ground_contact", "parts": ["legs"]}],
    }
    report = analyse_spatial(_spatial_scene([("seat", seat), ("legs", legs), ("orphan", orphan)]), manifest)
    codes = {f["code"] for f in report["findings"]}
    assert "floating_component" in codes, report["findings"]
    assert report["passed"] is False

    # a declared gap must be reported when the claim is false
    far = _box("seat", [0.10, 0.04, 0.10], [0.0, 0.80, 0.0])
    report2 = analyse_spatial(_spatial_scene([("seat", far), ("legs", legs)]), manifest)
    codes2 = {f["code"] for f in report2["findings"]}
    assert codes2 & {"gap_between_connected", "missing_support"}, report2["findings"]


def test_spatial_detects_intersection_and_orientation():
    base = _box("base", [0.40, 0.10, 0.40], [0.0, 0.05, 0.0])
    post = _box("post", [0.06, 0.60, 0.06], [0.0, 0.30, 0.0])
    buried = _box("buried", [0.08, 0.08, 0.08], [0.0, 0.05, 0.0])  # inside base, undeclared

    manifest = {
        "asset": "spatial_test2",
        "components": [
            {"name": "base", "level": "A", "material": "m", "technique": "box", "status": "built"},
            {"name": "post", "level": "A", "material": "m", "technique": "box", "status": "built",
             "spatial": {"relationships": [{"kind": "rests_on", "target": "base"}],
                         "orientation": {"longAxis": "x"}}},
            {"name": "buried", "level": "B", "material": "m", "technique": "box", "status": "built"},
        ],
        "spatialChecks": [{"id": "floor", "type": "ground_contact", "parts": ["base"]}],
    }
    report = analyse_spatial(_spatial_scene([("base", base), ("post", post), ("buried", buried)]), manifest)
    codes = {f["code"] for f in report["findings"]}
    assert "unintended_intersection" in codes, report["findings"]
    assert "incorrect_orientation" in codes, report["findings"]

    # the same overlap is legal once declared with a reference-based reason
    manifest["intentionalIntersections"] = [{"parts": ["base", "buried"], "reason": "test: deliberate embed"}]
    report2 = analyse_spatial(_spatial_scene([("base", base), ("post", post), ("buried", buried)]), manifest)
    pairs = [sorted(f["parts"]) for f in report2["findings"] if f["code"] == "unintended_intersection"]
    assert ["base", "buried"] not in pairs, report2["findings"]


def test_outlet_over_opening_check() -> None:
    from foundry.components import curved_spout
    from foundry.mesh_ops import apply_transform, revolved_solid, beveled_box

    counter = beveled_box([0.60, 0.03, 0.50], bevel=0.002, segments=2)
    counter.apply_translation([0.0, 0.80, 0.0])
    bowl = revolved_solid(
        [(0.0, 0.0), (0.09, 0.0), (0.15, 0.09), (0.16, 0.11), (0.14, 0.11), (0.13, 0.085), (0.0, 0.02)],
        segments=32,
    )
    bowl.apply_translation([0.0, 0.83, 0.0])
    riser = revolved_solid([(0.0, 0.0), (0.015, 0.0), (0.015, 0.06), (0.0, 0.06)], segments=20)
    riser = apply_transform(riser, position=(0.20, 0.83, -0.12))
    good = apply_transform(curved_spout(height=0.24, reach=0.17, radius=0.012, segments=20, arc_steps=18),
                           position=(0.20, 0.88, -0.12), rotation_deg=(0.0, -55.0, 0.0))
    bad = apply_transform(curved_spout(height=0.24, reach=0.17, radius=0.012, segments=20, arc_steps=18),
                          position=(0.20, 0.88, -0.12), rotation_deg=(0.0, 90.0, 0.0))

    manifest = {
        "asset": "faucet_test",
        "components": [
            {"name": "counter", "level": "A", "material": "m", "technique": "box", "status": "built"},
            {"name": "basin", "level": "A", "material": "m", "technique": "lathe", "status": "built"},
            {"name": "faucet_riser", "level": "B", "material": "m", "technique": "lathe", "status": "built"},
            {"name": "faucet_spout", "level": "A", "material": "m", "technique": "sweep", "status": "built"},
        ],
        "spatialChecks": [{"id": "outlet", "type": "outlet_over_opening", "part": "faucet_spout",
                           "body": "faucet_riser", "target": "basin", "openingFrac": 0.94,
                           "minHeightAboveRim": 0.0}],
    }
    ok = analyse_spatial(_spatial_scene([("counter", counter), ("basin", bowl), ("faucet_riser", riser), ("faucet_spout", good)]), manifest)
    assert not [f for f in ok["findings"] if f.get("checkId") == "outlet"], ok["findings"]

    wrong = analyse_spatial(_spatial_scene([("counter", counter), ("basin", bowl), ("faucet_riser", riser), ("faucet_spout", bad)]), manifest)
    assert [f for f in wrong["findings"] if f.get("checkId") == "outlet"], "spout pointing away from the bowl must fail"


def test_spatial_manifest_validation():
    base = {"asset": "t", "components": [
        {"name": "a", "level": "A", "material": "m", "technique": "x", "status": "built"},
        {"name": "b", "level": "B", "material": "m", "technique": "x", "status": "built"},
    ]}
    no_spatial = validate_spatial_manifest(base)
    assert not no_spatial["passed"] and any("No spatial relationships" in e for e in no_spatial["errors"])

    base["components"][1]["spatial"] = {"relationships": [{"kind": "floats_above", "target": "a"}]}
    bad_kind = validate_spatial_manifest(base)
    assert any("unknown spatial relationship kind" in e for e in bad_kind["errors"])

    base["components"][1]["spatial"] = {"relationships": [{"kind": "attached_to", "target": "ghost"}]}
    bad_target = validate_spatial_manifest(base)
    assert any("unknown component 'ghost'" in e for e in bad_target["errors"])

    base["components"][1]["spatial"] = {"relationships": [{"kind": "attached_to", "target": "a"}]}
    assert validate_spatial_manifest(base)["passed"]


def test_compare_metrics_and_silhouette(tmp_path=None):
    from PIL import Image, ImageDraw

    tmp = Path(tmp_path) if tmp_path else FOUNDRY_ROOT / "out" / "test_compare"
    tmp.mkdir(parents=True, exist_ok=True)

    def sheet(object_size, path):
        img = Image.new("RGB", (900, 600), (200, 200, 200))
        draw = ImageDraw.Draw(img)
        for r in range(2):
            for c in range(3):
                cx = c * 300 + 150
                cy = r * 300 + 150
                w, h = object_size
                draw.rectangle([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2], fill=(40, 30, 20))
        img.save(path)
        return path

    ref = sheet((120, 260), tmp / "ref.png")
    same = sheet((120, 260), tmp / "same.png")
    other = sheet((240, 120), tmp / "other.png")

    identical = compare_sheets(ref, same, tmp, prefix="ident", views=("front", "rear", "left", "right", "top", "bottom"))
    assert identical["minIoU"] > 0.95, identical

    different = compare_sheets(ref, other, tmp, prefix="diff", views=("front", "rear", "left", "right", "top", "bottom"))
    assert different["meanIoU"] < identical["meanIoU"]

    mask = silhouette(Image.new("RGB", (50, 50), (200, 200, 200)))
    assert mask.sum() == 0


def test_independent_review_state_machine():
    base = _box("base", [0.30, 0.10, 0.30], [0.0, 0.05, 0.0])
    top = _box("top", [0.30, 0.10, 0.30], [0.0, 0.15, 0.0])
    scene = _spatial_scene([("base", base), ("top", top)])
    tmp = FOUNDRY_ROOT / "out" / "test_review"
    tmp.mkdir(parents=True, exist_ok=True)
    glb = tmp / "review_fixture.glb"
    scene.export(str(glb), file_type="glb")

    comp = tmp / "component_manifest.json"
    comp.write_text(json.dumps({
        "asset": "review_fixture",
        "components": [
            {"name": "base", "level": "A", "material": "m", "technique": "box", "status": "built"},
            {"name": "top", "level": "A", "material": "m", "technique": "box", "status": "built",
             "spatial": {"relationships": [{"kind": "rests_on", "target": "base"}]}},
        ],
        "spatialChecks": [{"id": "floor", "type": "ground_contact", "parts": ["base"]}],
    }), encoding="utf-8")
    mat = tmp / "material_manifest.json"
    mat.write_text(json.dumps({"asset": "review_fixture", "materials": {"m": {"preset": "plaster"}}}), encoding="utf-8")

    docs = tmp / "docs"
    six = docs / "pilot4" / "sixview"
    six.mkdir(parents=True, exist_ok=True)
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (900, 600), (200, 200, 200))
    d = ImageDraw.Draw(img)
    for r in range(2):
        for c in range(3):
            d.rectangle([c * 300 + 100, r * 300 + 60, c * 300 + 200, r * 300 + 240], fill=(40, 30, 20))
    (six / "review_fixture.png").parent.mkdir(parents=True, exist_ok=True)
    img.save(six / "review_fixture.png")
    close = docs / "pilot4" / "closeup"
    close.mkdir(parents=True, exist_ok=True)
    img.save(close / "review_fixture_closeup_a.png")
    img.save(close / "review_fixture_closeup_b.png")

    rev_path = docs / "pilot4" / "refs" / "review_fixture" / "review.json"
    if rev_path.exists():
        rev_path.unlink()

    # self-review is refused
    try:
        run_review(asset="review_fixture", glb_path=glb, component_manifest=comp, material_manifest=mat,
                   reference=None, docs_root=docs, out_path=docs / "pilot4" / "refs" / "review_fixture" / "review.json",
                   reviewer="modeling-agent", modeler="modeling-agent")
    except ValueError:
        pass
    else:
        raise AssertionError("self-review must be refused")

    round1 = run_review(asset="review_fixture", glb_path=glb, component_manifest=comp, material_manifest=mat,
                        reference=None, docs_root=docs,
                        out_path=rev_path, reviewer="independent-reviewer", make_evidence=False)
    assert round1["verdict"] == "disapproved"  # no matched-camera evidence yet
    assert any(f["code"] == "visual_evidence_missing" for f in round1["findings"])

    round2 = run_review(asset="review_fixture", glb_path=glb, component_manifest=comp, material_manifest=mat,
                        reference=six / "review_fixture.png", docs_root=docs,
                        out_path=rev_path, reviewer="independent-reviewer", make_evidence=False,
                        accept=["visual_mismatch:fixture synthetic sheet", "incorrect_proportions:fixture",
                                "missing_material:fixture boxes carry no material by construction",
                                "incorrect_texture:fixture boxes carry no UVs by construction"])
    assert round2["round"] == 2
    assert round2["verdict"] == "approved", round2["findings"]
    assert round2["resolvedFromPreviousRound"], round2


if __name__ == "__main__":
    test_detect_inverted_closed_mesh()
    test_detect_inverted_open_mesh()
    test_new_geometry_operators()
    test_final_four_glbs()
    test_spatial_detects_floating_and_gap()
    test_spatial_detects_intersection_and_orientation()
    test_outlet_over_opening_check()
    test_spatial_manifest_validation()
    test_compare_metrics_and_silhouette()
    test_independent_review_state_machine()
    print("ALL ASSET FOUNDRY TESTS PASSED (10/10 test suites)")
