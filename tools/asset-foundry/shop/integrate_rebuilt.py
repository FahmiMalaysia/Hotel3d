#!/usr/bin/env python3
"""Ship reference-driven foundry rebuilds into the in-game shop.

`build_shop.py` still owns the 35 remaining declarative shop models. The four ids
listed in `REBUILT` were rebuilt from reference sheets with the modern
`models/*.py` pipeline, so this script copies their GLBs into the runtime folder
and refreshes the two generated registries from the foundry build reports:

  tools/asset-foundry/out/<id>/<id>.glb -> public/assets/models/shop/<id>.glb
  public/assets/models/shop/index.json  (triangles / meshes / kb / grounded / uvs)
  src/game/shopModels.ts                (triangles)

Run: python3 tools/asset-foundry/shop/integrate_rebuilt.py [--check]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FOUNDRY = ROOT / "tools" / "asset-foundry"
GLB_DIR = ROOT / "public" / "assets" / "models" / "shop"
INDEX = GLB_DIR / "index.json"
SHOP_MODELS = ROOT / "src" / "game" / "shopModels.ts"

# shop id -> reference sheet used as the working authority for the rebuild
REBUILT = {
    "almari_baju": "docs/ref/almari_baju_sixview.png",
    "tv_led": "docs/ref/tv_led_sixview.png",
    "peti_sejuk_mini": "docs/ref/peti_sejuk_mini_sixview.png",
    "kipas_berdiri": "docs/ref/kipas_berdiri_sixview.png",
    "cerek_elektrik": "docs/ref/cerek_elektrik_sixview.png",
    "mikro_ketuhar": "docs/ref/mikro_ketuhar_sixview.png",
    "laptop_kerja": "docs/ref/laptop_kerja_sixview.png",
    "lukisan_dinding": "docs/ref/lukisan_dinding_sixview.png",
    "aircond_unit": "docs/ref/aircond_unit_sixview.png",
    "rak_kayu": "docs/ref/rak_kayu_sixview.png",
}

# Shop ids that must NOT get a file of their own: the project owner already had the chair
# and the desk, so the v8 rebuilds were deleted as duplicates and the catalogue points at the
# room GLBs instead (chair.glb is the owner's own fixed file). Shipping them again would
# recreate the two-models-for-one-object problem.
ALIASED = {
    "kerusi_kayu": "public/assets/models/chair.glb",
    "meja_tulis": "public/assets/models/desk.glb",
}

# Shop ids whose shipped file lives in the ROOM folder instead of `models/shop/`. The catalogue
# entry points at the room file, so only one copy of the model exists (the owner asked for the
# duplicates to be deleted, not multiplied).
ROOM_TARGET = {
    "aircond_unit": "public/assets/models/aircond.glb",
}


def _report(item_id: str) -> dict:
    path = FOUNDRY / "out" / item_id / f"{item_id}_report.json"
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify only, do not write")
    args = ap.parse_args()

    index = json.loads(INDEX.read_text(encoding="utf-8"))
    ts = SHOP_MODELS.read_text(encoding="utf-8")
    problems: list[str] = []

    for item_id, sheet in REBUILT.items():
        src = FOUNDRY / "out" / item_id / f"{item_id}.glb"
        if not src.exists():
            problems.append(f"{item_id}: missing build {src}")
            continue
        report = _report(item_id)
        qa = report["qa"]
        if not (qa["groundedAtY0"] and qa["allPartsHaveUV"]):
            problems.append(f"{item_id}: report fails grounding/UV gate")
        if qa.get("degenerateTriangles", 0) or qa.get("hasInvertedFaces"):
            problems.append(f"{item_id}: report has degenerate/inverted faces")
        if not report["textures"]["withinBudget"]:
            problems.append(f"{item_id}: texture budget exceeded")

        data = src.read_bytes()
        sha = hashlib.sha256(data).hexdigest()[:12]
        entry = index["items"].setdefault(item_id, {"id": item_id})
        room_target = ROOM_TARGET.get(item_id)
        glb_rel = ("assets/" + room_target.split("public/assets/", 1)[1]) if room_target \
            else f"assets/models/shop/{item_id}.glb"
        entry.update({
            "glb": glb_rel,
            "triangles": qa["totalTriangles"],
            "meshes": qa["meshCount"],
            "kb": round(len(data) / 1024.0, 2),
            "grounded": bool(qa["groundedAtY0"]),
            "uvs": bool(qa["allPartsHaveUV"]),
            "invertedFaces": 0 if not qa.get("hasInvertedFaces") else len(qa.get("invertedParts", [])),
            "rebuild": {"pipeline": "tools/asset-foundry/models", "referenceSheet": sheet, "sha256": sha},
        })

        ts, count = re.subn(
            rf"({item_id}: \{{[^\n]*triangles: )\d+( \}})",
            rf"\g<1>{qa['totalTriangles']}\g<2>",
            ts,
        )
        if count != 1:
            problems.append(f"{item_id}: shopModels.ts entry not found ({count} matches)")

        print(f"{item_id:18} tris={qa['totalTriangles']:6} meshes={qa['meshCount']:3} "
              f"kb={len(data) / 1024.0:7.2f} sha={sha}")
        if not args.check:
            dst = (ROOT / room_target) if room_target else (GLB_DIR / f"{item_id}.glb")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    if problems:
        print("problems:")
        for p in problems:
            print(" -", p)
        return 1

    if not args.check:
        INDEX.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
        SHOP_MODELS.write_text(ts, encoding="utf-8")
        print(f"updated {INDEX.relative_to(ROOT)} and {SHOP_MODELS.relative_to(ROOT)}")
    else:
        print("check only: nothing written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
