"""Roblox-style blocky NPC built from measured reference proportions.

The reference screenshot (93x167 px) was colour-segmented:

    part            px height   % of character height
    head + hair        53            35.3 %
    torso              43            28.7 %
    legs + shoes       45            30.0 %

    head width         58 px = 38.7 % of height  (as wide as the torso)
    torso + arms       77 px = 51.3 % of height

The previous human NPC had a head only 9.7 % of its height, i.e. **3.6x too
small** for this art style - that is why it read as a "realistic" character and
not as the blocky avatar in the reference.

This generator therefore builds measured, bevel-edged blocks (not spheres):
every part is its own rounded box, rigidly bound to a single bone (exactly how
Roblox characters deform), and the face is painted on the head's front face.

    python3 tools/asset-foundry/models/roblox_npc.py            # build GLB
    python3 tools/asset-foundry/models/roblox_npc.py --preview  # pose sheet
    python3 tools/asset-foundry/models/roblox_npc.py --check    # extreme poses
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
sys.path.insert(0, str(ROOT / "tools" / "asset-foundry" / "models"))

from gltf_skin import Bone, Clip, count_glb_parts, write_skinned_glb  # noqa: E402
from myth_npc import (  # noqa: E402
    pal,
    quat_from_euler,
    render_pose,
    sstep,
    _render_grid,
)

OUT_DIR = ROOT / "tools" / "asset-foundry" / "out" / "roblox_npc"

# --------------------------------------------------------------------------
# palette (sRGB, as seen in the reference)
# --------------------------------------------------------------------------
SKIN = (0.93, 0.80, 0.28)          # yellow head / hands
SKIN_SHADE = (0.78, 0.62, 0.16)
HAIR = (0.74, 0.28, 0.14)          # red hair block
SHIRT = (0.34, 0.78, 0.42)         # green torso
SHIRT_SHADE = (0.20, 0.62, 0.28)
ARM = (0.34, 0.78, 0.42)           # sleeves match the shirt
TROUSERS = (0.55, 0.66, 0.64)      # dark teal shorts/trousers
TROUSERS_SHADE = (0.42, 0.54, 0.52)
SHOE = (0.80, 0.81, 0.84)          # light grey trainers
SHOE_SOLE = (0.60, 0.62, 0.66)
EYE_WHITE = (0.97, 0.97, 0.97)
EYE_DARK = (0.05, 0.05, 0.06)

# --------------------------------------------------------------------------
# measured proportions (metres) - fractions taken from the reference image
# --------------------------------------------------------------------------
HEIGHT = 1.75
SHOE_H = 0.15
LEG_H = 0.42
TORSO_H = 0.51
HEAD_H = 0.58

SHOE_TOP = SHOE_H                       # 0.13
LEG_TOP = SHOE_TOP + LEG_H              # 0.55
TORSO_TOP = LEG_TOP + TORSO_H           # 1.06
HEAD_TOP = TORSO_TOP + HEAD_H           # 1.64

TORSO_W, TORSO_D = 0.560, 0.300
ARM_W, ARM_D = 0.210, 0.260
LEG_W, LEG_D = 0.235, 0.280
SHOE_W, SHOE_D, SHOE_LEN = 0.220, 0.150, 0.395
HEAD_W, HEAD_D = 0.600, 0.550
HAIR_H = 0.110

ARM_X = TORSO_W / 2 + ARM_W / 2         # 0.375
LEG_X = 0.1225
BEVEL = 0.012

# uniform scale so the finished avatar stands exactly HEIGHT tall
_TOP_BEFORE = HEAD_TOP - HAIR_H * 0.35 + HAIR_H / 2 + BEVEL
K = HEIGHT / _TOP_BEFORE


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------
def sd_round_box(p: np.ndarray, center: Sequence[float], half: Sequence[float], r: float) -> np.ndarray:
    q = np.abs(p - np.asarray(center, float)) - (np.asarray(half, float) - r)
    outside = np.linalg.norm(np.maximum(q, 0.0), axis=1)
    inside = np.minimum(np.max(q, axis=1), 0.0)
    return outside + inside - r


def disc_mesh(center, rx: float, ry: float, depth: float, segments: int = 28):
    """Elliptical prism facing +z - used for the round eyes/pupils."""
    c = np.asarray(center, float)
    th = np.linspace(0.0, 2.0 * np.pi, segments, endpoint=False)
    ring = np.stack([rx * np.cos(th), ry * np.sin(th)], axis=1)
    verts: List[List[float]] = []
    faces: List[List[int]] = []
    zf = c[2] + depth / 2
    zb = c[2] - depth / 2
    for pt in ring:                      # 0..segments-1 front ring
        verts.append([c[0] + pt[0], c[1] + pt[1], zf])
    for pt in ring:                      # segments..2*segments-1 back ring
        verts.append([c[0] + pt[0], c[1] + pt[1], zb])
    cfi = len(verts)
    verts.append([c[0], c[1], zf])
    cbi = len(verts)
    verts.append([c[0], c[1], zb])
    for i in range(segments):
        j = (i + 1) % segments
        faces.append([cfi, i, j])
        faces.append([cbi, segments + j, segments + i])
        faces.append([i, segments + i, segments + j])
        faces.append([i, segments + j, j])
    return np.asarray(verts, np.float64), np.asarray(faces, np.int64)


def box_mesh(center, half, voxel=0.0, r=0.0):
    """A real box: 24 vertices (flat per-face) and 12 triangles.

    Roblox blocks are hard-edged by design, and building them explicitly keeps
    the whole avatar under a few thousand triangles instead of the 400k that
    marching cubes produced - while the face stays perfectly crisp because the
    eyes/mouth are geometry, not painted on a coarse surface.
    """
    c = np.asarray(center, float)
    h = np.asarray(half, float)
    verts: List[List[float]] = []
    faces: List[List[int]] = []
    for axis in range(3):
        for sign in (-1.0, 1.0):
            n = np.zeros(3)
            n[axis] = sign
            u = np.zeros(3)
            v = np.zeros(3)
            u[(axis + 1) % 3] = 1.0
            v[(axis + 2) % 3] = 1.0
            base = len(verts)
            for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = c + n * h + u * (du * h[(axis + 1) % 3]) + v * (dv * h[(axis + 2) % 3])
                verts.append(p.tolist())
            if sign > 0:
                faces += [[base, base + 1, base + 2], [base, base + 2, base + 3]]
            else:
                faces += [[base, base + 2, base + 1], [base, base + 3, base + 2]]
    return np.asarray(verts, np.float64), np.asarray(faces, np.int64)


# --------------------------------------------------------------------------
# parts
# --------------------------------------------------------------------------
@dataclass
class Part:
    name: str
    center: Tuple[float, float, float]
    half: Tuple[float, float, float]
    bone: str
    color: Tuple[float, float, float]
    paint: Callable[[np.ndarray], np.ndarray] | None = None
    shape: str = "box"          # "box" | "disc"


def face_parts(head_front: float, cy: float) -> List["Part"]:
    """Eyes, pupils, brows and mouth as thin blocks just in front of the face."""
    bits: List[Part] = []
    z = head_front
    for sx in (-1.0, 1.0):
        bits.append(Part("eye", (sx * 0.128, cy, z + 0.004), (0.052, 0.045, 0.007), "head", EYE_WHITE, None, "disc"))
        bits.append(Part("pupil", (sx * 0.128, cy - 0.004, z + 0.012), (0.022, 0.023, 0.005), "head", EYE_DARK, None, "disc"))
        bits.append(Part("brow", (sx * 0.128, cy + 0.062, z + 0.003), (0.036, 0.009, 0.006), "head", EYE_DARK))
    bits.append(Part("mouth", (0.0, cy - 0.128, z + 0.003), (0.038, 0.008, 0.006), "head", EYE_DARK))
    return bits


def build_parts() -> List[Part]:
    parts: List[Part] = []

    # torso
    parts.append(
        Part("torso", (0.0, (LEG_TOP + TORSO_TOP) / 2, 0.0), (TORSO_W / 2, TORSO_H / 2, TORSO_D / 2), "torso", SHIRT)
    )
    # head + hair
    head_c = (0.0, TORSO_TOP + HEAD_H / 2, 0.0)
    head_front = HEAD_D / 2
    parts.append(Part("head", head_c, (HEAD_W / 2, HEAD_H / 2, HEAD_D / 2), "head", SKIN))
    parts.extend(face_parts(head_front, TORSO_TOP + HEAD_H * 0.56))
    parts.append(
        Part(
            "hair",
            (0.0, HEAD_TOP - HAIR_H * 0.35, 0.0),
            (HEAD_W / 2 + 0.006, HAIR_H / 2, HEAD_D / 2 + 0.006),
            "head",
            HAIR,
        )
    )
    # arms (upper + lower as one block, Roblox style)
    for sx, bone in ((1.0, "arm_L"), (-1.0, "arm_R")):
        parts.append(
            Part(
                f"arm_{bone[-1]}",
                (sx * ARM_X, (LEG_TOP + TORSO_TOP) / 2 + 0.005, 0.0),
                (ARM_W / 2, TORSO_H / 2 + 0.035, ARM_D / 2),
                bone,
                ARM,
            )
        )
    # legs
    for sx, bone in ((1.0, "leg_L"), (-1.0, "leg_R")):
        parts.append(
            Part(
                f"leg_{bone[-1]}",
                (sx * LEG_X, (SHOE_TOP + LEG_TOP) / 2, 0.0),
                (LEG_W / 2, LEG_H / 2, LEG_D / 2),
                bone,
                TROUSERS,
            )
        )
        # shoe: longer than the leg, sticking forward
        parts.append(
            Part(
                f"shoe_{bone[-1]}",
                (sx * LEG_X, SHOE_H / 2 + 0.005, (SHOE_LEN - LEG_D) / 2 * 0.6),
                (SHOE_W / 2, SHOE_H / 2, SHOE_LEN / 2),
                bone,
                SHOE,
            )
        )
    return parts


def build_bones() -> List[Bone]:
    B: List[Bone] = []

    def add(name, head, parent=None):
        B.append(Bone(name=name, head=tuple(float(v) * K for v in head), parent=parent))
        return len(B) - 1

    root = add("root", (0.0, LEG_TOP, 0.0))
    torso = add("torso", (0.0, LEG_TOP, 0.0), root)
    add("head", (0.0, TORSO_TOP, 0.0), torso)
    add("arm_L", (ARM_X, TORSO_TOP - 0.02, 0.0), torso)
    add("arm_R", (-ARM_X, TORSO_TOP - 0.02, 0.0), torso)
    add("leg_L", (LEG_X, LEG_TOP, 0.0), root)
    add("leg_R", (-LEG_X, LEG_TOP, 0.0), root)
    return B


# --------------------------------------------------------------------------
# animation (blocky, 30 fps)
# --------------------------------------------------------------------------
def _idle(t: float):
    ph = t * 6.283185307179586
    bob = 0.012 * np.sin(ph)
    return (
        {
            "arm_L": (0.05 * np.sin(ph), 0.0, 0.06),
            "arm_R": (-0.05 * np.sin(ph), 0.0, -0.06),
            "torso": (0.02 * np.sin(ph), 0.0, 0.0),
            "head": (0.02 * np.sin(ph + 0.7), 0.05 * np.sin(ph * 0.5), 0.0),
        },
        np.array([0.0, bob, 0.0]),
    )


def _walk(t: float):
    ph = t * 6.283185307179586
    swing = 0.62 * np.sin(ph)
    return (
        {
            "leg_L": (swing, 0.0, 0.0),
            "leg_R": (-swing, 0.0, 0.0),
            "arm_L": (-swing * 0.85, 0.0, 0.06),
            "arm_R": (swing * 0.85, 0.0, -0.06),
            "torso": (0.04, 0.10 * np.sin(ph * 2), 0.0),
            "head": (0.0, -0.06 * np.sin(ph * 2), 0.0),
        },
        np.array([0.0, 0.030 * abs(np.cos(ph)) - 0.015, 0.0]),
    )


def _wave(t: float):
    ph = t * 6.283185307179586
    return (
        {
            "arm_R": (0.0, 0.0, -2.35 + 0.28 * np.sin(ph * 2)),
            "arm_L": (0.0, 0.0, 0.10),
            "torso": (0.0, 0.10, 0.0),
            "head": (0.0, -0.14, 0.06),
        },
        np.array([0.0, 0.006 * np.sin(ph * 2), 0.0]),
    )


def _enter(t: float):
    ph = t * 6.283185307179586
    swing = 0.55 * np.sin(ph)
    return (
        {
            "leg_L": (swing, 0.0, 0.0),
            "leg_R": (-swing, 0.0, 0.0),
            "arm_L": (-swing * 0.7, 0.0, 0.10),
            "arm_R": (swing * 0.7, 0.0, -0.10),
            "torso": (0.06, 0.0, 0.0),
            "head": (0.05, 0.0, 0.0),
        },
        np.array([0.0, 0.02 * abs(np.cos(ph)), 0.0]),
    )


CLIP_DEFS = [
    ("idle", _idle, 2.6, 30),
    ("walk", _walk, 0.95, 30),
    ("wave", _wave, 2.0, 30),
    ("enter", _enter, 1.6, 30),
]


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
# assembly
# --------------------------------------------------------------------------
def build_mesh(voxel: float = 0.006):
    parts = build_parts()
    bones = build_bones()
    bone_index = {b.name: i for i, b in enumerate(bones)}
    all_v, all_f, all_c, all_j = [], [], [], []
    off = 0
    for part in parts:
        if part.shape == "disc":
            v, f = disc_mesh(part.center, part.half[0], part.half[1], part.half[2] * 2.0)
        else:
            v, f = box_mesh(part.center, part.half, voxel=voxel)
        c = part.paint(v) if part.paint else np.tile(np.asarray(pal(part.color)), (len(v), 1))
        all_v.append(v)
        all_f.append(f + off)
        all_c.append(c)
        all_j.append(np.full(len(v), bone_index[part.bone], dtype=np.int64))
        off += len(v)
        print(f"[roblox] {part.name:10s} {len(v):6d} v  {len(f):6d} tri  bone={part.bone}")
    for arr in all_v:
        arr *= K
    return (
        np.vstack(all_v),
        np.vstack(all_f),
        np.vstack(all_c),
        np.concatenate(all_j),
        bones,
    )


def build(out_path: Path | None = None, voxel: float = 0.006) -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    verts, faces, colors, joint_ids, bones = build_mesh(voxel=voxel)
    verts[:, 1] -= verts[:, 1].min()
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.fix_normals()
    normals = np.asarray(mesh.vertex_normals, np.float64)

    # rigid skinning: every vertex belongs 100% to its part's bone
    joints = np.zeros((len(verts), 4), dtype=np.int64)
    weights = np.zeros((len(verts), 4), dtype=np.float64)
    joints[:, 0] = joint_ids
    weights[:, 0] = 1.0

    clips = bake_clips(bones)
    out_path = out_path or (OUT_DIR / "roblox_npc.glb")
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
        name="RobloxNPC",
        roughness=0.86,
        emissive=(0.02, 0.02, 0.02),
    )
    height = float(verts[:, 1].max())
    stats["height"] = height
    stats["validation"] = count_glb_parts(Path(out_path))
    print(f"[roblox] {len(verts)} verts / {len(faces)} tris | height {height:.3f} m | bones {len(bones)}")
    print(f"[roblox] proportions: head {HEAD_H / HEIGHT:.1%} torso {TORSO_H / HEIGHT:.1%} "
          f"legs {LEG_H / HEIGHT:.1%} | head width {HEAD_W / HEIGHT:.1%} of height")
    print(f"[export] {stats}")
    return stats


def preview(voxel: float = 0.006) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    verts, faces, colors, joint_ids, bones = build_mesh(voxel=voxel)
    verts[:, 1] -= verts[:, 1].min()
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.fix_normals()
    fc = colors[faces].mean(axis=1)
    from myth_npc import bone_world_matrices, skin_mesh

    joints = np.zeros((len(verts), 4), dtype=np.int64)
    weights = np.zeros((len(verts), 4), dtype=np.float64)
    joints[:, 0] = joint_ids
    weights[:, 0] = 1.0

    panels = [
        render_pose(verts, faces, fc, 460, 0, 2, 2.10, (0, 0.90, 0)),
        render_pose(verts, faces, fc, 460, 38, 8, 2.10, (0, 0.90, 0)),
        render_pose(verts, faces, fc, 460, 90, 4, 2.10, (0, 0.90, 0)),
        render_pose(verts, faces, fc, 460, 0, 0, 0.62, (0, 1.38, 0.02)),
        render_pose(verts, faces, fc, 460, 22, 2, 0.62, (0.01, 1.36, 0.02)),
    ]
    for name, phase, az in (("walk", 0.28, 22), ("wave", 0.5, 10), ("enter", 0.22, 45)):
        fn = dict((n, f) for n, f, _d, _fps in CLIP_DEFS)[name]
        pose, root_off = fn(phase)
        mats = bone_world_matrices(bones, pose)
        pv = skin_mesh(verts, joints, weights, bones, mats) + np.asarray(root_off)
        panels.append(render_pose(pv, faces, fc, 460, az, 6, 2.15, (0, 0.92, 0)))
    path = OUT_DIR / "preview.png"
    _render_grid(panels, path, cols=4, size=460)
    print(f"[roblox] preview -> {path}")
    return path


def check(voxel: float = 0.006) -> Path:
    """Extreme poses - proves the rigid skinning does not tear or drag parts."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    verts, faces, colors, joint_ids, bones = build_mesh(voxel=voxel)
    verts[:, 1] -= verts[:, 1].min()
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.fix_normals()
    fc = colors[faces].mean(axis=1)
    from myth_npc import bone_world_matrices, skin_mesh

    joints = np.zeros((len(verts), 4), dtype=np.int64)
    weights = np.zeros((len(verts), 4), dtype=np.float64)
    joints[:, 0] = joint_ids
    weights[:, 0] = 1.0

    poses = {
        "arms_up": {"arm_L": (0.0, 0.0, 1.55), "arm_R": (0.0, 0.0, -1.55)},
        "arms_fwd": {"arm_L": (-1.55, 0.0, 0.0), "arm_R": (-1.55, 0.0, 0.0)},
        "legs_fwd": {"leg_L": (-0.9, 0.0, 0.0), "leg_R": (0.9, 0.0, 0.0)},
        "head_turn": {"head": (0.0, 1.1, 0.0), "torso": (0.0, 0.5, 0.0)},
    }
    panels = []
    for name, pose in poses.items():
        mats = bone_world_matrices(bones, pose)
        pv = skin_mesh(verts, joints, weights, bones, mats)
        panels.append(render_pose(pv, faces, fc, 470, 22, 6, 2.2, (0, 0.92, 0)))
        print(f"[check] {name}: x[{pv[:,0].min():.2f},{pv[:,0].max():.2f}] y[{pv[:,1].min():.2f},{pv[:,1].max():.2f}]")
    path = OUT_DIR / "rigcheck.png"
    _render_grid(panels, path, cols=2, size=470)
    print(f"[check] -> {path}")
    return path


def compare_reference() -> None:
    ref = {"head": 0.353, "torso": 0.287, "legs": 0.300, "head_width": 0.387, "body_width": 0.513}
    mine = {
        "head": HEAD_H / HEIGHT,
        "torso": TORSO_H / HEIGHT,
        "legs": (LEG_H + SHOE_H) / HEIGHT,
        "head_width": HEAD_W / HEIGHT,
        "body_width": (TORSO_W + 2 * ARM_W) / HEIGHT,
    }
    print(f"{'part':12s} {'reference':>10s} {'model':>8s} {'diff':>8s}")
    for k in ref:
        print(f"{k:12s} {ref[k]:9.1%} {mine[k]:8.1%} {(mine[k]-ref[k]):+8.1%}")
    print(f"previous human model head: 9.7% of height -> this model {mine['head']:.1%}")


def main() -> None:
    if "--preview" in sys.argv:
        preview()
        return
    if "--check" in sys.argv:
        check()
        return
    compare_reference()
    build()


if __name__ == "__main__":
    main()
