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
from foundry.model_runner import run_python_model
from foundry.renderer import render_all_views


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


def cmd_build_model(args: argparse.Namespace) -> int:
    script_path = Path(args.script).resolve()
    out_dir = Path(args.out).resolve() if args.out else script_path.parent.parent / "out" / script_path.stem
    report = run_python_model(script_path, out_dir, render_views=not args.no_render)
    qa = report["qa"]
    tex = report["textures"]
    print(f"[PYMODEL] {script_path.stem}: glb {qa['glbSizeKB']} KB, tris {qa['totalTriangles']}, "
          f"meshes {qa['meshCount']}, UVs OK: {qa['allPartsHaveUV']}, grounded: {qa['groundedAtY0']}, "
          f"tex {tex['totalKB']} KB / {tex['budgetKB']} KB")
    print(f"[PYMODEL] report: {out_dir / (script_path.stem + '_report.json')}")
    return 0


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

    args = p.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
