# Hotel3D — Reusable Python Modeling Techniques

Reference guide for `tools/asset-foundry/foundry/mesh_ops.py` and `tools/asset-foundry/foundry/components.py`.

## Core Shape Operators (`foundry/mesh_ops.py`)
- **`beveled_box(size, bevel, segments, uv_scale)`** — chamfered rectangular solids (frames, cabinets, bezels, plinths, monitor bodies).
- **`revolved_solid(profile, segments, uv_scale)`** — closed watertight rotational solid around Y-axis (lamp bases, stems, knobs, finials, buttons, faucet collars).
- **`lathe(profile, segments, uv_scale, cap_ends)`** — rotational surface with optional caps and automatic degenerate-triangle cleanup.
- **`solidify_shell(mesh, thickness, radial_axis, uv_scale)`** — adds real wall thickness to open shells (lampshades, basins, hoods) so exterior faces point outward and interior faces point inward without `DoubleSide`.
- **`loft(rings, cap_ends, uv_scale)`** — smooth loft between multiple equal-count 3D rings.
- **`extrude_profile(profile_xz, height, uv_scale)`** — vertical extrusion of any 2D XZ polygon.
- **`sweep_tube(path, radius, segments, cap_ends, uv_scale)`** — parallel-transport swept tube along 3D paths (cables, pipes, handles, spouts, upholstery piping).
- **`sculpted_cushion(size, segments, roundness, pinch_seam, uv_scale)`** — plump superellipsoid cushion/pillow with outward-verified winding.
- **`draped_duvet(width, length, thickness, drop, fold_depth, segments, uv_scale)`** — solidified draped cloth shell.
- **`curved_headboard(width, height, depth, arch_height, segments, uv_scale)`** — arched beveled panel.
- **`mirror_mesh(mesh, axis)`** — reflects geometry across X/Y/Z while guaranteeing outward normals on both closed and open meshes.

## Reusable Detail Components (`foundry/components.py`)
- **`ferrule_leg()`** — tapered wooden leg + brass ferrule pair.
- **`knob()`** — turned circular knob / finial.
- **`button()`** — domed upholstery or push button.
- **`drain_ring()`** — metallic drain/overflow bezel ring.
- **`curved_spout()`** — gooseneck faucet spout via `sweep_tube`.
- **`lever_handle()`** — faucet or cabinet lever handle.
- **`piping_loop()`** — rounded-rectangle upholstery piping cord.
- **`bracket()`** — L-shaped mounting bracket.
- **`harp_frame()`** — wire lamp harp frame.

## Face-Orientation Guarantees
- **`remove_degenerate_faces(mesh)`** drops zero-area triangles while preserving UVs.
- **`ensure_outward_normals(mesh, radial_axis=None, prefer_centroid=True)`** checks signed volume for watertight solids and area-weighted normal dot products for open meshes.
- **Never** globally enable `DoubleSide` in materials or exporters.
