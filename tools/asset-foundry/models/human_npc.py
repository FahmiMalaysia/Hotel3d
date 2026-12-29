"""Human NPC — stylised game character (NOT photoreal, NOT low-poly).

Same philosophy as the Myth NPC: one continuous implicit surface, polygonised
with marching cubes, so limbs, jawline, clothing folds and hair all grow out of
each other instead of being stuck-on primitives. On top of that:

  * real human proportions (~1.73 m, head 1:7.4 - game stylisation, not chibi),
  * painted clothing & face detail (shirt, sleeves, collar, trousers, shoes,
    hair, eyes with sclera/iris/pupil/catch-light, brows, lips, a hint of blush),
  * a 27-bone rig with smooth weights taken from the same distance field,
  * baked clips: idle / walk / wave / enter.

Usage:
    python3 tools/asset-foundry/models/human_npc.py            # ~1.73 m hero
    python3 tools/asset-foundry/models/human_npc.py --fast     # coarse check
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
import trimesh
from skimage import measure

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "asset-foundry"))
sys.path.insert(0, str(ROOT / "tools" / "asset-foundry" / "models"))

from gltf_skin import Bone, Clip, count_glb_parts, write_skinned_glb  # noqa: E402
from myth_npc import (  # noqa: E402  (shared SDF + skinning toolkit)
    Prim,
    dominant_region,
    pal,
    quat_from_euler,
    quat_to_matrix,
    sd_ellipsoid,
    sd_round_cone,
    sd_sphere,
    smin,
    smooth_weights,
    sstep,
    top_influences,
    _render_grid,
    render_pose,
)

OUT_DIR = ROOT / "tools" / "asset-foundry" / "out" / "human_npc"


def smax(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    return -smin(-a, -b, k)


def is_carve(prim: Prim) -> bool:
    return prim.region.startswith("~")

# --------------------------------------------------------------------------
# palette (sRGB)
# --------------------------------------------------------------------------
SKIN = (0.86, 0.66, 0.52)
SKIN_SHADE = (0.66, 0.46, 0.36)
LIP = (0.72, 0.40, 0.36)
BROW = (0.24, 0.15, 0.10)
HAIR = (0.18, 0.12, 0.09)
EYE_WHITE = (0.84, 0.83, 0.80)
IRIS = (0.36, 0.23, 0.12)
PUPIL = (0.03, 0.025, 0.02)
SHIRT = (0.86, 0.88, 0.93)
SHIRT_SHADE = (0.62, 0.66, 0.74)
COLLAR = (0.74, 0.78, 0.86)
TROUSERS = (0.50, 0.55, 0.65)
TROUSERS_SHADE = (0.38, 0.42, 0.52)
BELT = (0.40, 0.32, 0.25)
SHOE = (0.28, 0.26, 0.25)
SHOE_SOLE = (0.46, 0.43, 0.39)
SOCK = (0.62, 0.62, 0.66)

# --------------------------------------------------------------------------
# proportions (metres)
# --------------------------------------------------------------------------
HEIGHT = 1.73
HEAD_C = (0.0, 1.592, 0.004)
EYE_Y = 1.606
EYE_X = 0.0360
EYE_Z = 0.0735
EYE_R = 0.0195
SHOULDER_Y = 1.395
HIP_Y = 0.925
KNEE_Y = 0.470
ANKLE_Y = 0.085


def build_primitives() -> List[Prim]:
    P: List[Prim] = []

    def add(fn, bone, region, k=0.03):
        P.append(Prim(fn, bone, region, k))

    # ---------------- torso (skin base) --------------------------------
    add(lambda p: sd_ellipsoid(p, (0.0, 0.930, 0.0), (0.138, 0.098, 0.102)), "hips", "skin", 0.06)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.045, 0.0), (0.128, 0.095, 0.098)), "spine", "skin", 0.06)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.215, 0.004), (0.152, 0.115, 0.108)), "chest", "skin", 0.06)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.340, 0.0), (0.170, 0.070, 0.104)), "chest", "skin", 0.05)
    add(lambda p: sd_round_cone(p, (0.0, 1.372, 0.004), (0.0, 1.468, 0.008), 0.052, 0.043), "neck", "skin", 0.030)

    # ---------------- head ----------------------------------------------
    # Narrow skull + a mandible chain of its own: 156 mm wide, 1.75 head-heights
    # long, so the silhouette has a jawline instead of a melon.
    add(lambda p: sd_ellipsoid(p, (0.0, 1.606, -0.008), (0.078, 0.102, 0.092)), "head", "skin", 0.026)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.574, 0.028), (0.069, 0.058, 0.070)), "head", "skin", 0.016)
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.050, 1.594, 0.042), (0.028, 0.020, 0.028)), "head", "skin", 0.013)  # cheekbone
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.031, 1.633, 0.063), (0.028, 0.0090, 0.016)), "head", "skin", 0.010)  # brow ridge
        add(lambda p, sx=sx: sd_sphere(p, (sx * 0.077, 1.590, -0.012), 0.019), "head", "skin", 0.012)  # ear
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.059, 1.568, -0.006), (sx * 0.040, 1.518, 0.028), 0.021, 0.018), "jaw", "skin", 0.012)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.040, 1.520, 0.028), (sx * 0.013, 1.503, 0.052), 0.016, 0.013), "jaw", "skin", 0.010)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.5035, 0.052), (0.019, 0.015, 0.015)), "jaw", "skin", 0.010)  # chin
    add(lambda p: sd_ellipsoid(p, (0.0, 1.540, 0.070), (0.028, 0.017, 0.021)), "jaw", "skin", 0.010)  # muzzle

    # nose: bridge -> tip -> wings, with carved nostrils
    add(lambda p: sd_round_cone(p, (0.0, 1.618, 0.066), (0.0, 1.580, 0.082), 0.0090, 0.0130), "head", "nose", 0.010)
    add(lambda p: sd_sphere(p, (0.0, 1.5755, 0.0885), 0.0135), "head", "nose", 0.008)
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_sphere(p, (sx * 0.0135, 1.5705, 0.0815), 0.0098), "head", "nose", 0.006)
        add(lambda p, sx=sx: sd_sphere(p, (sx * 0.0092, 1.5645, 0.0862), 0.0052), "head", "~nostril", 0.0030)

    # mouth: two lips with a carved slit between them
    add(lambda p: sd_ellipsoid(p, (0.0, 1.5402, 0.0765), (0.0225, 0.0068, 0.0128)), "jaw", "lip", 0.007)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.5298, 0.0760), (0.0205, 0.0082, 0.0125)), "jaw", "lip", 0.007)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.5356, 0.0805), (0.0215, 0.0020, 0.0105)), "jaw", "~slit", 0.0022)

    # eyes: ball proud of the face by ~4 mm, lids form an almond opening
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_sphere(p, (sx * EYE_X, EYE_Y, EYE_Z), EYE_R), "head", "eye", 0.004)
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * EYE_X, EYE_Y + 0.0142, EYE_Z + 0.0040), (0.0255, 0.0118, 0.0180)), "head", "skin", 0.005)
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * EYE_X, EYE_Y - 0.0148, EYE_Z + 0.0050), (0.0245, 0.0112, 0.0170)), "head", "skin", 0.005)
        # canthi: cover the ball's left/right ends so the opening is an almond
        add(lambda p, sx=sx: sd_sphere(p, (sx * (EYE_X - 0.0150), EYE_Y + 0.0010, EYE_Z + 0.0035), 0.0085), "head", "skin", 0.004)
        add(lambda p, sx=sx: sd_sphere(p, (sx * (EYE_X + 0.0150), EYE_Y + 0.0015, EYE_Z + 0.0035), 0.0090), "head", "skin", 0.004)

    # ---------------- arms (kept clear of the torso, no accidental welding) --
    for sx, (b_up, b_fore, b_hand) in (
        (1.0, ("arm_L", "forearm_L", "hand_L")),
        (-1.0, ("arm_R", "forearm_R", "hand_R")),
    ):
        add(lambda p, sx=sx: sd_sphere(p, (sx * 0.168, 1.362, 0.0), 0.050), "chest", "skin", 0.024)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.192, 1.356, 0.0), (sx * 0.235, 1.130, 0.006), 0.048, 0.034), b_up, "skin", 0.024)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.235, 1.130, 0.006), (sx * 0.262, 0.900, 0.018), 0.034, 0.026), b_fore, "skin", 0.022)
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.268, 0.842, 0.022), (0.028, 0.049, 0.019)), b_hand, "skin", 0.016)
        for fi, (fx, fz, fl) in enumerate(((-0.016, 0.010, 0.032), (-0.005, 0.014, 0.034), (0.006, 0.012, 0.032), (0.016, 0.006, 0.026))):
            add(
                lambda p, sx=sx, fx=fx, fz=fz, fl=fl: sd_round_cone(
                    p,
                    (sx * (0.268 + fx), 0.820, 0.022 + fz),
                    (sx * (0.268 + fx * 1.18), 0.820 - fl, 0.024 + fz),
                    0.0098,
                    0.0078,
                ),
                b_hand,
                "skin",
                0.008,
            )
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.252, 0.850, 0.032), (sx * 0.238, 0.812, 0.042), 0.0105, 0.0090), b_hand, "skin", 0.009)

    # ---------------- legs ---------------------------------------------
    for sx, (b_thigh, b_shin, b_foot) in (
        (1.0, ("thigh_L", "shin_L", "foot_L")),
        (-1.0, ("thigh_R", "shin_R", "foot_R")),
    ):
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.080, 0.930, 0.0), (sx * 0.092, KNEE_Y, 0.004), 0.082, 0.058), b_thigh, "skin", 0.035)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.092, KNEE_Y, 0.004), (sx * 0.099, 0.100, 0.0), 0.062, 0.040), b_shin, "skin", 0.030)
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.100, 0.048, 0.055), (0.052, 0.048, 0.105)), b_foot, "skin", 0.024)

    # ---------------- clothing: shirt ----------------------------------
    add(lambda p: sd_ellipsoid(p, (0.0, 1.215, 0.004), (0.166, 0.129, 0.121)), "chest", "shirt", 0.022)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.075, 0.0), (0.132, 0.100, 0.104)), "spine", "shirt", 0.022)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.345, 0.0), (0.198, 0.086, 0.120)), "chest", "shirt", 0.022)
    add(lambda p: sd_ellipsoid(p, (0.0, 0.982, 0.0), (0.150, 0.068, 0.112)), "hips", "shirt", 0.022)
    # crew-neck collar
    add(lambda p: sd_round_cone(p, (0.0, 1.372, 0.004), (0.0, 1.418, 0.008), 0.078, 0.062), "chest", "collar", 0.010)
    # sleeves hug the upper arm down to just above the elbow
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_sphere(p, (sx * 0.170, 1.364, 0.0), 0.062), "chest", "sleeve", 0.014)
        add(
            lambda p, sx=sx: sd_round_cone(p, (sx * 0.150, 1.378, 0.0), (sx * 0.221, 1.152, 0.005), 0.061, 0.044),
            "arm_L" if sx > 0 else "arm_R",
            "sleeve",
            0.016,
        )

    # ---------------- clothing: trousers --------------------------------
    add(lambda p: sd_ellipsoid(p, (0.0, 0.898, 0.0), (0.152, 0.104, 0.116)), "hips", "trousers", 0.022)
    for sx, bone in ((1.0, "thigh_L"), (-1.0, "thigh_R")):
        add(
            lambda p, sx=sx: sd_round_cone(p, (sx * 0.080, 0.952, 0.0), (sx * 0.092, KNEE_Y + 0.010, 0.004), 0.092, 0.068),
            bone,
            "trousers",
            0.020,
        )
        add(
            lambda p, sx=sx: sd_round_cone(p, (sx * 0.092, KNEE_Y + 0.010, 0.004), (sx * 0.099, 0.150, 0.002), 0.071, 0.048),
            "shin_L" if sx > 0 else "shin_R",
            "trousers",
            0.018,
        )
    # belt
    add(lambda p: sd_round_cone(p, (0.0, 0.989, 0.0), (0.0, 0.998, 0.0), 0.150, 0.149), "hips", "belt", 0.006)

    # ---------------- shoes + socks -------------------------------------
    for sx, bone in ((1.0, "foot_L"), (-1.0, "foot_R")):
        add(
            lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.100, 0.048, 0.058), (0.058, 0.052, 0.118)),
            bone,
            "shoe",
            0.018,
        )
        add(
            lambda p, sx=sx: sd_round_cone(p, (sx * 0.100, 0.170, 0.0), (sx * 0.100, 0.120, 0.010), 0.050, 0.052),
            bone,
            "sock",
            0.014,
        )

    # ---------------- hair ----------------------------------------------
    add(lambda p: sd_ellipsoid(p, (0.0, 1.652, -0.014), (0.093, 0.088, 0.101)), "head", "hair", 0.014)
    add(lambda p: sd_ellipsoid(p, (0.0, 1.612, -0.072), (0.072, 0.076, 0.046)), "head", "hair", 0.016)
    # fringe over the forehead
    add(lambda p: sd_ellipsoid(p, (0.0, 1.672, 0.050), (0.080, 0.026, 0.038)), "head", "hair", 0.012)
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.082, 1.632, 0.000), (0.020, 0.056, 0.078)), "head", "hair", 0.012)

    return P


# --------------------------------------------------------------------------
# bones
# --------------------------------------------------------------------------
def build_bones() -> List[Bone]:
    B: List[Bone] = []

    def add(name, head, parent=None):
        B.append(Bone(name=name, head=tuple(float(v) for v in head), parent=parent))
        return len(B) - 1

    root = add("root", (0.0, 0.925, 0.0))
    spine = add("spine", (0.0, 1.045, 0.0), root)
    chest = add("chest", (0.0, 1.215, 0.004), spine)
    neck = add("neck", (0.0, 1.395, 0.006), chest)
    head = add("head", (0.0, 1.475, 0.008), neck)
    add("jaw", (0.0, 1.545, 0.020), head)
    al = add("arm_L", (0.184, 1.368, 0.0), chest)
    fl = add("forearm_L", (0.235, 1.130, 0.006), al)
    add("hand_L", (0.262, 0.900, 0.018), fl)
    ar = add("arm_R", (-0.184, 1.368, 0.0), chest)
    fr = add("forearm_R", (-0.235, 1.130, 0.006), ar)
    add("hand_R", (-0.262, 0.900, 0.018), fr)
    tl = add("thigh_L", (0.082, 0.930, 0.0), root)
    sl = add("shin_L", (0.092, KNEE_Y, 0.004), tl)
    fol = add("foot_L", (0.099, 0.100, 0.0), sl)
    add("toe_L", (0.100, 0.035, 0.090), fol)
    tr = add("thigh_R", (-0.082, 0.930, 0.0), root)
    sr = add("shin_R", (-0.092, KNEE_Y, 0.004), tr)
    for2 = add("foot_R", (-0.099, 0.100, 0.0), sr)
    add("toe_R", (-0.100, 0.035, 0.090), for2)
    return B


# --------------------------------------------------------------------------
# animation
# --------------------------------------------------------------------------
def _idle(t: float):
    a = 2.0 * np.pi * t
    breath = np.sin(a)
    pose = {
        "spine": (0.016 * breath, 0.0, 0.0),
        "chest": (0.022 * breath, 0.010 * np.sin(a * 0.5), 0.0),
        "neck": (-0.014 * breath, 0.0, 0.0),
        "head": (0.020 * np.sin(a + 0.8), 0.070 * np.sin(a * 0.5 + 0.3), 0.026 * np.sin(a * 0.4)),
        "arm_L": (0.030 * np.sin(a + 0.5), 0.0, 0.048),
        "arm_R": (0.030 * np.sin(a + 0.8), 0.0, -0.048),
        "forearm_L": (-0.16, 0.0, 0.0),
        "forearm_R": (-0.16, 0.0, 0.0),
        "thigh_L": (0.0, 0.0, 0.010),
        "thigh_R": (0.0, 0.0, -0.010),
    }
    return pose, np.array([0.0, 0.005 * (np.cos(a) - 1.0), 0.0])


def _walk(t: float):
    ph = 2.0 * np.pi * t
    s = np.sin(ph)
    knee_l = max(0.0, np.sin(ph + 1.2))
    knee_r = max(0.0, np.sin(ph + 1.2 + np.pi))
    pose = {
        "spine": (0.045, 0.05 * s, 0.055 * s),
        "chest": (0.015, -0.10 * s, 0.0),
        "neck": (-0.03, 0.0, 0.0),
        "head": (0.01, 0.05 * s, -0.02 * s),
        "thigh_L": (0.55 * s, 0.0, 0.02),
        "thigh_R": (-0.55 * s, 0.0, -0.02),
        "shin_L": (0.70 * knee_l, 0.0, 0.0),
        "shin_R": (0.70 * knee_r, 0.0, 0.0),
        "foot_L": (-0.25 * s - 0.05, 0.0, 0.0),
        "foot_R": (0.25 * s - 0.05, 0.0, 0.0),
        "arm_L": (-0.48 * s, 0.0, 0.10),
        "arm_R": (0.48 * s, 0.0, -0.10),
        "forearm_L": (-0.32 - 0.20 * max(0.0, s), 0.0, 0.0),
        "forearm_R": (-0.32 - 0.20 * max(0.0, -s), 0.0, 0.0),
    }
    return pose, np.array([0.012 * s, 0.008 * (np.cos(2 * ph) - 1.0) - 0.004, 0.0])


def _wave(t: float):
    a = 2.0 * np.pi * t
    up = min(1.0, t / 0.22) * min(1.0, (1.0 - t) / 0.18)
    w = np.sin(a * 3.0)
    pose = {
        "spine": (0.0, 0.04 * up, -0.04 * up),
        "chest": (0.0, 0.0, -0.08 * up),
        "head": (0.03 * up, 0.14 * up, 0.09 * up),
        "arm_R": (0.0, 0.0, -(0.18 + 1.90 * up)),
        "forearm_R": (0.0, 0.0, -(0.10 + 0.50 * up + 0.32 * w * up)),
        "hand_R": (0.0, 0.0, 0.22 * w * up),
        "arm_L": (0.0, 0.0, 0.10 * up),
        "forearm_L": (-0.20, 0.0, 0.0),
    }
    return pose, np.array([0.0, 0.006 * np.sin(a * 2.0), 0.0])


def _enter(t: float):
    a = 2.0 * np.pi * t
    push = np.sin(np.pi * min(1.0, max(0.0, (t - 0.05) / 0.55)))
    step = np.sin(a)
    pose = {
        "spine": (0.15 * push, 0.0, 0.0),
        "chest": (0.10 * push, -0.08 * push, 0.0),
        "neck": (-0.18 * push, 0.0, 0.0),
        "head": (-0.14 * push, 0.10 * push, 0.0),
        "arm_R": (-1.30 * push, 0.0, -0.26 * push),
        "forearm_R": (-0.30 * push - 0.20, 0.0, 0.0),
        "hand_R": (0.0, 0.0, 0.18 * push),
        "arm_L": (0.30 * push, 0.0, 0.16 * push),
        "forearm_L": (-0.40 * push - 0.20, 0.0, 0.0),
        "thigh_L": (0.50 * push + 0.18 * step, 0.0, 0.0),
        "thigh_R": (-0.32 * push - 0.18 * step, 0.0, 0.0),
        "shin_L": (0.40 * push, 0.0, 0.0),
        "shin_R": (0.46 * push, 0.0, 0.0),
        "foot_L": (-0.22 * push, 0.0, 0.0),
        "foot_R": (-0.18 * push, 0.0, 0.0),
    }
    return pose, np.array([0.0, -0.026 * push, 0.0])


CLIP_DEFS = (
    ("idle", _idle, 3.2, 30),
    ("walk", _walk, 0.95, 30),
    ("wave", _wave, 2.2, 30),
    ("enter", _enter, 1.8, 30),
)


def bake_clips(bones: List[Bone]) -> List[Clip]:
    clips: List[Clip] = []
    for name, fn, duration, fps in CLIP_DEFS:
        frames = int(round(duration * fps)) + 1
        times = np.linspace(0.0, duration, frames, dtype=np.float32)
        rots = np.zeros((frames, len(bones), 4), dtype=np.float32)
        trans = np.zeros((frames, len(bones), 3), dtype=np.float32)
        for fi, time in enumerate(times):
            t = float((time / duration) % 1.0)
            pose, root_off = fn(t if fi < frames - 1 else 0.0)
            for bi, bone in enumerate(bones):
                rx, ry, rz = pose.get(bone.name, (0.0, 0.0, 0.0))
                rots[fi, bi] = quat_from_euler(rx, ry, rz)
                if bone.parent is None:
                    trans[fi, bi] = np.asarray(bone.head, float) + root_off
                else:
                    trans[fi, bi] = np.asarray(bone.head, float) - np.asarray(bones[bone.parent].head, float)
        clips.append(Clip(name=name, times=times, rots=rots, trans=trans))
    return clips


# --------------------------------------------------------------------------
# colouring
# --------------------------------------------------------------------------
REGION_COLORS = {
    "skin": SKIN,
    "nose": SKIN,
    "lip": LIP,
    "eye": SKIN,
    "shirt": SHIRT,
    "collar": COLLAR,
    "sleeve": SHIRT,
    "trousers": TROUSERS,
    "belt": BELT,
    "shoe": SHOE,
    "sock": SOCK,
    "hair": HAIR,
}


def paint(verts: np.ndarray, faces: np.ndarray, prims: Sequence[Prim], owner: np.ndarray) -> np.ndarray:
    solid_idx = [i for i, pr in enumerate(prims) if not is_carve(pr)]
    dists = np.stack([prims[i].fn(verts) for i in solid_idx], axis=1)
    palette = np.stack([pal(REGION_COLORS[prims[i].region]) for i in solid_idx])
    w = np.exp(-((dists / 0.0075) ** 2))
    w /= np.maximum(w.sum(axis=1, keepdims=True), 1e-12)
    col = w @ palette
    owner_region = np.array([prims[i].region for i in solid_idx])[owner]

    v = verts
    skin = pal(SKIN)
    skin_shade = pal(SKIN_SHADE)
    hair = pal(HAIR)

    import os
    _dbg = os.environ.get("HUMAN_DEBUG") == "1"
    _probe = None
    if _dbg:
        cand = np.where((np.abs(v[:, 0]) > 0.235) & (v[:, 1] > 1.0) & (v[:, 1] < 1.05))[0]
        _probe = int(cand[0]) if len(cand) else 0
        print("  probe", _probe, np.round(col[_probe] * 255).astype(int), "owner", owner_region[_probe])

    def blend(mask, target, strength=1.0, _name=""):
        a = np.clip(mask, 0.0, 1.0)[:, None] * strength
        col[:] = col * (1.0 - a) + np.asarray(target, dtype=np.float64) * a
        if _dbg:
            print(f"  {_name:22s} a={float(a[_probe, 0]):.3f} -> {np.round(col[_probe] * 255).astype(int)}")

    # gentle vertical shading so the flat regions are not dead flat
    grad = np.clip((1.45 - v[:, 1]) / 1.45, 0.0, 1.0) * 0.10
    col[:] = col * (1.0 - grad[:, None]) + skin_shade * grad[:, None]

    # ---- eyes: painted only on the eyeball's own surface -----------------
    is_eye = owner_region == "eye"
    if is_eye.any():
        idx = np.where(is_eye)[0]
        pv = v[idx]
        sx = np.where(pv[:, 0] >= 0.0, 1.0, -1.0)
        c = np.stack([sx * EYE_X, np.full(len(idx), EYE_Y), np.full(len(idx), EYE_Z)], axis=1)
        d = pv - c
        r = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
        ang = np.arccos(np.clip(d[:, 2] / r, -1.0, 1.0))    # 0 = looking straight ahead
        eye_col = np.tile(np.asarray(pal(EYE_WHITE)), (len(idx), 1))
        # 20.5 mm ball -> ang 0.30 rad is a 6 mm iris radius, 0.125 a 2.5 mm pupil
        m_limbus = sstep(0.42, 0.35, ang)[:, None]
        eye_col = eye_col * (1 - m_limbus) + np.asarray(pal((0.22, 0.14, 0.08))) * m_limbus
        m_iris = sstep(0.375, 0.305, ang)[:, None]
        eye_col = eye_col * (1 - m_iris) + np.asarray(pal(IRIS)) * m_iris
        m_pupil = sstep(0.165, 0.128, ang)[:, None]
        eye_col = eye_col * (1 - m_pupil) + np.asarray(pal(PUPIL)) * m_pupil
        # soft shadow under the upper lid + a catch-light on the iris
        eye_col *= (0.84 + 0.16 * sstep(0.06, 0.26, ang))[:, None]
        gx = d[:, 0] + sx * 0.0026
        gy = d[:, 1] - 0.0030
        catch = np.exp(-((np.hypot(gx, gy) / 0.0017) ** 2)) * sstep(0.30, 0.20, ang)
        eye_col = eye_col * (1 - catch[:, None]) + np.asarray(pal((1.0, 1.0, 1.0))) * catch[:, None]
        col[idx] = eye_col

    # ---- eyebrows --------------------------------------------------------
    for sx in (-1.0, 1.0):
        ex = (v[:, 0] - sx * 0.0385) / 0.0285
        ey = (v[:, 1] - 1.6375 - 0.10 * (v[:, 0] - sx * 0.0385)) / 0.0068
        blend(sstep(1.0, 0.35, ex * ex + ey * ey) * sstep(0.048, 0.066, v[:, 2]) * (owner_region == "skin"), pal(BROW), 0.95)

    # ---- eyeshadow / lid crease -----------------------------------------
    for sx in (-1.0, 1.0):
        lx = (v[:, 0] - sx * EYE_X) / 0.0295
        ly = (v[:, 1] - 1.6225) / 0.0075
        blend(sstep(1.0, 0.30, lx * lx + ly * ly) * sstep(0.062, 0.078, v[:, 2]), pal((0.52, 0.34, 0.27)), 0.55)

    # ---- mouth line + lip shade -----------------------------------------
    slit = sstep(0.0060, 0.0018, np.abs(v[:, 1] - 1.5308)) * sstep(0.030, 0.020, np.abs(v[:, 0])) * sstep(0.070, 0.084, v[:, 2])
    blend(slit, pal((0.36, 0.16, 0.16)), 0.92)
    lip_shade = sstep(0.008, 0.002, np.abs(v[:, 1] - 1.5240)) * sstep(0.030, 0.022, np.abs(v[:, 0])) * sstep(0.072, 0.086, v[:, 2])
    blend(lip_shade, pal((0.60, 0.30, 0.28)), 0.45)
    cupid = sstep(0.0045, 0.0012, np.abs(v[:, 0])) * sstep(0.0060, 0.0015, np.abs(v[:, 1] - 1.5375)) * sstep(0.072, 0.086, v[:, 2])
    blend(cupid, pal((0.45, 0.22, 0.21)), 0.5)

    # ---- nostrils + nose shading ----------------------------------------
    for sx in (-1.0, 1.0):
        nx = (v[:, 0] - sx * 0.0100) / 0.0058
        ny = (v[:, 1] - 1.5600) / 0.0050
        blend(sstep(1.0, 0.15, nx * nx + ny * ny) * sstep(0.082, 0.094, v[:, 2]), pal((0.30, 0.18, 0.15)), 0.85)
    for sx in (-1.0, 1.0):
        nx = (v[:, 0] - sx * 0.0165) / 0.0125
        ny = (v[:, 1] - 1.5720) / 0.0130
        blend(sstep(1.0, 0.10, nx * nx + ny * ny) * sstep(0.078, 0.092, v[:, 2]), pal((0.62, 0.42, 0.33)), 0.35)

    # ---- jaw shadow so the jawline reads --------------------------------
    jaw_line = sstep(0.010, 0.0, np.abs((v[:, 1] - (1.556 - 0.42 * np.abs(v[:, 0]))) )) * sstep(0.030, 0.060, np.abs(v[:, 0])) * sstep(0.075, 0.040, np.abs(v[:, 0]))
    blend(jaw_line * sstep(1.520, 1.548, v[:, 1]), pal((0.58, 0.38, 0.30)), 0.45)

    # ---- cheeks ---------------------------------------------------------
    for sx in (-1.0, 1.0):
        dx = (v[:, 0] - sx * 0.050) / 0.026
        dy = (v[:, 1] - 1.5600) / 0.018
        blend(sstep(1.0, 0.15, dx * dx + dy * dy) * sstep(0.062, 0.082, v[:, 2]) * 0.30, pal((0.88, 0.50, 0.44)))

    # ---- clothing detail ------------------------------------------------
    sleeve_cuff = sstep(1.138, 1.150, v[:, 1]) * sstep(1.186, 1.170, v[:, 1]) * sstep(0.130, 0.170, np.abs(v[:, 0]))
    blend(sleeve_cuff, pal(SHIRT_SHADE), 0.85)
    shirt_shadow = sstep(0.968, 0.985, v[:, 1]) * sstep(1.010, 0.995, v[:, 1])
    blend(shirt_shadow, pal(SHIRT_SHADE), 0.5)  # hem over the belt
    trouser_crease = sstep(0.020, 0.004, np.abs(v[:, 0])) * sstep(0.190, 0.260, v[:, 1]) * sstep(0.720, 0.640, v[:, 1])
    blend(trouser_crease, pal(TROUSERS_SHADE), 0.45)
    shoe_sole = sstep(0.030, 0.020, v[:, 1])
    blend(shoe_sole, pal(SHOE_SOLE), 0.9)
    shoe_lace = sstep(0.038, 0.050, v[:, 1]) * sstep(0.082, 0.070, v[:, 1]) * sstep(0.070, 0.100, v[:, 2])
    blend(shoe_lace, pal((0.55, 0.54, 0.52)), 0.6)
    sock_band = sstep(0.118, 0.130, v[:, 1]) * sstep(0.166, 0.152, v[:, 1])
    blend(sock_band, pal(TROUSERS_SHADE), 0.35)

    # ---- hair volume shading -------------------------------------------
    hair_sel = owner_region == "hair"
    blend(np.where(hair_sel, sstep(1.66, 1.60, v[:, 1]), 0.0), hair * 0.65, 0.5)
    strand = np.sin(v[:, 0] * 210.0) * 0.5 + 0.5
    blend(np.where(hair_sel, 0.14 * strand * sstep(1.70, 1.62, v[:, 1]), 0.0), hair * 1.9, 0.6)

    # ---- cavity occlusion ------------------------------------------------
    cavity = np.abs(dists).min(axis=1)
    col *= np.clip(1.0 - 4.0 * cavity, 0.70, 1.0)[:, None]

    # one light smoothing pass to kill single-vertex speckle
    n = len(v)
    e0 = np.concatenate([faces[:, 0], faces[:, 1], faces[:, 2]])
    e1 = np.concatenate([faces[:, 1], faces[:, 2], faces[:, 0]])
    deg = np.bincount(e0, minlength=n).astype(np.float64)
    deg[deg == 0] = 1.0
    acc = np.zeros_like(col)
    np.add.at(acc, e0, col[e1])
    np.add.at(acc, e1, col[e0])
    acc /= deg[:, None]
    head_mask = (v[:, 1] > 1.44)[:, None]
    col = np.where(head_mask, 0.94 * col + 0.06 * acc, 0.80 * col + 0.20 * acc)
    return np.clip(col, 0.0, 1.0)


# --------------------------------------------------------------------------
# mesh
# --------------------------------------------------------------------------
def _smooth_mesh(mesh: trimesh.Trimesh, iterations: int = 3, keep_sharp_above: float = 1.44) -> None:
    """Laplacian smoothing that leaves the head alone.

    The face is the one place where marching-cubes smoothing destroys detail
    (eyes collapse, the jawline rounds off), so vertices above the neck keep
    their shape while the body still gets soft, organic limbs.
    """
    V = np.asarray(mesh.vertices, dtype=np.float64)
    F = np.asarray(mesh.faces)
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    e = np.unique(np.sort(e, axis=1), axis=0)
    deg = np.bincount(e.ravel(), minlength=len(V)).astype(np.float64)
    deg[deg == 0] = 1.0
    sharp = V[:, 1] > keep_sharp_above
    for _ in range(iterations):
        acc = np.zeros_like(V)
        np.add.at(acc, e[:, 0], V[e[:, 1]])
        np.add.at(acc, e[:, 1], V[e[:, 0]])
        avg = acc / deg[:, None]
        Vnew = 0.55 * V + 0.45 * avg
        Vnew[sharp] = V[sharp]
        V = Vnew
    mesh.vertices = V


def build_mesh(voxel: float = 0.0052, smooth_iters: int = 3, bounds=None):
    prims = build_primitives()
    if bounds is None:
        lo = np.array([-0.40, -0.03, -0.24])
        hi = np.array([0.40, 1.80, 0.22])
    else:
        lo = np.array(bounds[0], dtype=np.float64)
        hi = np.array(bounds[1], dtype=np.float64)
    shape = tuple(int(np.ceil((hi[i] - lo[i]) / voxel)) + 1 for i in range(3))
    xs = lo[0] + np.arange(shape[0]) * voxel
    ys = lo[1] + np.arange(shape[1]) * voxel
    zs = lo[2] + np.arange(shape[2]) * voxel
    print(f"[human] grid {shape[0]}x{shape[1]}x{shape[2]} voxel={voxel} ({np.prod(shape)/1e6:.2f}M samples)")

    volume = np.empty(shape, dtype=np.float32)
    for zi, z in enumerate(zs):
        plane = np.stack(np.meshgrid(xs, ys, indexing="ij"), axis=-1)
        pts = np.concatenate([plane, np.full((shape[0], shape[1], 1), z)], axis=2).reshape(-1, 3)
        d = np.full(len(pts), 1e3)
        for prim in prims:
            sd = prim.fn(pts)
            d = smax(d, -sd, prim.k) if is_carve(prim) else smin(d, sd, prim.k)
        volume[:, :, zi] = d.reshape(shape[0], shape[1])

    verts, faces, _n, _v = measure.marching_cubes(volume, level=0.0, spacing=(voxel, voxel, voxel))
    verts = verts + lo
    print(f"[human] marching cubes -> {len(verts)} verts / {len(faces)} tris")

    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    mesh.merge_vertices()
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    # Keep every real shell: an arm that no longer fuses into the torso is a
    # separate island, and dropping it (as the old code did) is what made limbs
    # "disappear" whenever a gap opened up. Only specks are thrown away.
    parts = mesh.split(only_watertight=False)
    keep = [m for m in parts if len(m.faces) >= 150]
    if len(keep) != len(parts):
        print(f"[human] dropping {len(parts) - len(keep)} speck shell(s)")
    if len(keep) > 1:
        print(f"[human] {len(keep)} shells (kept all)")
        vs, fs, off = [], [], 0
        for m in keep:
            vs.append(np.asarray(m.vertices))
            fs.append(np.asarray(m.faces) + off)
            off += len(m.vertices)
        mesh = trimesh.Trimesh(vertices=np.vstack(vs), faces=np.vstack(fs), process=False)
    else:
        mesh = keep[0]
    _smooth_mesh(mesh, iterations=smooth_iters, keep_sharp_above=1.44)
    mesh.fix_normals()
    mesh.remove_unreferenced_vertices()
    return np.asarray(mesh.vertices, np.float64), np.asarray(mesh.faces, np.int64)


def owner_prims(verts: np.ndarray, prims: Sequence[Prim]):
    """Index of the primitive whose surface the vertex actually sits on.

    The old weighting used ``exp(-(max(d, 0)/sigma)**2)``, so every vertex that
    happened to lie *inside* another primitive's volume picked up that bone -
    a hand hanging next to the hip was literally welded to the thigh. Using the
    owner primitive (smallest |sdf|) keeps each vertex on its own body part.
    """
    solid = [pr for pr in prims if not is_carve(pr)]
    d = np.stack([np.abs(pr.fn(verts)) for pr in solid], axis=1)
    return np.argmin(d, axis=1), d, solid


def _bone_neighbourhood(bones: Sequence[Bone], max_hops: int = 2) -> np.ndarray:
    """Bones closer than `max_hops` in the skeleton tree may share weights."""
    n = len(bones)
    adj: List[List[int]] = [[] for _ in range(n)]
    for i, b in enumerate(bones):
        if b.parent is not None and 0 <= b.parent < n:
            adj[i].append(b.parent)
            adj[b.parent].append(i)
    reach = np.eye(n, dtype=bool)
    frontier = np.eye(n, dtype=bool)
    for _ in range(max_hops):
        nxt = frontier.copy()
        for i in range(n):
            for j in adj[i]:
                nxt[j] |= frontier[i]
        frontier = nxt
        reach |= nxt
    return reach


def _smooth_masked(W, faces, reach, own, iterations=2, lam=0.5):
    """Laplacian weight smoothing that can never leak outside the bone's
    neighbourhood - so smoothing softens joints without re-introducing bleed."""
    edges = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    a, b = edges[:, 0], edges[:, 1]
    deg = np.zeros(len(W))
    np.add.at(deg, a, 1.0)
    np.add.at(deg, b, 1.0)
    deg = np.maximum(deg, 1.0)[:, None]
    for _ in range(iterations):
        acc = np.zeros_like(W)
        np.add.at(acc, a, W[b])
        np.add.at(acc, b, W[a])
        W = (1.0 - lam) * W + lam * (acc / deg)
        W *= reach[own]
        W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-12)
    return W


def compute_weights(verts, faces, prims, bones, owner, d_all, sigma=0.048, smooth_iters=3):
    bi = {b.name: i for i, b in enumerate(bones)}
    own = np.array([bi.get(prims[o].bone, 0) for o in owner])
    reach = _bone_neighbourhood(bones, max_hops=2)
    W = np.zeros((len(verts), len(bones)))
    prox = np.exp(-(d_all / sigma) ** 2)
    for pi, prim in enumerate(prims):
        b = bi.get(prim.bone)
        if b is None:
            continue
        allowed = reach[own, b]
        if allowed.any():
            W[allowed, b] += prox[allowed, pi]
    empty = W.sum(axis=1) <= 1e-9
    if empty.any():
        W[empty, own[empty]] = 1.0
    W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-12)
    return _smooth_masked(W, faces, reach, own, iterations=smooth_iters)


def build(out_path: Path | None = None, voxel: float = 0.0042, smooth_iters: int = 3) -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prims = build_primitives()
    verts, faces = build_mesh(voxel=voxel, smooth_iters=smooth_iters)
    verts[:, 1] -= verts[:, 1].min()

    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.fix_normals()
    normals = np.asarray(mesh.vertex_normals, np.float64)

    owner, d_all, solid = owner_prims(verts, prims)
    colors = paint(verts, faces, prims, owner)
    bones = build_bones()
    W = compute_weights(verts, faces, solid, bones, owner, d_all)
    joints, weights = top_influences(W, 4)
    clips = bake_clips(bones)

    print(
        f"[human] {len(verts)} verts / {len(faces)} tris | height {verts[:,1].max():.3f} m | "
        f"bones {len(bones)} | clips {[c.name for c in clips]}"
    )
    out_path = out_path or (OUT_DIR / "human_npc.glb")
    stats = write_skinned_glb(
        out_path,
        verts=verts,
        faces=faces,
        normals=normals,
        colors=colors,
        joints=joints,
        weights=weights,
        bones=bones,
        clips=clips,
        name="HumanNPC",
        roughness=0.72,
        emissive=(0.01, 0.01, 0.012),
    )
    stats["height"] = float(verts[:, 1].max())
    stats["validation"] = count_glb_parts(Path(out_path))
    print(f"[export] {stats}")
    return stats


def preview(voxel: float = 0.0044, smooth_iters: int = 3) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prims = build_primitives()
    verts, faces = build_mesh(voxel=voxel, smooth_iters=smooth_iters)
    verts[:, 1] -= verts[:, 1].min()
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.fix_normals()
    owner, d_all, solid = owner_prims(verts, prims)
    colors = paint(verts, faces, prims, owner)
    bones = build_bones()
    W = compute_weights(verts, faces, solid, bones, owner, d_all)
    joints, weights = top_influences(W, 4)
    face_colors = colors[faces].mean(axis=1)

    from myth_npc import bone_world_matrices, skin_mesh

    panels = [
        render_pose(verts, faces, face_colors, 460, 0, 4, 2.05, (0, 0.90, 0)),
        render_pose(verts, faces, face_colors, 460, 40, 8, 2.05, (0, 0.90, 0)),
        render_pose(verts, faces, face_colors, 460, 165, 8, 2.05, (0, 0.90, 0)),
        render_pose(verts, faces, face_colors, 460, 0, 0, 0.30, (0, 1.60, 0.02)),
        render_pose(verts, faces, face_colors, 460, 35, 6, 0.32, (0.01, 1.59, 0.02)),
    ]
    for clip_name, phase, az in (("walk", 0.26, 25), ("wave", 0.5, 8), ("enter", 0.22, 50)):
        fn = dict((n, f) for n, f, _d, _fps in CLIP_DEFS)[clip_name]
        pose, root_off = fn(phase)
        mats = bone_world_matrices(bones, pose)
        mats[0][:3, 3] += root_off
        posed = skin_mesh(verts, joints, weights, bones, mats)
        panels.append(render_pose(posed, faces, face_colors, 460, az, 6, 2.10, (0, 0.90, 0)))

    out = OUT_DIR / "preview.png"
    _render_grid(panels, out, cols=3)
    print(f"[preview] {out}")
    return out



# --------------------------------------------------------------------------
# self-checking renders (fast iteration, no game / CI needed)
# --------------------------------------------------------------------------
def head_preview(voxel: float = 0.0026) -> Path:
    """Close-up face sheet - the fast loop for getting eyes/nose/mouth right."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prims = build_primitives()
    verts, faces = build_mesh(voxel=voxel, smooth_iters=1, bounds=((-0.135, 1.435, -0.135), (0.135, 1.725, 0.165)))
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.fix_normals()
    owner, _d, _solid = owner_prims(verts, prims)
    colors = paint(verts, faces, prims, owner)
    fc = colors[faces].mean(axis=1)
    c = (0.0, 1.588, 0.02)
    panels = [
        render_pose(verts, faces, fc, 520, 0, 0, 0.26, c),
        render_pose(verts, faces, fc, 520, 28, 4, 0.26, c),
        render_pose(verts, faces, fc, 520, 78, 2, 0.26, c),
        render_pose(verts, faces, fc, 520, 12, 2, 0.115, (0.0, 1.600, 0.055)),
    ]
    from myth_npc import _render_grid

    path = OUT_DIR / "head.png"
    _render_grid(panels, path, cols=2, size=520)
    print(f"[head] {len(verts)} verts / {len(faces)} tris -> {path}")
    return path


def rig_check(voxel: float = 0.0060) -> Path:
    """Extreme poses: the test that catches weights bleeding between parts."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prims = build_primitives()
    verts, faces = build_mesh(voxel=voxel, smooth_iters=2)
    verts[:, 1] -= verts[:, 1].min()
    owner, d_all, solid = owner_prims(verts, prims)
    colors = paint(verts, faces, prims, owner)
    bones = build_bones()
    W = compute_weights(verts, faces, solid, bones, owner, d_all)
    joints, weights = top_influences(W, 4)
    fc = colors[faces].mean(axis=1)
    from myth_npc import bone_world_matrices, skin_mesh, _render_grid

    poses = {
        "arms_up": {"arm_L": (0.0, 0.0, 1.45), "arm_R": (0.0, 0.0, -1.45)},
        "arms_fwd": {"arm_L": (1.30, 0.0, 0.30), "arm_R": (1.30, 0.0, -0.30)},
        "legs_apart": {"thigh_L": (0.0, 0.0, 0.45), "thigh_R": (0.0, 0.0, -0.45),
                        "arm_L": (0.0, 0.0, 0.40), "arm_R": (0.0, 0.0, -0.40)},
        "head_turn": {"head": (0.0, 0.9, 0.0), "neck": (0.0, 0.35, 0.0)},
    }
    panels = []
    for name, pose in poses.items():
        mats = bone_world_matrices(bones, pose)
        pv = skin_mesh(verts, joints, weights, bones, mats)
        panels.append(render_pose(pv, faces, fc, 470, 20, 6, 2.15, (0, 0.92, 0)))
        print(f"[rig] {name}: x[{pv[:,0].min():.2f},{pv[:,0].max():.2f}] y[{pv[:,1].min():.2f},{pv[:,1].max():.2f}]")
    path = OUT_DIR / "rigcheck.png"
    _render_grid(panels, path, cols=2, size=470)
    print(f"[rig] -> {path}")
    return path


def main() -> None:
    fast = "--fast" in sys.argv
    if "--head" in sys.argv:
        head_preview(voxel=0.0032 if fast else 0.0026)
        return
    if "--rig" in sys.argv:
        rig_check(voxel=0.0075 if fast else 0.0060)
        return
    if "--preview" in sys.argv:
        preview(voxel=0.0075 if fast else 0.0044)
        return
    build(voxel=0.0075 if fast else 0.0042, smooth_iters=2 if fast else 3)


if __name__ == "__main__":
    main()
