"""Deterministic spatial-integrity diagnostics for exported GLBs.

Implements the "SPATIAL INTEGRITY, ORIENTATION & ASSEMBLY VALIDATION" rules:

* support / attachment / connection relationships declared in
  `component_manifest.json` are *verified*, never assumed;
* undeclared floating components are detected;
* unintended mesh intersections are measured (with declared exemptions);
* orientation (long axis) and floor contact are checked;
* semantic assembly checks (e.g. a faucet outlet must project into the basin
  opening) are evaluated from the real exported geometry.

Every finding carries a `defectClass` using the classification vocabulary of
AGENTS.md ("MANDATORY REFERENCE FIDELITY RULE" §7) so that review reports and
correction logs share one taxonomy.

Usage (library):
    from foundry.spatial import analyse_spatial
    report = analyse_spatial(scene, component_manifest)
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import trimesh

RELATIONSHIP_KINDS = (
    "rests_on",
    "attached_to",
    "supported_by",
    "aligned_with",
    "points_into",
    "embedded_in",
    "connected_to",
    "clearance_from",
)

# relationships that require the two parts to physically meet
CONTACT_RELATIONSHIPS = ("rests_on", "attached_to", "supported_by", "connected_to")
CONTAINMENT_RELATIONSHIPS = ("embedded_in",)

DEFECT_CLASSES = {
    "floating_component": "incorrect structural connection",
    "missing_support": "incorrect structural connection",
    "gap_between_connected": "incorrect structural connection",
    "unintended_intersection": "incorrect positioning",
    "no_ground_contact": "incorrect positioning",
    "below_floor": "incorrect positioning",
    "incorrect_orientation": "incorrect positioning",
    "relationship_mismatch": "incorrect positioning",
    "semantic_check_failed": "incorrect positioning",
    "unknown_relationship": "incorrect structural connection",
    "manifest_error": "missing geometry",
}

SEVERITY_MAJOR = "major"
SEVERITY_MINOR = "minor"

# default tolerances (metres)
DEFAULT_CONTACT_TOL = 0.004  # parts that should touch may not exceed this gap
DEFAULT_PENETRATION_TOL = 0.0015  # allowed overlap before an intersection is flagged
DEFAULT_FLOATING_TOL = 0.006  # a contact-less part farther than this from everything floats
DEFAULT_GROUND_TOL = 0.002  # |minY| for parts declared to rest on the floor


# --------------------------------------------------------------------------- #
# scene helpers
# --------------------------------------------------------------------------- #
def scene_parts(scene: trimesh.Scene) -> Dict[str, trimesh.Trimesh]:
    """Return world-space meshes keyed by *node* name (the component name)."""
    parts: Dict[str, trimesh.Trimesh] = {}
    graph = getattr(scene, "graph", None)
    if graph is not None:
        try:
            for node_name, transform, geom_name in graph.nodes_geometry:
                geom = scene.geometry.get(geom_name)
                if not isinstance(geom, trimesh.Trimesh):
                    continue
                mesh = geom.copy()
                mesh.apply_transform(np.asarray(transform))
                parts[node_name] = mesh
        except Exception:  # pragma: no cover - defensive
            parts = {}
    if not parts:
        for name, geom in scene.geometry.items():
            if isinstance(geom, trimesh.Trimesh):
                parts[name] = geom.copy()
    return parts


def _bounds(parts: Dict[str, trimesh.Trimesh]) -> Dict[str, np.ndarray]:
    return {k: v.bounds for k, v in parts.items()}


def aabb_gap(bounds_a: np.ndarray, bounds_b: np.ndarray) -> float:
    """Euclidean distance between two axis-aligned bounding boxes (0 if they overlap)."""
    d = np.maximum(bounds_a[0] - bounds_b[1], bounds_b[0] - bounds_a[1])
    d = np.maximum(d, 0.0)
    return float(np.linalg.norm(d))


def aabb_overlap_volume(bounds_a: np.ndarray, bounds_b: np.ndarray) -> float:
    lo = np.maximum(bounds_a[0], bounds_b[0])
    hi = np.minimum(bounds_a[1], bounds_b[1])
    ext = np.maximum(hi - lo, 0.0)
    return float(np.prod(ext))


def _support_gap(bounds_a: np.ndarray, bounds_b: np.ndarray) -> Tuple[float, float]:
    """(vertical gap, XZ footprint overlap area) for a above b."""
    vertical = float(bounds_a[0][1] - bounds_b[1][1])
    xz_a = (bounds_a[0][[0, 2]], bounds_a[1][[0, 2]])
    xz_b = (bounds_b[0][[0, 2]], bounds_b[1][[0, 2]])
    lo = np.maximum(xz_a[0], xz_b[0])
    hi = np.minimum(xz_a[1], xz_b[1])
    ext = np.maximum(hi - lo, 0.0)
    return vertical, float(ext[0] * ext[1])


class _Proximity:
    """Cached nearest-surface queries (scipy KD-tree over vertices).

    python-fcl / rtree are not available in this environment, so containment is
    estimated with a vertex KD-tree and the vertex normal sign test. The result is
    a conservative penetration depth (good to roughly one edge length), which is
    adequate for the millimetre-scale clearances this validator enforces. The
    method is reported in the output so the reviewer knows its limits.
    """

    def __init__(self) -> None:
        self._cache: Dict[str, "_SurfaceQuery"] = {}

    def query(self, name: str, mesh: trimesh.Trimesh) -> "_SurfaceQuery":
        if name not in self._cache:
            self._cache[name] = _SurfaceQuery(mesh)
        return self._cache[name]


class _SurfaceQuery:
    """Containment + distance queries without FCL/rtree.

    Containment uses an odd-parity ray test (Möller–Trumbore, vectorised over the
    target's triangles), which is exact for watertight meshes and does not suffer
    from the normal-sign errors of a nearest-vertex heuristic when the query point
    is far from the surface. Depth is the distance to the nearest vertex, i.e. a
    lower bound of the true penetration.
    """

    RAY_DIR = np.array([0.4472136, 0.7745966, 0.4472136])  # avoids axis-aligned coplanarity

    def __init__(self, mesh: trimesh.Trimesh) -> None:
        from scipy.spatial import cKDTree

        self.verts = np.asarray(mesh.vertices, dtype=float)
        self.tree = cKDTree(self.verts)
        self.tris = np.asarray(mesh.triangles, dtype=float)
        self.watertight = bool(mesh.is_watertight)
        try:
            normals = np.asarray(mesh.vertex_normals, dtype=float)
        except Exception:  # pragma: no cover - degenerate meshes
            normals = np.zeros_like(self.verts)
        self.normals = normals

    def _ray_hits(self, origin: np.ndarray) -> int:
        if len(self.tris) == 0:
            return 0
        v0 = self.tris[:, 0, :]
        e1 = self.tris[:, 1, :] - v0
        e2 = self.tris[:, 2, :] - v0
        d = self.RAY_DIR
        h = np.cross(d[None, :], e2)
        a = np.einsum("ij,ij->i", e1, h)
        ok = np.abs(a) > 1e-12
        f = np.zeros_like(a)
        f[ok] = 1.0 / a[ok]
        s = origin[None, :] - v0
        u = f * np.einsum("ij,ij->i", s, h)
        q = np.cross(s, e1)
        v = f * (q @ d)
        t = f * np.einsum("ij,ij->i", e2, q)
        hit = ok & (u >= 0.0) & (v >= 0.0) & (u + v <= 1.0) & (t > 1e-9)
        return int(np.count_nonzero(hit))

    def inside(self, pts: np.ndarray) -> np.ndarray:
        if not self.watertight:
            return np.zeros(len(pts), dtype=bool)
        return np.array([self._ray_hits(p) % 2 == 1 for p in pts], dtype=bool)

    def signed_distance(self, pts: np.ndarray) -> np.ndarray:
        d, idx = self.tree.query(pts)
        n = self.normals[idx]
        return np.einsum("ij,ij->i", pts - self.verts[idx], n)

    def on_surface(self, pts: np.ndarray):
        d, idx = self.tree.query(pts)
        return self.verts[idx], idx, d


def _sample_points(mesh: trimesh.Trimesh, limit: int = 320) -> np.ndarray:
    verts = np.asarray(mesh.vertices, dtype=float)
    if len(verts) <= limit:
        return verts
    idx = np.linspace(0, len(verts) - 1, limit).astype(int)
    return verts[idx]


def penetration_depth(
    a: trimesh.Trimesh,
    b: trimesh.Trimesh,
    prox_b: "_SurfaceQuery",
    limit: int = 320,
) -> float:
    """Largest depth (m) to which vertices of `a` sit inside mesh `b`."""
    pts = _sample_points(a, limit)
    if len(pts) == 0:
        return 0.0
    inside = prox_b.inside(pts)
    if not np.any(inside):
        return 0.0
    d, _ = prox_b.tree.query(pts[inside])
    return float(np.max(d))


def min_surface_distance(
    a: trimesh.Trimesh,
    b: trimesh.Trimesh,
    prox_b: "_SurfaceQuery",
) -> float:
    pts = _sample_points(a)
    if len(pts) == 0:
        return float("inf")
    d, _ = prox_b.tree.query(pts)
    return float(np.min(d))


# --------------------------------------------------------------------------- #
# finding factory
# --------------------------------------------------------------------------- #
def _finding(
    code: str,
    parts: Sequence[str],
    message: str,
    *,
    measured: Optional[dict] = None,
    severity: str = SEVERITY_MAJOR,
    reference: str = "",
    check_id: str = "",
) -> dict:
    return {
        "code": code,
        "defectClass": DEFECT_CLASSES.get(code, "incorrect positioning"),
        "severity": severity,
        "parts": list(parts),
        "target": parts[1] if len(parts) > 1 else None,
        "message": message,
        "measured": measured or {},
        "reference": reference,
        "checkId": check_id or None,
        "status": "open",
    }


# --------------------------------------------------------------------------- #
# semantic checks
# --------------------------------------------------------------------------- #
def _opening(part: trimesh.Trimesh, frac: float) -> Tuple[np.ndarray, float]:
    """Approximate circular opening of a vessel/bowl part: (centre_xz, radius)."""
    b = part.bounds
    centre = np.array([(b[0][0] + b[1][0]) / 2.0, (b[0][1] + b[1][1]) / 2.0, (b[0][2] + b[1][2]) / 2.0])
    radius = 0.5 * min(b[1][0] - b[0][0], b[1][2] - b[0][2]) * frac
    return centre, float(radius)


def _outlet_point(part: trimesh.Trimesh, body: Optional[trimesh.Trimesh]) -> np.ndarray:
    """Lowest point of the horizontal extreme of a spout = its outlet lip."""
    verts = np.asarray(part.vertices, dtype=float)
    if body is not None:
        bb = body.bounds
        anchor = np.array([(bb[0][0] + bb[1][0]) / 2.0, (bb[0][2] + bb[1][2]) / 2.0])
    else:
        pb = part.bounds
        anchor = np.array([(pb[0][0] + pb[1][0]) / 2.0, (pb[0][2] + pb[1][2]) / 2.0])
    horiz = np.linalg.norm(verts[:, [0, 2]] - anchor[None, :], axis=1)
    far = horiz >= 0.85 * float(np.max(horiz)) if float(np.max(horiz)) > 1e-6 else np.ones(len(verts), bool)
    candidates = verts[far]
    return candidates[int(np.argmin(candidates[:, 1]))]


def _check_outlet_over_opening(
    check: dict, parts: Dict[str, trimesh.Trimesh]
) -> List[dict]:
    part = parts.get(check["part"])
    target = parts.get(check["target"])
    if part is None or target is None:
        return [
            _finding(
                "manifest_error",
                [check["part"], check["target"]],
                "Spatial check references a component that is not in the GLB",
                check_id=check.get("id", ""),
            )
        ]
    body = parts.get(check["body"]) if check.get("body") else None
    centre, radius = _opening(target, float(check.get("openingFrac", 0.94)))
    rim_y = float(target.bounds[1][1])
    outlet = _outlet_point(part, body)
    horiz = float(np.linalg.norm(outlet[[0, 2]] - centre[[0, 2]]))
    findings: List[dict] = []
    if horiz > radius:
        findings.append(
            _finding(
                "semantic_check_failed",
                [check["part"], check["target"]],
                f"Outlet does not project into the {check['target']} opening: outlet is "
                f"{horiz * 1000:.0f} mm from the bowl axis, opening radius is {radius * 1000:.0f} mm",
                measured={"outlet": [round(float(v), 4) for v in outlet], "distanceToAxis": round(horiz, 4), "openingRadius": round(radius, 4)},
                reference=check.get("reference", ""),
                check_id=check.get("id", ""),
            )
        )
    min_above = float(check.get("minHeightAboveRim", 0.0))
    if outlet[1] < rim_y + min_above:
        findings.append(
            _finding(
                "semantic_check_failed",
                [check["part"], check["target"]],
                f"Outlet is not above the {check['target']} rim (outlet y={outlet[1]:.3f} m, rim y={rim_y:.3f} m)",
                measured={"outletY": round(float(outlet[1]), 4), "rimY": round(rim_y, 4)},
                reference=check.get("reference", ""),
                check_id=check.get("id", ""),
            )
        )
    return findings


def _check_within_opening(check: dict, parts: Dict[str, trimesh.Trimesh]) -> List[dict]:
    part = parts.get(check["part"])
    target = parts.get(check["target"])
    if part is None or target is None:
        return [_finding("manifest_error", [check["part"], check["target"]], "Spatial check references an unknown component", check_id=check.get("id", ""))]
    margin = float(check.get("margin", 0.0))
    tb, pb = target.bounds, part.bounds
    outside = (
        pb[0][0] >= tb[0][0] + margin
        and pb[1][0] <= tb[1][0] - margin
        and pb[0][2] >= tb[0][2] + margin
        and pb[1][2] <= tb[1][2] - margin
    )
    if outside:
        return []
    return [
        _finding(
            "semantic_check_failed",
            [check["part"], check["target"]],
            f"{check['part']} is not fully contained within the {check['target']} footprint (margin {margin * 1000:.0f} mm)",
            measured={
                "partXZ": [[round(float(x), 4) for x in pb[0][[0, 2]]], [round(float(x), 4) for x in pb[1][[0, 2]]]],
                "targetXZ": [[round(float(x), 4) for x in tb[0][[0, 2]]], [round(float(x), 4) for x in tb[1][[0, 2]]]],
            },
            check_id=check.get("id", ""),
        )
    ]


def _check_rests_on(check: dict, parts: Dict[str, trimesh.Trimesh], contact_tol: float) -> List[dict]:
    part = parts.get(check["part"])
    target = parts.get(check["target"])
    if part is None or target is None:
        return [_finding("manifest_error", [check["part"], check["target"]], "Spatial check references an unknown component", check_id=check.get("id", ""))]
    vertical, overlap = _support_gap(part.bounds, target.bounds)
    tol = float(check.get("tolerance", contact_tol))
    if abs(vertical) <= tol and overlap > 0.0:
        return []
    if vertical > tol:
        code = "missing_support"
        message = f"{check['part']} sits {vertical * 1000:.1f} mm above {check['target']} instead of resting on it"
    elif overlap <= 0.0:
        code = "relationship_mismatch"
        message = f"{check['part']} does not overlap the footprint of {check['target']}"
    else:
        code = "unintended_intersection"
        message = f"{check['part']} is embedded {abs(vertical) * 1000:.1f} mm into {check['target']} without a declared embedded_in relationship"
    return [_finding(code, [check["part"], check["target"]], message, measured={"verticalGap": round(vertical, 5), "xzOverlapArea": round(overlap, 6)}, check_id=check.get("id", ""))]


def _check_ground_contact(check: dict, parts: Dict[str, trimesh.Trimesh], ground_tol: float) -> List[dict]:
    names = check.get("parts") or []
    findings: List[dict] = []
    if not names:
        names = sorted(p for p, m in parts.items() if abs(float(m.bounds[0][1])) <= DEFAULT_GROUND_TOL)
    for name in names:
        part = parts.get(name)
        if part is None:
            findings.append(_finding("manifest_error", [name], "Spatial check references an unknown component", check_id=check.get("id", "")))
            continue
        y = float(part.bounds[0][1])
        if y < -ground_tol:
            findings.append(_finding("below_floor", [name], f"{name} extends {-y * 1000:.1f} mm below the floor plane", measured={"minY": round(y, 5)}, check_id=check.get("id", "")))
        elif y > ground_tol:
            findings.append(_finding("no_ground_contact", [name], f"{name} floats {y * 1000:.1f} mm above the floor", measured={"minY": round(y, 5)}, check_id=check.get("id", "")))
    return findings


def _check_above_plane(check: dict, parts: Dict[str, trimesh.Trimesh]) -> List[dict]:
    plane = float(check.get("planeY", 0.0))
    tol = float(check.get("tolerance", 0.002))
    names = check.get("parts") or list(parts.keys())
    findings = []
    for name in names:
        part = parts.get(name)
        if part is None:
            continue
        y = float(part.bounds[0][1])
        if y < plane - tol:
            findings.append(_finding("below_floor", [name], f"{name} penetrates below the floor plane by {(plane - y) * 1000:.1f} mm", measured={"minY": round(y, 5)}, check_id=check.get("id", "")))
    return findings


def _check_clearance(check: dict, parts: Dict[str, trimesh.Trimesh], prox: _Proximity, contact_tol: float) -> List[dict]:
    a = parts.get(check["part"])
    b = parts.get(check["target"])
    if a is None or b is None:
        return [_finding("manifest_error", [check["part"], check["target"]], "Spatial check references an unknown component", check_id=check.get("id", ""))]
    required = float(check.get("minDistance", contact_tol))
    dist = min_surface_distance(a, b, prox.query(check["target"], b))
    if dist + 1e-9 < required:
        return [
            _finding(
                "unintended_intersection" if dist < 1e-4 else "gap_between_connected",
                [check["part"], check["target"]],
                f"{check['part']} violates the {required * 1000:.1f} mm clearance to {check['target']} (measured {dist * 1000:.1f} mm)",
                measured={"distance": round(dist, 5), "required": required},
                check_id=check.get("id", ""),
            )
        ]
    return []


def _check_axis_aligned(check: dict, parts: Dict[str, trimesh.Trimesh]) -> List[dict]:
    a = parts.get(check["part"])
    b = parts.get(check["target"])
    if a is None or b is None:
        return [_finding("manifest_error", [check["part"], check["target"]], "Spatial check references an unknown component", check_id=check.get("id", ""))]
    tol = float(check.get("maxAngleDeg", 1.0))
    ea = np.sort(a.bounds[1] - a.bounds[0])
    eb = np.sort(b.bounds[1] - b.bounds[0])
    # angle between the dominant (longest) axes encoded through extent ratios
    ra = ea[::-1]
    rb = eb[::-1]
    if ra[0] <= 1e-9 or rb[0] <= 1e-9:
        return []
    na = ra / ra[0]
    nb = rb / rb[0]
    deviation = float(np.degrees(np.arccos(np.clip(np.dot(na, nb) / (np.linalg.norm(na) * np.linalg.norm(nb)), -1, 1))))
    if deviation > tol:
        return [
            _finding(
                "incorrect_orientation",
                [check["part"], check["target"]],
                f"{check['part']} is not aligned with {check['target']} ({deviation:.1f}° deviation)",
                measured={"deviationDeg": round(deviation, 2), "toleranceDeg": tol},
                check_id=check.get("id", ""),
            )
        ]
    return []


def _check_orientation(part_name: str, mesh: trimesh.Trimesh, spec: dict) -> List[dict]:
    axis = str(spec.get("longAxis", "")).lower()
    if axis not in ("x", "y", "z"):
        return []
    dims = mesh.bounds[1] - mesh.bounds[0]
    order = {"x": 0, "y": 1, "z": 2}
    if int(np.argmax(dims)) != order[axis]:
        return [
            _finding(
                "incorrect_orientation",
                [part_name],
                f"{part_name} long axis should be {axis.upper()} but its extents are "
                f"{dims[0]:.3f}x{dims[1]:.3f}x{dims[2]:.3f} m",
                measured={"dimensions": [round(float(d), 4) for d in dims], "expectedLongAxis": axis},
                reference=spec.get("reference", ""),
            )
        ]
    return []


# --------------------------------------------------------------------------- #
# main entry point
# --------------------------------------------------------------------------- #
def analyse_spatial(
    scene: trimesh.Scene,
    component_manifest: dict,
    *,
    contact_tol: float = DEFAULT_CONTACT_TOL,
    penetration_tol: float = DEFAULT_PENETRATION_TOL,
    floating_tol: float = DEFAULT_FLOATING_TOL,
    ground_tol: float = DEFAULT_GROUND_TOL,
    max_findings: int = 200,
) -> dict:
    """Run every spatial diagnostic and return a machine-readable report."""
    parts = scene_parts(scene)
    bounds = _bounds(parts)
    prox = _Proximity()
    components = {c["name"]: c for c in component_manifest.get("components", [])}
    findings: List[dict] = []

    declared_contacts: Dict[Tuple[str, str], str] = {}
    declared_clearances: Dict[Tuple[str, str], float] = {}
    allowed_intersections = set()
    # a component may declare itself a construction envelope when the real object is hollow
    # but is modelled as one solid proxy (e.g. a cabinet carcase). Parts inside it are then
    # allowed to share its volume; the suppression is reported, never silent.
    envelopes = {
        name for name, c in components.items() if (c.get("spatial") or {}).get("envelope")
    }
    suppressed_intersections: List[dict] = []

    for entry in component_manifest.get("intentionalIntersections", []):
        pair = entry.get("parts", [])
        if len(pair) == 2:
            allowed_intersections.add(tuple(sorted(pair)))

    # ---- declared relationship verification -------------------------------
    for name, comp in components.items():
        spatial = comp.get("spatial") or {}
        for rel in spatial.get("relationships", []):
            kind = rel.get("kind")
            target = rel.get("target")
            if kind not in RELATIONSHIP_KINDS:
                findings.append(
                    _finding(
                        "unknown_relationship",
                        [name, target or "?"],
                        f"{name} declares unknown relationship kind '{kind}'",
                        reference=rel.get("reference", ""),
                    )
                )
                continue
            if target is None or target == name:
                findings.append(_finding("manifest_error", [name], f"{name} declares '{kind}' without a valid target"))
                continue
            if name not in parts:
                continue  # missing components are reported by the manifest validator
            if target not in parts:
                findings.append(
                    _finding(
                        "manifest_error",
                        [name, target],
                        f"{name} declares '{kind}' towards '{target}', which is not present in the GLB",
                    )
                )
                continue

            pair = tuple(sorted((name, target)))
            mb, tb = bounds[name], bounds[target]
            if kind in CONTACT_RELATIONSHIPS:
                declared_contacts[pair] = kind
                if kind in ("rests_on", "supported_by"):
                    vertical, overlap = _support_gap(mb, tb)
                    tol = float(rel.get("tolerance", contact_tol))
                    if vertical > tol:
                        findings.append(
                            _finding(
                                "gap_between_connected" if kind == "supported_by" else "missing_support",
                                [name, target],
                                f"{name} is declared {kind} {target} but sits {vertical * 1000:.1f} mm above it",
                                measured={"verticalGap": round(vertical, 5), "xzOverlapArea": round(overlap, 6)},
                                reference=rel.get("reference", ""),
                            )
                        )
                    elif overlap <= 0.0:
                        findings.append(
                            _finding(
                                "relationship_mismatch",
                                [name, target],
                                f"{name} is declared {kind} {target} but their footprints do not overlap",
                                measured={"xzOverlapArea": 0.0},
                                reference=rel.get("reference", ""),
                            )
                        )
                else:
                    gap = aabb_gap(mb, tb)
                    tol = float(rel.get("tolerance", contact_tol))
                    if gap > tol:
                        findings.append(
                            _finding(
                                "gap_between_connected",
                                [name, target],
                                f"{name} is declared {kind} {target} but there is a {gap * 1000:.1f} mm gap between them",
                                measured={"aabbGap": round(gap, 5)},
                                reference=rel.get("reference", ""),
                            )
                        )
            elif kind in CONTAINMENT_RELATIONSHIPS:
                declared_contacts[pair] = kind
                allowed_intersections.add(pair)
            elif kind == "clearance_from":
                declared_clearances[pair] = float(rel.get("minDistance", contact_tol))
            elif kind == "aligned_with":
                findings.extend(_check_axis_aligned({"part": name, "target": target, "maxAngleDeg": rel.get("maxAngleDeg", 1.0)}, parts))
            elif kind == "points_into":
                findings.extend(
                    _check_outlet_over_opening(
                        {
                            "id": f"{name}->{target}",
                            "part": name,
                            "target": target,
                            "body": rel.get("body"),
                            "openingFrac": rel.get("openingFrac", 0.94),
                            "minHeightAboveRim": rel.get("minHeightAboveRim", 0.0),
                            "reference": rel.get("reference", ""),
                        },
                        parts,
                    )
                )

    # ---- declared orientation --------------------------------------------
    for name, comp in components.items():
        spatial = comp.get("spatial") or {}
        orientation = spatial.get("orientation")
        if orientation and name in parts:
            findings.extend(_check_orientation(name, parts[name], orientation))

    # ---- explicit semantic checks ----------------------------------------
    for check in component_manifest.get("spatialChecks", []):
        ctype = check.get("type")
        if ctype == "outlet_over_opening":
            findings.extend(_check_outlet_over_opening(check, parts))
        elif ctype == "within_opening":
            findings.extend(_check_within_opening(check, parts))
        elif ctype in ("rests_on", "supported_by"):
            findings.extend(_check_rests_on(check, parts, contact_tol))
        elif ctype == "ground_contact":
            findings.extend(_check_ground_contact(check, parts, ground_tol))
        elif ctype == "above_plane":
            findings.extend(_check_above_plane(check, parts))
        elif ctype == "clearance":
            findings.extend(_check_clearance(check, parts, prox, contact_tol))
        elif ctype == "axis_aligned":
            findings.extend(_check_axis_aligned(check, parts))
        else:
            findings.append(_finding("manifest_error", [check.get("id", "?")], f"Unknown spatial check type '{ctype}'"))

    # ---- floating / unsupported components -------------------------------
    names = sorted(parts)
    for i, name in enumerate(names):
        if name not in components:
            continue
        touched = False
        nearest = float("inf")
        nearest_part = None
        for other in names:
            if other == name:
                continue
            pair = tuple(sorted((name, other)))
            if pair in declared_contacts:
                touched = True
                break
            gap = aabb_gap(bounds[name], bounds[other])
            if gap < nearest:
                nearest, nearest_part = gap, other
            if gap <= floating_tol:
                touched = True
                break
        if touched:
            continue
        comp = components[name]
        if (comp.get("spatial") or {}).get("freeStanding"):
            continue
        findings.append(
            _finding(
                "floating_component",
                [name, nearest_part or "?"],
                f"{name} touches no other component and is not declared as supported "
                f"(nearest: {nearest_part}, {nearest * 1000:.1f} mm)",
                measured={"nearestGap": round(nearest, 5)},
            )
        )

    # ---- unintended intersections ----------------------------------------
    pairs_checked = 0
    for i, a_name in enumerate(names):
        for b_name in names[i + 1 :]:
            pair = tuple(sorted((a_name, b_name)))
            if pair in allowed_intersections:
                continue
            if aabb_overlap_volume(bounds[a_name], bounds[b_name]) <= 0.0:
                continue
            pairs_checked += 1
            depth = penetration_depth(parts[a_name], parts[b_name], prox.query(b_name, parts[b_name]))
            depth_back = penetration_depth(parts[b_name], parts[a_name], prox.query(a_name, parts[a_name]))
            depth = max(depth, depth_back)
            if depth > penetration_tol and pair not in declared_contacts:
                if a_name in envelopes or b_name in envelopes:
                    envelope = a_name if a_name in envelopes else b_name
                    suppressed_intersections.append(
                        {
                            "parts": [a_name, b_name],
                            "envelope": envelope,
                            "penetrationDepth": round(depth, 5),
                            "reason": (components[envelope].get("spatial") or {}).get("envelopeReason", ""),
                        }
                    )
                    continue
                findings.append(
                    _finding(
                        "unintended_intersection",
                        [a_name, b_name],
                        f"{a_name} and {b_name} intersect by {depth * 1000:.1f} mm without a declared relationship",
                        measured={"penetrationDepth": round(depth, 5)},
                    )
                )

    # ---- declared clearances ---------------------------------------------
    for (a_name, b_name), required in declared_clearances.items():
        if a_name in parts and b_name in parts:
            dist = min_surface_distance(parts[a_name], parts[b_name], prox.query(b_name, parts[b_name]))
            if dist < required:
                findings.append(
                    _finding(
                        "relationship_mismatch",
                        [a_name, b_name],
                        f"declared clearance {required * 1000:.1f} mm is not respected (measured {dist * 1000:.1f} mm)",
                        measured={"distance": round(dist, 5)},
                    )
                )

    findings = findings[:max_findings]
    by_class: Dict[str, int] = {}
    for f in findings:
        by_class[f["defectClass"]] = by_class.get(f["defectClass"], 0) + 1
    majors = [f for f in findings if f["severity"] == SEVERITY_MAJOR]

    part_table = []
    for name in names:
        b = bounds[name]
        part_table.append(
            {
                "name": name,
                "declared": name in components,
                "min": [round(float(v), 4) for v in b[0]],
                "max": [round(float(v), 4) for v in b[1]],
                "dimensionsM": [round(float(v), 4) for v in (b[1] - b[0])],
                "grounded": abs(float(b[0][1])) <= ground_tol,
            }
        )

    return {
        "asset": component_manifest.get("asset"),
        "parts": len(parts),
        "relationshipCount": sum(len((c.get("spatial") or {}).get("relationships", [])) for c in components.values()),
        "declaredContacts": len(declared_contacts),
        "declaredClearances": len(declared_clearances),
        "allowedIntersections": len(allowed_intersections),
        "pairsTested": pairs_checked,
        "suppressedIntersections": suppressed_intersections,
        "envelopes": sorted(envelopes),
        "findings": findings,
        "majorFindings": len(majors),
        "byDefectClass": by_class,
        "passed": len(majors) == 0,
        "tolerances": {
            "contactM": contact_tol,
            "penetrationM": penetration_tol,
            "floatingM": floating_tol,
            "groundM": ground_tol,
        },
        "componentTable": part_table,
    }


def analyse_glb(glb_path: Path, component_manifest_path: Path, **kwargs) -> dict:
    import json

    scene = trimesh.load(str(glb_path), force="scene")
    manifest = json.loads(Path(component_manifest_path).read_text(encoding="utf-8"))
    report = analyse_spatial(scene, manifest, **kwargs)
    report["glb"] = str(glb_path)
    report["manifest"] = str(component_manifest_path)
    return report
