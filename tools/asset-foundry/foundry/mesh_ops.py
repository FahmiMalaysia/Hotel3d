"""Real 3D mesh construction & editing operators for Hotel3D Asset Foundry.

All geometry is returned as `trimesh.Trimesh` objects with:
- Clean outward-facing normals
- Real-world meter-scaled UVs (`mesh.visual.uv`)
- Support for beveling, lathe/rotational turning, profile extrusion,
  sculpted/subdivided cushions & pillows, lofted draped bedding,
  mirroring, solidification, origin control, and joining.
"""

from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple
import numpy as np
import trimesh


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


def apply_transform(
    mesh: trimesh.Trimesh,
    position: Sequence[float] = (0.0, 0.0, 0.0),
    rotation_deg: Sequence[float] = (0.0, 0.0, 0.0),
    scale: Sequence[float] = (1.0, 1.0, 1.0),
) -> trimesh.Trimesh:
    """Apply scale, Euler XYZ rotation (degrees), and translation to a mesh."""
    m = mesh.copy()
    sx, sy, sz = scale
    if (sx, sy, sz) != (1.0, 1.0, 1.0):
        T_s = np.diag([sx, sy, sz, 1.0])
        m.apply_transform(T_s)
    rx, ry, rz = np.deg2rad(rotation_deg)
    if rx != 0.0 or ry != 0.0 or rz != 0.0:
        R = trimesh.transformations.euler_matrix(rx, ry, rz, axes="sxyz")
        m.apply_transform(R)
    tx, ty, tz = position
    if tx != 0.0 or ty != 0.0 or tz != 0.0:
        T_t = trimesh.transformations.translation_matrix([tx, ty, tz])
        m.apply_transform(T_t)
    return m


def _superellipse_2d(angle: np.ndarray, p: float) -> Tuple[np.ndarray, np.ndarray]:
    ca = np.cos(angle)
    sa = np.sin(angle)
    x = np.sign(ca) * (np.abs(ca) ** p)
    y = np.sign(sa) * (np.abs(sa) ** p)
    return x, y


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
        return m

    # Build vertical profile from bottom (-h/2) to top (+h/2) with rounded bevel caps
    y_rings: List[Tuple[float, float]] = []  # (y, inset)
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

    # Build rounded rectangle perimeter around XZ plane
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

    # Cap bottom and top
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
    m.fix_normals()
    m.visual = trimesh.visual.TextureVisuals(uv=compute_box_uvs(m, uv_scale))
    return m


def lathe(
    profile: Sequence[Tuple[float, float]],
    segments: int = 24,
    uv_scale: float = 1.0,
) -> trimesh.Trimesh:
    """Rotational lathe around Y-axis from [(radius, y), ...] profile."""
    pts = [(float(r), float(y)) for r, y in profile]
    segs = max(8, int(segments))
    verts: List[List[float]] = []
    uvs: List[List[float]] = []
    faces: List[List[int]] = []

    arc_lens = [0.0]
    for i in range(1, len(pts)):
        dr = pts[i][0] - pts[i - 1][0]
        dy = pts[i][1] - pts[i - 1][1]
        arc_lens.append(arc_lens[-1] + float(np.hypot(dr, dy)))

    for i, (r, y) in enumerate(pts):
        v = arc_lens[i] * uv_scale
        for s in range(segs + 1):
            ang = (s / segs) * (2.0 * np.pi)
            verts.append([np.cos(ang) * r, y, np.sin(ang) * r])
            uvs.append([(s / segs) * max(0.2, 2.0 * np.pi * max(r, 0.02)) * uv_scale, v])

    stride = segs + 1
    for i in range(len(pts) - 1):
        for s in range(segs):
            a = i * stride + s
            b = a + 1
            c = a + stride + 1
            d = a + stride
            faces.append([a, d, c])
            faces.append([a, c, b])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    m.fix_normals()
    m.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs))
    return m


def sculpted_cushion(
    size: Sequence[float],
    segments: Tuple[int, int] = (18, 12),
    roundness: float = 0.35,
    pinch_seam: float = 0.0,
    uv_scale: float = 1.4,
) -> trimesh.Trimesh:
    """Create a plump, smoothly subdivided pillow or rounded mattress cushion.

    Uses a superellipsoid surface with optional pinched edge seam so pillows
    and mattresses look genuinely upholstered rather than primitive boxes.
    """
    w, h, d = float(size[0]), float(size[1]), float(size[2])
    nu, nv = max(10, int(segments[0])), max(6, int(segments[1]))
    # Exponent p controls squareness (0.18 = crisp mattress, 0.55 = soft pillow)
    p_xz = float(np.clip(roundness, 0.12, 0.9))
    p_y = float(np.clip(roundness * 1.15, 0.15, 0.95))

    verts: List[List[float]] = []
    uvs: List[List[float]] = []
    for iv in range(nv + 1):
        v = iv / nv
        phi = (v - 0.5) * np.pi  # -pi/2 .. +pi/2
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
            faces.append([a, b, c])
            faces.append([a, c, d_i])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    m.merge_vertices()
    m.fix_normals()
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
) -> trimesh.Trimesh:
    """Create a sculpted, softly draped hotel duvet shell with organic folds & side overhang."""
    nx, nz = max(12, int(segments[0])), max(12, int(segments[1]))
    hw = width / 2.0
    hl = length / 2.0

    def height_at(u: float, v: float) -> Tuple[float, float, float]:
        # u in [-1, 1] across width, v in [-1, 1] along length (-1 = head, +1 = foot)
        x = u * (hw + drop * 0.65)
        z = v * (hl + drop * 0.55)
        # How far past the mattress edge we are
        ox = max(0.0, (abs(u) - 0.78) / 0.22)
        oz = max(0.0, (v - 0.78) / 0.22)
        edge_drop = -drop * (ox ** 1.7 + oz ** 1.7) * 0.78
        edge_drop = max(-drop * 1.05, edge_drop)

        # Subtle natural fabric drape ripples (deterministic cosine waves)
        ripple = (
            np.sin(u * np.pi * 2.5 + 0.4) * np.cos(v * np.pi * 2.0) * fold_depth * 0.55
            + np.sin(v * np.pi * 4.5) * fold_depth * 0.25
        )
        # Flatten ripples at the very head edge (turned-down sheet line)
        head_blend = np.clip((v + 1.0) / 0.35, 0.2, 1.0)
        y = edge_drop + ripple * head_blend
        return x, y, z

    # Solidified top & bottom shell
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
            # Top surface
            faces.append([a, d_i, c])
            faces.append([a, c, b])
            # Bottom surface
            faces.append([n_top + a, n_top + b, n_top + c])
            faces.append([n_top + a, n_top + c, n_top + d_i])

    # Stitch outer rim (solidify)
    for ix in range(nx):
        # Back edge (iz=0)
        a, b = ix, ix + 1
        faces.append([a, b, n_top + b])
        faces.append([a, n_top + b, n_top + a])
        # Front edge (iz=nz)
        a, b = nz * stride + ix, nz * stride + ix + 1
        faces.append([a, n_top + b, b])
        faces.append([a, n_top + a, n_top + b])

    for iz in range(nz):
        # Left edge (ix=0)
        a, b = iz * stride, (iz + 1) * stride
        faces.append([a, n_top + b, b])
        faces.append([a, n_top + a, n_top + b])
        # Right edge (ix=nx)
        a, b = iz * stride + nx, (iz + 1) * stride + nx
        faces.append([a, b, n_top + b])
        faces.append([a, n_top + b, n_top + a])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    m.fix_normals()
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

    # Front and back arched profiles
    for side in (-1.0, 1.0):
        z = side * hd
        for i in range(nx + 1):
            t = i / nx
            x = -hw + t * width
            arch = np.sin(t * np.pi) * arch_height
            verts.append([x, 0.0, z])
            verts.append([x, height + arch, z])

    stride = 2 * (nx + 1)
    # Back face (side=-1)
    for i in range(nx):
        b0, t0, b1, t1 = 2 * i, 2 * i + 1, 2 * (i + 1), 2 * (i + 1) + 1
        faces.append([b0, t1, t0])
        faces.append([b0, b1, t1])
    # Front face (side=+1)
    for i in range(nx):
        b0, t0 = stride + 2 * i, stride + 2 * i + 1
        b1, t1 = stride + 2 * (i + 1), stride + 2 * (i + 1) + 1
        faces.append([b0, t0, t1])
        faces.append([b0, t1, b1])
    # Top arch cap
    for i in range(nx):
        a0, a1 = 2 * i + 1, 2 * (i + 1) + 1
        b0, b1 = stride + 2 * i + 1, stride + 2 * (i + 1) + 1
        faces.append([a0, a1, b1])
        faces.append([a0, b1, b0])
    # Bottom cap
    for i in range(nx):
        a0, a1 = 2 * i, 2 * (i + 1)
        b0, b1 = stride + 2 * i, stride + 2 * (i + 1)
        faces.append([a0, b1, a1])
        faces.append([a0, b0, b1])
    # Left cap
    faces.append([0, 1, stride + 1])
    faces.append([0, stride + 1, stride])
    # Right cap
    r0, r1 = 2 * nx, 2 * nx + 1
    faces.append([r0, stride + r1, r1])
    faces.append([r0, stride + r0, stride + r1])

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    m.fix_normals()
    m.visual = trimesh.visual.TextureVisuals(uv=compute_box_uvs(m, uv_scale))
    return m


def mirror_mesh(mesh: trimesh.Trimesh, axis: str = "x") -> trimesh.Trimesh:
    """Mirror a mesh across X, Y, or Z plane and preserve outward normals."""
    idx = {"x": 0, "y": 1, "z": 2}[axis.lower()]
    mat = np.eye(4)
    mat[idx, idx] = -1.0
    m = mesh.copy()
    m.apply_transform(mat)
    m.invert()
    m.fix_normals()
    return m


def join_meshes(meshes: Iterable[trimesh.Trimesh]) -> trimesh.Trimesh:
    """Join multiple Trimesh components into one."""
    items = list(meshes)
    if not items:
        raise ValueError("join_meshes requires at least one mesh")
    if len(items) == 1:
        return items[0]
    return trimesh.util.concatenate(items)
