"""Incremental SHA-256 asset manifest generator & sync tool for Hotel3D.

Keeps asset filenames STABLE (e.g. `models/sofa.glb`) and uses SHA-256 hashes
inside `public/assets/manifest.json` to detect new, modified, and unchanged files.
Never deletes remote assets automatically without explicit flag.
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
from pathlib import Path
from typing import Dict, List, Tuple

ASSET_ROOT = Path(__file__).resolve().parent.parent.parent / "public" / "assets"
MANIFEST_PATH = ASSET_ROOT / "manifest.json"
INCLUDE_DIRS = ("models", "os-icons")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def scan_local_assets(root: Path = ASSET_ROOT) -> Dict[str, dict]:
    entries: Dict[str, dict] = {}
    for sub in INCLUDE_DIRS:
        sub_dir = root / sub
        if not sub_dir.exists():
            continue
        for p in sorted(sub_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(root).as_posix()
            mime, _ = mimetypes.guess_type(p.name)
            if p.suffix.lower() == ".glb":
                mime = "model/gltf-binary"
            entries[rel] = {
                "path": rel,
                "url": f"/assets/{rel}",
                "sizeBytes": p.stat().st_size,
                "sha256": sha256_file(p),
                "mimeType": mime or "application/octet-stream",
            }
    return entries


def diff_manifests(
    previous: Dict[str, dict], current: Dict[str, dict]
) -> Tuple[List[str], List[str], List[str]]:
    new_files: List[str] = []
    modified_files: List[str] = []
    unchanged_files: List[str] = []
    for rel, meta in current.items():
        old = previous.get(rel)
        if old is None:
            new_files.append(rel)
        elif old.get("sha256") != meta["sha256"]:
            modified_files.append(rel)
        else:
            unchanged_files.append(rel)
    return new_files, modified_files, unchanged_files


def sync_manifest(root: Path = ASSET_ROOT, manifest_path: Path = MANIFEST_PATH) -> dict:
    previous_assets: Dict[str, dict] = {}
    if manifest_path.exists():
        try:
            old_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            previous_assets = old_data.get("assets", {})
        except Exception:
            previous_assets = {}

    current_assets = scan_local_assets(root)
    new_f, mod_f, unch_f = diff_manifests(previous_assets, current_assets)

    upload_bytes = sum(current_assets[k]["sizeBytes"] for k in (new_f + mod_f))
    skipped_bytes = sum(current_assets[k]["sizeBytes"] for k in unch_f)

    manifest = {
        "schemaVersion": 1,
        "hashAlgorithm": "sha256",
        "assetCount": len(current_assets),
        "totalBytes": sum(v["sizeBytes"] for v in current_assets.values()),
        "assets": current_assets,
    }

    # Atomic write via temp file
    tmp = manifest_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    tmp.replace(manifest_path)

    return {
        "new": new_f,
        "modified": mod_f,
        "unchanged": unch_f,
        "uploadCount": len(new_f) + len(mod_f),
        "skippedCount": len(unch_f),
        "uploadBytes": upload_bytes,
        "skippedBytes": skipped_bytes,
        "totalAssets": len(current_assets),
    }


if __name__ == "__main__":
    result = sync_manifest()
    print(json.dumps(result, indent=2))
