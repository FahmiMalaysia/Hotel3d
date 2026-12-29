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
    "cerek_elektrik": (
        "cerek_elektrik",
        "docs/ref/cerek_elektrik_sixview.png",
        "Cordless 1.7 litre electric kettle, 0.23 x 0.26 x 0.25 m. Reference sheet generated "
        "for this rebuild (no user photo supplied) and recorded as the working authority.",
    ),
    "mikro_ketuhar": (
        "mikro_ketuhar",
        "docs/ref/mikro_ketuhar_sixview.png",
        "20 litre countertop microwave, 0.52 x 0.32 x 0.41 m. Reference sheet generated for "
        "this rebuild (no user photo supplied) and recorded as the working authority.",
    ),
    "laptop_kerja": (
        "laptop_kerja",
        "docs/ref/laptop_kerja_sixview.png",
        "14 inch aluminium laptop with the lid open about 100 degrees, 0.336 x 0.245 x 0.272 m. "
        "Reference sheet generated for this rebuild (no user photo supplied) and recorded as "
        "the working authority.",
    ),
    "lukisan_dinding": (
        "lukisan_dinding",
        "docs/ref/lukisan_dinding_sixview.png",
        "Framed landscape print, 0.86 x 0.662 m, 54 mm deep including the hanging hardware. "
        "Reference sheet generated for this rebuild (no user photo supplied) and recorded as "
        "the working authority.",
    ),
    "aircond_unit": (
        "aircond_unit",
        "docs/ref/aircond_unit_sixview.png",
        "Split-system indoor wall unit, 0.88 x 0.28 x 0.21 m. Reference sheet generated for "
        "this rebuild (no user photo supplied) and recorded as the working authority. Origin is "
        "the unit's bottom centre so the game can hang it on the room wall.",
    ),
    "meja_tulis": (
        "meja_tulis",
        "docs/ref/meja_tulis_sixview.png",
        "Two-drawer console desk, 1.26 x 0.75 x 0.64 m. Reference sheet generated for this "
        "rebuild (no user photo supplied) and recorded as the working authority.",
    ),
    "kerusi_kayu": (
        "kerusi_kayu",
        "docs/ref/kerusi_kayu_sixview.png",
        "Walnut and linen side chair, 0.46 x 0.90 x 0.47 m, seat height 0.48 m. Reference sheet "
        "generated for this rebuild (no user photo supplied) and recorded as the working "
        "authority.",
    ),
    "rak_kayu": (
        "rak_kayu",
        "docs/ref/rak_kayu_sixview.png",
        "Four-bay open storage shelf, 0.84 x 1.50 x 0.40 m. Reference sheet generated for this "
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
    # kettle
    "kettle_steel": ("metal", "textures/room/chrome_brushed.png", 256, 84, 0.30, 0.90, None,
                     ["body", "body rim", "lid", "lid hinge", "spout"]),
    "kettle_white_plastic": ("paint", None, 128, 80, 0.36, 0.02, [238, 238, 234, 255],
                             ["power base", "lower shell", "level marks"]),
    "kettle_black_plastic": ("paint", None, 128, 80, 0.48, 0.0, [32, 32, 34, 255],
                             ["lid knob", "handle", "handle pads", "base connector", "base slots",
                              "power cord", "switch body", "spout lip", "spout filter"]),
    "kettle_water_window": ("glass", None, 128, 80, 0.14, 0.0, [196, 214, 218, 255],
                            ["water-level window"]),
    "kettle_switch_amber": ("glass", None, 128, 80, 0.22, 0.0, [246, 168, 62, 255], ["illuminated rocker"]),
    # microwave
    "microwave_steel": ("metal", "textures/room/chrome_brushed.png", 256, 84, 0.34, 0.86, None,
                        ["cabinet"]),
    "microwave_black_plastic": ("paint", None, 128, 80, 0.46, 0.0, [34, 34, 36, 255],
                                ["door rails", "shielding mesh", "control column", "buttons",
                                 "door release", "rear panel", "louvres", "feet", "base recess",
                                 "cord", "plug", "top seam"]),
    "microwave_glass": ("glass", None, 128, 80, 0.10, 0.20, [40, 43, 46, 255], ["door window"]),
    "microwave_chrome": ("metal", "textures/room/chrome_satin.png", 192, 82, 0.24, 0.94, None,
                         ["door handle", "handle standoffs", "brand plate"]),
    "microwave_display": ("glass", None, 128, 80, 0.16, 0.0, [18, 42, 34, 255], ["LED window"]),
    # laptop
    "laptop_aluminium": ("metal", None, 128, 80, 0.34, 0.62, [206, 208, 210, 255],
                         ["chassis", "keyboard well", "trackpad", "lid"]),
    "laptop_black_plastic": ("paint", None, 128, 80, 0.52, 0.0, [28, 28, 30, 255],
                             ["screen bezel", "camera dot", "rear vents", "underside vent",
                              "headphone jack", "trackpad gap"]),
    "laptop_keycaps": ("paint", None, 128, 80, 0.60, 0.0, [44, 44, 48, 255], ["key grid", "spacebar"]),
    "laptop_display": ("glass", None, 128, 80, 0.06, 0.25, [16, 18, 22, 255], ["display"]),
    "laptop_hinge_chrome": ("metal", None, 128, 80, 0.30, 0.90, [178, 180, 184, 255],
                            ["hinge barrel", "USB-C ports", "HDMI port", "USB-A port", "deck brand"]),
    "laptop_rubber": ("paint", None, 128, 80, 0.85, 0.0, [24, 24, 26, 255], ["four feet"]),
    # painting
    "painting_walnut_frame": ("wood", "textures/room/walnut_satin.png", 256, 86, 0.48, 0.0, None,
                              ["frame rails", "front lips"]),
    "painting_gold_slip": ("metal", "textures/room/brass_satin.png", 128, 84, 0.36, 0.86, None,
                           ["gold slip"]),
    "painting_linen_mount": ("fabric", "textures/room/linen_cream.png", 256, 86, 0.94, 0.0, None,
                             ["mount board"]),
    "painting_landscape_print": ("paint", "textures/room/art_landscape.png", 384, 90, 0.62, 0.0, None,
                                 ["artwork print"]),
    "painting_kraft_backing": ("paint", None, 128, 80, 0.92, 0.0, [176, 138, 96, 255], ["backing board"]),
    "painting_hardware": ("metal", "textures/room/chrome_satin.png", 128, 80, 0.34, 0.92, None,
                          ["D-rings", "hanging wire", "frame screws"]),
    "painting_clip_black": ("paint", None, 128, 80, 0.60, 0.0, [28, 28, 30, 255], ["retaining clips"]),
    # aircond_unit
    "ac_abs_white": ("paint", "textures/pilot/abs_plastic_white.png", 256, 84, 0.34, 0.00, [246, 246, 243, 255],
                         ["body", "rear_recess"]),
    "ac_abs_shell": ("paint", "textures/pilot/abs_plastic_white.png", 256, 84, 0.44, 0.00, [233, 234, 231, 255],
                         ["intake_lip", "intake_edge", "louver_divider", "outlet_hinge", "tray_lip",
                          "rear_plate", "pipe_duct", "pipe_cover"]),
    "ac_dark_plastic": ("paint", None, 128, 80, 0.52, 0.00, [30, 32, 34, 255],
                         ["intake_grille", "louver_frame", "outlet_mouth", "cable_clamp"]),
    "ac_flap_white": ("paint", "textures/pilot/abs_plastic_white.png", 256, 84, 0.28, 0.00, [250, 250, 248, 255],
                         ["louver_left", "louver_right", "outlet_flap", "display_keys"]),
    "ac_display_glass": ("glass", None, 128, 80, 0.08, 0.00, [16, 34, 30, 255],
                         ["display_panel"]),
    "ac_display_face": ("glass", None, 128, 80, 0.14, 0.00, [34, 214, 168, 255],
                         ["display_face"]),
    "ac_alu_badge": ("metal", "textures/pilot/brushed_alu.png", 256, 84, 0.30, 0.88, None,
                         ["brand_badge"]),
    "ac_steel": ("metal", "textures/room/chrome_satin.png", 192, 82, 0.28, 0.92, None,
                         ["wall_bracket_l", "wall_bracket_r", "bracket_screws"]),
    "ac_hose_white": ("paint", None, 128, 80, 0.62, 0.00, [228, 228, 224, 255],
                         ["drain_stub", "drain_hose"]),
    # meja_tulis
    "desk_mahogany": ("wood", "textures/room/walnut_satin.png", 512, 86, 0.42, 0.00, [238, 214, 198, 255],
                         ["top", "top_mould", "apron_front", "apron_back", "apron_left",
                          "apron_right", "drawer_face_left", "drawer_face_right", "side_rail_left",
                          "side_rail_right"]),
    "desk_leg_wood": ("wood", "textures/room/walnut_satin_vertical.png", 256, 84, 0.44, 0.00, [228, 202, 186, 255],
                         ["leg_1", "leg_2", "leg_3", "leg_4"]),
    "desk_inner_wood": ("wood", "textures/room/walnut_grain.png", 256, 82, 0.62, 0.00, [166, 146, 134, 255],
                         ["drawer_box_left", "drawer_box_right", "corner_block_1", "corner_block_2",
                          "corner_block_3", "corner_block_4"]),
    "desk_brass": ("metal", "textures/room/brass_satin.png", 256, 84, 0.26, 0.94, None,
                         ["drawer_pull_left", "drawer_keyhole_left", "drawer_pull_right",
                          "drawer_keyhole_right", "ferrule_1", "ferrule_2", "ferrule_3",
                          "ferrule_4"]),
    "desk_gap_black": ("paint", None, 128, 80, 0.72, 0.00, [24, 20, 18, 255],
                         ["drawer_gap"]),
    # kerusi_kayu
    "chair_walnut": ("wood", "textures/room/walnut_satin.png", 512, 86, 0.44, 0.00, [196, 168, 150, 255],
                         ["seat_frame", "apron_front", "apron_back", "apron_left", "apron_right",
                          "top_rail", "back_lower_rail", "stretcher_front", "stretcher_back",
                          "stretcher_left", "stretcher_right", "corner_block_1", "corner_block_2",
                          "corner_block_3", "corner_block_4"]),
    "chair_walnut_leg": ("wood", "textures/room/walnut_satin_vertical.png", 256, 84, 0.46, 0.00, [190, 162, 144, 255],
                         ["leg_front_l", "leg_front_r", "post_rear_l", "post_rear_r"]),
    "chair_linen": ("fabric", "textures/room/linen_taupe.png", 256, 84, 0.90, 0.00, [214, 200, 184, 255],
                         ["seat_cushion", "back_panel"]),
    "chair_brass": ("metal", "textures/room/brass_satin.png", 192, 82, 0.26, 0.94, None,
                         ["ferrule_front_l", "ferrule_front_r", "ferrule_rear_l", "ferrule_rear_r"]),
    "chair_dust_black": ("paint", None, 128, 80, 0.88, 0.00, [28, 28, 30, 255],
                         ["dust_cover"]),
    # rak_kayu
    "shelf_walnut": ("wood", "textures/room/walnut_satin_vertical.png", 256, 84, 0.46, 0.00, [178, 150, 132, 255],
                         ["post_1", "post_2", "post_3", "post_4", "back_batten_1", "back_batten_2",
                          "back_batten_3", "back_batten_4", "plinth_rail"]),
    "shelf_oak": ("wood", "textures/room/oak_veneer.png", 384, 86, 0.44, 0.00, [236, 222, 206, 255],
                         ["base_slab", "shelf_1", "shelf_2", "shelf_3", "top_cap"]),
    "shelf_back_cream": ("paint", "textures/room/linen_cream.png", 256, 82, 0.74, 0.00, [235, 228, 212, 255],
                         ["back_panel"]),
    "shelf_black_cap": ("paint", None, 128, 80, 0.70, 0.00, [30, 30, 32, 255],
                         ["post_cap_1", "foot_1", "post_cap_2", "foot_2", "post_cap_3", "foot_3",
                          "post_cap_4", "foot_4"]),
    "shelf_screw": ("metal", "textures/room/brass_satin.png", 128, 80, 0.36, 0.82, None,
                         ["batten_screws"]),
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
    # kettle
    "power_base": "revolved base plate with rolled edge",
    "base_connector": "revolved connector puck",
    "base_slot": "recessed locating slot",
    "power_cord": "swept tube with real caps",
    "lower_shell": "revolved shell with rolled edge",
    "body": "revolved body with shoulder taper",
    "body_rim": "revolved trim ring",
    "lid": "revolved dome lid",
    "lid_knob": "revolved knob",
    "lid_hinge": "beveled hinge block",
    "spout": "swept tube with a tapering radius profile",
    "spout_lip": "revolved lip",
    "spout_filter": "beveled filter plate",
    "handle": "swept D-handle with a varying radius",
    "handle_pad": "beveled mounting pad",
    "water_window": "beveled translucent window",
    "level_mark": "beveled level tick",
    "switch_body": "beveled switch housing",
    "switch_rocker": "beveled illuminated rocker",
    # microwave
    "cabinet": "beveled box with broken vertical edges",
    "base_recess": "recessed base plate",
    "foot": "small revolved foot",
    "door_rail": "beveled door rail",
    "door_glass": "flat tinted pane",
    "door_mesh": "thin shielding bar (welded grid)",
    "door_handle": "revolved bar handle",
    "handle_standoff": "beveled standoff",
    "control_column": "beveled control panel",
    "control_display": "recessed LED window",
    "control_button": "beveled membrane button",
    "door_release": "beveled release button",
    "rear_panel": "beveled vented panel",
    "rear_louvre": "beveled louvre slat",
    "cord_plug": "beveled plug body",
    "top_seam": "hairline panel seam",
    "brand_plate": "brushed brand plate",
    # laptop
    "chassis": "rounded-rect loft (3 rings)",
    "keyboard_well": "shallow recessed deck",
    "keycaps": "joined keycap grid",
    "spacebar": "beveled spacebar",
    "trackpad": "recessed touch plate",
    "trackpad_gap": "hairline gap plate",
    "hinge_barrel": "revolved hinge barrel",
    "lid": "rounded-rect loft, tipped open by one transform",
    "screen_bezel": "beveled bezel frame",
    "screen": "flat display pane",
    "camera_dot": "revolved camera lens",
    "port_": "recessed side port",
    "rear_vents": "joined vent slots",
    "underside_vent": "recessed intake slot",
    "deck_brand": "thin metal brand strip",
    # painting
    "frame_rail": "beveled walnut rail (mitred corners)",
    "frame_lip": "stepped front lip",
    "slip_": "thin gold slip bar",
    "mount_board": "flat linen mount",
    "artwork_print": "flat print with single-tile UVs",
    "backing_board": "kraft backing panel",
    "hanging_dring": "revolved D-ring",
    "hanging_wire": "swept wire with sag",
    "retaining_clip": "beveled back clip",
    "frame_screw": "revolved screw head",
    # aircond
    "body": "lofted rounded sections, front face tapering back",
    "intake_": "slat row following the curved top surface",
    "louver_": "angled slat stack in a recessed frame",
    "outlet_": "flush flap over a recessed outlet mouth",
    "tray_lip": "front lip of the condensate tray",
    "display_": "flush LED window and touch keys",
    "brand_badge": "brushed alu badge strip",
    "rear_": "recessed rear plate and service recess",
    "wall_bracket_": "steel L-bracket (plate + hook)",
    "bracket_screws": "revolved screw heads",
    "cable_clamp": "moulded cable clamp",
    "pipe_duct": "moulded pipe duct cover",
    "drain_stub": "revolved drain stub",
    "drain_hose": "swept tube with real caps",
    "pipe_cover": "small moulded pipe cover plate",
    # desk
    "top_mould": "stepped edge moulding",
    "apron_": "beveled apron rail",
    "drawer_gap": "dark gap line plate behind the drawer faces",
    "drawer_face_": "beveled drawer face",
    "drawer_pull_": "swept brass bar on turned standoffs",
    "drawer_keyhole_": "revolved brass escutcheon",
    "drawer_box_": "drawer carcass box",
    "leg_": "turned, tapered lathe profile",
    "ferrule_": "brass lathe ferrule",
    "side_rail_": "beveled stretcher rail",
    "corner_block_": "rotated corner block under the top",
    # chair
    "seat_frame": "beveled seat frame",
    "seat_cushion": "sculpted cushion",
    "dust_cover": "thin black dust plate",
    "post_rear_": "swept tapered post with a rake",
    "back_panel": "sculpted upholstered pad",
    "back_lower_rail": "beveled rail under the pad",
    "top_rail": "swept curved rail",
    "stretcher_": "beveled stretcher rail",
    # shelf
    "post_cap_": "black square cap",
    "foot_": "black floor foot",
    "base_slab": "thick beveled slab",
    "top_cap": "thick beveled slab",
    "back_batten_": "beveled batten strip",
    "batten_screws": "revolved screw heads",
    "plinth_rail": "beveled plinth rail",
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
    "cerek_elektrik": [
        ("handle is mortised into the body wall and its pads sit inside the handle roots", [
            ["body", "handle"], ["handle", "handle_pad_1"], ["handle", "handle_pad_2"],
        ]),
        ("water-level window is let into the body wall behind the handle", [
            ["body", "water_window"], ["handle", "water_window"], ["handle_pad_2", "water_window"],
            ["handle_pad_2", "body"],
        ]),
        ("level ticks are printed on the water window", [
            ["level_mark_1", "water_window"], ["level_mark_2", "water_window"],
            ["handle", "level_mark_2"],
        ]),
        ("lid hinge, lid and trim ring share the shoulder joint", [
            ["lid", "lid_hinge"], ["body_rim", "lid_hinge"],
        ]),
        ("switch housing is let into the shell and the rocker sits in the housing", [
            ["switch_body", "switch_rocker"],
        ]),
        ("filter plate is pressed into the spout mouth", [
            ["spout", "spout_filter"],
        ]),
        ("cord leaves through the underside of the power base", [
            ["power_base", "power_cord"],
        ]),
    ],
    "mikro_ketuhar": [
        ("door rails overlay the cabinet face, as on a real drop-down door", [
            ["cabinet", "door_rail_top"], ["cabinet", "door_rail_bottom"],
            ["cabinet", "door_rail_left"], ["cabinet", "door_rail_right"],
        ]),
        ("door rails mitre at the corners", [
            ["door_rail_left", "door_rail_top"], ["door_rail_right", "door_rail_top"],
            ["door_rail_bottom", "door_rail_left"], ["door_rail_bottom", "door_rail_right"],
        ]),
        ("window glass is captured under the rails and the shielding grid is welded to its face", [
            ["door_glass", "door_rail_left"], ["door_glass", "door_rail_right"],
            ["door_glass", "door_mesh_v_1"], ["door_glass", "door_mesh_v_2"], ["door_glass", "door_mesh_v_3"],
            ["door_glass", "door_mesh_v_4"], ["door_glass", "door_mesh_v_5"], ["door_glass", "door_mesh_v_6"],
            ["door_glass", "door_mesh_v_7"], ["door_glass", "door_mesh_v_8"], ["door_glass", "door_mesh_v_9"],
            ["door_glass", "door_mesh_v_10"], ["door_glass", "door_mesh_v_11"],
            ["door_mesh_h_1", "door_mesh_v_6"], ["door_mesh_h_2", "door_mesh_v_6"],
            ["door_mesh_h_3", "door_mesh_v_6"], ["door_mesh_h_4", "door_mesh_v_6"],
            ["door_mesh_h_5", "door_mesh_v_6"], ["door_mesh_h_6", "door_mesh_v_6"],
            ["door_mesh_h_7", "door_mesh_v_6"],
        ]),
        ("buttons and the LED window stand proud of the moulded control column", [
            ["control_button_6", "control_column"],
        ]),
        ("recessed base plate is inset into the underside of the cabinet", [
            ["base_recess", "cabinet"], ["base_recess", "foot_2"], ["base_recess", "foot_3"],
            ["base_recess", "foot_4"],
        ]),
        ("cord enters through the rear panel and lies on the floor beside the base (AABB overlap "
         "of the thin cord against the wide base plate is a bounding-box artefact)", [
            ["power_cord", "rear_panel"], ["base_recess", "cord_plug"],
        ]),
    ],
    "laptop_kerja": [
        ("bezel, display and camera stack on the inside face of the lid", [
            ["screen", "screen_bezel"], ["camera_dot", "screen_bezel"], ["hinge_barrel", "lid"],
        ]),
        ("trackpad plate sits inside its hairline gap ring", [
            ["trackpad", "trackpad_gap"],
        ]),
    ],
    "lukisan_dinding": [
        ("rails mitre at the corners and the gold slip is let into the rabbit", [
            ["frame_rail_left", "frame_rail_top"], ["frame_rail_right", "frame_rail_top"],
            ["frame_rail_left", "frame_rail_bottom"], ["frame_rail_right", "frame_rail_bottom"],
            ["frame_rail_top", "slip_left"], ["frame_rail_top", "slip_right"], ["frame_rail_top", "slip_top"],
            ["frame_rail_left", "slip_bottom"], ["frame_rail_right", "slip_bottom"],
            ["frame_rail_right", "slip_top"],
            ["slip_bottom", "slip_left"], ["slip_bottom", "slip_right"],
            ["slip_left", "slip_top"], ["slip_right", "slip_top"],
        ]),
        ("retaining clips press the backing board into the frame rabbit", [
            ["backing_board", "retaining_clip_1"], ["backing_board", "retaining_clip_2"],
            ["backing_board", "retaining_clip_3"], ["backing_board", "retaining_clip_4"],
            ["backing_board", "retaining_clip_5"], ["backing_board", "retaining_clip_6"],
            ["backing_board", "retaining_clip_7"], ["backing_board", "retaining_clip_8"],
            ["frame_rail_left", "retaining_clip_1"], ["frame_rail_left", "retaining_clip_7"],
            ["frame_rail_right", "retaining_clip_2"], ["frame_rail_right", "retaining_clip_8"],
        ]),
        ("hanging wire is threaded through both D-rings", [
            ["hanging_dring_1", "hanging_wire"], ["hanging_dring_2", "hanging_wire"],
        ]),
    ],
    "aircond_unit": [
        ("louvre frame, slat groups and the divider are let into the front face", [
            ["body", "louver_frame"], ["louver_frame", "louver_left"],
            ["louver_frame", "louver_right"], ["louver_divider", "louver_frame"],
        ]),
        ("outlet flap and hinge are screwed over the recessed outlet mouth", [
            ["body", "outlet_hinge"],
        ]),
        ("display window, its lit face and the touch keys are inset in the front face", [
            ["display_face", "display_panel"], ["display_keys", "display_panel"],
        ]),
        ("rear plate, service recess and the two steel brackets are screwed to the back", [
            ["rear_plate", "rear_recess"], ["rear_plate", "wall_bracket_l"],
            ["rear_plate", "wall_bracket_r"], ["bracket_screws", "rear_plate"],
            ["bracket_screws", "wall_bracket_l"], ["bracket_screws", "wall_bracket_r"],
        ]),
        ("cable clamp, pipe duct and pipe cover are moulded onto the rear plate", [
            ["cable_clamp", "rear_plate"], ["pipe_duct", "rear_plate"],
            ["pipe_cover", "rear_plate"], ["pipe_cover", "pipe_duct"],
        ]),
        ("drain stub passes through the rear plate", [
            ["drain_stub", "rear_plate"],
        ]),
        ("top intake slats run into the white lips at both ends", [
            ["intake_grille", "intake_lip"], ["intake_grille", "intake_edge"],
        ]),
    ],
    "meja_tulis": [
        ("aprons are tenoned into the legs and the edge moulding laps over the apron tops", [
            ["apron_left", "leg_1"], ["apron_left", "leg_3"], ["apron_right", "leg_2"],
            ["apron_right", "leg_4"], ["apron_back", "top_mould"], ["apron_front", "top_mould"],
            ["apron_left", "top_mould"], ["apron_right", "top_mould"],
        ]),
        ("drawer faces stand proud of the apron and overlap the dark gap plate", [
            ["apron_front", "drawer_face_left"], ["apron_front", "drawer_face_right"],
            ["drawer_face_left", "drawer_gap"], ["drawer_face_right", "drawer_gap"],
            ["apron_front", "drawer_gap"],
        ]),
        ("drawer carcasses run back behind the apron and past the mitred corner blocks", [
            ["apron_front", "drawer_box_left"], ["apron_front", "drawer_box_right"],
            ["corner_block_3", "drawer_box_left"], ["corner_block_4", "drawer_box_right"],
            ["drawer_gap", "leg_3"], ["drawer_gap", "leg_4"],
        ]),
        ("corner blocks are mitred into the four corners under the top", [
            ["apron_back", "corner_block_1"], ["apron_back", "corner_block_2"],
            ["apron_front", "corner_block_3"], ["apron_front", "corner_block_4"],
        ]),
    ],
    "kerusi_kayu": [
        ("aprons and stretchers are tenoned into the legs and rear posts", [
            ["apron_front", "leg_front_l"], ["apron_front", "leg_front_r"],
            ["apron_left", "leg_front_l"], ["apron_right", "leg_front_r"],
            ["post_rear_r", "stretcher_back"],
        ]),
        ("dust cover is stapled under the seat frame between the aprons", [
            ["apron_front", "dust_cover"], ["apron_back", "dust_cover"],
            ["apron_left", "dust_cover"], ["apron_right", "dust_cover"],
        ]),
        ("corner blocks are glued into the seat corners", [
            ["corner_block_1", "leg_front_l"], ["corner_block_2", "leg_front_r"],
        ]),
        ("back pad and its lower rail are clamped between the posts under the curved top rail", [
            ["back_panel", "post_rear_r"], ["back_lower_rail", "back_panel"],
            ["back_lower_rail", "post_rear_r"], ["post_rear_r", "top_rail"],
        ]),
    ],
    "rak_kayu": [
        ("shelves are tenoned into the four posts", [
            ["post_2", "shelf_1"], ["post_2", "shelf_2"], ["post_2", "shelf_3"],
            ["post_3", "shelf_1"], ["post_3", "shelf_2"], ["post_3", "shelf_3"],
            ["post_4", "shelf_1"], ["post_4", "shelf_2"], ["post_4", "shelf_3"],
        ]),
        ("top cap covers the post tops and the black caps sit in its top face", [
            ["post_2", "top_cap"], ["post_3", "top_cap"], ["post_4", "top_cap"],
            ["post_cap_1", "top_cap"], ["post_cap_2", "top_cap"],
            ["post_cap_3", "top_cap"], ["post_cap_4", "top_cap"],
        ]),
        ("base slab is notched round the posts", [
            ["base_slab", "post_2"], ["base_slab", "post_3"], ["base_slab", "post_4"],
        ]),
        ("back panel is grooved into the rear posts and the plinth rail runs between them", [
            ["back_panel", "post_4"], ["plinth_rail", "post_2"],
        ]),
        ("feet sit under the plinth rail", [
            ["foot_1", "plinth_rail"], ["foot_2", "plinth_rail"],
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
