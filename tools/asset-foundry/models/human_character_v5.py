"""Hotel3D reception character v5 — anatomical mesh pipeline.

The character is built from the MakeHuman base mesh (CC0, vendored at
tools/asset-foundry/assets/makehuman_base.obj), which carries real human
topology: facial anatomy with eyelids, lips, nostrils, ears, fingers, toes.

Pipeline
--------
1. Load OBJ groups: `body`, the fitted clothing proxies (`helper-tights`),
   `helper-hair`, eyes, eyelashes and the `joint-*` skeleton markers.
2. Pose the A-pose body into a relaxed standing pose using real FK math
   (rotation-between-directions about the actual shoulder joints).
3. Scale to 1.74 m with feet on the floor.
4. Reuse the fitted garment proxies as a real uniform: split the tights
   proxy into blazer / trousers / shoes, cut a blazer opening, and add a
   shirt, tie, eyebrows, lips and eyes by normal-offsetting real surface
   regions.
5. Export one GLB with PBR materials.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import numpy as np
import trimesh

ASSETS = Path(__file__).resolve().parent.parent / "assets"
BASE_OBJ = ASSETS / "makehuman_base.obj"
OUT_DIR = Path(__file__).resolve().parent.parent / "out" / "human_character_v5"

TARGET_HEIGHT = 1.74  # metres

# posing
ARM_HANG_DEG = 10.0
FOREARM_HANG_DEG = 6.0
STANCE_NARROW = 0.26

# palette (linear-ish sRGB)
SKIN = [0.66, 0.45, 0.35, 1.0]
SKIN_DARK = [0.68, 0.47, 0.38, 1.0]
BLAZER = [0.055, 0.072, 0.135, 1.0]
SHIRT = [0.86, 0.86, 0.84, 1.0]
TIE = [0.30, 0.035, 0.055, 1.0]
TROUSERS = [0.095, 0.100, 0.118, 1.0]
SHOES = [0.045, 0.040, 0.038, 1.0]
HAIR = [0.048, 0.028, 0.018, 1.0]
EYE_WHITE = [0.80, 0.78, 0.74, 1.0]
IRIS = [0.20, 0.115, 0.055, 1.0]
BROW = [0.040, 0.022, 0.014, 1.0]
LIPS = [0.44, 0.20, 0.19, 1.0]


# --------------------------------------------------------------------------
# OBJ parsing
# --------------------------------------------------------------------------
def load_groups(path: Path):
    verts: list[list[float]] = []
    faces: dict[str, list[tuple[int, ...]]] = defaultdict(list)
    current = "default"
    for line in path.read_text().splitlines():
        if line.startswith("v "):
            verts.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("g "):
            current = line.split(None, 1)[1].strip()
        elif line.startswith("f "):
            faces[current].append(tuple(int(p.split("/")[0]) - 1 for p in line.split()[1:]))
    return np.asarray(verts, dtype=np.float64), faces


def remap(verts, face_list):
    """Rebuild a submesh and fan-triangulate so every face is a triangle."""
    used = sorted({i for f in face_list for i in f})
    lut = {old: new for new, old in enumerate(used)}
    tris = []
    for f in face_list:
        idx = [lut[i] for i in f]
        for k in range(1, len(idx) - 1):
            tris.append((idx[0], idx[k], idx[k + 1]))
    return verts[used], np.asarray(tris, dtype=np.int64)


def joint_position(verts, faces, name):
    v, _ = remap(verts, faces[name])
    return v.mean(axis=0)


# --------------------------------------------------------------------------
# Deformation helpers
# --------------------------------------------------------------------------
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / max(e1 - e0, 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def unit(v):
    v = np.asarray(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def rotate_about(points, origin, axis, angles):
    """Rodrigues rotation, one angle per point, shared axis + origin."""
    q = points - origin
    ang = np.asarray(angles, dtype=np.float64)
    c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
    k = np.asarray(axis, dtype=np.float64)
    return origin + q * c + np.cross(k, q) * s + k * (q @ k)[:, None] * (1.0 - c)


def rotation_between(src, dst):
    src, dst = unit(src), unit(dst)
    cross = np.cross(src, dst)
    n = np.linalg.norm(cross)
    dot = float(np.clip(src @ dst, -1.0, 1.0))
    if n < 1e-9:
        helper = np.array([0.0, 0.0, 1.0]) if abs(src[0]) < 0.9 else np.array([1.0, 0.0, 0.0])
        axis = unit(np.cross(src, helper))
        return axis, (0.0 if dot > 0 else np.pi)
    return cross / n, float(np.arccos(dot))


def posited(points, joints):
    """Relaxed standing pose applied to any point cloud in base-mesh space."""
    out = np.asarray(points, dtype=np.float64).copy()
    pelvis_y = joints["joint-pelvis"][1]
    hang = np.radians(ARM_HANG_DEG)

    for side, sign in (("l", 1.0), ("r", -1.0)):
        S = joints[f"joint-{side}-shoulder"]
        E = joints[f"joint-{side}-elbow"]
        d_up = unit(E - S)
        torso_x = abs(S[0])
        w_arm = smoothstep(torso_x * 0.80, torso_x * 1.34, np.abs(out[:, 0]))
        w_arm *= (out[:, 0] * sign) > 0.0
        w_arm *= smoothstep(pelvis_y + 0.1, pelvis_y + 1.3, out[:, 1])

        target = unit([np.sin(hang) * sign, -np.cos(hang), 0.02])
        axis, angle = rotation_between(d_up, target)
        out = rotate_about(out, S, axis, angle * w_arm)

    # narrow the stance (pure X compression ⇒ feet stay flat)
    knee_y = joints["joint-l-knee"][1]
    w_leg = smoothstep(pelvis_y, knee_y, out[:, 1])
    out[:, 0] *= 1.0 - STANCE_NARROW * w_leg
    return out


# --------------------------------------------------------------------------
# Mesh utilities
# --------------------------------------------------------------------------
def make(verts, faces, color, roughness=0.65):
    m = trimesh.Trimesh(vertices=np.asarray(verts), faces=np.asarray(faces), process=False)
    try:
        m.remove_unreferenced_vertices()
    except Exception:
        pass
    m.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(
            baseColorFactor=list(color), metallicFactor=0.0, roughnessFactor=roughness
        )
    )
    return m


def face_centroids(mesh):
    return mesh.triangles_center


def select_faces(mesh, predicate, thickness=0.0):
    """Copy of the faces whose centroid satisfies `predicate`, optionally offset."""
    keep = predicate(face_centroids(mesh))
    if keep.sum() == 0:
        return None
    v = mesh.vertices.copy()
    if thickness:
        v = v + mesh.vertex_normals * thickness
    return trimesh.Trimesh(vertices=v, faces=mesh.faces[keep], process=False)


def inflate(mesh: trimesh.Trimesh, thickness: float) -> trimesh.Trimesh:
    """Push a garment shell outwards so the skin underneath cannot poke through."""
    m = trimesh.Trimesh(
        vertices=mesh.vertices + mesh.vertex_normals * thickness, faces=mesh.faces, process=False
    )
    return m


def scale_shell(verts, faces, factor, y_max=1.10, bands=26):
    """Scale a limb's cross-section about its own per-band axis.

    Because the axis lies inside the limb, factor > 1 guarantees the shell is
    outside the skin everywhere - no normal-direction guesswork.
    """
    v = np.asarray(verts, dtype=np.float64).copy()
    y_lo, y_hi = v[:, 1].min(), min(y_max, v[:, 1].max())
    edges = np.linspace(y_lo, y_hi, bands)
    idx = np.clip(np.digitize(v[:, 1], edges), 0, bands - 1)
    for sign in (1.0, -1.0):
        side = np.sign(v[:, 0]) == sign
        cx = np.zeros(bands)
        cz = np.zeros(bands)
        for b in range(bands):
            m = side & (idx == b)
            if m.sum() >= 6:
                cx[b] = v[m, 0].mean()
                cz[b] = v[m, 2].mean()
            elif b:
                cx[b], cz[b] = cx[b - 1], cz[b - 1]
        cx_arr, cz_arr = cx[idx], cz[idx]
        v[:, 0] = np.where(side, cx_arr + (v[:, 0] - cx_arr) * factor, v[:, 0])
        v[:, 2] = np.where(side, cz_arr + (v[:, 2] - cz_arr) * factor, v[:, 2])
    return trimesh.Trimesh(vertices=v, faces=faces, process=False)


def radial_shell(verts, faces, thickness, y_max=1.10, bands=26):
    """Offset a limb region horizontally away from its own per-band axis.

    Robust where vertex normals are inconsistent: clothing generated this way
    can never end up inside the skin it is covering.
    """
    v = np.asarray(verts, dtype=np.float64).copy()
    y_lo, y_hi = v[:, 1].min(), min(y_max, v[:, 1].max())
    edges = np.linspace(y_lo, y_hi, bands)
    idx = np.clip(np.digitize(v[:, 1], edges), 0, bands - 1)
    for sign in (1.0, -1.0):
        side = np.sign(v[:, 0]) == sign
        cx = np.zeros(bands)
        cz = np.zeros(bands)
        for b in range(bands):
            m = side & (idx == b)
            if m.sum() >= 6:
                cx[b] = v[m, 0].mean()
                cz[b] = v[m, 2].mean()
            elif b:
                cx[b], cz[b] = cx[b - 1], cz[b - 1]
        cx_arr, cz_arr = cx[idx], cz[idx]
        d = np.stack([v[:, 0] - cx_arr, np.zeros(len(v)), v[:, 2] - cz_arr], axis=1)
        n = np.linalg.norm(d, axis=1)
        n[n < 1e-6] = 1.0
        d /= n[:, None]
        push = d * thickness * side[:, None]
        v += push
    return trimesh.Trimesh(vertices=v, faces=faces, process=False)


def smooth_shell(mesh: trimesh.Trimesh, iterations: int = 2) -> trimesh.Trimesh:
    """Relax a garment shell so cut edges and corners soften."""
    if len(mesh.vertices) < 40:
        return mesh
    m = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces, process=True)
    m.remove_unreferenced_vertices()
    try:
        trimesh.smoothing.filter_laplacian(m, lamb=0.35, iterations=iterations, volume_constraint=False)
    except Exception:
        pass
    return trimesh.Trimesh(vertices=m.vertices, faces=m.faces, process=False)


def drop_faces(mesh, predicate):
    keep = ~predicate(face_centroids(mesh))
    return trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces[keep], process=False)


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def build(scene: trimesh.Scene, groups, joints, body_posed, height):
    """Compose the receptionist. All thresholds are in metres."""
    bv, bf = body_posed.vertices, body_posed.faces
    body = make(bv, bf, SKIN, 0.58)
    body.fix_normals()
    scene.add_geometry(body, geom_name="body", node_name="body")

    shoulder_y = joints["joint-l-shoulder"][1]
    pelvis_y = joints["joint-pelvis"][1]
    ankle_y = joints["joint-l-ankle"][1]
    knee_y = joints["joint-l-knee"][1]
    eye_y = joints["joint-l-eye"][1]

    chin_y = eye_y - 0.098
    collar = shoulder_y + 0.045
    waist = pelvis_y + 0.135
    blazer_hem = waist - 0.035

    # ---- shirt: a disjoint face subset of the body surface ------------
    # (same surface, so it can never z-fight or poke through the blazer)
    def chest_zone(c):
        return (
            (c[:, 1] > pelvis_y + 0.115)
            & (c[:, 1] < shoulder_y + 0.055)
            & (np.abs(c[:, 0]) < 0.115)
            & (c[:, 2] > -0.010)
        )

    shirt_faces = chest_zone(face_centroids(body))
    if shirt_faces.any():
        skin_faces = ~shirt_faces
        body_only = trimesh.Trimesh(vertices=bv, faces=bf[skin_faces], process=False)
        shirt = trimesh.Trimesh(vertices=bv, faces=bf[shirt_faces], process=False)
        scene = scene  # keep reference
        scene.geometry.pop("body", None)
        scene.graph.transforms.remove_node("body")
        scene.add_geometry(make(body_only.vertices, body_only.faces, SKIN, 0.58),
                           geom_name="body", node_name="body")
        scene.add_geometry(make(shirt.vertices, shirt.faces, SHIRT, 0.78),
                           geom_name="shirt", node_name="shirt")

    # ---- eyes + lashes ------------------------------------------------
    for side in ("l", "r"):
        name = f"helper-{side}-eye"
        ev, ef = groups[name]
        centre = ev.mean(axis=0)
        radius = float(np.linalg.norm(ev - centre, axis=1).max())
        eye = make(ev, ef, EYE_WHITE, 0.22)
        scene.add_geometry(eye, geom_name=name, node_name=name)
        front = face_centroids(eye)
        keep = front[:, 2] > centre[2] + radius * 0.90
        if keep.any():
            iris = trimesh.Trimesh(
                vertices=ev + np.array([0.0, 0.0, radius * 0.012]),
                faces=ef[keep],
                process=False,
            )
            scene.add_geometry(make(iris.vertices, iris.faces, IRIS, 0.28),
                               geom_name=f"{name}-iris", node_name=f"{name}-iris")

    # ---- eyebrows + lips ----------------------------------------------
    brows = select_faces(
        body,
        lambda c: (c[:, 1] > eye_y + 0.014)
        & (c[:, 1] < eye_y + 0.028)
        & (np.abs(c[:, 0]) > 0.014)
        & (np.abs(c[:, 0]) < 0.060)
        & (c[:, 2] > 0.030),
        0.0035,
    )
    if brows is not None:
        scene.add_geometry(make(brows.vertices, brows.faces, BROW, 0.9), geom_name="eyebrows",
                           node_name="eyebrows")

    lips = select_faces(
        body,
        lambda c: (c[:, 1] > eye_y - 0.118)
        & (c[:, 1] < eye_y - 0.078)
        & (np.abs(c[:, 0]) < 0.032)
        & (c[:, 2] > 0.045),
        0.0022,
    )
    if lips is not None:
        scene.add_geometry(make(lips.vertices, lips.faces, LIPS, 0.45), geom_name="lips",
                           node_name="lips")

    # ---- hair: fitted scalp cap + a bob built from the hair proxy -----
    scalp = select_faces(
        body,
        lambda c: (c[:, 1] > eye_y + 0.032) & (np.abs(c[:, 0]) < 0.095),
        0.011,
    )
    if scalp is not None:
        scene.add_geometry(make(scalp.vertices, scalp.faces, HAIR, 0.55), geom_name="hair_cap",
                           node_name="hair_cap")

    hv, hf = groups["helper-hair"]
    bob = trimesh.Trimesh(vertices=hv, faces=hf, process=False)
    bob = drop_faces(
        bob,
        lambda c: ((np.abs(c[:, 0]) < 0.070) & (c[:, 2] > 0.008))  # no curtains on the face
        | (c[:, 1] < shoulder_y - 0.03),                          # bob length at the jaw
    )
    if len(bob.faces):
        scene.add_geometry(make(bob.vertices, bob.faces, HAIR, 0.55), geom_name="hair",
                           node_name="hair")

    # ---- uniform: the fitted MakeHuman garment proxy, re-cut -----------
    tv, tf = groups["helper-tights"]
    tights = trimesh.Trimesh(vertices=tv, faces=tf, process=False)
    tcent = face_centroids(tights)
    shoe_line = tv[:, 1].min() + 0.075

    upper = trimesh.Trimesh(vertices=tv, faces=tf[tcent[:, 1] > waist - 0.02], process=False)
    blazer = drop_faces(
        upper,
        lambda c: (c[:, 1] > collar)  # open collar
        | ((np.abs(c[:, 0]) < 0.060) & (c[:, 2] > 0.0) & (c[:, 1] < collar)),  # front
    )
    blazer = inflate(blazer, 0.004)
    scene.add_geometry(make(blazer.vertices, blazer.faces, BLAZER, 0.55), geom_name="blazer",
                       node_name="blazer")

    lower = trimesh.Trimesh(vertices=tv, faces=tf[tcent[:, 1] <= waist - 0.02], process=False)
    lcent = face_centroids(lower)
    trousers = inflate(
        trimesh.Trimesh(vertices=lower.vertices, faces=lower.faces[lcent[:, 1] > shoe_line],
                        process=False), 0.005)
    shoes = inflate(
        trimesh.Trimesh(vertices=lower.vertices, faces=lower.faces[lcent[:, 1] <= shoe_line],
                        process=False), 0.006)
    scene.add_geometry(make(trousers.vertices, trousers.faces, TROUSERS, 0.62),
                       geom_name="trousers", node_name="trousers")
    scene.add_geometry(make(shoes.vertices, shoes.faces, SHOES, 0.42), geom_name="shoes",
                       node_name="shoes")

    tie = select_faces(
        body,
        lambda c: chest_zone(c) & (np.abs(c[:, 0]) < 0.026) & (c[:, 2] > 0.006),
        0.0075,
    )
    if tie is not None:
        scene.add_geometry(make(tie.vertices, tie.faces, TIE, 0.5), geom_name="tie",
                           node_name="tie")


def main() -> None:
    verts, faces = load_groups(BASE_OBJ)

    joints = {n: joint_position(verts, faces, n) for n in faces if n.startswith("joint-")}

    # gather every part, pose them all with the same deformation
    part_names = [
        "body",
        "helper-tights",
        "helper-hair",
        "helper-l-eye",
        "helper-r-eye",
        "helper-l-eyelashes-1",
        "helper-l-eyelashes-2",
        "helper-r-eyelashes-1",
        "helper-r-eyelashes-2",
    ]
    source = {}
    for name in part_names:
        if name in faces:
            source[name] = remap(verts, faces[name])

    blob = np.concatenate([v for v, _ in source.values()], axis=0)
    posed = posited(blob, joints)

    groups, cursor = {}, 0
    for name, (v, f) in source.items():
        groups[name] = (posed[cursor:cursor + len(v)], f)
        cursor += len(v)
    print(f"parts: {', '.join(groups)}")

    # scale to target height with feet at y=0
    allv = posed
    height_raw = allv[:, 1].max() - allv[:, 1].min()
    scale = TARGET_HEIGHT / height_raw
    offset = np.array([0.0, -allv[:, 1].min() * scale, 0.0])
    # centre x/z on the body only
    bv0 = groups["body"][0]
    offset[0] = -((bv0[:, 0].min() + bv0[:, 0].max()) / 2.0) * scale
    offset[2] = -((bv0[:, 2].min() + bv0[:, 2].max()) / 2.0) * scale

    def finalize(v):
        return np.asarray(v) * scale + offset

    joints_s = {k: np.asarray(v) * scale + offset for k, v in joints.items()}
    groups = {k: (finalize(v), f) for k, (v, f) in groups.items()}

    body_posed = trimesh.Trimesh(vertices=groups["body"][0], faces=groups["body"][1], process=False)
    body_posed.fix_normals()

    scene = trimesh.Scene()
    build(scene, groups, joints_s, body_posed, TARGET_HEIGHT)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    glb = OUT_DIR / "human_character_v5.glb"
    scene.export(glb)
    print(f"[export] {glb}  {glb.stat().st_size} bytes  parts={len(scene.geometry)}")

    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from render_preview import render

    render(glb, OUT_DIR / "preview.png")


if __name__ == "__main__":
    main()
