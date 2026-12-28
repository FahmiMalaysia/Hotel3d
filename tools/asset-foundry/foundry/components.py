"""Reusable detailed component builders for Hotel3D Asset Foundry.

Built strictly on top of real geometry operators (`lathe`, `sweep_tube`,
`beveled_box`, `loft`, `solidify_shell`) — never fake box stand-ins.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple
import numpy as np
import trimesh

from .mesh_ops import (
    apply_transform,
    beveled_box,
    circle_ring,
    revolved_solid,
    rounded_rect_ring,
    sweep_tube,
)


def ferrule_leg(
    height: float = 0.36,
    top_radius: float = 0.024,
    bot_radius: float = 0.015,
    ferrule_height: float = 0.05,
    segments: int = 16,
) -> Tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """Return (wood_shaft, brass_ferrule) watertight pair sitting from y=0..height."""
    fh = max(0.01, min(float(ferrule_height), float(height) * 0.45))
    r_mid = float(bot_radius) + (float(top_radius) - float(bot_radius)) * (fh / float(height))
    ferrule = revolved_solid(
        [
            (float(bot_radius) * 0.92, 0.0),
            (float(bot_radius), 0.004),
            (r_mid, fh),
            (r_mid * 0.96, fh + 0.002),
        ],
        segments=segments,
        uv_scale=4.0,
    )
    shaft = revolved_solid(
        [
            (r_mid * 0.99, fh),
            (float(top_radius), float(height)),
        ],
        segments=segments,
        uv_scale=2.5,
    )
    return shaft, ferrule


def knob(
    radius: float = 0.016,
    height: float = 0.024,
    segments: int = 16,
) -> trimesh.Trimesh:
    """Turned circular knob / finial oriented along +Y from y=0..height."""
    r = float(radius)
    h = float(height)
    return revolved_solid(
        [
            (r * 0.42, 0.0),
            (r * 0.36, h * 0.32),
            (r * 0.85, h * 0.55),
            (r, h * 0.72),
            (r * 0.78, h * 0.92),
            (r * 0.35, h),
        ],
        segments=segments,
        uv_scale=6.0,
    )


def button(
    radius: float = 0.011,
    thickness: float = 0.007,
    segments: int = 14,
) -> trimesh.Trimesh:
    """Domed upholstery button or small push-button."""
    r = float(radius)
    t = float(thickness)
    return revolved_solid(
        [
            (r * 0.7, 0.0),
            (r, t * 0.35),
            (r * 0.88, t * 0.78),
            (r * 0.45, t),
        ],
        segments=segments,
        uv_scale=8.0,
    )


def drain_ring(
    outer_radius: float = 0.032,
    inner_radius: float = 0.021,
    height: float = 0.005,
    segments: int = 20,
) -> trimesh.Trimesh:
    """Metallic basin drain flange ring with recessed lip."""
    ro, ri, h = float(outer_radius), float(inner_radius), float(height)
    return revolved_solid(
        [
            (ro, 0.0),
            (ro, h * 0.7),
            (ro * 0.92, h),
            (ri, h),
            (ri, h * 0.25),
            (ri * 0.95, 0.0),
        ],
        segments=segments,
        uv_scale=6.0,
    )


def curved_spout(
    height: float = 0.14,
    reach: float = 0.13,
    radius: float = 0.011,
    segments: int = 14,
    arc_steps: int = 12,
) -> trimesh.Trimesh:
    """Gooseneck faucet spout rising along +Y and curving forward along +Z."""
    pts: List[List[float]] = []
    rise_h = float(height) * 0.55
    r_arc = float(reach) * 0.5
    pts.append([0.0, 0.0, 0.0])
    pts.append([0.0, rise_h, 0.0])
    for i in range(1, arc_steps + 1):
        t = (i / arc_steps) * np.pi
        z = r_arc * (1.0 - np.cos(t))
        y = rise_h + r_arc * np.sin(t)
        pts.append([0.0, y, z])
    pts.append([0.0, rise_h - 0.02, float(reach)])
    return sweep_tube(pts, radius=radius, segments=segments, cap_ends=True, uv_scale=4.0)


def lever_handle(
    length: float = 0.068,
    thickness: float = 0.009,
    width: float = 0.016,
) -> trimesh.Trimesh:
    """Sleek faucet or cabinet lever handle extending along +Z from origin."""
    base = revolved_solid(
        [
            (width * 0.75, 0.0),
            (width * 0.70, thickness * 2.1),
            (width * 0.55, thickness * 2.8),
        ],
        segments=14,
        uv_scale=6.0,
    )
    bar = beveled_box([width, thickness, length], bevel=thickness * 0.35, segments=2, uv_scale=4.0)
    bar = apply_transform(bar, position=(0.0, thickness * 2.0, length * 0.42))
    return trimesh.util.concatenate([base, bar])


def piping_loop(
    width: float,
    depth: float,
    corner_radius: float = 0.035,
    tube_radius: float = 0.006,
    y: float = 0.0,
    segments: int = 8,
) -> trimesh.Trimesh:
    """Rounded-rectangle upholstery piping cord loop in the XZ plane."""
    ring = rounded_rect_ring(width, depth, radius=corner_radius, corner_segments=4, y=y)
    # Close loop by repeating first point
    closed = np.vstack([ring, ring[0]])
    return sweep_tube(closed, radius=tube_radius, segments=segments, cap_ends=False, uv_scale=3.0)


def bracket(
    width: float = 0.032,
    height: float = 0.055,
    depth: float = 0.045,
    thickness: float = 0.006,
) -> trimesh.Trimesh:
    """L-shaped mounting bracket with two beveled arms."""
    vert = beveled_box([width, height, thickness], bevel=0.0015, segments=2, uv_scale=5.0)
    vert = apply_transform(vert, position=(0.0, height / 2.0, -depth / 2.0 + thickness / 2.0))
    horiz = beveled_box([width, thickness, depth], bevel=0.0015, segments=2, uv_scale=5.0)
    horiz = apply_transform(horiz, position=(0.0, thickness / 2.0, 0.0))
    return trimesh.util.concatenate([vert, horiz])


def harp_frame(
    height: float = 0.22,
    width: float = 0.14,
    tube_radius: float = 0.0032,
) -> trimesh.Trimesh:
    """Traditional wire lamp harp frame holding the lampshade finial."""
    hw = float(width) / 2.0
    h = float(height)
    pts = [
        [-hw * 0.35, 0.0, 0.0],
        [-hw * 0.85, h * 0.18, 0.0],
        [-hw, h * 0.52, 0.0],
        [-hw * 0.72, h * 0.86, 0.0],
        [0.0, h, 0.0],
        [hw * 0.72, h * 0.86, 0.0],
        [hw, h * 0.52, 0.0],
        [hw * 0.85, h * 0.18, 0.0],
        [hw * 0.35, 0.0, 0.0],
    ]
    return sweep_tube(pts, radius=tube_radius, segments=8, cap_ends=True, uv_scale=6.0)
