#!/usr/bin/env python3
"""Hotel3D Asset Foundry CLI.

Usage:
  python3 tools/asset-foundry/foundry.py build specs/hotel_bed.json
  python3 tools/asset-foundry/foundry.py inspect out/hotel_bed/hotel_bed.glb
  python3 tools/asset-foundry/foundry.py render out/hotel_bed/hotel_bed.glb
  python3 tools/asset-foundry/foundry.py verify out/hotel_bed/hotel_bed.glb
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import trimesh

# Ensure local package import works regardless of cwd
sys.path.insert(0, str(Path(__file__).resolve().parent))

from foundry.builder import build_from_spec
from foundry.inspector import inspect_scene
from foundry.materials import TEXTURE_BUDGET_BYTES
from foundry.compare import compare_sheets
from foundry.manifest_validator import validate_against_manifests, validate_spatial_manifest
from foundry.model_runner import run_python_model
from foundry.renderer import render_all_views
from foundry.review import render_sheet_for, run_review
from foundry.spatial import analyse_glb


def cmd_build(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).resolve()
    spec_name = spec_path.stem
    out_dir = Path(args.out).resolve() if args.out else spec_path.parent.parent / "out" / spec_name
    out_dir.mkdir(parents=True, exist_ok=True)

    scene, registry, spec = build_from_spec(spec_path, out_dir)
    glb_path = out_dir / f"{spec_name}.glb"
    glb_bytes = scene.export(file_type="glb")
    glb_path.write_bytes(glb_bytes)

    mesh_report = inspect_scene(scene, glb_path=glb_path)
    tex_report = registry.budget_report()
    renders = render_all_views(scene, out_dir / "renders") if not args.no_render else {}

    report = {
        "asset": spec_name,
        "spec": str(spec_path),
        "glb": str(glb_path),
        "mesh": mesh_report,
        "textures": tex_report,
        "renders": renders,
        "status": "PASS" if tex_report["withinBudget"] else "FAIL_TEXTURE_BUDGET",
    }
    report_path = out_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"[FOUNDRY] Built {spec_name} -> {glb_path}")
    print(f"  Meshes: {mesh_report['meshCount']} | Verts: {mesh_report['totalVertices']} | Tris: {mesh_report['totalTriangles']}")
    print(f"  Dims (m): {mesh_report['dimensionsM']} | Grounded Y=0: {mesh_report['groundedAtY0']} | UVs OK: {mesh_report['allPartsHaveUV']}")
    print(f"  GLB Size: {mesh_report['glbSizeKB']} KB")
    print(f"  Unique Textures: {tex_report['uniqueTextureCount']} | Total: {tex_report['totalKB']} KB / {tex_report['budgetKB']} KB -> {'PASS' if tex_report['withinBudget'] else 'OVER BUDGET'}")
    for t in tex_report["textures"]:
        print(f"    - {t['name']} ({t['width']}x{t['height']} {t['format']}): {t['sizeKB']} KB")
    if renders:
        print(f"  Renders: {len(renders)} views saved to {out_dir / 'renders'}")
    print(f"  Report: {report_path}")
    return 0 if tex_report["withinBudget"] else 2


def cmd_inspect(args: argparse.Namespace) -> int:
    glb_path = Path(args.glb).resolve()
    scene = trimesh.load(glb_path, force="scene")
    report = inspect_scene(scene, glb_path=glb_path)
    print(json.dumps(report, indent=2))
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    glb_path = Path(args.glb).resolve()
    out_dir = Path(args.out).resolve() if args.out else glb_path.parent / "renders"
    scene = trimesh.load(glb_path, force="scene")
    paths = render_all_views(scene, out_dir)
    print(json.dumps(paths, indent=2))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    glb_path = Path(args.glb).resolve()
    report_path = glb_path.parent / "report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        ok = report["textures"]["totalBytes"] <= TEXTURE_BUDGET_BYTES and report["mesh"]["allPartsHaveUV"]
        print(f"[VERIFY] {glb_path.name}: {'PASS' if ok else 'FAIL'} "
              f"(tex {report['textures']['totalKB']} KB / 600 KB, glb {report['mesh']['glbSizeKB']} KB, "
              f"tris {report['mesh']['totalTriangles']})")
        return 0 if ok else 1
    scene = trimesh.load(glb_path, force="scene")
    m = inspect_scene(scene, glb_path=glb_path)
    print(f"[VERIFY] {glb_path.name}: glb {m['glbSizeKB']} KB, tris {m['totalTriangles']}, UVs OK: {m['allPartsHaveUV']}")
    return 0


def _manifest_for(asset: str, explicit: str | None) -> Path | None:
    if explicit:
        return Path(explicit).resolve()
    default = Path("docs/pilot4/refs") / asset / "component_manifest.json"
    return default.resolve() if default.exists() else None


def cmd_build_model(args: argparse.Namespace) -> int:
    script_path = Path(args.script).resolve()
    out_dir = Path(args.out).resolve() if args.out else script_path.parent.parent / "out" / script_path.stem
    manifest = _manifest_for(script_path.stem, args.manifest)
    report = run_python_model(script_path, out_dir, render_views=not args.no_render, component_manifest=manifest)
    qa = report["qa"]
    tex = report["textures"]
    print(f"[PYMODEL] {script_path.stem}: glb {qa['glbSizeKB']} KB, tris {qa['totalTriangles']}, "
          f"meshes {qa['meshCount']}, UVs OK: {qa['allPartsHaveUV']}, grounded: {qa['groundedAtY0']}, "
          f"tex {tex['totalKB']} KB / {tex['budgetKB']} KB (build {report['buildId']})")
    spatial = report.get("spatial")
    if spatial:
        print(f"[SPATIAL] {spatial['parts']} parts, {spatial['relationshipCount']} relationships, "
              f"{spatial['pairsTested']} pairs tested -> {'PASS' if spatial['passed'] else 'FAIL'} "
              f"({spatial['majorFindings']} major)")
        for f in spatial["findings"][:12]:
            print(f"  ! {f['code']} [{f['defectClass']}] {f['message']}")
    if manifest is None:
        print("[SPATIAL] no component manifest found - spatial diagnostics skipped (pass --manifest)")
    print(f"[PYMODEL] report: {out_dir / (script_path.stem + '_report.json')}")
    return 0 if (spatial is None or spatial["passed"]) else 3


def cmd_spatial(args: argparse.Namespace) -> int:
    report = analyse_glb(Path(args.glb), Path(args.manifest))
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[SPATIAL] {report['asset']}: {report['parts']} parts, {report['relationshipCount']} relationships, "
          f"{report['pairsTested']} pairs tested -> {'PASS' if report['passed'] else 'FAIL'} "
          f"({report['majorFindings']} major)")
    for f in report["findings"]:
        print(f"  ! {f['code']} [{f['defectClass']}] {f['message']}")
    return 0 if report["passed"] else 3


def cmd_compare(args: argparse.Namespace) -> int:
    summary = compare_sheets(Path(args.reference), Path(args.render), Path(args.out), prefix=args.prefix)
    print(f"[COMPARE] mean IoU {summary['meanIoU']:.3f}, min {summary['minIoU']:.3f}, "
          f"max aspect error {summary['maxAspectErrorPct']:.1f}%")
    for v in summary["views"]:
        print(f"  - {v['view']:7s} IoU {v['silhouetteIoU']:.3f}  aspect err {v['aspectErrorPct']:.1f}%")
    for k, v in summary["images"].items():
        print(f"  {k}: {v}")
    return 0


def cmd_review_model(args: argparse.Namespace) -> int:
    asset = args.asset.lower()
    refs = Path("docs/pilot4/refs") / asset
    comp = Path(args.component_manifest) if args.component_manifest else refs / "component_manifest.json"
    mat = Path(args.material_manifest) if args.material_manifest else refs / "material_manifest.json"
    reference = args.reference
    if reference is None and comp.exists():
        manifest = json.loads(comp.read_text(encoding="utf-8"))
        candidate = manifest.get("referenceSheet")
        if candidate:
            reference = candidate
    render_sheet = Path(args.render_sheet) if args.render_sheet else None
    if args.new_render or render_sheet is None:
        out_dir = Path("docs/pilot4/sixview")
        render_sheet = render_sheet_for(Path(args.glb), asset, out_dir)
    report = run_review(
        asset=asset,
        glb_path=Path(args.glb),
        component_manifest=comp,
        material_manifest=mat,
        reference=Path(reference) if reference else None,
        docs_root=Path(args.docs),
        reviewer=args.reviewer,
        modeler=args.modeler,
        render_sheet=render_sheet,
        build_report=Path(args.build_report) if args.build_report else None,
        iou_accept=args.iou,
        accept=args.accept,
        notes=args.notes,
    )
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2), encoding="utf-8")
    comp_summary = report.get("comparison") or {}
    print(f"[REVIEW] round {report['round']} build {report['reviewedBuild']['sha256'][:12]} "
          f"-> {report['verdict'].upper()}")
    if comp_summary:
        print(f"  visual: mean IoU {comp_summary['meanIoU']:.3f}, min {comp_summary['minIoU']:.3f}")
    print(f"  findings: {report['openFindings']} open, {report['majorFindings']} major, "
          f"{len(report['acceptedLimitations'])} accepted limitation(s)")
    for f in report["findings"]:
        tier = "ACCEPTED" if f["status"] == "accepted-limitation" else f["severity"].upper()
        print(f"  ! [{tier}] {f['code']} [{f['defectClass']}] {f['message']}")
    if report["resolvedFromPreviousRound"]:
        for r in report["resolvedFromPreviousRound"]:
            print(f"  + resolved: {r['key']}")
    print(f"  review file: {report['reviewFile']}")
    return 0 if report["verdict"] == "approved" else 4


def main() -> int:
    p = argparse.ArgumentParser(description="Hotel3D Asset Foundry CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    pb = sub.add_parser("build", help="Build GLB, compress textures, inspect & render from JSON spec")
    pb.add_argument("spec", help="Path to asset JSON specification")
    pb.add_argument("--out", help="Output directory (default: out/<spec_name>)")
    pb.add_argument("--no-render", action="store_true", help="Skip headless preview rendering")
    pb.set_defaults(func=cmd_build)

    pm = sub.add_parser("build-model", help="Build GLB from a Python model script in models/ (foundry ops)")
    pm.add_argument("script", help="Path to a models/<name>.py exposing build_model(registry)")
    pm.add_argument("--out", help="Output directory (default: out/<script_stem>)")
    pm.add_argument("--no-render", action="store_true", help="Skip headless preview rendering")
    pm.add_argument("--manifest", help="Component manifest for spatial diagnostics (default: docs/pilot4/refs/<name>/)")
    pm.set_defaults(func=cmd_build_model)

    pi = sub.add_parser("inspect", help="Inspect geometry statistics of a GLB")
    pi.add_argument("glb", help="Path to GLB file")
    pi.set_defaults(func=cmd_inspect)

    pr = sub.add_parser("render", help="Render multi-angle preview PNGs of a GLB")
    pr.add_argument("glb", help="Path to GLB file")
    pr.add_argument("--out", help="Output directory for PNGs")
    pr.set_defaults(func=cmd_render)

    pv = sub.add_parser("verify", help="Verify texture budget & QA checks")
    pv.add_argument("glb", help="Path to GLB file")
    pv.set_defaults(func=cmd_verify)

    ps = sub.add_parser("spatial", help="Run spatial-integrity diagnostics against a component manifest")
    ps.add_argument("glb", help="Path to GLB file")
    ps.add_argument("--manifest", required=True, help="Path to component_manifest.json")
    ps.add_argument("--json", help="Write the full report to this path")
    ps.set_defaults(func=cmd_spatial)

    pc = sub.add_parser("compare", help="Matched-camera reference vs exported-GLB comparison evidence")
    pc.add_argument("reference", help="Original reference image")
    pc.add_argument("render", help="Six-view render sheet of the exported GLB")
    pc.add_argument("--out", required=True, help="Output directory for comparison images")
    pc.add_argument("--prefix", default="comparison", help="File name prefix")
    pc.set_defaults(func=cmd_compare)

    pv2 = sub.add_parser("review-model", help="Independent review round (fresh audit of the exported GLB)")
    pv2.add_argument("asset", help="Asset id, e.g. chair")
    pv2.add_argument("--glb", required=True, help="Exported GLB to review")
    pv2.add_argument("--component-manifest", help="Default: docs/pilot4/refs/<asset>/component_manifest.json")
    pv2.add_argument("--material-manifest", help="Default: docs/pilot4/refs/<asset>/material_manifest.json")
    pv2.add_argument("--reference", help="Original reference image (default: manifest referenceSheet)")
    pv2.add_argument("--render-sheet", help="Six-view sheet of the GLB (default: docs/pilot4/sixview/<asset>.png)")
    pv2.add_argument("--build-report", help="Build report JSON (for texture accounting)")
    pv2.add_argument("--docs", default="docs", help="Docs root")
    pv2.add_argument("--reviewer", default="independent-reviewer", help="Reviewer identity (must differ from modeler)")
    pv2.add_argument("--modeler", default="modeling-agent", help="Modeling agent identity")
    pv2.add_argument("--iou", type=float, default=0.90, help="Minimum silhouette IoU per view")
    pv2.add_argument("--accept", action="append", default=[], help="Accept a finding as a limitation: CODE:reason")
    pv2.add_argument("--notes", default="", help="Reviewer notes for this round")
    pv2.add_argument("--new-render", action="store_true", help="Render the six-view sheet from the GLB before comparing")
    pv2.add_argument("--json", help="Copy the review round JSON to this path")
    pv2.set_defaults(func=cmd_review_model)

    args = p.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
