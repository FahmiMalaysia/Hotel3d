"""Myth NPC — "Bunian Kecil" — cute mythological hotel guardian.

Pipeline (all numpy, no Blender):

  1. Describe the creature as a set of signed-distance primitives (spheres,
     ellipsoids, tapered capsules) that are **smooth-unioned** together.
     Because the surface is an implicit blend, horns / ears / tail / limbs grow
     organically out of the body instead of being separate stuck-on objects.
  2. Polygonise with marching cubes, Laplacian-smooth, and paint the features
     into a dense vertex-colour buffer (eyes, iris, pupils, mouth, blush,
     horns, moss hair, leaf tunic, belt, tail leaf, chest gem).
  3. Skin it: every primitive carries a bone name, so per-vertex weights fall
     out of the same distance field (smoothly blended across joints).
  4. Bake four real animation clips (idle / walk / wave / enter) as local bone
     rotations and write one skinned GLB with `gltf_skin`.

Usage:
    python3 tools/asset-foundry/models/myth_npc.py            # full quality
    python3 tools/asset-foundry/models/myth_npc.py --fast      # coarse shape check
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Sequence, Tuple

import numpy as np
import trimesh
from skimage import measure

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "asset-foundry"))

from gltf_skin import Bone, Clip, count_glb_parts, write_skinned_glb  # noqa: E402

OUT_DIR = ROOT / "tools" / "asset-foundry" / "out" / "myth_npc"

# --------------------------------------------------------------------------
# palette (sRGB, converted to linear before export)
# --------------------------------------------------------------------------
SKIN = (0.48, 0.67, 0.53)
SKIN_DEEP = (0.34, 0.51, 0.39)
EAR_INNER = (0.68, 0.47, 0.45)
HORN = (0.74, 0.63, 0.44)
HORN_TIP = (0.52, 0.42, 0.28)
MOSS = (0.24, 0.42, 0.20)
MOSS_DARK = (0.15, 0.28, 0.12)
EYE_WHITE = (0.97, 0.98, 0.95)
IRIS = (0.90, 0.44, 0.04)
IRIS_RIM = (0.40, 0.19, 0.03)
PUPIL = (0.02, 0.015, 0.015)
GLINT = (1.0, 1.0, 1.0)
MOUTH = (0.24, 0.08, 0.10)
BLUSH = (0.90, 0.52, 0.50)
TUNIC = (0.36, 0.55, 0.24)
TUNIC_DARK = (0.26, 0.41, 0.16)
BELT = (0.46, 0.31, 0.17)
LEAF = (0.42, 0.74, 0.24)
GEM = (0.30, 0.95, 0.86)


def srgb_to_linear(c: Sequence[float]) -> np.ndarray:
    arr = np.asarray(c, dtype=np.float64)
    return np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)


# The game renders with ACES filmic tone mapping, which lifts and desaturates
# mid-tones. Swatches are therefore pre-compensated so the creature keeps its
# saturation in-engine instead of turning into a pastel blob.
GAME_SATURATION = 1.70
GAME_EXPOSURE = 0.52


def pal(c: Sequence[float]) -> np.ndarray:
    """sRGB swatch -> linear vertex colour, pre-compensated for ACES.

    Bright swatches (eye whites, catch-lights) keep full exposure - dimming them
    is what previously turned the sclera into grey sockets.
    """
    rgb = np.asarray(c, dtype=np.float64)[:3]
    lum = float(rgb @ np.array([0.2126, 0.7152, 0.0722]))
    exposure = GAME_EXPOSURE if lum < 0.75 else 1.0
    rgb = np.clip(lum + (rgb - lum) * GAME_SATURATION, 0.0, 1.0) * exposure
    return srgb_to_linear(rgb)


# --------------------------------------------------------------------------
# signed distance primitives (numpy, vectorised over Nx3 points)
# --------------------------------------------------------------------------
def sd_sphere(p: np.ndarray, c: Sequence[float], r: float) -> np.ndarray:
    return np.linalg.norm(p - np.asarray(c, float), axis=1) - r


def sd_ellipsoid(p: np.ndarray, c: Sequence[float], radii: Sequence[float]) -> np.ndarray:
    r = np.asarray(radii, float)
    q = (p - np.asarray(c, float)) / r
    k0 = np.linalg.norm(q, axis=1)
    k1 = np.linalg.norm(q / r, axis=1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def sd_round_cone(p: np.ndarray, a, b, r1: float, r2: float) -> np.ndarray:
    """Exact tapered capsule (iq's round cone)."""
    a = np.asarray(a, float)
    ba = np.asarray(b, float) - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    xv = pa * l2 - ba[None, :] * y[:, None]
    x2 = np.einsum("ij,ij->i", xv, xv)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    out = np.empty(len(p))
    c1 = np.sign(z) * a2 * z2 > k
    c2 = (~c1) & (np.sign(y) * a2 * y2 < k)
    rest = ~(c1 | c2)
    out[c1] = np.sqrt(x2[c1] + z2[c1]) * il2 - r2
    if c2.any():
        out[c2] = np.sqrt(x2[c2] + y2[c2]) * il2 - r1
    if rest.any():
        out[rest] = (np.sqrt(x2[rest] * a2 * il2) + y[rest] * rr) * il2 - r1
    return out


def smin(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)


@dataclass
class Prim:
    fn: Callable[[np.ndarray], np.ndarray]
    bone: str
    region: str
    k: float = 0.025  # smooth-union radius used when this primitive is merged


# --------------------------------------------------------------------------
# the creature
# --------------------------------------------------------------------------
HEAD_C = (0.0, 0.700, 0.005)
HEAD_R = (0.176, 0.166, 0.174)
EYE_C = 0.0715
EYE_Y = 0.7140
EYE_Z = 0.1235
EYE_R = 0.0525
MOUTH_Y = 0.6375
MOUTH_Z = 0.1320


def build_primitives() -> List[Prim]:
    P: List[Prim] = []

    def add(fn, bone, region, k=0.025):
        P.append(Prim(fn, bone, region, k))

    # ---- torso: pear shaped, smooth blend -------------------------------
    add(lambda p: sd_ellipsoid(p, (0.0, 0.335, 0.010), (0.132, 0.105, 0.112)), "spine", "skin", 0.05)
    add(lambda p: sd_ellipsoid(p, (0.0, 0.415, 0.000), (0.126, 0.100, 0.108)), "spine", "skin", 0.05)
    add(lambda p: sd_ellipsoid(p, (0.0, 0.480, -0.004), (0.128, 0.088, 0.104)), "chest", "skin", 0.05)
    add(lambda p: sd_sphere(p, (0.0, 0.300, 0.008), 0.118), "root", "skin", 0.05)
    # little pot belly
    add(lambda p: sd_ellipsoid(p, (0.0, 0.370, 0.055), (0.098, 0.078, 0.070)), "spine", "skin", 0.04)

    # ---- neck + head ----------------------------------------------------
    add(lambda p: sd_round_cone(p, (0.0, 0.520, -0.006), (0.0, 0.592, 0.002), 0.052, 0.056), "neck", "skin", 0.03)
    add(lambda p: sd_ellipsoid(p, HEAD_C, HEAD_R), "head", "skin", 0.035)
    # cheeks
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_sphere(p, (sx * 0.083, 0.6525, 0.086), 0.062), "head", "skin", 0.032)
    # muzzle / upper lip mass
    add(lambda p: sd_ellipsoid(p, (0.0, 0.6515, 0.113), (0.055, 0.046, 0.050)), "head", "skin", 0.030)
    # chin
    add(lambda p: sd_sphere(p, (0.0, 0.6075, 0.098), 0.048), "head", "skin", 0.032)
    # small button nose
    add(lambda p: sd_sphere(p, (0.0, 0.6705, 0.1370), 0.0165), "head", "nose", 0.017)
    # brow ridge above the eyes
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.077, 0.7665, 0.113), (0.058, 0.030, 0.036)), "head", "skin", 0.026)

    # ---- big cute eyes (bulging spheres, tiny blend -> eyelid crease) ----
    for sx in (-1.0, 1.0):
        add(
            lambda p, sx=sx: sd_sphere(p, (sx * EYE_C, EYE_Y, EYE_Z), EYE_R),
            "head",
            "eye",
            0.008,
        )

    # ---- ears: long tapered leaf-ears swept up and back -----------------
    for sx, bone in ((1.0, "ear_L"), (-1.0, "ear_R")):
        add(
            lambda p, sx=sx: sd_round_cone(p, (sx * 0.150, 0.7150, -0.012), (sx * 0.300, 0.8300, -0.052), 0.049, 0.010),
            bone,
            "ear",
            0.020,
        )
        # small lobe blending it into the skull
        add(lambda p, sx=sx: sd_sphere(p, (sx * 0.146, 0.7060, 0.000), 0.044), bone, "ear", 0.022)

    # ---- horns: two-segment curved cones -------------------------------
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.0580, 0.7980, 0.0560), (sx * 0.0900, 0.8880, 0.0180), 0.0300, 0.0215), "head", "horn", 0.016)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.0900, 0.8880, 0.0180), (sx * 0.1105, 0.9455, -0.0320), 0.0215, 0.0092), "head", "horn", 0.013)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.1105, 0.9455, -0.0320), (sx * 0.1150, 0.9620, -0.0640), 0.0092, 0.0026), "head", "horn", 0.011)

    # ---- mossy hair: crown tuft + side locks + back mass ----------------
    add(lambda p: sd_ellipsoid(p, (0.0, 0.8360, -0.020), (0.126, 0.056, 0.116)), "head", "hair", 0.030)
    add(lambda p: sd_ellipsoid(p, (0.0, 0.8200, -0.098), (0.108, 0.078, 0.070)), "head", "hair", 0.030)
    for ang, tilt in ((0.0, 0.0), (0.55, 0.06), (-0.55, 0.06), (0.95, -0.02), (-0.95, -0.02)):
        add(
            lambda p, ang=ang, tilt=tilt: sd_round_cone(
                p,
                (np.sin(ang) * 0.058, 0.8620 + tilt, -0.032 + np.cos(ang) * 0.010),
                (np.sin(ang) * 0.112, 0.9020 + tilt, -0.092 + np.cos(ang) * 0.026),
                0.028,
                0.004,
            ),
            "head",
            "hair",
            0.018,
        )
    # moss over the shoulders
    for sx in (-1.0, 1.0):
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.098, 0.5100, -0.030), (0.062, 0.048, 0.058)), "chest", "hair", 0.026)

    # ---- chest gem ------------------------------------------------------
    add(lambda p: sd_sphere(p, (0.0, 0.4880, 0.096), 0.0225), "chest", "gem", 0.010)

    # ---- arms -----------------------------------------------------------
    for sx, (b_arm, b_fore, b_hand) in ((1.0, ("arm_L", "forearm_L", "hand_L")), (-1.0, ("arm_R", "forearm_R", "hand_R"))):
        add(lambda p, sx=sx: sd_sphere(p, (sx * 0.112, 0.4900, 0.002), 0.058), b_arm, "skin", 0.030)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.118, 0.4850, 0.002), (sx * 0.172, 0.3650, 0.014), 0.049, 0.040), b_arm, "skin", 0.026)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.172, 0.3650, 0.014), (sx * 0.198, 0.2820, 0.030), 0.040, 0.034), b_fore, "skin", 0.024)
        # mitten hand + three chubby fingers
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.2035, 0.2500, 0.034), (0.040, 0.048, 0.038)), b_hand, "skin", 0.020)
        for fi, (fx, fy, fz, fr) in enumerate(((0.006, -0.036, 0.012, 0.0145), (0.000, -0.042, -0.008, 0.0140), (-0.008, -0.034, -0.026, 0.0130))):
            add(
                lambda p, sx=sx, fx=fx, fy=fy, fz=fz, fr=fr: sd_round_cone(
                    p,
                    (sx * (0.2035 + fx * sx), 0.2380, 0.030 + fz),
                    (sx * (0.2035 + fx * sx * 1.2), 0.2380 + fy, 0.030 + fz * 1.9),
                    fr + 0.004,
                    fr,
                ),
                b_hand,
                "skin",
                0.012,
            )

    # ---- legs -----------------------------------------------------------
    for sx, (b_thigh, b_shin, b_foot) in ((1.0, ("thigh_L", "shin_L", "foot_L")), (-1.0, ("thigh_R", "shin_R", "foot_R"))):
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.060, 0.3000, 0.004), (sx * 0.072, 0.1600, 0.010), 0.062, 0.048), b_thigh, "skin", 0.030)
        add(lambda p, sx=sx: sd_round_cone(p, (sx * 0.072, 0.1600, 0.010), (sx * 0.074, 0.0520, 0.004), 0.048, 0.038), b_shin, "skin", 0.026)
        # foot: rounded wedge + three toes
        add(lambda p, sx=sx: sd_ellipsoid(p, (sx * 0.074, 0.0330, 0.032), (0.050, 0.036, 0.070)), b_foot, "skin", 0.024)
        for tx in (-0.020, 0.0, 0.020):
            add(lambda p, sx=sx, tx=tx: sd_sphere(p, (sx * 0.074 + tx, 0.0270, 0.088), 0.0195), b_foot, "skin", 0.014)

    # ---- leaf tunic: flared skirt blended onto the hips ------------------
    add(lambda p: sd_round_cone(p, (0.0, 0.4480, 0.004), (0.0, 0.3180, 0.010), 0.130, 0.166), "root", "tunic", 0.026)
    # tunic shoulder cape
    add(lambda p: sd_ellipsoid(p, (0.0, 0.4980, -0.004), (0.150, 0.058, 0.122)), "chest", "tunic", 0.028)

    # ---- tail: three curling segments ending in a leaf -------------------
    add(lambda p: sd_round_cone(p, (0.0, 0.3250, -0.095), (0.006, 0.3300, -0.198), 0.048, 0.037), "tail1", "skin", 0.026)
    add(lambda p: sd_round_cone(p, (0.006, 0.3300, -0.198), (0.022, 0.4250, -0.252), 0.037, 0.026), "tail2", "skin", 0.024)
    add(lambda p: sd_round_cone(p, (0.022, 0.4250, -0.252), (0.032, 0.5330, -0.256), 0.026, 0.016), "tail3", "skin", 0.022)
    add(lambda p: sd_ellipsoid(p, (0.040, 0.5920, -0.250), (0.055, 0.037, 0.018)), "tail4", "leaf", 0.015)
    add(lambda p: sd_ellipsoid(p, (0.048, 0.6380, -0.236), (0.035, 0.032, 0.015)), "tail4", "leaf", 0.015)

    return P


def field(points: np.ndarray, prims: Sequence[Prim]) -> np.ndarray:
    d = np.full(len(points), 1e3)
    for prim in prims:
        d = smin(d, prim.fn(points), prim.k)
    return d


def dominant_region(points: np.ndarray, prims: Sequence[Prim]) -> Tuple[np.ndarray, np.ndarray]:
    """Return (index of the most influential primitive, its signed distance)."""
    dists = np.stack([prim.fn(points) for prim in prims], axis=1)
    idx = np.argmin(dists, axis=1)
    return idx, dists


# --------------------------------------------------------------------------
# bones
# --------------------------------------------------------------------------
def build_bones() -> List[Bone]:
    B: List[Bone] = []

    def add(name, head, parent=None):
        B.append(Bone(name=name, head=tuple(float(v) for v in head), parent=parent))
        return len(B) - 1

    root = add("root", (0.0, 0.3000, 0.004))
    spine = add("spine", (0.0, 0.3850, 0.004), root)
    chest = add("chest", (0.0, 0.4700, 0.000), spine)
    neck = add("neck", (0.0, 0.5550, 0.000), chest)
    head = add("head", (0.0, 0.6050, 0.002), neck)
    add("ear_L", (0.150, 0.7150, -0.012), head)
    add("ear_R", (-0.150, 0.7150, -0.012), head)
    al = add("arm_L", (0.112, 0.4900, 0.002), chest)
    fl = add("forearm_L", (0.172, 0.3650, 0.014), al)
    add("hand_L", (0.198, 0.2820, 0.030), fl)
    ar = add("arm_R", (-0.112, 0.4900, 0.002), chest)
    fr = add("forearm_R", (-0.172, 0.3650, 0.014), ar)
    add("hand_R", (-0.198, 0.2820, 0.030), fr)
    tl = add("thigh_L", (0.060, 0.3000, 0.004), root)
    sl = add("shin_L", (0.072, 0.1600, 0.010), tl)
    add("foot_L", (0.074, 0.0520, 0.004), sl)
    tr = add("thigh_R", (-0.060, 0.3000, 0.004), root)
    sr = add("shin_R", (-0.072, 0.1600, 0.010), tr)
    add("foot_R", (-0.074, 0.0520, 0.004), sr)
    t1 = add("tail1", (0.0, 0.3250, -0.095), root)
    t2 = add("tail2", (0.006, 0.3300, -0.198), t1)
    t3 = add("tail3", (0.022, 0.4250, -0.252), t2)
    add("tail4", (0.032, 0.5330, -0.256), t3)
    return B


# --------------------------------------------------------------------------
# animation authoring
# --------------------------------------------------------------------------
def quat_from_euler(rx: float, ry: float, rz: float) -> np.ndarray:
    cx, sx = np.cos(rx * 0.5), np.sin(rx * 0.5)
    cy, sy = np.cos(ry * 0.5), np.sin(ry * 0.5)
    cz, sz = np.cos(rz * 0.5), np.sin(rz * 0.5)
    # ZYX intrinsic (yaw, pitch, roll) — matches a humanoid rig convention
    w = cx * cy * cz + sx * sy * sz
    x = sx * cy * cz - cx * sy * sz
    y = cx * sy * cz + sx * cy * sz
    z = cx * cy * sz - sx * sy * cz
    return np.array([x, y, z, w])


def _pose_idle(t: float) -> Tuple[Dict[str, Tuple[float, float, float]], np.ndarray]:
    a = 2.0 * np.pi * t
    breath = np.sin(a)
    pose = {
        "spine": (0.018 * breath, 0.020 * np.sin(a * 0.5), 0.010 * np.sin(a + 0.4)),
        "chest": (0.028 * breath, -0.014 * np.sin(a * 0.5), 0.0),
        "neck": (-0.020 * breath, 0.0, 0.0),
        "head": (0.030 * np.sin(a + 0.9), 0.075 * np.sin(a * 0.5 + 0.2), 0.035 * np.sin(a * 0.5)),
        "ear_L": (0.0, 0.0, 0.10 * np.sin(a * 2.0 + 0.3)),
        "ear_R": (0.0, 0.0, -0.10 * np.sin(a * 2.0 + 1.1)),
        "arm_L": (0.05 * np.sin(a + 0.6), 0.0, 0.045 * np.sin(a * 0.5)),
        "arm_R": (0.05 * np.sin(a + 0.9), 0.0, -0.045 * np.sin(a * 0.5)),
        "forearm_L": (-0.16 + 0.05 * np.sin(a), 0.0, 0.0),
        "forearm_R": (-0.16 + 0.05 * np.sin(a + 0.5), 0.0, 0.0),
        "tail1": (0.0, 0.16 * np.sin(a), 0.0),
        "tail2": (0.0, 0.22 * np.sin(a - 0.7), 0.0),
        "tail3": (0.10 * np.sin(a - 1.2), 0.28 * np.sin(a - 1.4), 0.0),
        "tail4": (0.12 * np.sin(a - 1.8), 0.32 * np.sin(a - 2.0), 0.0),
    }
    root_offset = np.array([0.0, 0.006 * (np.cos(a) - 1.0), 0.0])
    return pose, root_offset


def _pose_walk(t: float) -> Tuple[Dict[str, Tuple[float, float, float]], np.ndarray]:
    ph = 2.0 * np.pi * t
    swing = np.sin(ph)
    knee_l = max(0.0, np.sin(ph + 1.15))
    knee_r = max(0.0, np.sin(ph + 1.15 + np.pi))
    pose = {
        "spine": (0.05, 0.05 * swing, 0.06 * swing),
        "chest": (0.02, -0.10 * swing, 0.0),
        "neck": (-0.04, 0.0, 0.0),
        "head": (0.02, 0.05 * swing, -0.03 * swing),
        "thigh_L": (0.62 * swing, 0.0, 0.03),
        "thigh_R": (-0.62 * swing, 0.0, -0.03),
        "shin_L": (0.75 * knee_l, 0.0, 0.0),
        "shin_R": (0.75 * knee_r, 0.0, 0.0),
        "foot_L": (-0.32 * swing - 0.10, 0.0, 0.0),
        "foot_R": (0.32 * swing - 0.10, 0.0, 0.0),
        "arm_L": (-0.50 * swing, 0.0, 0.12),
        "arm_R": (0.50 * swing, 0.0, -0.12),
        "forearm_L": (-0.30 - 0.25 * max(0.0, swing), 0.0, 0.0),
        "forearm_R": (-0.30 - 0.25 * max(0.0, -swing), 0.0, 0.0),
        "ear_L": (0.0, 0.0, 0.16 * np.sin(2.0 * ph + 0.4)),
        "ear_R": (0.0, 0.0, -0.16 * np.sin(2.0 * ph + 1.2)),
        "tail1": (-0.12, 0.18 * np.sin(2.0 * ph), 0.0),
        "tail2": (-0.10, 0.24 * np.sin(2.0 * ph - 0.6), 0.0),
        "tail3": (0.12 * np.sin(2.0 * ph - 1.0), 0.30 * np.sin(2.0 * ph - 1.2), 0.0),
        "tail4": (0.14 * np.sin(2.0 * ph - 1.6), 0.34 * np.sin(2.0 * ph - 1.8), 0.0),
    }
    root_offset = np.array([0.014 * swing, 0.010 * (np.cos(2.0 * ph) - 1.0) - 0.006, 0.0])
    return pose, root_offset


def _pose_wave(t: float) -> Tuple[Dict[str, Tuple[float, float, float]], np.ndarray]:
    a = 2.0 * np.pi * t
    raise_amt = min(1.0, t / 0.25) * min(1.0, (1.0 - t) / 0.2)
    wave = np.sin(a * 3.0)
    pose = {
        "spine": (0.0, 0.05 * raise_amt, -0.05 * raise_amt),
        "chest": (0.0, 0.0, -0.10 * raise_amt),
        "head": (0.04 * raise_amt, 0.16 * raise_amt, 0.10 * raise_amt),
        "arm_R": (0.0, 0.0, -(0.20 + 1.85 * raise_amt)),
        "forearm_R": (0.0, 0.0, -(0.10 + 0.55 * raise_amt + 0.35 * wave * raise_amt)),
        "hand_R": (0.0, 0.0, 0.25 * wave * raise_amt),
        "arm_L": (0.0, 0.0, 0.10 * raise_amt),
        "forearm_L": (-0.20, 0.0, 0.0),
        "ear_L": (0.0, 0.0, 0.24 * raise_amt * (0.6 + 0.4 * wave)),
        "ear_R": (0.0, 0.0, -0.24 * raise_amt * (0.6 - 0.4 * wave)),
        "tail1": (0.0, 0.25 * np.sin(a * 2.0), 0.0),
        "tail2": (0.0, 0.32 * np.sin(a * 2.0 - 0.6), 0.0),
        "tail3": (0.0, 0.38 * np.sin(a * 2.0 - 1.2), 0.0),
        "tail4": (0.0, 0.42 * np.sin(a * 2.0 - 1.8), 0.0),
    }
    root_offset = np.array([0.0, 0.008 * np.sin(a * 2.0), 0.0])
    return pose, root_offset


def _pose_enter(t: float) -> Tuple[Dict[str, Tuple[float, float, float]], np.ndarray]:
    """Ducking / leaning through a doorway while pushing the door open."""
    a = 2.0 * np.pi * t
    push = np.sin(np.pi * min(1.0, max(0.0, (t - 0.05) / 0.55)))  # 0 -> 1 -> 0 over the push
    step = np.sin(a)
    pose = {
        "spine": (0.16 * push, 0.0, 0.0),
        "chest": (0.12 * push, -0.10 * push, 0.0),
        "neck": (-0.20 * push, 0.0, 0.0),
        "head": (-0.16 * push, 0.12 * push, 0.0),
        "arm_R": (-1.35 * push, 0.0, -0.30 * push),
        "forearm_R": (-0.35 * push - 0.20, 0.0, 0.0),
        "hand_R": (0.0, 0.0, 0.20 * push),
        "arm_L": (0.35 * push, 0.0, 0.18 * push),
        "forearm_L": (-0.45 * push - 0.20, 0.0, 0.0),
        "thigh_L": (0.55 * push + 0.20 * step, 0.0, 0.0),
        "thigh_R": (-0.35 * push - 0.20 * step, 0.0, 0.0),
        "shin_L": (0.45 * push, 0.0, 0.0),
        "shin_R": (0.50 * push, 0.0, 0.0),
        "foot_L": (-0.25 * push, 0.0, 0.0),
        "foot_R": (-0.20 * push, 0.0, 0.0),
        "ear_L": (0.0, 0.0, 0.18 * push),
        "ear_R": (0.0, 0.0, -0.18 * push),
        "tail1": (-0.25 * push, 0.10 * np.sin(a * 2.0), 0.0),
        "tail2": (-0.20 * push, 0.16 * np.sin(a * 2.0 - 0.6), 0.0),
        "tail3": (0.0, 0.22 * np.sin(a * 2.0 - 1.2), 0.0),
        "tail4": (0.0, 0.26 * np.sin(a * 2.0 - 1.8), 0.0),
    }
    root_offset = np.array([0.0, -0.030 * push, 0.0])
    return pose, root_offset


CLIP_DEFS = (
    ("idle", _pose_idle, 3.2, 30),
    ("walk", _pose_walk, 0.95, 30),
    ("wave", _pose_wave, 2.2, 30),
    ("enter", _pose_enter, 1.8, 30),
)


def bake_clips(bones: List[Bone]) -> List[Clip]:
    index = {b.name: i for i, b in enumerate(bones)}
    clips: List[Clip] = []
    for name, fn, duration, fps in CLIP_DEFS:
        frames = int(round(duration * fps)) + 1
        times = np.linspace(0.0, duration, frames, dtype=np.float32)
        rots = np.zeros((frames, len(bones), 4), dtype=np.float32)
        trans = np.zeros((frames, len(bones), 3), dtype=np.float32)
        for fi, time in enumerate(times):
            t = float((time / duration) % 1.0)
            # loop-friendly: sample phase so that the last frame equals the first
            pose, root_off = fn(t if fi < frames - 1 else 0.0)
            for bi, bone in enumerate(bones):
                rx, ry, rz = pose.get(bone.name, (0.0, 0.0, 0.0))
                rots[fi, bi] = quat_from_euler(rx, ry, rz)
                if bone.parent is None:
                    head = np.asarray(bone.head, float)
                    trans[fi, bi] = head + root_off
                else:
                    trans[fi, bi] = np.asarray(bone.head, float) - np.asarray(bones[bone.parent].head, float)
        clips.append(Clip(name=name, times=times, rots=rots, trans=trans))
        assert index["root"] == 0
    return clips


# --------------------------------------------------------------------------
# skinning helpers
# --------------------------------------------------------------------------
def compute_weights(
    verts: np.ndarray,
    prims: Sequence[Prim],
    bones: List[Bone],
    sigma: float = 0.030,
    max_influences: int = 4,
) -> Tuple[np.ndarray, np.ndarray]:
    bone_index = {b.name: i for i, b in enumerate(bones)}
    W = np.zeros((len(verts), len(bones)))
    for prim in prims:
        d = prim.fn(verts)
        infl = np.exp(-(np.maximum(d, 0.0) / sigma) ** 2)
        W[:, bone_index[prim.bone]] += infl
    # fall back for stray vertices: nearest bone head
    empty = W.sum(axis=1) <= 1e-9
    if empty.any():
        heads = np.array([b.head for b in bones])
        dist = np.linalg.norm(verts[empty][:, None, :] - heads[None, :, :], axis=2)
        W[empty, np.argmin(dist, axis=1)] = 1.0
    W /= W.sum(axis=1, keepdims=True)
    return W, bone_index


def smooth_weights(W: np.ndarray, faces: np.ndarray, iterations: int = 3) -> np.ndarray:
    n = W.shape[0]
    e0 = np.concatenate([faces[:, 0], faces[:, 1], faces[:, 2]])
    e1 = np.concatenate([faces[:, 1], faces[:, 2], faces[:, 0]])
    deg = np.bincount(e0, minlength=n).astype(np.float64)
    deg[deg == 0] = 1.0
    for _ in range(iterations):
        acc = np.zeros_like(W)
        np.add.at(acc, e0, W[e1])
        np.add.at(acc, e1, W[e0])
        acc /= deg[:, None]
        W = 0.35 * W + 0.65 * acc
        W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-9)
    return W


def top_influences(W: np.ndarray, max_influences: int = 4) -> Tuple[np.ndarray, np.ndarray]:
    order = np.argsort(-W, axis=1)[:, :max_influences]
    joints = np.zeros((W.shape[0], 4), dtype=np.uint8)
    weights = np.zeros((W.shape[0], 4), dtype=np.float32)
    for k in range(4):
        if k < max_influences:
            joints[:, k] = order[:, k]
            weights[:, k] = np.take_along_axis(W, order[:, k : k + 1], axis=1)[:, 0]
        else:
            joints[:, k] = order[:, 0]
    weights /= np.maximum(weights.sum(axis=1, keepdims=True), 1e-9)
    return joints, weights


def skin_mesh(verts, joints, weights, bones, poses_world) -> np.ndarray:
    """CPU skinning, used for the offline pose previews."""
    heads = np.array([b.head for b in bones], dtype=np.float64)
    out = np.zeros_like(verts)
    for k in range(joints.shape[1]):
        for bi in range(len(bones)):
            sel = joints[:, k] == bi
            if not sel.any():
                continue
            w = weights[sel, k][:, None]
            out[sel] += w * (verts[sel] @ poses_world[bi][:3, :3].T + poses_world[bi][:3, 3] - heads[bi] @ poses_world[bi][:3, :3].T)
    return out


def bone_world_matrices(bones, pose_rots: Dict[str, Sequence[float]]) -> List[np.ndarray]:
    """Forward-kinematics for previewing a baked pose."""
    mats: List[np.ndarray] = []
    for bone in bones:
        rx, ry, rz = pose_rots.get(bone.name, (0.0, 0.0, 0.0))
        R = _euler_matrix(rx, ry, rz)
        local = np.eye(4)
        local[:3, :3] = R
        if bone.parent is None:
            local[:3, 3] = bone.head
            mats.append(local)
        else:
            local[:3, 3] = np.asarray(bone.head, float) - np.asarray(bones[bone.parent].head, float)
            mats.append(mats[bone.parent] @ local)
    return mats


def _euler_matrix(rx: float, ry: float, rz: float) -> np.ndarray:
    q = quat_from_euler(rx, ry, rz)
    return quat_to_matrix(q)


def quat_to_matrix(q: np.ndarray) -> np.ndarray:
    x, y, z, w = q
    n = x * x + y * y + z * z + w * w
    if n < 1e-12:
        return np.eye(3)
    s = 2.0 / n
    return np.array(
        [
            [1 - s * (y * y + z * z), s * (x * y - z * w), s * (x * z + y * w)],
            [s * (x * y + z * w), 1 - s * (x * x + z * z), s * (y * z - x * w)],
            [s * (x * z - y * w), s * (y * z + x * w), 1 - s * (x * x + y * y)],
        ]
    )


# --------------------------------------------------------------------------
# colouring
# --------------------------------------------------------------------------
REGION_COLORS = {
    "skin": SKIN,
    "nose": SKIN,
    "eye": EYE_WHITE,
    "ear": SKIN,
    "horn": HORN,
    "hair": MOSS,
    "tunic": TUNIC,
    "leaf": LEAF,
    "gem": GEM,
}


def sstep(edge0: float, edge1: float, x) -> np.ndarray:
    """Smooth 0..1 ramp (works with edge0 > edge1 for a falling ramp)."""
    t = np.clip((np.asarray(x, dtype=np.float64) - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def paint(verts: np.ndarray, faces: np.ndarray, prims: Sequence[Prim]) -> np.ndarray:
    """Paint the creature with soft, anti-aliased vertex colours.

    Hard per-vertex region masks produced visibly jagged edges (the eye whites
    and the hairline looked torn). Every boundary here is therefore blended with
    a smoothstep / gaussian falloff spanning a few millimetres, and region
    colours themselves are mixed by the signed-distance field, which gives the
    painted look of a hand-airbrushed model instead of a voxel collage.
    """
    dists = np.stack([prim.fn(verts) for prim in prims], axis=1)
    palette = np.stack([pal(REGION_COLORS[p.region]) for p in prims])

    # region blending: near-equal SDF distance -> soft colour transition
    sigma = 0.0085
    w = np.exp(-((dists / sigma) ** 2))
    w /= np.maximum(w.sum(axis=1, keepdims=True), 1e-12)
    col = w @ palette

    v = verts
    skin = pal(SKIN)
    skin_deep = pal(SKIN_DEEP)

    def blend(mask, target):
        a = np.clip(mask, 0.0, 1.0)[:, None]
        col[:] = col * (1.0 - a) + np.asarray(target, dtype=np.float64) * a

    # ---- body shading gradient ------------------------------------------
    grad = np.clip((0.56 - v[:, 1]) / 0.56, 0.0, 1.0) * 0.16
    col[:] = col * (1.0 - grad[:, None]) + skin_deep * grad[:, None]

    # ---- eyes: sclera / iris / rim / pupil / catch-lights ---------------
    for sx in (-1.0, 1.0):
        c = np.array([sx * EYE_C, EYE_Y, EYE_Z])
        d = v - c
        r_ball = np.linalg.norm(d, axis=1)
        radial = np.hypot(d[:, 0], d[:, 1])
        ball = sstep(EYE_R + 0.0065, EYE_R - 0.0010, r_ball)
        front = sstep(-0.010, 0.002, d[:, 2]) * ball

        blend(front, pal(EYE_WHITE))
        # upper lid shadow, only on the very top of the eyeball
        lid = front * sstep(0.0300, 0.0430, d[:, 1]) * 0.45
        blend(lid, skin_deep)
        blend(front * sstep(0.0312, 0.0274, radial), pal(IRIS))
        band = front * (sstep(0.0352, 0.0312, radial) * sstep(0.0260, 0.0286, radial))
        blend(band, pal(IRIS_RIM))
        blend(front * sstep(0.0214, 0.0176, radial), pal(PUPIL))
        # main catch-light (upper outer) + small secondary glint
        gx = d[:, 0] - sx * 0.0115
        gy = d[:, 1] - 0.0150
        blend(front * np.exp(-((np.hypot(gx, gy) / 0.0092) ** 2)), pal(GLINT))
        gx2 = d[:, 0] + sx * 0.0135
        gy2 = d[:, 1] + 0.0105
        blend(front * np.exp(-((np.hypot(gx2, gy2) / 0.0052) ** 2)) * 0.8, pal(GLINT))

    # ---- mossy eyebrows --------------------------------------------------
    for sx in (-1.0, 1.0):
        ex = (v[:, 0] - sx * 0.0790) / 0.0480
        ey = (v[:, 1] - 0.7900 - 0.11 * (v[:, 0] - sx * 0.0790)) / 0.0135
        brow = sstep(1.0, 0.55, ex * ex + ey * ey) * sstep(0.070, 0.095, v[:, 2])
        blend(brow * 0.92, pal(MOSS_DARK))

    # ---- smile -----------------------------------------------------------
    mx = v[:, 0]
    my = v[:, 1] - (MOUTH_Y + 0.014 * (mx / 0.030) ** 2)
    mouth = (
        sstep(0.0092, 0.0034, np.abs(my))
        * sstep(0.0345, 0.0250, np.abs(mx))
        * sstep(0.095, 0.120, v[:, 2])
    )
    blend(mouth * 0.95, pal(MOUTH))
    # tiny lower lip highlight
    lipy = v[:, 1] - (MOUTH_Y - 0.0072 + 0.010 * (mx / 0.030) ** 2)
    lip = (
        sstep(0.0055, 0.0015, np.abs(lipy))
        * sstep(0.0280, 0.0180, np.abs(mx))
        * sstep(0.095, 0.115, v[:, 2])
    )
    blend(lip * 0.5, pal(EAR_INNER))

    # ---- blush -----------------------------------------------------------
    for sx in (-1.0, 1.0):
        dx = (v[:, 0] - sx * 0.1030) / 0.0330
        dy = (v[:, 1] - 0.6560) / 0.0225
        blush = sstep(1.0, 0.15, dx * dx + dy * dy) * sstep(0.060, 0.085, v[:, 2])
        blend(blush * 0.55, pal(BLUSH))

    # ---- inner ear warmth ------------------------------------------------
    ear_warm = sstep(0.150, 0.185, np.abs(v[:, 0])) * sstep(-0.010, 0.030, v[:, 2])
    ear_warm *= sstep(0.86, 0.74, v[:, 1])
    blend(ear_warm * 0.55, pal(EAR_INNER))

    # ---- horn tips darken ------------------------------------------------
    blend(sstep(0.880, 0.945, v[:, 1]) * 0.75, pal(HORN_TIP))

    # ---- hair depth ------------------------------------------------------
    blend(sstep(0.815, 0.760, v[:, 1]) * 0.35, pal(MOSS_DARK))

    # ---- belt band, buckle and tunic hem ---------------------------------
    belt = sstep(0.4200, 0.4270, v[:, 1]) * sstep(0.4530, 0.4460, v[:, 1])
    blend(belt * 0.95, pal(BELT))
    buckle = belt * sstep(0.0300, 0.0230, np.abs(v[:, 0])) * sstep(0.080, 0.095, v[:, 2])
    blend(buckle * 0.95, pal(GEM) * np.array([1.0, 0.86, 0.30]))
    hem = sstep(0.3480, 0.3320, v[:, 1])
    blend(hem * 0.7, pal(TUNIC_DARK))

    # ---- soft cavity occlusion on the blended surface --------------------
    cavity = np.maximum(0.0, dists.min(axis=1))
    ao = np.clip(1.0 - 4.2 * cavity, 0.66, 1.0)[:, None]
    col = col * ao

    # ---- one light smoothing pass over the mesh so no edge flickers ------
    n = len(v)
    e0 = np.concatenate([faces[:, 0], faces[:, 1], faces[:, 2]])
    e1 = np.concatenate([faces[:, 1], faces[:, 2], faces[:, 0]])
    deg = np.bincount(e0, minlength=n).astype(np.float64)
    deg[deg == 0] = 1.0
    acc = np.zeros_like(col)
    np.add.at(acc, e0, col[e1])
    np.add.at(acc, e1, col[e0])
    acc /= deg[:, None]
    col = 0.78 * col + 0.22 * acc
    return np.clip(col, 0.0, 1.0)


# --------------------------------------------------------------------------
# mesh build
# --------------------------------------------------------------------------
def build_mesh(voxel: float = 0.0055, smooth_iters: int = 4) -> Tuple[np.ndarray, np.ndarray]:
    prims = build_primitives()
    lo = np.array([-0.40, -0.03, -0.32])
    hi = np.array([0.40, 0.98, 0.28])
    shape = tuple(int(np.ceil((hi[i] - lo[i]) / voxel)) + 1 for i in range(3))
    xs = lo[0] + np.arange(shape[0]) * voxel
    ys = lo[1] + np.arange(shape[1]) * voxel
    zs = lo[2] + np.arange(shape[2]) * voxel
    print(f"[myth] grid {shape[0]}x{shape[1]}x{shape[2]} voxel={voxel} ({np.prod(shape)/1e6:.2f}M samples)")

    volume = np.empty(shape, dtype=np.float32)
    for zi, z in enumerate(zs):
        plane = np.stack(np.meshgrid(xs, ys, indexing="ij"), axis=-1)
        pts = np.concatenate([plane, np.full((shape[0], shape[1], 1), z)], axis=2).reshape(-1, 3)
        volume[:, :, zi] = field(pts, prims).reshape(shape[0], shape[1])

    verts, faces, _normals, _values = measure.marching_cubes(volume, level=0.0, spacing=(voxel, voxel, voxel))
    verts = verts + lo
    print(f"[myth] marching cubes -> {len(verts)} verts / {len(faces)} tris")

    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    mesh.merge_vertices()
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    # keep the biggest shell only (stray blobs from tight blends)
    parts = mesh.split(only_watertight=False)
    if len(parts) > 1:
        parts.sort(key=lambda m: len(m.faces), reverse=True)
        print(f"[myth] dropping {len(parts) - 1} stray shell(s)")
        mesh = parts[0]
    trimesh.smoothing.filter_laplacian(mesh, lamb=0.55, iterations=smooth_iters)
    trimesh.smoothing.filter_humphrey(mesh, alpha=0.1, beta=0.5, iterations=6)
    mesh.fix_normals()
    mesh.remove_unreferenced_vertices()
    return np.asarray(mesh.vertices, dtype=np.float64), np.asarray(mesh.faces, dtype=np.int64)


def _render_grid(panels, out_path: Path, cols: int = 3, size: int = 460) -> None:
    from PIL import Image

    rows = int(np.ceil(len(panels) / cols))
    canvas = np.ones((rows * size, cols * size, 3), dtype=np.float64)
    for i, panel in enumerate(panels):
        r, c = divmod(i, cols)
        canvas[r * size : (r + 1) * size, c * size : (c + 1) * size] = panel
    Image.fromarray((np.clip(canvas, 0, 1) ** (1 / 1.1) * 255).astype(np.uint8)).save(out_path)


def render_pose(
    verts: np.ndarray,
    faces: np.ndarray,
    face_colors: np.ndarray,
    size: int,
    azimuth: float,
    elevation: float,
    frame_size: float,
    target: Sequence[float],
):
    from render_preview import _background, _camera, _rasterize

    sx, sy, sz, _ = _camera(verts, azimuth, elevation, np.asarray(target, float), frame_size, size)
    img, cov = _rasterize(sx, sy, sz, faces, face_colors, size)
    out = _background(size)
    out[cov] = img[cov]
    return out


def preview(voxel: float = 0.0075, smooth_iters: int = 3) -> Path:
    """Build the mesh in memory and render a pose sheet for eyeballing."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prims = build_primitives()
    verts, faces = build_mesh(voxel=voxel, smooth_iters=smooth_iters)
    verts[:, 1] -= verts[:, 1].min()
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.fix_normals()
    colors = paint(verts, faces, prims)
    bones = build_bones()
    W, _ = compute_weights(verts, prims, bones)
    W = smooth_weights(W, faces, iterations=3)
    joints, weights = top_influences(W, 4)

    face_colors = colors[faces].mean(axis=1)
    panels = []
    panels.append(render_pose(verts, faces, face_colors, 460, 0, 6, 1.10, (0, 0.50, 0)))
    panels.append(render_pose(verts, faces, face_colors, 460, 38, 10, 1.10, (0, 0.50, 0)))
    panels.append(render_pose(verts, faces, face_colors, 460, 168, 8, 1.10, (0, 0.50, 0)))
    # close-up on the face
    panels.append(render_pose(verts, faces, face_colors, 460, 0, 2, 0.42, (0, 0.74, 0.02)))
    panels.append(render_pose(verts, faces, face_colors, 460, 42, 12, 0.44, (0.02, 0.74, 0.02)))
    # posed frames
    for clip_name, phase, az in (("walk", 0.28, 28), ("wave", 0.5, 10), ("enter", 0.22, 55)):
        fn = dict((n, f) for n, f, _d, _fps in CLIP_DEFS)[clip_name]
        pose, root_off = fn(phase)
        mats = bone_world_matrices(bones, pose)
        head = np.asarray(bones[0].head, float)
        mats[0][:3, 3] += root_off
        posed = skin_mesh(verts, joints, weights, bones, mats)
        panels.append(render_pose(posed, faces, face_colors, 460, az, 8, 1.15, (0, 0.50, 0)))

    out = OUT_DIR / "preview.png"
    _render_grid(panels, out, cols=3)
    print(f"[preview] {out}")
    return out


def build(out_path: Path | None = None, voxel: float = 0.0055, smooth_iters: int = 4) -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prims = build_primitives()
    verts, faces = build_mesh(voxel=voxel, smooth_iters=smooth_iters)

    # ground the character exactly at y = 0
    verts[:, 1] -= verts[:, 1].min()
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.fix_normals()
    normals = np.asarray(mesh.vertex_normals, dtype=np.float64)

    colors = paint(verts, faces, prims)
    bones = build_bones()
    W, _ = compute_weights(verts, prims, bones)
    W = smooth_weights(W, faces, iterations=3)
    joints, weights = top_influences(W, 4)
    clips = bake_clips(bones)

    height = float(verts[:, 1].max())
    print(
        f"[myth] {len(verts)} verts / {len(faces)} tris | height {height:.3f} m | "
        f"bones {len(bones)} | clips {[c.name for c in clips]}"
    )

    out_path = out_path or (OUT_DIR / "myth_npc.glb")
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
        name="BunianKecil",
        roughness=0.86,
        emissive=(0.02, 0.03, 0.025),
    )
    stats["height"] = height
    stats["validation"] = count_glb_parts(Path(out_path))
    print(f"[export] {stats}")
    return stats


def main() -> None:
    fast = "--fast" in sys.argv
    build(voxel=0.011 if fast else 0.0055, smooth_iters=3 if fast else 4)


if __name__ == "__main__":
    main()
