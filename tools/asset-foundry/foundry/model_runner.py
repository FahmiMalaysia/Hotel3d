"""Runner for Python-scripted Asset Foundry models (`tools/asset-foundry/models/*.py`)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import uuid
from pathlib import Path
from typing import Dict, Any, Optional

import trimesh

from .inspector import inspect_scene
from .materials import MaterialRegistry
from .renderer import render_all_views
from .spatial import analyse_spatial


def run_python_model(
    script_path: Path,
    out_dir: Path,
    render_views: bool = True,
    component_manifest: Optional[Path] = None,
) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = script_path.stem
    tex_dir = out_dir / "textures"
    registry = MaterialRegistry(output_tex_dir=tex_dir)

    spec = importlib.util.spec_from_file_location(f"foundry_model_{stem}", str(script_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load model script: {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    scene: trimesh.Scene = module.build_model(registry)
    # Ground to Y=0
    bounds = scene.bounds
    if bounds is not None:
        min_y = float(bounds[0][1])
        if abs(min_y) > 1e-6:
            scene.apply_transform(trimesh.transformations.translation_matrix([0.0, -min_y, 0.0]))

    glb_path = out_dir / f"{stem}.glb"
    scene.export(str(glb_path), file_type="glb")

    # Re-import exported GLB to verify post-export geometry & face orientation
    reloaded = trimesh.load(str(glb_path), force="scene")
    qa = inspect_scene(reloaded, glb_path=glb_path)
    tex_report = registry.budget_report()

    renders = {}
    if render_views:
        renders = render_all_views(reloaded, out_dir / "renders" / stem)

    spatial = None
    if component_manifest is not None and Path(component_manifest).exists():
        manifest = json.loads(Path(component_manifest).read_text(encoding="utf-8"))
        spatial = analyse_spatial(reloaded, manifest)

    report = {
        "model": stem,
        "script": str(script_path),
        "glb": str(glb_path),
        "buildId": uuid.uuid4().hex[:12],
        "glbSha256": hashlib.sha256(glb_path.read_bytes()).hexdigest(),
        "builtBy": "modeling-agent",
        "componentManifest": str(component_manifest) if component_manifest else None,
        "qa": qa,
        "textures": tex_report,
        "spatial": spatial,
        "renders": renders,
    }
    report_path = out_dir / f"{stem}_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
