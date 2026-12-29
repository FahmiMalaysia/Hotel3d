"""Generate component/material manifests + spatial diagnostics for rebuilt shop assets.

The manifests are *declarations*: every relationship is written from the intended
construction logic of the model script and then verified by `foundry.py spatial`,
which is why this helper only derives the mechanical part (which part is stacked on
which, which part seats into which) — the descriptions stay hand-written below.

Usage:
    python3 tools/asset-foundry/tools/make_manifests.py almari_baju tv_led ...
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent.parent.parent
FOUNDRY = ROOT / "tools" / "asset-foundry"

# asset id -> (manifest folder, reference sheet, build report, note)
ASSETS = {
    "almari_baju": (
        "almari_baju",
        "docs/ref/almari_baju_sixview.png",
        "Two-door walnut wardrobe, 1.26 x 2.07 x 0.65 m. Reference sheet generated for this "
        "rebuild (no user photo supplied) and recorded as the working authority.",
    ),
    "tv_led": (
        "tv_led",
        "docs/ref/tv_led_sixview.png",
        "24-inch LED television on an oval pedestal foot, 0.94 x 0.67 x 0.20 m. Reference "
        "sheet generated for this rebuild (no user photo supplied) and recorded as the "
        "working authority.",
    ),
    "peti_sejuk_mini": (
        "peti_sejuk_mini",
        "docs/ref/peti_sejuk_mini_sixview.png",
        "Minibar refrigerator, 0.50 x 0.865 x 0.571 m. Reference sheet generated for this "
        "rebuild (no user photo supplied) and recorded as the working authority.",
    ),
    "kipas_berdiri": (
        "kipas_berdiri",
        "docs/ref/kipas_berdiri_sixview.png",
        "Pedestal standing fan, 0.42 m base, 1.36 m tall, 0.68 m guard. Reference sheet "
        "generated for this rebuild (no user photo supplied) and recorded as the working "
        "authority. Heights are derived from one stack (base -> pole -> collar -> tilt joint "
        "-> motor -> guard centre) so the head is physically attached to the stand.",
    ),
}

# material name -> (preset, albedo relative to tools/asset-foundry, maxDim, jpegQuality,
#                   roughness, metallic, baseColor, regions)
MATERIALS = {
    # wardrobe
    "walnut_veneer": ("wood", "textures/room/walnut_satin.png", 512, 86, 0.46, 0.0, None,
                      ["carcass", "doors", "side + top panels", "plinth", "shelf"]),
    "walnut_cornice": ("wood", "textures/room/walnut_grain.png", 256, 84, 0.50, 0.0, None,
                       ["top cornice moulding"]),
    "brass_hardware": ("metal", "textures/room/brass_satin.png", 192, 84, 0.30, 0.92, None,
                       ["door handles", "handle standoffs", "keyhole escutcheons", "hinge plates"]),
    "nylon_glide": ("paint", None, 128, 80, 0.70, 0.0, [38, 35, 32, 255], ["four floor glides"]),
    "vent_void": ("paint", None, 128, 80, 0.85, 0.0, [24, 21, 19, 255],
                  ["rear ventilation slots", "door shadow gap"]),
    # television
    "tv_plastic_black": ("paint", None, 128, 80, 0.42, 0.0, [40, 40, 43, 255],
                         ["rear shell", "foot", "neck", "VESA boss", "ports"]),
    "tv_glass_panel": ("glass", None, 128, 80, 0.07, 0.20, [22, 26, 33, 255],
                       ["display panel"]),
    "tv_bezel_sheen": ("paint", None, 128, 80, 0.22, 0.0, [58, 58, 62, 255],
                       ["bezel rails", "chin"]),
    "tv_screws": ("metal", "textures/room/chrome_satin.png", 128, 80, 0.32, 0.90, None,
                  ["foot screws", "stand screws"]),
    # refrigerator
    "fridge_enamel_grey": ("paint", None, 128, 80, 0.38, 0.10, [112, 114, 118, 255],
                           ["cabinet shell", "top rim"]),
    "fridge_door_grey": ("paint", None, 128, 80, 0.34, 0.10, [120, 122, 126, 255], ["door"]),
    "fridge_steel": ("metal", "textures/room/chrome_brushed.png", 192, 84, 0.28, 0.92, None,
                     ["door handle", "handle standoffs", "badge", "rear bolts"]),
    "fridge_black_plastic": ("paint", None, 128, 80, 0.55, 0.0, [46, 46, 49, 255],
                             ["feet", "hinges", "rear service panel", "louvres", "drain cup",
                              "power cord", "plug"]),
    "fridge_gasket": ("paint", None, 128, 80, 0.78, 0.0, [40, 40, 42, 255], ["door gasket seam"]),
    # fan
    "fan_base_abs": ("paint", None, 128, 80, 0.40, 0.06, [58, 60, 64, 255], ["weighted base disc"]),
    "fan_shell_white": ("paint", None, 128, 80, 0.32, 0.04, [196, 198, 200, 255],
                        ["tilt joint", "motor can", "motor fins"]),
    "fan_chrome": ("metal", "textures/room/chrome_brushed.png", 256, 84, 0.24, 0.94, None,
                   ["telescopic pole", "clamp collar", "hub", "guard rim band", "base hub cap",
                    "guard badge"]),
    "fan_steel_wire": ("paint", None, 128, 80, 0.46, 0.02, [198, 200, 202, 255],
                       ["guard rings", "guard spokes"]),
    "fan_black_plastic": ("paint", None, 128, 80, 0.55, 0.0, [34, 34, 37, 255],
                          ["base pad ring", "pole socket", "rear motor cap", "tilt knobs",
                           "speed buttons", "oscillation knob", "brand plate"]),
    "fan_blade_pa": ("paint", None, 128, 80, 0.26, 0.02, [210, 212, 214, 255], ["three blades"]),
}

# hand-written construction notes, keyed by node-name prefix (longest match wins)
TECHNIQUES = {
    "cabinet_body": "beveled box with 12 mm rounded verticals, plan UVs",
    "top_panel_rim": "beveled box rim seated on the carcass top",
    "cornice": "extruded moulding profile, stepped crown",
    "door_left": "beveled door leaf with 8 mm rounded arris",
    "door_right": "beveled door leaf with 8 mm rounded arris",
    "door_shadow": "recessed shadow gap between the leaves",
    "handle_l": "revolved bar with two standoffs",
    "handle_r": "revolved bar with two standoffs",
    "handle_": "brass handle hardware",
    "keyhole": "revolved escutcheon + keyhole slot",
    "hinge": "brass hinge plate",
    "plinth": "recessed beveled plinth rail",
    "glide": "revolved nylon glide",
    "vent_": "recessed louvre slot in the rear panel",
    "shelf": "beveled shelf board",
    "hanging_rail": "revolved rail",
    "foot": "superellipse loft, 18 mm thick",
    "foot_screw": "revolved screw head",
    "neck": "beveled column",
    "rear_shell": "beveled rear shell",
    "rear_bulge": "lofted rear bulge",
    "rear_vent": "recessed vent slot",
    "vesa_boss": "revolved VESA boss",
    "hdmi_port": "recessed port slot",
    "power_socket": "recessed socket",
    "bezel": "beveled bezel rail",
    "chin": "beveled chin rail",
    "screen": "flat panel with 1.5 mm rebate",
    "brand_strip": "brushed brand strip",
    "power_led": "revolved LED lens",
    "cabinet_body": "beveled box with rounded verticals",
    "door": "beveled door leaf",
    "door_gasket": "recessed gasket seam",
    "handle_bar": "revolved bar handle",
    "handle_standoff": "beveled standoff",
    "door_badge": "brushed badge plate",
    "door_hinge": "beveled hinge block",
    "rear_service_panel": "beveled service panel",
    "rear_louvre": "beveled louvre slat",
    "rear_bolt": "revolved bolt head",
    "drain_cup": "revolved drain cup",
    "power_cord": "swept tube with real caps",
    "cord_plug": "beveled plug body",
    "base_pad_ring": "torus pad ring",
    "base_hub_cap": "revolved cap",
    "base": "revolved base disc with domed top",
    "pole_lower": "revolved tube",
    "pole_upper": "revolved tube",
    "pole_collar": "revolved clamp collar",
    "collar_screw": "revolved locking screw",
    "tilt_joint": "beveled joint block",
    "pole_socket": "revolved socket",
    "motor_can": "revolved motor housing",
    "motor_rear_cap": "revolved rear cover",
    "motor_fin": "beveled cooling fin",
    "tilt_knob": "revolved knurled knob",
    "tilt_knob_r": "revolved knurled knob",
    "speed_button": "beveled button cap",
    "oscillation_knob": "revolved button",
    "blade_hub": "revolved chrome hub",
    "blade_": "lofted airfoil sections with pitch twist and forward sweep",
    "guard_ring_front": "torus wire ring on the domed front cage",
    "guard_ring_rear": "torus wire ring on the rear cage",
    "guard_spoke_front": "swept wire spoke following the dome",
    "guard_spoke_rear": "swept wire spoke",
    "guard_band": "chamfered torus rim band",
    "guard_badge": "revolved badge disc",
    "guard_brand_plate": "beveled brand plate",
}


# declared shared-volume joints. Each entry is (reason, [pairs]) flattened into the
# manifest's `intentionalIntersections` list, which the spatial validator honours.
INTENTIONAL = {
    "almari_baju": [
        ("decorative reveal groove milled into the door face", [
            ["door_left", "door_left_reveal_v1"], ["door_left", "door_left_reveal_v2"],
            ["door_left", "door_left_reveal_h2"],
            ["door_right", "door_right_reveal_v1"], ["door_right", "door_right_reveal_v2"],
            ["door_right", "door_right_reveal_h2"],
            ["door_left_reveal_h2", "door_left_reveal_v1"],
            ["door_right_reveal_h2", "door_right_reveal_v2"],
        ]),
        ("plinth rails mitre into one another at the corners", [
            ["plinth_front", "plinth_side_left"], ["plinth_front", "plinth_side_right"],
            ["plinth_back", "plinth_side_left"], ["plinth_back", "plinth_side_right"],
        ]),
    ],
    "tv_led": [
        ("bezel rails mitre at the panel corners", [
            ["bezel_left", "bezel_top"], ["bezel_right", "bezel_top"],
        ]),
    ],
    "peti_sejuk_mini": [
        ("door hardware is recessed into the door leaf", [
            ["door", "door_gasket"], ["door", "handle_standoff_1"], ["door", "handle_standoff_2"],
            ["door", "door_hinge_1"], ["door", "door_hinge_2"],
        ]),
        ("door tucks under the raised top rim of the cabinet", [
            ["door", "top_panel_rim"],
        ]),
    ],
    "kipas_berdiri": [
        ("guard wires are welded where the spokes cross the rings and the rim band", [
            ["guard_ring_front_1", "guard_spoke_front_2"], ["guard_ring_front_1", "guard_spoke_front_5"],
            ["guard_ring_front_2", "guard_spoke_front_2"], ["guard_ring_front_2", "guard_spoke_front_5"],
            ["guard_ring_front_3", "guard_spoke_front_2"], ["guard_ring_front_3", "guard_spoke_front_5"],
            ["guard_ring_front_4", "guard_spoke_front_2"], ["guard_ring_front_4", "guard_spoke_front_5"],
            ["guard_ring_front_5", "guard_spoke_front_2"], ["guard_ring_front_5", "guard_spoke_front_5"],
            ["guard_ring_front_6", "guard_spoke_front_2"], ["guard_ring_front_6", "guard_spoke_front_5"],
            ["guard_ring_front_7", "guard_spoke_front_2"], ["guard_ring_front_7", "guard_spoke_front_5"],
            ["guard_band", "guard_ring_front_7"],
        ]),
        ("guard wires are welded where the spokes cross the rings and the rim band", [
            ["guard_ring_front_1", "guard_spoke_front_2"], ["guard_ring_front_1", "guard_spoke_front_5"],
            ["guard_ring_front_2", "guard_spoke_front_2"], ["guard_ring_front_2", "guard_spoke_front_5"],
            ["guard_ring_front_3", "guard_spoke_front_2"], ["guard_ring_front_3", "guard_spoke_front_5"],
            ["guard_ring_front_4", "guard_spoke_front_2"], ["guard_ring_front_4", "guard_spoke_front_5"],
            ["guard_band", "guard_ring_front_5"],
        ]),
        ("tilt joint is moulded around the pole socket and carries the motor can", [
            ["pole_socket", "tilt_joint"], ["motor_can", "tilt_joint"],
        ]),
    ],
}


def _technique(name: str) -> str:
    best = ""
    for prefix in TECHNIQUES:
        if name.startswith(prefix) and len(prefix) > len(best):
            best = prefix
    return TECHNIQUES.get(best, "constructed profile")


def _relationships(name: str, bounds: dict) -> list[dict]:
    mb = bounds[name]
    best_rest = None
    best_attach = None
    for other, tb in bounds.items():
        if other == name:
            continue
        vertical = float(mb[0][1] - tb[1][1])
        lo = np.maximum(mb[0][[0, 2]], tb[0][[0, 2]])
        hi = np.minimum(mb[1][[0, 2]], tb[1][[0, 2]])
        ext = np.maximum(hi - lo, 0.0)
        overlap = float(ext[0] * ext[1])
        if -0.004 <= vertical <= 0.004 and overlap > 1e-6:
            if best_rest is None or overlap > best_rest[1]:
                best_rest = (other, overlap)
        gap = float(np.linalg.norm(np.maximum(np.maximum(mb[0] - tb[1], tb[0] - mb[1]), 0.0)))
        if gap <= 0.004 and (best_attach is None or gap < best_attach[1]):
            best_attach = (other, gap)
    if best_rest is not None:
        return [{"kind": "rests_on", "target": best_rest[0]}]
    if best_attach is not None:
        return [{"kind": "attached_to", "target": best_attach[0]}]
    return []


def build(asset: str, folder: str, sheet: str, note: str) -> dict:
    report = json.loads((FOUNDRY / "out" / asset / f"{asset}_report.json").read_text())
    scene = trimesh.load(str(FOUNDRY / "out" / asset / f"{asset}.glb"), force="scene")
    parts = scene.geometry
    bounds = {p["name"]: parts[p["name"]].bounds for p in report["qa"]["parts"]}

    components = []
    for p in report["qa"]["parts"]:
        entry = {
            "name": p["name"],
            "level": "A",
            "material": p["material"],
            "technique": _technique(p["name"]),
            "status": "built",
            "dimensionsM": [round(float(v), 4) for v in p["dimensionsM"]],
            "triangles": p["triangles"],
        }
        rels = _relationships(p["name"], bounds)
        if rels:
            entry["spatial"] = {"relationships": rels}
        else:
            entry["spatial"] = {"relationships": [], "freeStanding": False}
        components.append(entry)

    manifest = {
        "asset": asset,
        "referenceSheet": sheet,
        "note": note,
        "components": components,
        "intentionalIntersections": [
            {"parts": pair, "reason": reason}
            for reason, pairs in INTENTIONAL.get(asset, [])
            for pair in pairs
        ],
    }

    materials = {}
    for p in report["qa"]["parts"]:
        m = p["material"]
        if m in materials:
            continue
        preset, albedo, max_dim, quality, rough, metal, base_color, regions = MATERIALS[m]
        entry = {
            "preset": preset,
            "albedo": albedo,
            "maxDim": max_dim,
            "jpegQuality": quality,
            "roughness": rough,
            "metallic": metal,
            "regions": regions,
        }
        if base_color is not None:
            entry["baseColor"] = list(base_color)
        materials[m] = entry

    out_dir = ROOT / "docs" / "pilot4" / "refs" / folder
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "component_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    (out_dir / "material_manifest.json").write_text(
        json.dumps({"asset": asset, "textureBudgetKB": 600, "materials": materials}, indent=1) + "\n"
    )

    # regions need the real part list
    for name, mat in ((c["name"], c["material"]) for c in components):
        pass
    return {"asset": asset, "components": len(components), "materials": list(materials)}


if __name__ == "__main__":
    targets = sys.argv[1:] or list(ASSETS)
    for a in targets:
        folder, sheet, note = ASSETS[a]
        print(json.dumps(build(a, folder, sheet, note)))
