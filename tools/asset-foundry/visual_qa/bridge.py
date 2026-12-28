#!/usr/bin/env python3
"""
Hotel3D Visual QA Screenshot-to-AI Bridge Helper.

Responsibilities:
1. Validate downloaded PNG artifacts from GitHub Actions (`hotel3d-visual-qa`).
2. Emit structured QA metadata pointing to exact PNG paths for the CURRENT AI
   agent to open with its native multimodal `read_file` tool.

IMPORTANT:
- This script does NOT perform AI vision, OCR, or fake image description.
- It sets `image_delivery_status = "pending_native_read_file"` and
  `visual_inspection_status = "pending"` until the active AI agent actually
  invokes `read_file` on each PNG and inspects the pixels.
"""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
from typing import Any


DEFAULT_ARTIFACT_DIR = Path("tools/asset-foundry/out/visual_qa")
MIN_PNG_BYTES = 5000


def read_png_dimensions(path: Path) -> tuple[int, int]:
    """Read (width, height) from a PNG IHDR header without extra dependencies."""
    with path.open("rb") as f:
        header = f.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG file: {path}")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def validate_target_artifacts(
    target: str,
    artifact_dir: Path = DEFAULT_ARTIFACT_DIR,
    run_id: str | None = None,
    commit_sha: str | None = None,
) -> dict[str, Any]:
    report_path = artifact_dir / "visual-qa-report.json"
    shots_dir = artifact_dir / "screenshots"

    result: dict[str, Any] = {
        "target": target,
        "run_id": run_id,
        "commit_sha": commit_sha,
        "artifact_dir": str(artifact_dir),
        "capture_status": "missing",
        "image_delivery_status": "pending_native_read_file",
        "visual_inspection_status": "pending",
        "validated_images": [],
        "inspected_images": [],
        "observations": [],
        "defects": [],
        "corrections_required": [],
        "errors": [],
    }

    if not shots_dir.exists():
        result["errors"].append(f"Screenshots directory not found: {shots_dir}")
        return result

    qa_report: dict[str, Any] | None = None
    if report_path.exists():
        try:
            qa_report = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            result["errors"].append(f"Failed to parse {report_path}: {exc}")

    matches = sorted(shots_dir.glob(f"{target}__*.png"))
    if not matches:
        result["errors"].append(f"No screenshots found for target '{target}' in {shots_dir}")
        return result

    all_valid = True
    for png in matches:
        size = png.stat().st_size
        entry: dict[str, Any] = {
            "filename": png.name,
            "path": str(png),
            "bytes": size,
            "valid": False,
        }
        try:
            w, h = read_png_dimensions(png)
            entry["width"] = w
            entry["height"] = h
            if size < MIN_PNG_BYTES:
                entry["error"] = f"PNG too small ({size} bytes) - likely blank"
                all_valid = False
            else:
                entry["valid"] = True
        except Exception as exc:
            entry["error"] = str(exc)
            all_valid = False
        result["validated_images"].append(entry)

    if qa_report:
        target_report = qa_report.get("targets", {}).get(target)
        if target_report:
            result["qa_report_target_status"] = target_report.get("status")
            if target_report.get("status") != "passed":
                all_valid = False
                result["errors"].append(
                    f"visual-qa-report.json reported status='{target_report.get('status')}' for '{target}'"
                )

    result["capture_status"] = "completed" if all_valid else "failed"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Hotel3D Visual QA artifacts for AI read_file inspection.")
    parser.add_argument("--target", required=True, help="Target ID (e.g. human_character)")
    parser.add_argument("--artifact-dir", default=str(DEFAULT_ARTIFACT_DIR))
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--commit-sha", default=None)
    args = parser.parse_args()

    out = validate_target_artifacts(
        target=args.target,
        artifact_dir=Path(args.artifact_dir),
        run_id=args.run_id,
        commit_sha=args.commit_sha,
    )
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
