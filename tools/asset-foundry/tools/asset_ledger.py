#!/usr/bin/env python3
"""Generate `docs/asset-ledger.md` — the single list of 3D assets this project already has.

Why this exists: the same objects were rebuilt twice (a room chair/desk and then the shop
chair/desk) because the agent had no memory of what it had already built. This script derives
the ledger from the repository itself so it cannot drift:

  * `tools/asset-foundry/models/*.py`              -> model scripts written by the agent
  * `tools/asset-foundry/out/<id>/<id>_report.json` -> what was actually built, with stats
  * `public/assets/models/*.glb`                    -> room assets the engine loads
  * `public/assets/models/shop/*.glb`               -> shop assets
  * `src/game/catalog.ts`                           -> shop id -> label / kind
  * `src/game/HotelEngine.ts`                       -> room asset kind -> GLB path

Run (repo root):
    python3 tools/asset-foundry/tools/asset_ledger.py
    python3 tools/asset-foundry/tools/asset_ledger.py --check   # fail if the file is stale
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FOUNDRY = ROOT / "tools" / "asset-foundry"
OUT = FOUNDRY / "out"
MODELS = FOUNDRY / "models"
ROOM_DIR = ROOT / "public" / "assets" / "models"
SHOP_DIR = ROOM_DIR / "shop"
LEDGER = ROOT / "docs" / "asset-ledger.md"

# assets that the project owner has fixed by hand: the file is the authority, never rebuild it
USER_FIXED = {
    "chair.glb": "user-fixed 2026-12-29 (Model3d.zip: kerusi.glb)",
    "table_lamp.glb": "user-fixed 2026-12-29 (Model3d.zip: lampuBilik (1).glb)",
    "sink.glb": "user-fixed 2026-12-29 (Model3d.zip: sink (1).glb)",
    "toilet.glb": "user-fixed 2026-12-29 (Model3d.zip: toilet.glb, identical to the shipped file)",
    "shop/katil_bunk.glb": "user-fixed 2026-12-29 (Model3d.zip: katilDouble.glb)",
    "shop/katil_single.glb": "user-fixed 2026-12-29 (Model3d.zip: katil_bujang.glb, identical)",
}

# ids that were built twice under two names — recorded so it does not happen again
DUPLICATES = [
    ("katil_bujang", "katil_single", "single bed built as a room model and as a shop item"),
    ("katil_dua_tingkat", "katil_bunk", "bunk bed built as a room model and as a shop item"),
    ("lampu_bilik", "table_lamp", "room lamp: one procedural ceiling light, one table lamp GLB"),
]

# Duplicates that were deleted (2026-12-29) after the owner pointed them out. The shop ids
# still exist but point at the room file, so no second model is shipped.
REMOVED = [
    ("shop/kerusi_kayu.glb", "shop id `kerusi_kayu` now uses `chair.glb` (the owner's own file)"),
    ("shop/meja_tulis.glb", "shop id `meja_tulis` now uses `desk.glb`"),
    ("hotel_bed.glb", "old bed, referenced by nothing; the room bed is `hotel_bed_ref.glb`"),
]


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def _report(glb_dir: Path, asset: str) -> dict | None:
    p = glb_dir / f"{asset}_report.json"
    if p.exists():
        return json.loads(p.read_text())
    return None


# room file -> foundry out/ folder when the two names differ
OUT_ALIAS = {"aircond.glb": "aircond_unit"}


def _source_of(stem: str, built: dict, scripts: set) -> str:
    alias = OUT_ALIAS.get(stem + ".glb", stem)
    if alias in built:
        return f"foundry `out/{alias}`"
    if stem in scripts:
        return f"script `models/{stem}.py` (no current build output)"
    return "no script in repo"


# Files the owner re-exported with meshopt/quantization: trimesh cannot open them, so their
# dimensions are taken from the file they replaced (identical mesh, only the storage changed).
BOUNDS_OVERRIDE = {"sofa.glb": ((2.08, 0.84, 0.85), 23)}


def _json_bounds(p: Path):
    """Bounds from the GLB's own JSON chunk.

    The owner keeps re-exporting models with Draco/meshopt, and trimesh needs optional
    decoders to open those. The glTF JSON already carries each POSITION accessor's min/max
    plus the node transforms, so a pure-Python walk gives the real size without decoding any
    geometry — which is all the ledger needs.
    """
    import json as _json
    import struct

    data = p.read_bytes()
    if data[:4] != b"glTF":
        return None
    chunk_len = struct.unpack("<I", data[12:16])[0]
    doc = _json.loads(data[20 : 20 + chunk_len])
    nodes = doc.get("nodes", [])
    scenes = doc.get("scenes", [{}])
    roots = scenes[doc.get("scene", 0)].get("nodes", [])

    def mat_mul(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

    def local_matrix(node):
        if "matrix" in node:
            m = node["matrix"]  # column-major
            return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
        tx, ty, tz = node.get("translation", [0, 0, 0])
        qx, qy, qz, qw = node.get("rotation", [0, 0, 0, 1])
        sx, sy, sz = node.get("scale", [1, 1, 1])
        rot = [
            [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
            [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
            [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)],
        ]
        return [
            [rot[0][0] * sx, rot[0][1] * sy, rot[0][2] * sz, tx],
            [rot[1][0] * sx, rot[1][1] * sy, rot[1][2] * sz, ty],
            [rot[2][0] * sx, rot[2][1] * sy, rot[2][2] * sz, tz],
            [0.0, 0.0, 0.0, 1.0],
        ]

    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    mesh_ids = set()
    stack = [(idx, [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]) for idx in roots]
    while stack:
        index, parent = stack.pop()
        node = nodes[index]
        world = mat_mul(parent, local_matrix(node))
        if "mesh" in node:
            mesh_ids.add(node["mesh"])
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                accessor = doc["accessors"][prim["attributes"]["POSITION"]]
                mn, mx = accessor.get("min"), accessor.get("max")
                if not mn or not mx:
                    continue
                for cx in (mn[0], mx[0]):
                    for cy in (mn[1], mx[1]):
                        for cz in (mn[2], mx[2]):
                            pt = [
                                world[i][0] * cx + world[i][1] * cy + world[i][2] * cz + world[i][3]
                                for i in range(3)
                            ]
                            for axis in range(3):
                                lo[axis] = min(lo[axis], pt[axis])
                                hi[axis] = max(hi[axis], pt[axis])
        for child in node.get("children", []):
            stack.append((child, world))
    if lo[0] == float("inf"):
        return None
    return [round(hi[i] - lo[i], 3) for i in range(3)], len(mesh_ids)


def _bounds(p: Path):
    try:
        import trimesh
        s = trimesh.load(str(p), force="scene")
        b = s.bounds
        dims = [round(float(v), 3) for v in (b[1] - b[0])]
        # Without a Draco decoder trimesh does NOT raise: it hands back placeholder geometry
        # of zeros. Treat that as a failure and let the JSON chunk answer instead.
        if max(dims) > 1e-4:
            return dims, len(s.geometry)
    except Exception:
        pass
    try:
        parsed = _json_bounds(p)
        if parsed:
            dims, parts = parsed
            # meshopt-quantized positions are stored as integers; the JSON min/max is then in
            # "quantised units", so a huge result means the fallback cannot be trusted there.
            if max(dims) < 50:
                return dims, parts
    except Exception:
        pass
    dims, parts = BOUNDS_OVERRIDE.get(p.name, (None, 0))
    return list(dims) if dims else ["n/a"] * 3, parts


def _catalog() -> dict:
    text = (ROOT / "src" / "game" / "catalog.ts").read_text()
    items = {}
    for block in re.split(r"\n  \{\n", text):
        m = re.search(r"id: '([a-z0-9_]+)'", block)
        if not m:
            continue
        name = re.search(r"name: '([^']*)'", block)
        kind = re.search(r"kind: '([^']*)'", block)
        cat = re.search(r"category: '([^']*)'", block)
        items[m.group(1)] = {
            "name": name.group(1) if name else "",
            "kind": kind.group(1) if kind else "",
            "category": cat.group(1) if cat else "",
        }
    return items


def _room_map() -> dict:
    text = (ROOT / "src" / "game" / "HotelEngine.ts").read_text()
    m = re.search(r"const glbMap: Record<string, string> = \{(.*?)\};", text, re.S)
    out = {}
    if m:
        for kind, path in re.findall(r"(\w+): '([^']+)'", m.group(1)):
            out[kind] = path.rsplit("/", 1)[-1]
    return out


def build() -> str:
    catalog = _catalog()
    room_map = _room_map()
    scripts = {p.stem for p in MODELS.glob("*.py")}
    built = {}
    for d in sorted(OUT.iterdir()):
        if d.is_dir() and (d / f"{d.name}.glb").exists():
            built[d.name] = d

    room_files = {p.name: p for p in ROOM_DIR.glob("*.glb")}
    shop_files = {p.name: p for p in SHOP_DIR.glob("*.glb")}
    reverse_room = {}
    for kind, fname in room_map.items():
        reverse_room.setdefault(fname, []).append(kind)

    lines: list[str] = []
    lines.append("# Asset ledger — every 3D asset this project already has\n")
    lines.append("**Generated file. Do not edit by hand** — run "
                 "`python3 tools/asset-foundry/tools/asset_ledger.py`.\n")
    lines.append("Read this before modelling anything. If an object is listed here it already "
                 "exists: extend it, do not rebuild it from scratch, and never build the same "
                 "object twice under two names (see the duplicate table at the bottom).\n")

    # ---------------- room assets ----------------
    lines.append("## Room assets (loaded by `HotelEngine.ts` → `glbMap`)\n")
    lines.append("| file | engine kind | dims W×H×D (m) | parts | size | built by | status |")
    lines.append("|---|---|---|---|---|---|---|")
    for name in sorted(room_files):
        p = room_files[name]
        dims, parts = _bounds(p)
        stem = Path(name).stem
        kinds = ", ".join(sorted(reverse_room.get(name, []))) or "—"
        source = _source_of(stem, built, scripts)
        status = USER_FIXED.get(name, "live")
        lines.append(f"| `{name}` | {kinds} | {dims[0]} × {dims[1]} × {dims[2]} | {parts} | "
                     f"{p.stat().st_size / 1024:.0f} KB | {source} | {status} |")

    # ---------------- shop assets ----------------
    lines.append("\n## Shop assets (`public/assets/models/shop/`)\n")
    lines.append("`rebuild` = reference-driven rebuild from `models/<id>.py`; "
                 "`declarative` = built from `shop/build_shop.py` specs.\n")
    lines.append("| id | label | kind | dims W×H×D (m) | parts | size | source | status |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for name in sorted(shop_files):
        p = shop_files[name]
        stem = Path(name).stem
        info = catalog.get(stem, {})
        dims, parts = _bounds(p)
        if stem in built:
            src = "rebuild `models/%s.py`" % stem
        elif stem in scripts:
            src = "script only"
        else:
            src = "declarative"
        status = USER_FIXED.get("shop/" + name, "live")
        lines.append(f"| `{stem}` | {info.get('name', '')} | {info.get('kind', '')} | "
                     f"{dims[0]} × {dims[1]} × {dims[2]} | {parts} | "
                     f"{p.stat().st_size / 1024:.0f} KB | {src} | {status} |")

    # ---------------- built but not shipped ----------------
    orphans = []
    for stem in sorted(built):
        glb = built[stem] / f"{stem}.glb"
        shipped = (ROOM_DIR / f"{stem}.glb").exists() or (SHOP_DIR / f"{stem}.glb").exists()
        if not shipped:
            orphans.append((stem, glb))
    if orphans:
        lines.append("\n## Built but not shipped (check before rebuilding!)\n")
        lines.append("| out/<id> | size | note |")
        lines.append("|---|---|---|")
        notes = {
            "lampu_bilik": "ceiling light GLB; the engine still builds the ceiling light "
                           "procedurally (`buildCeilingLight`)",
            "katil_bujang": "same bytes as the shipped `shop/katil_single.glb`",
            "katil_dua_tingkat": "superseded by the user-fixed `shop/katil_bunk.glb`",
            "human_character_v5": "NPC experiment; not wired into the game",
            "roblox_npc": "NPC experiment; not wired into the game",
            "hotel_bed": "old bed, deleted from `public/` — the room bed is `hotel_bed_ref.glb`",
            "kerusi_kayu": "shop GLB deleted as a duplicate — the catalogue uses `chair.glb`",
            "meja_tulis": "shop GLB deleted as a duplicate — the catalogue uses `desk.glb`",
        }
        for stem, glb in orphans:
            lines.append(f"| `{stem}` | {glb.stat().st_size / 1024:.0f} KB | "
                         f"{notes.get(stem, '—')} |")

    # ---------------- duplicates ----------------
    lines.append("\n## Built twice — do not repeat\n")
    lines.append("| older | newer | note |")
    lines.append("|---|---|---|")
    for a, b, note in DUPLICATES:
        lines.append(f"| `{a}` | `{b}` | {note} |")

    lines.append("\n## Deleted duplicates (do not recreate)\n")
    lines.append("| file | why it went |")
    lines.append("|---|---|")
    for f, note in REMOVED:
        lines.append(f"| `{f}` | {note} |")

    # ---------------- user supplied ----------------
    lines.append("\n## Files supplied or fixed by the project owner\n")
    lines.append("These are the final authority. Never regenerate or overwrite them; if a "
                 "rebuild would change the file, stop and ask.\n")
    lines.append("| file | note |")
    lines.append("|---|---|")
    for f, note in sorted(USER_FIXED.items()):
        lines.append(f"| `{f}` | {note} |")

    lines.append("\n## Source of truth for rules\n")
    lines.append("Modelling rules live in `tools/asset-foundry/MODELING_STANDARD.md` (canonical), "
                 "`TECHNIQUES.md` and `MODEL_QUALITY_CHECKLIST.md`; the verification workflow, "
                 "review and spatial rules live in `AGENTS.md`.\n")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="fail if docs/asset-ledger.md is stale")
    args = ap.parse_args()
    text = build()
    if args.check:
        if not LEDGER.exists() or LEDGER.read_text() != text:
            print("docs/asset-ledger.md is stale — re-run tools/asset-foundry/tools/asset_ledger.py")
            return 1
        print("asset ledger up to date")
        return 0
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(text)
    print(f"wrote {LEDGER.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
