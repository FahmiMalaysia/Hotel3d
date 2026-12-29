"""Independent model review stage (fresh-context, export-only audit).

Implements the "INDEPENDENT MODEL REVIEWER" rules:

* two distinct responsibilities — the modeling agent produces the GLB and its
  evidence and may never approve its own work; the reviewer inspects the
  *exported* GLB from a fresh context;
* the review never imports the model script, so it cannot inherit the modeling
  agent's assumptions;
* every round is appended to `<asset>/review.json` with the reviewed build
  hash, findings classified into the AGENTS.md defect vocabulary, and the
  verdict;
* a build cannot be approved while a major finding is open, while required
  visual evidence is missing, or while silhouette agreement stays below the
  acceptance threshold;
* corrections are tracked round over round (`open` → `resolved`), and genuine
  limitations must be declared explicitly, never silently dropped.

CLI: `python3 tools/asset-foundry/foundry.py review-model <asset> ...`
"""

from __future__ import annotations

import hashlib
import json
import os
import socket
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import trimesh

from .compare import compare_sheets
from .inspector import inspect_scene
from .manifest_validator import validate_against_manifests
from .spatial import analyse_spatial

DEFAULT_IOU_ACCEPT = 0.90
DEFAULT_ASPECT_TOL = 8.0
MIN_CLOSEUPS = 2


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _key(finding: dict) -> str:
    parts = "+".join(sorted(finding.get("parts") or []))
    return f"{finding.get('code')}|{parts}"


def _finding(
    code: str,
    defect_class: str,
    parts: Sequence[str],
    message: str,
    *,
    severity: str = "major",
    measured: Optional[dict] = None,
) -> dict:
    return {
        "code": code,
        "defectClass": defect_class,
        "severity": severity,
        "parts": list(parts),
        "message": message,
        "measured": measured or {},
        "status": "open",
    }


def _evidence_index(docs_root: Path, asset: str, render_sheet: Optional[Path]) -> dict:
    sixview = docs_root / "pilot4" / "sixview" / f"{asset}.png"
    if render_sheet is None and sixview.exists():
        render_sheet = sixview
    closeups = sorted((docs_root / "pilot4" / "closeup").glob(f"{asset}_closeup_*.png"))
    return {
        "sixView": str(render_sheet) if render_sheet and Path(render_sheet).exists() else None,
        "closeUps": [str(p) for p in closeups],
        "closeUpCount": len(closeups),
        "complete": bool(render_sheet and Path(render_sheet).exists()) and len(closeups) >= MIN_CLOSEUPS,
        "minimumCloseUps": MIN_CLOSEUPS,
    }


def _texture_report(glb_path: Path, build_report: Optional[Path]) -> dict:
    if build_report and Path(build_report).exists():
        try:
            return json.loads(Path(build_report).read_text(encoding="utf-8")).get("textures", {})
        except Exception:
            pass
    scene = trimesh.load(str(glb_path), force="scene")
    total = 0
    for name, geom in scene.geometry.items():
        mat = getattr(getattr(geom, "visual", None), "material", None)
        img = getattr(mat, "baseColorTexture", None) or getattr(mat, "image", None)
        if img is not None:
            import io

            buf = io.BytesIO()
            img.save(buf, format="PNG")
            total += len(buf.getvalue())
    return {"totalBytes": total, "totalKB": round(total / 1024.0, 2), "budgetKB": 600.0, "withinBudget": total <= 600 * 1024}


def run_review(
    *,
    asset: str,
    glb_path: Path,
    component_manifest: Path,
    material_manifest: Path,
    reference: Optional[Path],
    docs_root: Path = Path("docs"),
    out_path: Optional[Path] = None,
    reviewer: str = "independent-reviewer",
    modeler: str = "modeling-agent",
    render_sheet: Optional[Path] = None,
    build_report: Optional[Path] = None,
    iou_accept: float = DEFAULT_IOU_ACCEPT,
    aspect_tol: float = DEFAULT_ASPECT_TOL,
    accept: Sequence[str] = (),
    notes: str = "",
    make_evidence: bool = True,
) -> dict:
    """Run one independent review round and append it to `<asset>/review.json`."""
    asset = asset.lower()
    glb_path = Path(glb_path)
    docs_root = Path(docs_root)
    out_path = Path(out_path) if out_path else docs_root / "pilot4" / "refs" / asset / "review.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if reviewer.strip().lower() == modeler.strip().lower():
        raise ValueError(
            "Independence violation: the reviewer must differ from the modeling agent. "
            "Run the review as a separate stage/context (different --reviewer)."
        )

    glb_sha = sha256_file(glb_path)
    scene = trimesh.load(str(glb_path), force="scene")
    qa = inspect_scene(scene, glb_path=glb_path)
    tex = _texture_report(glb_path, build_report)
    manifest = json.loads(Path(component_manifest).read_text(encoding="utf-8"))
    spatial = analyse_spatial(scene, manifest)

    findings: List[dict] = []
    for f in spatial["findings"]:
        findings.append(
            {
                "code": f["code"],
                "defectClass": f["defectClass"],
                "severity": f["severity"],
                "parts": f["parts"],
                "message": f["message"],
                "measured": f["measured"],
                "status": "open",
                "source": "spatial",
            }
        )

    # manifest / material validation as review findings
    val = validate_against_manifests(
        {"qa": qa, "textures": tex}, Path(component_manifest), Path(material_manifest)
    )
    for name in val["missingComponents"]:
        findings.append(_finding("missing_geometry", "missing geometry", [name], f"Declared component '{name}' is absent from the exported GLB"))
    for name in val["unimplementedComponents"]:
        findings.append(_finding("missing_geometry", "missing geometry", [name], f"Component '{name}' is still marked not_implemented", severity="minor"))
    for name in val["unusedMaterials"]:
        findings.append(_finding("missing_material", "missing material", [name], f"Declared material '{name}' is not assigned to any part in the GLB"))
    if qa["hasInvertedFaces"]:
        findings.append(_finding("incorrect_geometry", "incorrect geometry", qa["invertedParts"], f"Inverted faces on {len(qa['invertedParts'])} part(s)"))
    if qa["degenerateTriangles"]:
        findings.append(_finding("incorrect_geometry", "incorrect geometry", [], f"{qa['degenerateTriangles']} degenerate triangles"))
    if qa["nonManifoldEdges"]:
        findings.append(_finding("incorrect_geometry", "incorrect geometry", [], f"{qa['nonManifoldEdges']} non-manifold edges"))
    if not qa["allPartsHaveUV"]:
        findings.append(_finding("incorrect_texture", "incorrect texture", [], "One or more parts have no UV coordinates"))
    if not qa["groundedAtY0"]:
        findings.append(_finding("incorrect_positioning", "incorrect positioning", [], "Asset is not grounded at Y=0"))
    if not tex.get("withinBudget", True):
        findings.append(_finding("incorrect_texture", "incorrect texture", [], f"Texture budget exceeded: {tex.get('totalKB')} KB"))

    # ---- matched-camera visual comparison --------------------------------
    evidence = _evidence_index(docs_root, asset, render_sheet)
    comparison = None
    if reference and Path(reference).exists() and evidence["sixView"]:
        comp_dir = docs_root / "pilot4" / "review" / asset
        try:
            comparison = compare_sheets(Path(reference), Path(evidence["sixView"]), comp_dir, prefix="comparison")
        except Exception as exc:  # pragma: no cover - defensive
            comparison = None
            findings.append(_finding("visual_evidence_missing", "incorrect geometry", [], f"Comparison render failed: {exc}", severity="minor"))
    if comparison:
        for view in comparison["views"]:
            if view["silhouetteIoU"] < iou_accept:
                findings.append(
                    _finding(
                        "visual_mismatch",
                        "incorrect geometry",
                        [view["view"]],
                        f"{view['view']} silhouette IoU {view['silhouetteIoU']:.3f} is below the {iou_accept:.2f} acceptance threshold",
                        measured=view,
                    )
                )
            if view["aspectErrorPct"] > aspect_tol:
                findings.append(
                    _finding(
                        "incorrect_proportions",
                        "incorrect proportions",
                        [view["view"]],
                        f"{view['view']} silhouette aspect differs from the reference by {view['aspectErrorPct']:.1f}%",
                        measured=view,
                    )
                )
    else:
        findings.append(
            _finding(
                "visual_evidence_missing",
                "incorrect geometry",
                [],
                "No matched-camera comparison was produced: reference image or six-view render is missing",
            )
        )

    if not evidence["complete"]:
        findings.append(
            _finding(
                "visual_evidence_missing",
                "incorrect geometry",
                [],
                f"Visual evidence incomplete: six-view sheet {'present' if evidence['sixView'] else 'MISSING'}, "
                f"{evidence['closeUpCount']} close-up(s) (need >= {MIN_CLOSEUPS})",
            )
        )

    # ---- explicit accepted limitations ----------------------------------
    accepted: List[dict] = []
    for spec in accept:
        code, _, rest = spec.partition(":")
        reason = rest.strip() or "documented limitation"
        accepted.append({"key": code, "reason": reason})

    for f in findings:
        k = _key(f)
        for acc in accepted:
            if acc["key"] and (k.startswith(acc["key"]) or acc["key"] == f["code"]):
                f["status"] = "accepted-limitation"
                f["acceptedReason"] = acc["reason"]
                f["severity"] = "minor"

    # ---- round bookkeeping ----------------------------------------------
    state = {"asset": asset, "reviewer": reviewer, "rounds": []}
    if out_path.exists():
        try:
            state = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            state = {"asset": asset, "reviewer": reviewer, "rounds": []}
    rounds = state.get("rounds", [])
    previous = rounds[-1] if rounds else None
    prev_open = {}
    if previous:
        for f in previous.get("findings", []):
            if f.get("status") == "open":
                prev_open[_key(f)] = f

    current_keys = {_key(f) for f in findings}
    resolved = []
    for k, f in prev_open.items():
        if k not in current_keys:
            resolved.append({"key": k, "message": f.get("message", ""), "resolvedInRound": len(rounds) + 1})

    blocker = [f for f in findings if f["severity"] == "major"]
    evidence_ok = evidence["complete"] and bool(comparison)
    verdict = "approved" if (not blocker and evidence_ok) else "disapproved"
    if verdict == "approved" and not comparison:
        verdict = "disapproved"

    round_entry = {
        "round": len(rounds) + 1,
        "timestamp": _now(),
        "reviewer": reviewer,
        "modeler": modeler,
        "reviewMode": "independent-export-audit",
        "reviewId": uuid.uuid4().hex[:12],
        "host": socket.gethostname(),
        "pid": os.getpid(),
        "reviewedBuild": {
            "glb": str(glb_path),
            "sha256": glb_sha,
            "glbKB": qa["glbSizeKB"],
            "triangles": qa["totalTriangles"],
            "meshes": qa["meshCount"],
        },
        "findings": findings,
        "resolvedFromPreviousRound": resolved,
        "comparison": comparison,
        "evidence": evidence,
        "spatial": {
            "parts": spatial["parts"],
            "relationshipCount": spatial["relationshipCount"],
            "pairsTested": spatial["pairsTested"],
            "passed": spatial["passed"],
            "byDefectClass": spatial["byDefectClass"],
        },
        "validation": val,
        "qa": {
            "groundedAtY0": qa["groundedAtY0"],
            "allPartsHaveUV": qa["allPartsHaveUV"],
            "invertedParts": qa["invertedParts"],
            "nonManifoldEdges": qa["nonManifoldEdges"],
            "degenerateTriangles": qa["degenerateTriangles"],
        },
        "textures": tex,
        "notes": notes,
        "verdict": verdict,
        "majorFindings": len(blocker),
        "openFindings": sum(1 for f in findings if f["status"] == "open"),
        "acceptedLimitations": [f["message"] for f in findings if f["status"] == "accepted-limitation"],
    }
    rounds.append(round_entry)
    state.update(
        {
            "asset": asset,
            "reviewer": reviewer,
            "modeler": modeler,
            "status": verdict,
            "currentRound": round_entry["round"],
            "reviewedBuildSha256": glb_sha,
            "rounds": rounds,
        }
    )
    out_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    round_entry["reviewFile"] = str(out_path)
    return round_entry


def render_sheet_for(glb_path: Path, asset: str, out_dir: Path, size: int = 720) -> Path:
    """Render the six-view sheet of the *exported* GLB via the texrender tool."""
    out_dir.mkdir(parents=True, exist_ok=True)
    script = Path(".tooling/texrender/texpreview.py")
    target = out_dir / f"{asset}.png"
    subprocess.run(
        [sys.executable, str(script), "--glb", str(glb_path), "--sheet", "--size", str(size), "--out", str(out_dir)],
        check=True,
    )
    return target
