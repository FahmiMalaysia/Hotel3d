#!/usr/bin/env python3
"""Hotel3D shop catalogue -> Asset Foundry specs.

Every object sold in the in-game shop (`src/game/catalog.ts` -> `SHOP_ITEMS`,
39 items / 37 kinds) gets a spec here: named Level A/B/C components, a real
material per region, and the same metres used by the game engine.

Run:  python3 tools/asset-foundry/shop/build_shop.py [--only id1,id2] [--no-render]
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[3]
FOUNDRY = ROOT / "tools" / "asset-foundry"
sys.path.insert(0, str(FOUNDRY))

from foundry.builder import build_from_spec  # noqa: E402
from foundry.inspector import inspect_scene  # noqa: E402
from foundry.renderer import render_all_views  # noqa: E402
from foundry.manifest_validator import validate_against_manifests  # noqa: E402

# These four shop items were rebuilt from reference sheets with the modern
# `models/*.py` pipeline and are shipped by `shop/integrate_rebuilt.py`. Keep them
# out of the declarative path so a full rebuild cannot silently downgrade them.
REBUILT = {
    "almari_baju", "tv_led", "peti_sejuk_mini", "kipas_berdiri",
    "cerek_elektrik", "mikro_ketuhar", "laptop_kerja", "lukisan_dinding",
    "aircond_unit", "meja_tulis", "kerusi_kayu", "rak_kayu",
}

# Files the project owner fixed by hand (see docs/asset-ledger.md). These are the authority:
# a full shop rebuild must never overwrite them.
USER_FIXED = {"katil_bunk", "katil_single"}

# Ids whose shop entry reuses an existing room GLB (no shop file of its own), see
# tools/asset-foundry/shop/integrate_rebuilt.py ALIASED.
ALIASED = {"kerusi_kayu": "public/assets/models/chair.glb", "meja_tulis": "public/assets/models/desk.glb"}

SPEC_DIR = FOUNDRY / "specs" / "shop"
OUT_DIR = FOUNDRY / "out" / "shop"
GLB_DIR = ROOT / "public" / "assets" / "models" / "shop"


# ----------------------------------------------------------------------------- helpers
def B(name, mat, size, pos, bevel=0.01, level="A", rot=None, mirror=None):
    c = {"name": name, "op": "beveled_box", "material": mat, "size": list(size),
         "position": list(pos), "bevel": bevel, "level": level}
    if rot:
        c["rotation_deg"] = list(rot)
    if mirror:
        c["mirror"] = mirror
    return c


def CYL(name, mat, r_top, r_bottom, h, pos, seg=20, level="B", rot=None):
    profile = [[0.0, 0.0], [r_bottom, 0.0], [r_top, h], [0.0, h]]
    c = {"name": name, "op": "lathe", "material": mat, "profile": profile,
         "segments": seg, "position": list(pos), "level": level}
    if rot:
        c["rotation_deg"] = list(rot)
    return c


def CUSH(name, mat, size, pos, roundness=0.32, level="B", rot=None):
    c = {"name": name, "op": "sculpted_cushion", "material": mat, "size": list(size),
         "segments": [16, 10], "roundness": roundness, "position": list(pos), "level": level}
    if rot:
        c["rotation_deg"] = list(rot)
    return c


def DUVET(name, mat, width, length, pos, level="B"):
    return {"name": name, "op": "draped_duvet", "material": mat, "width": width,
            "length": length, "thickness": 0.055, "drop": 0.2, "fold_depth": 0.02,
            "segments": [18, 16], "position": list(pos), "level": level}


WHITE = [245, 243, 238, 255]
CREAM = [236, 229, 214, 255]
OAK = [150, 102, 61, 255]
WALNUT = [124, 84, 52, 255]
DARKWOOD = [79, 53, 32, 255]
BRASS = [200, 157, 84, 255]
STEEL = [176, 182, 190, 255]
BLACKPLASTIC = [38, 40, 44, 255]
GREYPLASTIC = [120, 124, 130, 255]
TEAL = [74, 115, 101, 255]
SAGE = [156, 168, 146, 255]
LINEN = [244, 240, 232, 255]
CERAMIC = [248, 248, 244, 255]


def materials(**items):
    out = {"wood_oak": {"preset": "wood", "baseColor": OAK},
           "wood_walnut": {"preset": "wood", "baseColor": WALNUT},
           "wood_dark": {"preset": "wood", "baseColor": DARKWOOD},
           "metal_brass": {"preset": "metal", "baseColor": BRASS},
           "metal_steel": {"preset": "metal", "baseColor": STEEL, "roughness": 0.35, "metallic": 0.9},
           "fabric_linen": {"preset": "bedding", "baseColor": LINEN},
           "fabric_teal": {"preset": "fabric", "baseColor": TEAL},
           "fabric_sage": {"preset": "fabric", "baseColor": SAGE},
           "fabric_cream": {"preset": "fabric", "baseColor": CREAM},
           "ceramic_white": {"preset": "porcelain", "baseColor": CERAMIC},
           "plastic_white": {"preset": "fabric", "baseColor": [246, 246, 243, 255], "roughness": 0.4},
           "plastic_black": {"preset": "fabric", "baseColor": BLACKPLASTIC, "roughness": 0.42},
           "plastic_grey": {"preset": "fabric", "baseColor": GREYPLASTIC, "roughness": 0.5},
           "glass": {"preset": "glass"},
           "screen": {"preset": "fabric", "baseColor": [18, 20, 26, 255], "roughness": 0.22},
           "foliage": {"preset": "fabric", "baseColor": [72, 118, 74, 255], "roughness": 0.8}}
    out.update(items)
    return out


# ----------------------------------------------------------------------------- beds
def bed(width: float, length: float, pillows: int, height: float = 0.5) -> List[dict]:
    comps = []
    for i, (px, pz) in enumerate([(-width / 2 + 0.1, -length / 2 + 0.1), (width / 2 - 0.1, -length / 2 + 0.1),
                                  (-width / 2 + 0.1, length / 2 - 0.1), (width / 2 - 0.1, length / 2 - 0.1)]):
        comps.append(CYL(f"leg_{i+1}", "wood_dark", 0.032, 0.042, 0.16, (px, 0, pz), seg=12, level="C"))
    comps.append(B("frame", "wood_oak", (width, 0.2, length), (0, 0.24, 0), bevel=0.02))
    comps.append(B("headboard", "wood_oak", (width + 0.06, 0.92, 0.1), (0, 0.62, -length / 2 + 0.05), bevel=0.025))
    comps.append(B("headboard_pad", "fabric_sage", (width - 0.18, 0.5, 0.05), (0, 0.62, -length / 2 + 0.11), bevel=0.02, level="B"))
    comps.append(CUSH("mattress", "fabric_linen", (width - 0.06, 0.24, length - 0.1), (0, 0.44, 0), roundness=0.3))
    for i in range(pillows):
        px = 0.0 if pillows == 1 else (-0.36 if i == 0 else 0.36)
        comps.append(CUSH(f"pillow_{i+1}", "fabric_linen", (0.58, 0.16, 0.36), (px, 0.6, -length / 2 + 0.42), roundness=0.4, level="B"))
    comps.append(CUSH("blanket", "fabric_teal", (width - 0.02, 0.09, 1.05), (0, 0.56, length * 0.2), roundness=0.22, level="B"))
    comps.append(B("foot_rail", "wood_oak", (width + 0.04, 0.16, 0.07), (0, 0.4, length / 2 - 0.02), bevel=0.015, level="C"))
    return comps


SPECS: Dict[str, dict] = {}

SPECS["katil_single"] = {"label": "Katil Bujang", "category": "katil", "kind": "bed_single",
                         "components": bed(1.08, 2.02, 1)}
SPECS["katil_queen"] = {"label": "Katil Queen", "category": "katil", "kind": "bed_queen",
                        "components": bed(1.62, 2.04, 2)}
SPECS["katil_bunk"] = {"label": "Katil Dua Tingkat", "category": "katil", "kind": "bed_bunk",
                       "components": [
                           CYL("post_1", "metal_steel", 0.035, 0.035, 1.7, (-0.5, 0, -0.95), seg=12, level="B"),
                           B("post_2", "metal_steel", (0.07, 1.7, 0.07), (0.5, 0.85, -0.95), level="B"),
                           B("post_3", "metal_steel", (0.07, 1.7, 0.07), (-0.5, 0.85, 0.95), level="B"),
                           B("post_4", "metal_steel", (0.07, 1.7, 0.07), (0.5, 0.85, 0.95), level="B"),
                           B("deck_lower", "wood_dark", (1.06, 0.08, 1.96), (0, 0.34, 0), bevel=0.012),
                           B("deck_upper", "wood_dark", (1.06, 0.08, 1.96), (0, 1.24, 0), bevel=0.012),
                           CUSH("mattress_lower", "fabric_linen", (1.0, 0.16, 1.9), (0, 0.47, 0), roundness=0.28),
                           CUSH("mattress_upper", "fabric_linen", (1.0, 0.16, 1.9), (0, 1.37, 0), roundness=0.28),
                           B("ladder", "wood_oak", (0.34, 0.06, 0.06), (0.72, 0.9, 0.0), level="B", rot=(90, 0, 0)),
                           CYL("guard_rail", "metal_steel", 0.018, 0.018, 0.94, (0.0, 1.36, -0.98), seg=10, level="C", rot=(0, 0, 90)),
                       ]}

# ----------------------------------------------------------------------------- decor
SPECS["lukisan_dinding"] = {"label": "Gambar Hiasan Dinding", "category": "hiasan", "kind": "painting",
                            "components": [
                                B("frame", "wood_oak", (0.86, 0.62, 0.035), (0, 0.62, 0), bevel=0.008),
                                B("mat_board", "fabric_cream", (0.78, 0.54, 0.012), (0, 0.62, 0.026), bevel=0.004, level="B"),
                                B("canvas", "fabric_teal", (0.56, 0.36, 0.008), (0, 0.62, 0.036), bevel=0.003, level="B"),
                                B("hanging_wire", "metal_steel", (0.5, 0.008, 0.008), (0, 0.95, -0.02), level="C"),
                                CYL("screw_l", "metal_steel", 0.008, 0.008, 0.012, (-0.4, 0.3, 0.02), seg=8, level="C", rot=(90, 0, 0)),
                                CYL("screw_r", "metal_steel", 0.008, 0.008, 0.012, (0.4, 0.3, 0.02), seg=8, level="C", rot=(90, 0, 0)),
                            ]}
SPECS["pokok_hiasan"] = {"label": "Pokok Pasu Hiasan", "category": "hiasan", "kind": "plant",
                         "components": [
                             {"name": "pot", "op": "lathe", "material": "ceramic_white", "segments": 24,
                              "profile": [[0.0, 0.0], [0.16, 0.0], [0.19, 0.1], [0.22, 0.34], [0.2, 0.34], [0.0, 0.32]],
                              "position": [0, 0, 0], "level": "A"},
                             CYL("soil", "wood_dark", 0.19, 0.19, 0.03, (0, 0.3, 0), seg=20, level="C"),
                             CYL("trunk", "wood_dark", 0.026, 0.034, 0.42, (0, 0.32, 0), seg=10, level="B"),
                             CUSH("leaf_1", "foliage", (0.34, 0.05, 0.16), (0.12, 0.72, 0.02), roundness=0.45, level="B", rot=(0, 20, 12)),
                             CUSH("leaf_2", "foliage", (0.34, 0.05, 0.16), (-0.13, 0.78, 0.0), roundness=0.45, level="B", rot=(0, -25, -10)),
                             CUSH("leaf_3", "foliage", (0.3, 0.05, 0.15), (0.02, 0.95, 0.05), roundness=0.45, level="B", rot=(8, 40, 0)),
                             CUSH("leaf_4", "foliage", (0.28, 0.05, 0.14), (-0.02, 0.62, -0.1), roundness=0.45, level="C", rot=(-14, -60, 0)),
                         ]}
SPECS["karpet_lantai"] = {"label": "Karpet Bilik", "category": "hiasan", "kind": "rug",
                          "components": [
                              CUSH("carpet", "fabric_sage", (1.6, 0.02, 2.2), (0, 0.01, 0), roundness=0.06),
                              B("border", "fabric_teal", (1.66, 0.012, 2.26), (0, 0.004, 0), bevel=0.004, level="B"),
                              CUSH("pile", "fabric_cream", (1.2, 0.012, 1.8), (0, 0.022, 0), roundness=0.05, level="C"),
                          ]}

# ----------------------------------------------------------------------------- bathroom
SPECS["sinki_baru"] = {"label": "Sinki Bilik Air", "category": "bilik_air", "kind": "sink",
                       "components": [
                           B("basin", "ceramic_white", (0.56, 0.16, 0.42), (0, 0.82, 0), bevel=0.05),
                           B("basin_inner", "ceramic_white", (0.44, 0.1, 0.3), (0, 0.9, 0), bevel=0.04, level="B"),
                           CYL("pedestal", "ceramic_white", 0.09, 0.12, 0.8, (0, 0, 0), seg=18, level="A"),
                           CYL("tap_body", "metal_steel", 0.022, 0.026, 0.14, (0, 0.9, -0.14), seg=14, level="B"),
                           B("spout", "metal_steel", (0.03, 0.03, 0.14), (0, 1.04, -0.08), bevel=0.008, level="B"),
                           CYL("drain", "metal_steel", 0.032, 0.032, 0.012, (0, 0.9, 0.05), seg=16, level="C"),
                           B("lever", "metal_steel", (0.1, 0.02, 0.02), (0.05, 1.06, -0.14), bevel=0.006, level="C"),
                       ]}
SPECS["tandas_baru"] = {"label": "Mangkuk Tandas", "category": "bilik_air", "kind": "toilet",
                        "components": [
                            {"name": "bowl", "op": "lathe", "material": "ceramic_white", "segments": 24,
                             "profile": [[0.0, 0.0], [0.16, 0.0], [0.18, 0.06], [0.2, 0.34], [0.24, 0.4], [0.0, 0.4]],
                             "position": [0, 0, 0], "level": "A"},
                            CUSH("seat", "ceramic_white", (0.42, 0.05, 0.5), (0, 0.42, 0.03), roundness=0.4, level="B"),
                            B("cistern", "ceramic_white", (0.44, 0.36, 0.18), (0, 0.58, -0.22), bevel=0.03, level="A"),
                            CYL("flush_button", "metal_steel", 0.026, 0.026, 0.012, (0, 0.96, -0.22), seg=14, level="C"),
                            B("seat_hinge_l", "metal_steel", (0.04, 0.02, 0.06), (-0.16, 0.44, -0.16), level="C"),
                            B("seat_hinge_r", "metal_steel", (0.04, 0.02, 0.06), (0.16, 0.44, -0.16), level="C"),
                        ]}
SPECS["pancuran_baru"] = {"label": "Pancuran Mandian", "category": "bilik_air", "kind": "shower",
                          "components": [
                              CYL("shower_head", "metal_steel", 0.11, 0.1, 0.035, (0, 1.98, 0.12), seg=24),
                              CYL("head_face", "plastic_grey", 0.095, 0.095, 0.008, (0, 1.965, 0.12), seg=24, level="C"),
                              B("arm", "metal_steel", (0.03, 0.03, 0.24), (0, 2.02, 0.0), bevel=0.008, level="B"),
                              CYL("riser", "metal_steel", 0.016, 0.016, 0.9, (0, 1.1, -0.1), seg=12, level="B"),
                              B("mixer_body", "metal_steel", (0.16, 0.09, 0.07), (0, 1.0, -0.08), bevel=0.02, level="B"),
                              CYL("knob_l", "metal_brass", 0.028, 0.028, 0.03, (-0.09, 1.02, -0.05), seg=14, level="C", rot=(0, 0, 90)),
                              CYL("knob_r", "metal_brass", 0.028, 0.028, 0.03, (0.09, 1.02, -0.05), seg=14, level="C", rot=(0, 0, 90)),
                          ]}
SPECS["cermin_bilik_air"] = {"label": "Cermin Dinding", "category": "bilik_air", "kind": "mirror",
                             "components": [
                                 B("frame", "metal_steel", (0.62, 0.82, 0.03), (0, 1.5, 0), bevel=0.01),
                                 B("glass", "glass", (0.58, 0.78, 0.008), (0, 1.5, 0.02), level="A"),
                                 CYL("mount_l", "metal_steel", 0.012, 0.012, 0.05, (-0.24, 1.1, -0.02), seg=10, level="C", rot=(90, 0, 0)),
                                 CYL("mount_r", "metal_steel", 0.012, 0.012, 0.05, (0.24, 1.1, -0.02), seg=10, level="C", rot=(90, 0, 0)),
                             ]}

# ----------------------------------------------------------------------------- furniture
SPECS["meja_tulis"] = {"label": "Meja Bilik", "category": "perabot", "kind": "desk",
                       "components": [
                           B("top", "wood_oak", (1.26, 0.055, 0.64), (0, 0.74, 0), bevel=0.012),
                           *[CYL(f"leg_{i+1}", "wood_dark", 0.024, 0.03, 0.72, p, seg=12, level="B")
                             for i, p in enumerate([(-0.56, 0, -0.24), (0.56, 0, -0.24), (-0.56, 0, 0.24), (0.56, 0, 0.24)])],
                           B("apron", "wood_oak", (1.18, 0.06, 0.52), (0, 0.69, 0), bevel=0.008, level="B"),
                           B("drawer", "wood_oak", (0.4, 0.2, 0.54), (0.36, 0.6, 0), bevel=0.01, level="B"),
                           CYL("drawer_knob", "metal_brass", 0.016, 0.016, 0.024, (0.36, 0.6, 0.29), seg=12, level="C", rot=(90, 0, 0)),
                       ]}
SPECS["kerusi_kayu"] = {"label": "Kerusi", "category": "perabot", "kind": "chair",
                        "components": [
                            CUSH("seat", "fabric_teal", (0.44, 0.08, 0.42), (0, 0.45, 0), roundness=0.3),
                            B("seat_base", "wood_oak", (0.46, 0.05, 0.44), (0, 0.39, 0), bevel=0.012, level="B"),
                            *[CYL(f"leg_{i+1}", "wood_walnut", 0.019, 0.026, 0.39, p, seg=10, level="B")
                              for i, p in enumerate([(-0.19, 0, -0.18), (0.19, 0, -0.18), (-0.19, 0, 0.18), (0.19, 0, 0.18)])],
                            B("back_panel", "fabric_teal", (0.4, 0.4, 0.06), (0, 0.78, -0.19), bevel=0.02, level="A"),
                            *[B(f"upright_{i+1}", "wood_walnut", (0.04, 0.46, 0.04), p, bevel=0.008, level="C")
                              for i, p in enumerate([(-0.2, 0.62, -0.2), (0.2, 0.62, -0.2)])],
                            B("top_rail", "wood_walnut", (0.44, 0.05, 0.05), (0, 0.98, -0.19), bevel=0.01, level="C"),
                        ]}
SPECS["meja_sisi"] = {"label": "Meja Sisi Katil", "category": "perabot", "kind": "bedside_table",
                      "components": [
                          B("body", "wood_oak", (0.46, 0.5, 0.42), (0, 0.3, 0), bevel=0.014),
                          B("top", "wood_walnut", (0.5, 0.035, 0.46), (0, 0.57, 0), bevel=0.008, level="B"),
                          B("drawer", "wood_oak", (0.4, 0.16, 0.03), (0, 0.44, 0.21), bevel=0.008, level="B"),
                          CYL("knob", "metal_brass", 0.018, 0.018, 0.022, (0, 0.44, 0.24), seg=12, level="C", rot=(90, 0, 0)),
                          *[B(f"foot_{i+1}", "wood_dark", (0.05, 0.06, 0.05), p, level="C")
                            for i, p in enumerate([(-0.19, 0.03, -0.17), (0.19, 0.03, -0.17), (-0.19, 0.03, 0.17), (0.19, 0.03, 0.17)])],
                      ]}
SPECS["almari_baju"] = {"label": "Almari Pakaian", "category": "perabot", "kind": "wardrobe",
                        "components": [
                            B("carcass", "wood_oak", (1.2, 2.0, 0.56), (0, 1.0, 0), bevel=0.018),
                            B("door_left", "wood_walnut", (0.58, 1.9, 0.04), (-0.3, 1.02, 0.29), bevel=0.012, level="A"),
                            B("door_right", "wood_walnut", (0.58, 1.9, 0.04), (0.3, 1.02, 0.29), bevel=0.012, level="A"),
                            CYL("handle_l", "metal_brass", 0.014, 0.014, 0.16, (-0.06, 1.1, 0.33), seg=10, level="C"),
                            CYL("handle_r", "metal_brass", 0.014, 0.014, 0.16, (0.06, 1.1, 0.33), seg=10, level="C"),
                            B("cornice", "wood_walnut", (1.26, 0.08, 0.62), (0, 2.03, 0), bevel=0.014, level="B"),
                            *[B(f"plinth_{i+1}", "wood_dark", (0.1, 0.06, 0.5), p, level="C")
                              for i, p in enumerate([(-0.5, 0.03, 0), (0.5, 0.03, 0)])],
                        ]}
SPECS["rak_kayu"] = {"label": "Rak Barang", "category": "perabot", "kind": "shelf",
                     "components": [
                         *[B(f"post_{i+1}", "wood_dark", (0.05, 1.5, 0.05), p, bevel=0.008, level="B")
                           for i, p in enumerate([(-0.4, 0.75, -0.18), (0.4, 0.75, -0.18), (-0.4, 0.75, 0.18), (0.4, 0.75, 0.18)])],
                         *[B(f"shelf_{i+1}", "wood_oak", (0.84, 0.03, 0.4), (0, y, 0), bevel=0.006, level="A")
                           for i, y in enumerate([0.3, 0.66, 1.02, 1.38])],
                         B("back_panel", "fabric_cream", (0.82, 1.44, 0.012), (0, 0.86, -0.18), bevel=0.004, level="C"),
                     ]}

# ----------------------------------------------------------------------------- textiles
SPECS["cadar_baru"] = {"label": "Cadar Kapas", "category": "tekstil", "kind": "bedsheet",
                       "components": [
                           CUSH("sheet_layer_1", "fabric_linen", (0.5, 0.06, 0.36), (0, 0.03, 0), roundness=0.2),
                           CUSH("sheet_layer_2", "fabric_cream", (0.5, 0.06, 0.36), (0, 0.09, 0), roundness=0.2, level="B"),
                           CUSH("sheet_layer_3", "fabric_linen", (0.5, 0.06, 0.36), (0, 0.15, 0), roundness=0.2, level="B"),
                           B("fold_band", "fabric_teal", (0.52, 0.05, 0.06), (0, 0.12, 0.16), bevel=0.01, level="C"),
                       ]}
SPECS["set_bantal"] = {"label": "Set Bantal Empuk", "category": "tekstil", "kind": "pillow_set",
                       "components": [
                           CUSH("pillow_1", "fabric_linen", (0.6, 0.18, 0.38), (0, 0.09, 0), roundness=0.42),
                           CUSH("pillow_2", "fabric_linen", (0.6, 0.18, 0.38), (0, 0.27, 0.02), roundness=0.42, level="B"),
                           B("tag", "fabric_cream", (0.07, 0.02, 0.04), (0.26, 0.36, 0.12), bevel=0.004, level="C"),
                       ]}
SPECS["selimut_tebal"] = {"label": "Selimut Hotel", "category": "tekstil", "kind": "blanket",
                          "components": [
                              DUVET("duvet", "fabric_teal", 1.5, 1.9, (0, 0.1, 0)),
                              CUSH("fold_cuff", "fabric_linen", (1.5, 0.1, 0.3), (0, 0.16, -0.8), roundness=0.3, level="B"),
                          ]}
SPECS["set_tuala"] = {"label": "Set Tuala Mandi", "category": "tekstil", "kind": "towel_set",
                      "components": [
                          CUSH("towel_bath", "fabric_linen", (0.5, 0.07, 0.34), (0, 0.035, 0), roundness=0.18),
                          CUSH("towel_hand", "fabric_cream", (0.36, 0.06, 0.26), (0, 0.1, 0), roundness=0.18, level="B"),
                          CYL("towel_roll", "fabric_linen", 0.07, 0.07, 0.3, (0.3, 0.07, 0), seg=16, level="B", rot=(0, 0, 90)),
                          B("band", "fabric_teal", (0.52, 0.02, 0.06), (0, 0.075, 0.12), bevel=0.004, level="C"),
                      ]}

# ----------------------------------------------------------------------------- lighting
SPECS["mentol_led"] = {"label": "Mentol Lampu LED", "category": "pencahayaan", "kind": "lightbulb",
                       "components": [
                           {"name": "globe", "op": "lathe", "material": "ceramic_white", "segments": 20,
                            "profile": [[0.0, 0.03], [0.03, 0.03], [0.045, 0.06], [0.045, 0.11], [0.028, 0.13], [0.0, 0.13]],
                            "position": [0, 0, 0], "level": "A"},
                           CYL("base", "metal_steel", 0.018, 0.018, 0.045, (0, 0, 0), seg=16, level="B"),
                           CYL("thread", "metal_steel", 0.017, 0.017, 0.004, (0, 0.014, 0), seg=16, level="C"),
                           CYL("led_pad", "fabric_cream", 0.024, 0.024, 0.004, (0, 0.032, 0), seg=16, level="C"),
                       ]}
SPECS["lampu_siling"] = {"label": "Lampu Siling Baharu", "category": "pencahayaan", "kind": "ceiling_light",
                         "extra_materials": {
                             "abs_white": {"preset": "fabric", "baseColor": [246, 246, 243, 255], "roughness": 0.42,
                                           "albedo": "../../textures/pilot/abs_plastic_white.png", "max_dim": 512, "jpeg_quality": 82},
                             "diffuser_acrylic": {"preset": "glass", "baseColor": [250, 250, 246, 255], "roughness": 0.22,
                                                  "albedo": "../../textures/pilot/acrylic_diffuser.png", "max_dim": 512, "jpeg_quality": 84},
                         },
                         "components": [
                             CYL("mount_ring", "abs_white", 0.235, 0.235, 0.02, (0, 0.1, 0), seg=32, level="B"),
                             CYL("housing", "abs_white", 0.215, 0.225, 0.07, (0, 0.03, 0), seg=32),
                             CYL("rim", "abs_white", 0.232, 0.232, 0.014, (0, 0.092, 0), seg=32, level="B"),
                             CYL("led_board", "fabric_cream", 0.19, 0.19, 0.008, (0, 0.024, 0), seg=28, level="C"),
                             CYL("diffuser", "diffuser_acrylic", 0.2, 0.2, 0.012, (0, 0.012, 0), seg=32),
                             CYL("cable_gland", "plastic_grey", 0.014, 0.014, 0.02, (0.18, 0.095, 0), seg=12, level="C"),
                             *[CYL(f"screw_well_{i+1}", "metal_steel", 0.008, 0.008, 0.006, p, seg=10, level="C")
                               for i, p in enumerate([(-0.19, 0.112, 0), (0.19, 0.112, 0), (0, 0.112, 0.19)])],
                         ]}
SPECS["lampu_meja"] = {"label": "Lampu Meja", "category": "pencahayaan", "kind": "table_lamp",
                       "components": [
                           CYL("base", "metal_brass", 0.11, 0.13, 0.03, (0, 0, 0), seg=22),
                           CYL("stem", "metal_brass", 0.013, 0.016, 0.34, (0, 0.03, 0), seg=12, level="B"),
                           {"name": "shade", "op": "lathe", "material": "fabric_cream", "segments": 24,
                            "profile": [[0.0, 0.0], [0.16, 0.0], [0.1, 0.2], [0.0, 0.2]],
                            "position": [0, 0.34, 0], "level": "A"},
                           CYL("bulb", "fabric_cream", 0.035, 0.035, 0.05, (0, 0.42, 0), seg=14, level="C"),
                           CYL("switch", "plastic_black", 0.012, 0.012, 0.02, (0, 0.02, 0.12), seg=10, level="C", rot=(90, 0, 0)),
                       ]}

# ----------------------------------------------------------------------------- paint tins
def paint_tin(colour) -> List[dict]:
    return [
        CYL("tin_body", "paint_tin", 0.085, 0.085, 0.16, (0, 0, 0), seg=22),
        CYL("tin_lid", "metal_steel", 0.09, 0.09, 0.012, (0, 0.16, 0), seg=22, level="B"),
        CYL("label_band", "paint_label", 0.087, 0.087, 0.06, (0, 0.05, 0), seg=22, level="B"),
        B("bail_lug_l", "metal_steel", (0.014, 0.03, 0.02), (-0.085, 0.15, 0), level="C"),
        B("bail_lug_r", "metal_steel", (0.014, 0.03, 0.02), (0.085, 0.15, 0), level="C"),
        B("bail_handle", "metal_steel", (0.18, 0.008, 0.008), (0, 0.2, 0), level="C"),
    ]


for item_id, label, colour in (("cat_putih_sage", "Cat Dinding Hijau Lembut", [156, 168, 146]),
                              ("cat_krim", "Cat Dinding Krim Hangat", [237, 230, 216]),
                              ("cat_biru", "Cat Dinding Biru Tenang", [217, 229, 237])):
    SPECS[item_id] = {"label": label, "category": "pembaikan", "kind": "wall_paint",
                      "components": paint_tin(colour),
                      "extra_materials": {"paint_tin": {"preset": "paint", "baseColor": colour + [255]},
                                          "paint_label": {"preset": "fabric", "baseColor": [250, 250, 248, 255]}}}

SPECS["cermin_ganti"] = {"label": "Cermin Ganti (Anti Pecah)", "category": "pembaikan", "kind": "mirror_replace",
                         "components": [
                             B("frame", "wood_dark", (0.66, 0.86, 0.032), (0, 1.4, 0), bevel=0.012),
                             B("glass", "glass", (0.6, 0.8, 0.008), (0, 1.4, 0.024), level="A"),
                             B("shatter_film", "plastic_grey", (0.62, 0.82, 0.004), (0, 1.4, -0.02), level="C"),
                             *[B(f"clip_{i+1}", "metal_steel", (0.05, 0.02, 0.03), p, level="C")
                               for i, p in enumerate([(-0.3, 1.0, 0.02), (0.3, 1.0, 0.02), (0, 1.79, 0.02)])],
                         ]}

# ----------------------------------------------------------------------------- appliances
SPECS["aircond_unit"] = {"label": "Aircond Inverter 1.0HP", "category": "pendingin", "kind": "aircond",
                         "extra_materials": {
                             "abs_white": {"preset": "fabric", "baseColor": [246, 246, 243, 255], "roughness": 0.42,
                                           "albedo": "../../textures/pilot/abs_plastic_white.png", "max_dim": 512, "jpeg_quality": 82},
                             "alu_badge": {"preset": "metal", "baseColor": [188, 192, 197, 255], "roughness": 0.32, "metallic": 0.85,
                                           "albedo": "../../textures/pilot/brushed_alu.png", "max_dim": 256, "jpeg_quality": 80},
                         },
                         "components": [
                             B("body", "abs_white", (0.86, 0.28, 0.21), (0, 2.1, 0), bevel=0.03),
                             B("front_panel", "abs_white", (0.82, 0.2, 0.02), (0, 2.08, 0.11), bevel=0.012, level="B"),
                             *[B(f"louver_{i+1}", "abs_white", (0.78, 0.018, 0.03), (0, 2.02 - i * 0.045, 0.12), bevel=0.004, level="B")
                               for i in range(5)],
                             B("flap", "abs_white", (0.8, 0.05, 0.05), (0, 1.955, 0.115), bevel=0.012, level="B", rot=(18, 0, 0)),
                             B("display", "screen", (0.1, 0.03, 0.008), (0.3, 2.14, 0.12), level="C"),
                             B("badge", "alu_badge", (0.16, 0.02, 0.004), (-0.24, 2.14, 0.122), level="C"),
                             B("bracket_l", "metal_steel", (0.06, 0.2, 0.03), (-0.3, 2.1, -0.12), bevel=0.006, level="B"),
                             B("bracket_r", "metal_steel", (0.06, 0.2, 0.03), (0.3, 2.1, -0.12), bevel=0.006, level="B"),
                             CYL("drain_pipe", "plastic_grey", 0.012, 0.012, 0.3, (-0.35, 1.8, 0.02), seg=12, level="C"),
                             CYL("screw_l", "metal_steel", 0.007, 0.007, 0.012, (-0.38, 2.04, 0.122), seg=8, level="C", rot=(90, 0, 0)),
                             CYL("screw_r", "metal_steel", 0.007, 0.007, 0.012, (0.38, 2.04, 0.122), seg=8, level="C", rot=(90, 0, 0)),
                         ]}
SPECS["suis_dinding"] = {"label": "Suis & Soket Baharu", "category": "elektrik", "kind": "wall_switch",
                         "extra_materials": {
                             "abs_white": {"preset": "fabric", "baseColor": [246, 246, 243, 255], "roughness": 0.4,
                                           "albedo": "../../textures/pilot/abs_plastic_white.png", "max_dim": 512, "jpeg_quality": 82},
                             "alu_badge": {"preset": "metal", "baseColor": [188, 192, 197, 255], "roughness": 0.32, "metallic": 0.85,
                                           "albedo": "../../textures/pilot/brushed_alu.png", "max_dim": 256, "jpeg_quality": 80},
                         },
                         "components": [
                             B("wall_box", "plastic_grey", (0.13, 0.13, 0.035), (0, 0.4, -0.02), bevel=0.004, level="C"),
                             B("plate", "abs_white", (0.15, 0.15, 0.012), (0, 0.4, 0), bevel=0.005),
                             B("switch_1_well", "abs_white", (0.05, 0.066, 0.004), (-0.035, 0.42, 0.008), level="C"),
                             B("switch_1_rocker", "abs_white", (0.042, 0.056, 0.012), (-0.035, 0.421, 0.012), bevel=0.004, level="B", rot=(-8, 0, 0)),
                             B("switch_2_well", "abs_white", (0.05, 0.066, 0.004), (0.035, 0.42, 0.008), level="C"),
                             B("switch_2_rocker", "abs_white", (0.042, 0.056, 0.012), (0.035, 0.421, 0.012), bevel=0.004, level="B", rot=(-8, 0, 0)),
                             B("socket_module", "abs_white", (0.09, 0.07, 0.01), (0, 0.35, 0.008), bevel=0.004, level="B"),
                             *[CYL(f"socket_shutter_{i+1}", "plastic_grey", 0.008, 0.008, 0.004, p, seg=10, level="C")
                               for i, p in enumerate([(-0.018, 0.35, 0.016), (0.018, 0.35, 0.016)])],
                             CYL("led", "fabric_cream", 0.004, 0.004, 0.004, (0, 0.465, 0.012), seg=8, level="C"),
                             B("label_strip", "alu_badge", (0.1, 0.012, 0.003), (0, 0.455, 0.01), level="C"),
                             *[CYL(f"screw_{i+1}", "metal_steel", 0.005, 0.005, 0.006, p, seg=8, level="C")
                               for i, p in enumerate([(-0.062, 0.462, 0.01), (0.062, 0.462, 0.01)])],
                         ]}
SPECS["kipas_berdiri"] = {"label": "Kipas Berdiri", "category": "elektrik", "kind": "fan",
                          "components": [
                              CYL("base", "plastic_black", 0.17, 0.21, 0.04, (0, 0, 0), seg=24),
                              CYL("pole", "metal_steel", 0.017, 0.02, 0.95, (0, 0.04, 0), seg=14, level="A"),
                              B("motor", "plastic_black", (0.15, 0.14, 0.15), (0, 1.02, 0), bevel=0.03, level="B"),
                              *[B(f"blade_{i+1}", "plastic_grey", (0.3, 0.012, 0.11), (0, 1.02, 0.06), bevel=0.005, level="B", rot=(0, i * 120, 0))
                                for i in range(3)],
                              CYL("guard_ring", "metal_steel", 0.34, 0.34, 0.012, (0, 1.02, 0.05), seg=32, level="C", rot=(90, 0, 0)),
                              CYL("hub", "plastic_black", 0.036, 0.036, 0.05, (0, 1.02, 0.07), seg=16, level="C", rot=(90, 0, 0)),
                              B("speed_buttons", "plastic_grey", (0.08, 0.02, 0.02), (0, 0.98, -0.09), level="C"),
                          ]}
SPECS["peti_sejuk_mini"] = {"label": "Peti Sejuk Mini", "category": "dapur", "kind": "fridge",
                            "components": [
                                B("body", "plastic_white", (0.5, 0.85, 0.52), (0, 0.44, 0), bevel=0.02),
                                B("door", "plastic_white", (0.48, 0.8, 0.04), (0, 0.45, 0.27), bevel=0.012, level="A"),
                                B("door_gasket", "plastic_grey", (0.44, 0.76, 0.008), (0, 0.45, 0.25), level="C"),
                                CYL("handle", "metal_steel", 0.012, 0.012, 0.28, (0.19, 0.5, 0.3), seg=10, level="B"),
                                *[B(f"foot_{i+1}", "plastic_black", (0.05, 0.04, 0.05), p, level="C")
                                  for i, p in enumerate([(-0.19, 0.02, -0.2), (0.19, 0.02, -0.2), (-0.19, 0.02, 0.2), (0.19, 0.02, 0.2)])],
                                B("brand_strip", "metal_steel", (0.3, 0.02, 0.006), (0, 0.8, 0.29), level="C"),
                            ]}
SPECS["cerek_elektrik"] = {"label": "Cerek Elektrik", "category": "dapur", "kind": "kettle",
                           "components": [
                               CYL("base", "plastic_black", 0.09, 0.095, 0.03, (0, 0, 0), seg=22),
                               {"name": "body", "op": "lathe", "material": "metal_steel", "segments": 24,
                                "profile": [[0.0, 0.03], [0.1, 0.03], [0.105, 0.09], [0.088, 0.2], [0.05, 0.23], [0.0, 0.23]],
                                "position": [0, 0, 0], "level": "A"},
                               CYL("lid", "plastic_black", 0.052, 0.058, 0.022, (0, 0.23, 0), seg=20, level="B"),
                               CYL("lid_knob", "plastic_black", 0.014, 0.014, 0.018, (0, 0.25, 0), seg=10, level="C"),
                               B("handle", "plastic_black", (0.03, 0.14, 0.03), (0.1, 0.15, 0), bevel=0.008, level="B"),
                               B("spout", "metal_steel", (0.026, 0.05, 0.07), (-0.09, 0.2, 0), bevel=0.008, level="B"),
                               B("switch", "plastic_black", (0.03, 0.02, 0.012), (0, 0.06, 0.1), level="C"),
                           ]}
SPECS["mikro_ketuhar"] = {"label": "Mikro Ketuhar", "category": "dapur", "kind": "microwave",
                          "components": [
                              B("body", "plastic_black", (0.52, 0.3, 0.36), (0, 0.17, 0), bevel=0.014),
                              B("door", "plastic_grey", (0.36, 0.26, 0.02), (-0.06, 0.17, 0.19), bevel=0.008, level="A"),
                              B("door_glass", "glass", (0.3, 0.2, 0.006), (-0.06, 0.17, 0.2), level="B"),
                              B("control_panel", "plastic_grey", (0.13, 0.26, 0.012), (0.18, 0.17, 0.19), bevel=0.006, level="B"),
                              CYL("knob_top", "plastic_black", 0.02, 0.02, 0.02, (0.18, 0.26, 0.21), seg=12, level="C", rot=(90, 0, 0)),
                              CYL("knob_bottom", "plastic_black", 0.02, 0.02, 0.02, (0.18, 0.11, 0.21), seg=12, level="C", rot=(90, 0, 0)),
                              *[B(f"foot_{i+1}", "plastic_black", (0.04, 0.02, 0.04), p, level="C")
                                for i, p in enumerate([(-0.2, 0.01, -0.14), (0.2, 0.01, -0.14)])],
                          ]}
SPECS["tv_led"] = {"label": 'TV Pintar 40"', "category": "teknologi", "kind": "tv",
                   "components": [
                       B("screen", "screen", (0.9, 0.52, 0.03), (0, 0.72, 0), bevel=0.006),
                       B("bezel", "plastic_black", (0.94, 0.56, 0.02), (0, 0.72, -0.02), bevel=0.008, level="B"),
                       B("neck", "plastic_black", (0.1, 0.12, 0.06), (0, 0.4, -0.03), bevel=0.008, level="B"),
                       B("foot", "plastic_black", (0.44, 0.02, 0.2), (0, 0.34, -0.03), bevel=0.008, level="A"),
                       CYL("led", "fabric_cream", 0.004, 0.004, 0.004, (0.42, 0.46, 0.02), seg=8, level="C"),
                       B("brand", "plastic_grey", (0.06, 0.012, 0.004), (0, 0.45, 0.018), level="C"),
                   ]}
SPECS["pc_bilik_khas"] = {"label": "Set PC Meja", "category": "teknologi", "kind": "pc_setup",
                          "components": [
                              B("tower", "plastic_black", (0.2, 0.44, 0.42), (0.42, 0.22, 0), bevel=0.012),
                              B("tower_glass", "glass", (0.008, 0.34, 0.34), (0.53, 0.24, 0), level="B"),
                              B("monitor_panel", "screen", (0.56, 0.33, 0.025), (-0.1, 0.52, -0.02), bevel=0.005, level="A"),
                              B("monitor_stand", "plastic_black", (0.08, 0.14, 0.06), (-0.1, 0.36, -0.02), level="B"),
                              B("monitor_base", "plastic_black", (0.3, 0.015, 0.18), (-0.1, 0.3, -0.02), level="B"),
                              B("keyboard", "plastic_black", (0.42, 0.02, 0.14), (-0.1, 0.31, 0.2), bevel=0.006, level="A"),
                              CUSH("mouse", "plastic_black", (0.07, 0.035, 0.11), (0.16, 0.32, 0.2), roundness=0.45, level="B"),
                              B("mousepad", "fabric_teal", (0.24, 0.006, 0.2), (0.16, 0.302, 0.2), level="C"),
                          ]}
SPECS["laptop_kerja"] = {"label": "Laptop Kerja", "category": "teknologi", "kind": "laptop",
                         "components": [
                             B("base", "metal_steel", (0.34, 0.018, 0.24), (0, 0.009, 0), bevel=0.004),
                             B("keyboard", "plastic_black", (0.3, 0.006, 0.13), (0, 0.02, -0.02), level="B"),
                             B("trackpad", "plastic_grey", (0.1, 0.004, 0.07), (0, 0.02, 0.07), level="C"),
                             B("lid", "metal_steel", (0.34, 0.22, 0.012), (0, 0.12, -0.12), bevel=0.004, level="A", rot=(-100, 0, 0)),
                             B("screen", "screen", (0.31, 0.19, 0.004), (0, 0.12, -0.114), level="A", rot=(-100, 0, 0)),
                             B("hinge", "metal_steel", (0.3, 0.012, 0.012), (0, 0.02, -0.118), level="C"),
                         ]}
SPECS["router_wifi"] = {"label": "Router WiFi", "category": "teknologi", "kind": "router",
                        "components": [
                            B("body", "plastic_black", (0.22, 0.05, 0.16), (0, 0.03, 0), bevel=0.01),
                            *[CYL(f"antenna_{i+1}", "plastic_black", 0.007, 0.008, 0.16, p, seg=8, level="B")
                              for i, p in enumerate([(-0.09, 0.05, -0.06), (0.09, 0.05, -0.06), (0, 0.05, -0.075)])],
                            *[CYL(f"led_{i+1}", "fabric_cream", 0.0035, 0.0035, 0.004, (x, 0.058, 0.05), seg=8, level="C")
                              for i, x in enumerate([-0.05, 0, 0.05])],
                            B("ports", "metal_steel", (0.12, 0.012, 0.02), (0, 0.02, 0.08), level="C"),
                            *[B(f"foot_{i+1}", "plastic_grey", (0.02, 0.01, 0.02), p, level="C")
                              for i, p in enumerate([(-0.08, 0.005, -0.05), (0.08, 0.005, -0.05)])],
                        ]}
SPECS["set_mop_penyapu"] = {"label": "Set Penyapu & Mop", "category": "pembersihan", "kind": "broom_mop",
                            "components": [
                                CYL("broom_handle", "wood_oak", 0.011, 0.013, 1.1, (-0.12, 0, 0), seg=10),
                                B("broom_head", "wood_oak", (0.3, 0.05, 0.07), (-0.12, 0.03, 0), bevel=0.008, level="A"),
                                B("bristles", "fabric_cream", (0.28, 0.02, 0.06), (-0.12, 0.012, 0), bevel=0.006, level="B"),
                                CYL("mop_handle", "metal_steel", 0.013, 0.014, 1.05, (0.12, 0, 0), seg=10),
                                CYL("mop_head", "fabric_teal", 0.07, 0.11, 0.12, (0.12, 0, 0), seg=18, level="A"),
                                B("mop_band", "plastic_grey", (0.11, 0.03, 0.11), (0.12, 0.13, 0), bevel=0.006, level="C"),
                            ]}
SPECS["penggera_asap"] = {"label": "Penggera Asap", "category": "keselamatan", "kind": "smoke_alarm",
                          "extra_materials": {
                              "abs_white": {"preset": "fabric", "baseColor": [246, 246, 243, 255], "roughness": 0.4,
                                            "albedo": "../../textures/pilot/abs_plastic_white.png", "max_dim": 512, "jpeg_quality": 82},
                              "grille": {"preset": "fabric", "baseColor": [236, 236, 232, 255], "roughness": 0.55,
                                         "albedo": "../../textures/pilot/grille_perf.png", "max_dim": 256, "jpeg_quality": 80},
                          },
                          "components": [
                              CYL("mount_plate", "abs_white", 0.062, 0.062, 0.008, (0, 0.092, 0), seg=32, level="B"),
                              {"name": "housing_dome", "op": "lathe", "material": "abs_white", "segments": 32,
                               "profile": [[0.0, 0.0], [0.062, 0.0], [0.062, 0.028], [0.06, 0.04], [0.055, 0.05],
                                           [0.045, 0.058], [0.03, 0.062], [0.0, 0.064]],
                               "position": [0, 0.02, 0], "level": "A"},
                              CYL("grille_band", "grille", 0.0605, 0.0605, 0.014, (0, 0.028, 0), seg=32, level="B"),
                              *[B(f"vent_{i+1}", "plastic_grey", (0.022, 0.005, 0.006),
                                 (0.052 * __import__("math").sin(i * 1.0472), 0.045, 0.052 * __import__("math").cos(i * 1.0472)),
                                 bevel=0.001, level="C", rot=(0, __import__("math").degrees(i * 1.0472), 0)) for i in range(6)],
                              CYL("test_button", "abs_white", 0.015, 0.015, 0.007, (0.0, 0.082, 0.0), seg=16, level="C"),
                              CYL("led", "screen", 0.004, 0.004, 0.004, (0.022, 0.084, 0.018), seg=8, level="C"),
                              CYL("screw", "metal_steel", 0.005, 0.005, 0.006, (-0.026, 0.084, -0.02), seg=8, level="C"),
                          ]}
SPECS["peti_selamat"] = {"label": "Peti Selamat Mini", "category": "keselamatan", "kind": "safe_box",
                         "components": [
                             B("body", "metal_steel", (0.4, 0.4, 0.36), (0, 0.21, 0), bevel=0.012),
                             B("door", "metal_steel", (0.34, 0.34, 0.03), (0, 0.22, 0.19), bevel=0.01, level="A"),
                             CYL("dial", "metal_brass", 0.04, 0.04, 0.024, (0, 0.26, 0.21), seg=20, level="B", rot=(90, 0, 0)),
                             B("handle_lever", "metal_brass", (0.1, 0.022, 0.022), (0.09, 0.19, 0.21), bevel=0.006, level="B"),
                             CYL("hinge_top", "metal_steel", 0.012, 0.012, 0.05, (-0.16, 0.33, 0.19), seg=10, level="C"),
                             CYL("hinge_bottom", "metal_steel", 0.012, 0.012, 0.05, (-0.16, 0.11, 0.19), seg=10, level="C"),
                             *[B(f"foot_{i+1}", "plastic_black", (0.05, 0.02, 0.05), p, level="C")
                               for i, p in enumerate([(-0.15, 0.01, -0.13), (0.15, 0.01, -0.13), (-0.15, 0.01, 0.13), (0.15, 0.01, 0.13)])],
                         ]}


# ----------------------------------------------------------------------------- runner
def full_spec(item_id: str) -> dict:
    spec = SPECS[item_id]
    mats = materials()
    mats.update(spec.get("extra_materials", {}))
    return {
        "asset": f"shop_{item_id}",
        "label": spec["label"],
        "category": spec["category"],
        "kind": spec["kind"],
        "ground_to_y0": True,
        "materials": mats,
        "components": spec["components"],
    }


def write_manifests(item_id: str, spec: dict, out_dir: Path) -> None:
    comps = []
    for c in spec["components"]:
        comps.append({
            "name": c["name"], "material": c["material"], "level": c.get("level", "B"),
            "op": c["op"], "position": c.get("position", [0, 0, 0]),
            "size": c.get("size"), "profile": c.get("profile"),
        })
    (out_dir / "component_manifest.json").write_text(json.dumps({
        "asset": spec["asset"], "source": "src/game/catalog.ts#SHOP_ITEMS",
        "components": comps,
    }, indent=2), encoding="utf-8")

    used = sorted({c["material"] for c in spec["components"]})
    (out_dir / "material_manifest.json").write_text(json.dumps({
        "asset": spec["asset"],
        "materials": {m: spec["materials"][m] for m in used},
    }, indent=2), encoding="utf-8")

    lines = [f"# {spec['asset']} — reference analysis", "",
             f"- Nama dalam game: **{spec['label']}**",
             f"- Kategori: `{spec['category']}` · kind: `{spec['kind']}`",
             "- Skala: meter sebenar, grounded pada Y = 0.",
             "", "## Komponen", ""]
    for c in comps:
        lines.append(f"- **{c['name']}** · Level {c['level']} · `{c['op']}` · material `{c['material']}`")
    (out_dir / "reference_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()

    only = [s for s in args.only.split(",") if s]
    ids = [i for i in SPECS if (not only or i in only) and i not in REBUILT and i not in USER_FIXED and i not in ALIASED]
    if not only:
        print(f"skipping {len(REBUILT)} reference-rebuilt ids: {', '.join(sorted(REBUILT))}")
        print(f"skipping {len(USER_FIXED)} owner-fixed ids: {', '.join(sorted(USER_FIXED))}")
    SPEC_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    GLB_DIR.mkdir(parents=True, exist_ok=True)

    index = {}
    failed = []
    for item_id in ids:
        spec = full_spec(item_id)
        spec_path = SPEC_DIR / f"shop_{item_id}.json"
        spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
        out_dir = OUT_DIR / item_id
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            scene, registry, _ = build_from_spec(spec_path, out_dir)
            glb_bytes = scene.export(file_type="glb")
            glb_path = out_dir / f"shop_{item_id}.glb"
            glb_path.write_bytes(glb_bytes)
            shutil.copy2(glb_path, GLB_DIR / f"{item_id}.glb")
            mesh_report = inspect_scene(scene, glb_path=glb_path)
            tex_report = registry.budget_report()
            write_manifests(item_id, spec, out_dir)
            # Stage 7: manifest validation against the exported GLB
            validation = validate_against_manifests(
                {"qa": mesh_report, "textures": tex_report},
                out_dir / "component_manifest.json",
                out_dir / "material_manifest.json",
            )
            renders = {} if args.no_render else render_all_views(scene, out_dir / "renders")
            report = {"asset": spec["asset"], "glb": str(glb_path.relative_to(ROOT)),
                      "mesh": mesh_report, "textures": tex_report, "renders": renders,
                      "validation": validation}
            (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            index[item_id] = {
                "id": item_id, "label": spec["label"], "kind": spec["kind"],
                "category": spec["category"], "glb": f"assets/models/shop/{item_id}.glb",
                "triangles": mesh_report["totalTriangles"], "meshes": mesh_report["meshCount"],
                "kb": mesh_report["glbSizeKB"],
                "grounded": mesh_report["groundedAtY0"], "uvs": mesh_report["allPartsHaveUV"],
                "invertedFaces": mesh_report.get("invertedPartCount", 0),
            }
            ok = (mesh_report["groundedAtY0"] and mesh_report["allPartsHaveUV"]
                  and tex_report["withinBudget"] and mesh_report.get("degenerateTriangles", 0) == 0
                  and not validation.get("passed") is False)
            print(f"{'OK ' if ok else 'WARN'} {item_id:18} tris={mesh_report['totalTriangles']:5} "
                  f"meshes={mesh_report['meshCount']:2} glb={mesh_report['glbSizeKB']}KB "
                  f"tex={tex_report['totalKB']}KB")
            if not validation.get("passed", True):
                print(f"     manifest: {validation.get('issues')}")
            if not ok:
                failed.append(item_id)
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {item_id}: {exc}")
            failed.append(item_id)

    index_path = GLB_DIR / "index.json"
    if only and index_path.exists():
        previous = json.loads(index_path.read_text(encoding="utf-8")).get("items", {})
        previous.update(index)
        index = previous
    index_path.write_text(json.dumps({
        "generated": "tools/asset-foundry/shop/build_shop.py",
        "count": len(index), "items": index,
    }, indent=2), encoding="utf-8")
    print(f"\n{len(index)}/{len(ids)} models built -> public/assets/models/shop/")
    if failed:
        print("problems:", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
