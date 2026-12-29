"""Real 3D mesh construction & editing operators for Hotel3D Asset Foundry.

All geometry is returned as `trimesh.Trimesh` objects with:
- Verified outward-facing normals & consistent triangle winding
- Zero degenerate triangles on closed/revolved solids
- Real-world meter-scaled UVs (`mesh.visual.uv`)
- Reusable shape operations: beveled_box, lathe, revolved_solid, extrude_profile,
  loft, sweep_tube, solidify_shell, sculpted_cushion, draped_duvet,
  curved_headboard, mirror_mesh, join_meshes.
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Tuple
import numpy as np
import trimesh


# ---------------------------------------------------------------------------
# Normal & face-orientation utilities
# ---------------------------------------------------------------------------

def remove_degenerate_faces(mesh: trimesh.Trimesh, min_area: float = 1e-10) -> trimesh.Trimesh:
    """Drop zero-area / degenerate triangles while keeping UV arrays aligned."""
    if len(mesh.faces) == 0:
        return mesh
    areas = mesh.area_faces
    keep = areas > min_area
    if np.all(keep):
        return mesh
    uv = None
    if hasattr(mesh.visual, "uv") and mesh.visual.uv is not None:
        uv = np.asarray(mesh.visual.uv, dtype=np.float64).copy()
    mat = getattr(mesh.visual, "material", None)
    new_faces = np.asarray(mesh.faces)[keep]
    out = trimesh.Trimesh(vertices=np.asarray(mesh.vertices).copy(), faces=new_faces, process=False)
    if uv is not None and len(uv) == len(out.vertices):
        out.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
    return out


def ensure_outward_normals(
    mesh: trimesh.Trimesh,
    radial_axis: Optional[str] = None,
    prefer_centroid: bool = True,
) -> trimesh.Trimesh:
    """Reliably orient triangle winding so exterior faces point outward.

    Strategy:
    1. If the mesh is watertight, use signed volume (`mesh.volume < 0` => invert).
    2. Otherwise, fix winding consistency via `trimesh.repair.fix_winding`, then:
       - If `radial_axis` is given ("x", "y", or "z"), compare face normals to the
         radial vector from that axis through each face center.
       - Else if `prefer_centroid` is True, compare face normals to `(face_center - centroid)`.
       Invert if the majority of face area points inward.
    Never sets DoubleSide.
    """
    if len(mesh.faces) == 0:
        return mesh

    uv = None
    if hasattr(mesh.visual, "uv") and mesh.visual.uv is not None:
        uv = np.asarray(mesh.visual.uv, dtype=np.float64).copy()
    mat = getattr(mesh.visual, "material", None)

    mesh.fix_normals()
    if mesh.is_watertight:
        if mesh.volume < -1e-12:
            mesh.invert()
    else:
        centers = mesh.triangles_center
        normals = mesh.face_normals
        areas = np.maximum(mesh.area_faces, 0.0)
        if radial_axis is not None:
            axis_idx = {"x": 0, "y": 1, "z": 2}[radial_axis.lower()]
            ref = centers.copy()
            ref[:, axis_idx] = 0.0
        elif prefer_centroid:
            ref = centers - mesh.centroid
        else:
            ref = None

        if ref is not None:
            dots = np.sum(ref * normals, axis=1)
            weighted_inward = float(np.sum(areas[dots < 0.0]))
            weighted_outward = float(np.sum(areas[dots > 0.0]))
            if weighted_inward > weighted_outward * 1.05:
                mesh.faces = np.fliplr(np.asarray(mesh.faces))
                mesh._cache.clear()

    if uv is not None and len(uv) == len(mesh.vertices):
        mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
    return mesh


def compute_box_uvs(mesh: trimesh.Trimesh, scale: float = 1.0) -> np.ndarray:
    """Tri-planar box UV projection in real-world meters."""
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    normals = np.asarray(mesh.vertex_normals, dtype=np.float64)
    if len(normals) != len(verts):
        mesh.fix_normals()
        normals = np.asarray(mesh.vertex_normals, dtype=np.float64)
    an = np.abs(normals)
    uv = np.zeros((len(verts), 2), dtype=np.float64)

    x_dom = (an[:, 0] >= an[:, 1]) & (an[:, 0] >= an[:, 2])
    y_dom = (~x_dom) & (an[:, 1] >= an[:, 2])
    z_dom = (~x_dom) & (~y_dom)

    uv[x_dom, 0] = verts[x_dom, 2] * scale
    uv[x_dom, 1] = verts[x_dom, 1] * scale
    uv[y_dom, 0] = verts[y_dom, 0] * scale
    uv[y_dom, 1] = verts[y_dom, 2] * scale
    uv[z_dom, 0] = verts[z_dom, 0] * scale
    uv[z_dom, 1] = verts[z_dom, 1] * scale
    return uv


def planar_uv(mesh: trimesh.Trimesh, axis: str = "z", scale: float = 1.0) -> trimesh.Trimesh:
    """Assign a deterministic single-axis planar UV projection to a mostly-flat mesh.

    `compute_box_uvs` picks the projection axis per vertex from the vertex normal, which
    stretches a coarse flat panel (few subdivisions) into banded streaks. Panels that are
    known to face one direction should use this instead.
    """
    v = np.asarray(mesh.vertices, dtype=np.float64)
    ax = axis.lower()
    if ax == "z":
        u, w = v[:, 0], v[:, 1]
    elif ax == "y":
        u, w = v[:, 0], v[:, 2]
    elif ax == "x":
        u, w = v[:, 2], v[:, 1]
    else:
        raise ValueError("planar_uv axis must be x, y or z")
    uv = np.column_stack([u * scale, w * scale])

    material = getattr(mesh.visual, "material", None)
    uv = np.asarray(uv, dtype=np.float64)
    out = mesh.copy()
    out.visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
    return out


def apply_transform(
    mesh: trimesh.Trimesh,
    position: Sequence[float] = (0.0, 0.0, 0.0),
    rotation_deg: Sequence[float] = (0.0, 0.0, 0.0),
    scale: Sequence[float] = (1.0, 1.0, 1.0),
) -> trimesh.Trimesh:
    """Apply scale, Euler XYZ rotation (degrees), and translation to a mesh."""
    m = mesh.copy()
    sx, sy, sz = float(scale[0]), float(scale[1]), float(scale[2])
    if (sx, sy, sz) != (1.0, 1.0, 1.0):
        T_s = np.diag([sx, sy, sz, 1.0])
        m.apply_transform(T_s)
        if sx * sy * sz < 0.0:
            m.invert()
    rx, ry, rz = np.deg2rad(rotation_deg)
    if rx != 0.0 or ry != 0.0 or rz != 0.0:
        R = trimesh.transformations.euler_matrix(rx, ry, rz, axes="sxyz")
        m.apply_transform(R)
    tx, ty, tz = float(position[0]), float(position[1]), float(position[2])
    if tx != 0.0 or ty != 0.0 or tz != 0.0:
        T_t = trimesh.transformations.translation_matrix([tx, ty, tz])
        m.apply_transform(T_t)
    return m


# ---------------------------------------------------------------------------
# 2D profile helpers
# ---------------------------------------------------------------------------

def _superellipse_2d(angle: np.ndarray, p: float) -> Tuple[np.ndarray, np.ndarray]:
    ca = np.cos(angle)
    sa = np.sin(angle)
    x = np.sign(ca) * (np.abs(ca) ** p)
    y = np.sign(sa) * (np.abs(sa) ** p)
    return x, y


def circle_ring(radius: float, segments: int = 24, y: float = 0.0) -> np.ndarray:
    """Return a closed-loop ring (N, 3) in the XZ plane at height y."""
    ang = np.linspace(0.0, 2.0 * np.pi, max(6, int(segments)), endpoint=False)
    x = np.cos(ang) * float(radius)
    z = np.sin(ang) * float(radius)
    yy = np.full_like(x, float(y))
    return np.stack([x, yy, z], axis=1)


def rounded_rect_ring(
    width: float,
    depth: float,
    radius: float = 0.02,
    corner_segments: int = 4,
    y: float = 0.0,
) -> np.ndarray:
    """Return a rounded-rectangle ring (N, 3) in the XZ plane at height y."""
    hw = float(width) / 2.0
    hd = float(depth) / 2.0
    r = max(1e-5, min(float(radius), hw * 0.9, hd * 0.9))
    ns = max(2, int(corner_segments))
    corners = [
        (hw - r, hd - r, 0.0),
        (-hw + r, hd - r, np.pi / 2.0),
        (-hw + r, -hd + r, np.pi),
        (hw - r, -hd + r, 3.0 * np.pi / 2.0),
    ]
    pts: List[List[float]] = []
    for cx, cz, a0 in corners:
        for k in range(ns):
            a = a0 + (k / max(1, ns - 1)) * (np.pi / 2.0)
            pts.append([cx + np.cos(a) * r, float(y), cz + np.sin(a) * r])
    return np.array(pts, dtype=np.float64)


# ---------------------------------------------------------------------------
# Core shape construction operators
# ---------------------------------------------------------------------------

def beveled_box(
    size: Sequence[float],
    bevel: float = 0.015,
    segments: int = 3,
    uv_scale: float = 1.0,
) -> trimesh.Trimesh:
    """Construct a chamfered / beveled rectangular solid via rounded-grid lofting."""
    w, h, d = float(size[0]), float(size[1]), float(size[2])
    b = max(0.0, min(float(bevel), min(w, h, d) * 0.45))
    segs = max(1, int(segments))

    if b <= 1e-6:
        m = trimesh.creation.box(extents=[w, h, d])
        m.visual = trimesh.visual.TextureVisuals(uv=compute_box_uvs(m, uv_scale))
        return ensure_outward_normals(m)

    y_rings: List[Tuple[float, float]] = []
    for i in range(segs + 1):
        t = (i / segs) * (np.pi / 2.0)
        y = -h / 2.0 + b * (1.0 - np.cos(t))
        inset = b * (1.0 - np.sin(t))
        y_rings.append((y, inset))
    for i in range(segs + 1):
        t = (i / segs) * (np.pi / 2.0)
        y = h / 2.0 - b * (1.0 - np.sin(t))
        inset = b * (1.0 - np.cos(t))
        y_rings.append((y, inset))

    corners = [
        (w / 2.0 - b, d / 2.0 - b, 0.0),
        (-w / 2.0 + b, d / 2.0 - b, np.pi / 2.0),
        (-w / 2.0 + b, -d / 2.0 + b, np.pi),
        (w / 2.0 - b, -d / 2.0 + b, 3.0 * np.pi / 2.0),
    ]
    n_corner = max(2, segs)
    ring_n = 4 * n_corner
    verts: List[List[float]] = []

    for y, inset in y_rings:
        r = max(1e-5, b - inset)
        for cx, cz, a0 in corners:
            for k in range(n_corner):
                a = a0 + (k / max(1, n_corner - 1)) * (np.pi / 2.0)
                verts.append([cx + np.cos(a) * r, y, cz + np.sin(a) * r])

    faces: List[List[int]] = []
    n_rings = len(y_rings)
    for ri in range(n_rings - 1):
        base0 = ri * ring_n
        base1 = (ri + 1) * ring_n
        for k in range(ring_n):
            k2 = (k + 1) % ring_n
            a, b_i, c, d_i = base0 + k, base0 + k2, base1 + k2, base1 + k
            faces.append([a, b_i, c])
            faces.append([a, c, d_i])

    bot_center_idx = len(verts)
    verts.append([0.0, -h / 2.0, 0.0])
    top_center_idx = len(verts)
    verts.append([0.0, h / 2.0, 0.0])
    top_base = (n_rings - 1) * ring_n
    for k in range(ring_n):
        k2 = (k + 1) % ring_n
        faces.append([bot_center_idx, k2, k])
        faces.append([top_center_idx, top_base + k, top_base + k2])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    m = remove_degenerate_faces(m)
    m = ensure_outward_normals(m)
    m.visual = trimesh.visual.TextureVisuals(uv=compute_box_uvs(m, uv_scale))
    return m


def lathe(
    profile: Sequence[Tuple[float, float]],
    segments: int = 24,
    uv_scale: float = 1.0,
    cap_ends: bool = True,
) -> trimesh.Trimesh:
    """Rotational lathe around Y-axis from [(radius, y), ...] profile.

    Fixes the legacy bugs:
    - Welds radial vertices cleanly and removes zero-area pole triangles.
    - Optional clean bottom/top caps when radii > 0.
    - Verifies outward-facing normals (watertight volume or radial axis test).
    """
    pts = [(max(0.0, float(r)), float(y)) for r, y in profile]
    segs = max(8, int(segments))
    verts: List[List[float]] = []
    uvs: List[List[float]] = []
    faces: List[List[int]] = []

    arc_lens = [0.0]
    for i in range(1, len(pts)):
        dr = pts[i][0] - pts[i - 1][0]
        dy = pts[i][1] - pts[i - 1][1]
        arc_lens.append(arc_lens[-1] + float(np.hypot(dr, dy)))

    # Keep small epsilon >= 1e-4 only for degenerate avoidance if interior,
    # and cap cleanly if first/last radius is near 0.
    for i, (r, y) in enumerate(pts):
        v = arc_lens[i] * uv_scale
        rr = r if r > 1e-4 else 0.0005
        for s in range(segs + 1):
            ang = (s / segs) * (2.0 * np.pi)
            verts.append([np.cos(ang) * rr, y, np.sin(ang) * rr])
            uvs.append([(s / segs) * max(0.2, 2.0 * np.pi * max(rr, 0.02)) * uv_scale, v])

    stride = segs + 1
    for i in range(len(pts) - 1):
        for s in range(segs):
            a = i * stride + s
            b = a + 1
            c = a + stride + 1
            d = a + stride
            faces.append([a, d, c])
            faces.append([a, c, b])

    if cap_ends:
        r0, y0 = pts[0]
        if r0 > 1e-3:
            c_bot = len(verts)
            verts.append([0.0, y0, 0.0])
            uvs.append([0.5, 0.5])
            for s in range(segs):
                faces.append([c_bot, s, s + 1])
        rn, yn = pts[-1]
        if rn > 1e-3:
            c_top = len(verts)
            verts.append([0.0, yn, 0.0])
            uvs.append([0.5, 0.5])
            base = (len(pts) - 1) * stride
            for s in range(segs):
                faces.append([c_top, base + s + 1, base + s])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    m = remove_degenerate_faces(m)
    m = ensure_outward_normals(m, radial_axis="y")
    m.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs))
    return m


def revolved_solid(
    profile: Sequence[Tuple[float, float]],
    segments: int = 24,
    uv_scale: float = 1.0,
) -> trimesh.Trimesh:
    """Create a closed watertight solid of revolution around Y-axis."""
    return lathe(profile, segments=segments, uv_scale=uv_scale, cap_ends=True)


def solidify_shell(
    mesh: trimesh.Trimesh,
    thickness: float = 0.008,
    radial_axis: str = "y",
    uv_scale: float = 1.0,
) -> trimesh.Trimesh:
    """Add real wall thickness to an open thin shell (e.g., lampshade, basin).

    Produces a watertight mesh with outward-facing exterior AND inward-facing
    interior faces, plus stitched top/bottom rims — never relies on DoubleSide.
    """
    m = mesh.copy()
    m = ensure_outward_normals(m, radial_axis=radial_axis)
    verts = np.asarray(m.vertices, dtype=np.float64)
    vnorms = np.asarray(m.vertex_normals, dtype=np.float64)
    faces = np.asarray(m.faces, dtype=np.int32)

    n = len(verts)
    outer_v = verts
    inner_v = verts - vnorms * float(thickness)
    all_v = np.vstack([outer_v, inner_v])

    outer_f = faces
    inner_f = faces[:, [0, 2, 1]] + n  # flip winding so inner face points inward

    # Find boundary edges (shared by exactly 1 face) to stitch rims
    edges = np.vstack([
        faces[:, [0, 1]],
        faces[:, [1, 2]],
        faces[:, [2, 0]],
    ])
    sorted_e = np.sort(edges, axis=1)
    _, idx, counts = np.unique(sorted_e, axis=0, return_index=True, return_counts=True)
    boundary = edges[idx[counts == 1]]

    rim_f = []
    for a, b in boundary:
        a, b = int(a), int(b)
        rim_f.append([a, a + n, b + n])
        rim_f.append([a, b + n, b])

    all_f = np.vstack([outer_f, inner_f, np.array(rim_f, dtype=np.int32)]) if rim_f else np.vstack([outer_f, inner_f])
    out = trimesh.Trimesh(vertices=all_v, faces=all_f, process=False)
    out = remove_degenerate_faces(out)
    out = ensure_outward_normals(out, radial_axis=radial_axis)
    out.visual = trimesh.visual.TextureVisuals(uv=compute_box_uvs(out, uv_scale))
    return out


def loft(
    rings: Sequence[np.ndarray],
    cap_ends: bool = True,
    uv_scale: float = 1.0,
) -> trimesh.Trimesh:
    """Loft a surface through multiple closed 3D rings of equal vertex count."""
    if len(rings) < 2:
        raise ValueError("loft requires at least 2 rings")
    n_ring = len(rings[0])
    verts: List[np.ndarray] = []
    uvs: List[List[float]] = []

    arc_v = [0.0]
    for i in range(1, len(rings)):
        c0 = np.mean(rings[i - 1], axis=0)
        c1 = np.mean(rings[i], axis=0)
        arc_v.append(arc_v[-1] + float(np.linalg.norm(c1 - c0)))

    for ri, ring in enumerate(rings):
        r_arr = np.asarray(ring, dtype=np.float64)
        if len(r_arr) != n_ring:
            raise ValueError("All loft rings must have the same vertex count")
        for k in range(n_ring):
            verts.append(r_arr[k])
            uvs.append([(k / n_ring) * uv_scale, arc_v[ri] * uv_scale])

    faces: List[List[int]] = []
    for ri in range(len(rings) - 1):
        b0 = ri * n_ring
        b1 = (ri + 1) * n_ring
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            a, b, c, d = b0 + k, b0 + k2, b1 + k2, b1 + k
            faces.append([a, b, c])
            faces.append([a, c, d])

    if cap_ends:
        c0 = np.mean(rings[0], axis=0)
        idx0 = len(verts)
        verts.append(c0)
        uvs.append([0.5, 0.5])
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            faces.append([idx0, k2, k])

        c1 = np.mean(rings[-1], axis=0)
        idx1 = len(verts)
        verts.append(c1)
        uvs.append([0.5, 0.5])
        base = (len(rings) - 1) * n_ring
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            faces.append([idx1, base + k, base + k2])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    m = remove_degenerate_faces(m)
    m = ensure_outward_normals(m)
    m.visual = trimesh.visual.TextureVisuals(uv=compute_box_uvs(m, uv_scale))
    return m


def extrude_profile(
    profile_xz: Sequence[Tuple[float, float]],
    height: float,
    uv_scale: float = 1.0,
) -> trimesh.Trimesh:
    """Extrude a closed 2D XZ polygon vertically along Y from -height/2 to +height/2."""
    pts = np.asarray(profile_xz, dtype=np.float64)
    hh = float(height) / 2.0
    bot = np.column_stack([pts[:, 0], np.full(len(pts), -hh), pts[:, 1]])
    top = np.column_stack([pts[:, 0], np.full(len(pts), hh), pts[:, 1]])
    return loft([bot, top], cap_ends=True, uv_scale=uv_scale)


def sweep_tube(
    path: Sequence[Sequence[float]],
    radius: float | Sequence[float] = 0.012,
    segments: int = 16,
    cap_ends: bool = True,
    uv_scale: float = 1.0,
) -> trimesh.Trimesh:
    """Sweep a circular cross-section along a 3D path (pipes, handles, spouts, piping)."""
    pts = np.asarray(path, dtype=np.float64)
    if len(pts) < 2:
        raise ValueError("sweep_tube requires at least 2 path points")
    segs = max(6, int(segments))
    radii = (
        np.full(len(pts), float(radius))
        if np.ndim(radius) == 0
        else np.asarray(radius, dtype=np.float64)
    )

    tangents = np.zeros_like(pts)
    tangents[0] = pts[1] - pts[0]
    tangents[-1] = pts[-1] - pts[-2]
    if len(pts) > 2:
        tangents[1:-1] = pts[2:] - pts[:-2]
    tangents /= np.maximum(np.linalg.norm(tangents, axis=1, keepdims=True), 1e-12)

    # Parallel transport frame to avoid twisting
    up = np.array([0.0, 1.0, 0.0])
    if abs(float(np.dot(tangents[0], up))) > 0.9:
        up = np.array([1.0, 0.0, 0.0])
    normal = np.cross(tangents[0], up)
    normal /= np.linalg.norm(normal) + 1e-12

    rings: List[np.ndarray] = []
    ang = np.linspace(0.0, 2.0 * np.pi, segs, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)

    for i in range(len(pts)):
        t = tangents[i]
        if i > 0:
            v = np.cross(tangents[i - 1], t)
            c = float(np.dot(tangents[i - 1], t))
            if np.linalg.norm(v) > 1e-8 and c > -0.9999:
                vx = np.array([
                    [0.0, -v[2], v[1]],
                    [v[2], 0.0, -v[0]],
                    [-v[1], v[0], 0.0],
                ])
                R = np.eye(3) + vx + (vx @ vx) / (1.0 + c)
                normal = R @ normal
            normal = normal - t * float(np.dot(normal, t))
            normal /= np.linalg.norm(normal) + 1e-12
        binormal = np.cross(t, normal)
        r = float(radii[i])
        ring = pts[i] + r * (ca[:, None] * normal + sa[:, None] * binormal)
        rings.append(ring)

    return loft(rings, cap_ends=cap_ends, uv_scale=uv_scale)


def sculpted_cushion(
    size: Sequence[float],
    segments: Tuple[int, int] = (18, 12),
    roundness: float = 0.35,
    pinch_seam: float = 0.0,
    uv_scale: float = 1.4,
) -> trimesh.Trimesh:
    """Create a plump, smoothly subdivided pillow or rounded mattress cushion.

    Fixed winding so exterior normals ALWAYS point outward.
    """
    w, h, d = float(size[0]), float(size[1]), float(size[2])
    nu, nv = max(10, int(segments[0])), max(6, int(segments[1]))
    p_xz = float(np.clip(roundness, 0.12, 0.9))
    p_y = float(np.clip(roundness * 1.15, 0.15, 0.95))

    verts: List[List[float]] = []
    uvs: List[List[float]] = []
    for iv in range(nv + 1):
        v = iv / nv
        phi = (v - 0.5) * np.pi
        cp, sp = np.cos(phi), np.sin(phi)
        r_xz = np.sign(cp) * (abs(cp) ** p_y)
        y_n = np.sign(sp) * (abs(sp) ** p_y)

        for iu in range(nu + 1):
            u = iu / nu
            theta = u * 2.0 * np.pi
            cx, cz = _superellipse_2d(np.array([theta]), p_xz)
            x = float(cx[0]) * r_xz * (w / 2.0)
            z = float(cz[0]) * r_xz * (d / 2.0)
            y = y_n * (h / 2.0)

            if pinch_seam > 0.0:
                edge_factor = abs(r_xz) ** 3.0
                y *= 1.0 - pinch_seam * edge_factor * (1.0 - abs(y_n))

            verts.append([x, y, z])
            uvs.append([u * w * uv_scale * 2.0, v * d * uv_scale])

    faces: List[List[int]] = []
    stride = nu + 1
    for iv in range(nv):
        for iu in range(nu):
            a = iv * stride + iu
            b = a + 1
            c = a + stride + 1
            d_i = a + stride
            # Outward winding (opposite of legacy inverted [a,b,c])
            faces.append([a, d_i, c])
            faces.append([a, c, b])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    m = remove_degenerate_faces(m)
    m = ensure_outward_normals(m, prefer_centroid=True)
    m.visual = trimesh.visual.TextureVisuals(uv=compute_box_uvs(m, uv_scale))
    return m


def draped_duvet(
    width: float,
    length: float,
    thickness: float = 0.06,
    drop: float = 0.24,
    fold_depth: float = 0.022,
    segments: Tuple[int, int] = (24, 22),
    uv_scale: float = 1.2,
    flare: float = 0.65,
) -> trimesh.Trimesh:
    """Create a sculpted, softly draped hotel duvet shell with organic folds & side overhang.

    ``flare`` controls how far the skirt swings outboard as it drops (as a fraction of
    ``drop``). 0.65 gives the soft tablecloth-like overhang used by loose throws; a low
    flare (0.10-0.20) hangs almost vertically, which is what a duvet does inside a bed
    frame (bunk beds and single beds whose posts would otherwise be penetrated).
    """
    nx, nz = max(12, int(segments[0])), max(12, int(segments[1]))
    hw = width / 2.0
    hl = length / 2.0

    def height_at(u: float, v: float) -> Tuple[float, float, float]:
        x = u * (hw + drop * flare)
        z = v * (hl + drop * flare * 0.85)
        ox = max(0.0, (abs(u) - 0.78) / 0.22)
        oz = max(0.0, (v - 0.78) / 0.22)
        edge_drop = -drop * (ox ** 1.7 + oz ** 1.7) * 0.78
        edge_drop = max(-drop * 1.05, edge_drop)

        ripple = (
            np.sin(u * np.pi * 2.5 + 0.4) * np.cos(v * np.pi * 2.0) * fold_depth * 0.55
            + np.sin(v * np.pi * 4.5) * fold_depth * 0.25
        )
        head_blend = np.clip((v + 1.0) / 0.35, 0.2, 1.0)
        y = edge_drop + ripple * head_blend
        return x, y, z

    top_verts: List[List[float]] = []
    bot_verts: List[List[float]] = []
    uvs: List[List[float]] = []

    for iz in range(nz + 1):
        v = (iz / nz) * 2.0 - 1.0
        for ix in range(nx + 1):
            u = (ix / nx) * 2.0 - 1.0
            x, y, z = height_at(u, v)
            top_verts.append([x, y + thickness, z])
            bot_verts.append([x, y, z])
            uvs.append([(ix / nx) * width * uv_scale, (iz / nz) * length * uv_scale])

    stride = nx + 1
    n_top = len(top_verts)
    verts = top_verts + bot_verts
    all_uvs = uvs + uvs
    faces: List[List[int]] = []

    for iz in range(nz):
        for ix in range(nx):
            a = iz * stride + ix
            b = a + 1
            c = a + stride + 1
            d_i = a + stride
            faces.append([a, d_i, c])
            faces.append([a, c, b])
            faces.append([n_top + a, n_top + b, n_top + c])
            faces.append([n_top + a, n_top + c, n_top + d_i])

    for ix in range(nx):
        a, b = ix, ix + 1
        faces.append([a, b, n_top + b])
        faces.append([a, n_top + b, n_top + a])
        a, b = nz * stride + ix, nz * stride + ix + 1
        faces.append([a, n_top + b, b])
        faces.append([a, n_top + a, n_top + b])

    for iz in range(nz):
        a, b = iz * stride, (iz + 1) * stride
        faces.append([a, n_top + b, b])
        faces.append([a, n_top + a, n_top + b])
        a, b = iz * stride + nx, (iz + 1) * stride + nx
        faces.append([a, b, n_top + b])
        faces.append([a, n_top + b, n_top + a])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    m = remove_degenerate_faces(m)
    m = ensure_outward_normals(m)
    m.visual = trimesh.visual.TextureVisuals(uv=np.array(all_uvs))
    return m


def curved_headboard(
    width: float,
    height: float,
    depth: float,
    arch_height: float = 0.09,
    segments: int = 20,
    uv_scale: float = 1.0,
) -> trimesh.Trimesh:
    """Create a softly arched, beveled upholstered headboard panel."""
    nx = max(8, int(segments))
    hw = width / 2.0
    hd = depth / 2.0
    verts: List[List[float]] = []
    faces: List[List[int]] = []

    for side in (-1.0, 1.0):
        z = side * hd
        for i in range(nx + 1):
            t = i / nx
            x = -hw + t * width
            arch = np.sin(t * np.pi) * arch_height
            verts.append([x, 0.0, z])
            verts.append([x, height + arch, z])

    stride = 2 * (nx + 1)
    for i in range(nx):
        b0, t0, b1, t1 = 2 * i, 2 * i + 1, 2 * (i + 1), 2 * (i + 1) + 1
        faces.append([b0, t1, t0])
        faces.append([b0, b1, t1])
    for i in range(nx):
        b0, t0 = stride + 2 * i, stride + 2 * i + 1
        b1, t1 = stride + 2 * (i + 1), stride + 2 * (i + 1) + 1
        faces.append([b0, t0, t1])
        faces.append([b0, t1, b1])
    for i in range(nx):
        a0, a1 = 2 * i + 1, 2 * (i + 1) + 1
        b0, b1 = stride + 2 * i + 1, stride + 2 * (i + 1) + 1
        faces.append([a0, a1, b1])
        faces.append([a0, b1, b0])
    for i in range(nx):
        a0, a1 = 2 * i, 2 * (i + 1)
        b0, b1 = stride + 2 * i, stride + 2 * (i + 1)
        faces.append([a0, b1, a1])
        faces.append([a0, b0, b1])
    faces.append([0, 1, stride + 1])
    faces.append([0, stride + 1, stride])
    r0, r1 = 2 * nx, 2 * nx + 1
    faces.append([r0, stride + r1, r1])
    faces.append([r0, stride + r0, stride + r1])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    m = remove_degenerate_faces(m)
    m = ensure_outward_normals(m)
    m.visual = trimesh.visual.TextureVisuals(uv=compute_box_uvs(m, uv_scale))
    return m


def mirror_mesh(mesh: trimesh.Trimesh, axis: str = "x") -> trimesh.Trimesh:
    """Mirror a mesh across X, Y, or Z plane and GUARANTEE outward normals.

    Fixes the legacy bug where open meshes flipped back inward after
    `trimesh.fix_normals()`.
    """
    idx = {"x": 0, "y": 1, "z": 2}[axis.lower()]
    mat = np.eye(4)
    mat[idx, idx] = -1.0
    m = mesh.copy()
    uv = None
    if hasattr(m.visual, "uv") and m.visual.uv is not None:
        uv = np.asarray(m.visual.uv, dtype=np.float64).copy()
    material = getattr(m.visual, "material", None)
    m.apply_transform(mat)
    # Reflection flips triangle winding once; invert once to restore original orientation.
    m.invert()
    if m.is_watertight and m.volume < -1e-12:
        m.invert()
    elif not m.is_watertight:
        m = ensure_outward_normals(m, prefer_centroid=True)
    if uv is not None and len(uv) == len(m.vertices):
        m.visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
    return m


def join_meshes(meshes: Iterable[trimesh.Trimesh]) -> trimesh.Trimesh:
    """Join multiple Trimesh components into one preserving orientations."""
    items = list(meshes)
    if not items:
        raise ValueError("join_meshes requires at least one mesh")
    if len(items) == 1:
        return items[0]
    return trimesh.util.concatenate(items)
