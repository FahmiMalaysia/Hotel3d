# Hotel3D — Permanent 3D Modeling Standard

**This document is the single source of truth for all 3D modeling tasks in Hotel3D.**

## MANDATORY REFERENCE-DRIVEN MODELING WORKFLOW

Every future AI agent creating or modifying a 3D asset MUST follow these 9 stages in order:

### Stage 1 — Generate a Six-View Reference Sheet
Before modeling, generate one high-resolution AI reference sheet showing the **same object** from six orthographic directions in a **3-column x 2-row** layout:

| Position | View |
| :--- | :--- |
| Top-left | Front |
| Top-middle | Rear |
| Top-right | Left |
| Bottom-left | Right |
| Bottom-middle | Top |
| Bottom-right | Bottom |

Requirements: identical proportions and component positions across all views, neutral background, no perspective distortion, no decorative text or extra props.

### Stage 2 — Analyze Everything in the Reference Image
Break every visible element into three detail levels:
- **Level A — Primary components**: large volumes defining the silhouette.
- **Level B — Secondary components**: smaller structural features (stands, rails, drawers, bezels, spouts, handles).
- **Level C — Micro-details**: buttons, indicator LEDs, ports, vents, screws, hinges, piping, seams, borders, rubber feet, cable connections.

Do not omit visible Level B or Level C components simply because they take extra work.

### Stage 3 — Create a Complete Component Manifest
Write `reference_analysis.md` and `component_manifest.json` (conforming to `tools/asset-foundry/templates/component_manifest.schema.json`) before writing geometry code. Record every component's name, detail level (A/B/C), reference view, approximate position, relative size, shape description, material ID, modeling technique, and status.

### Stage 4 — Create a Material Manifest
Write `material_manifest.json` (conforming to `tools/asset-foundry/templates/material_manifest.schema.json`) documenting every visually distinct material (never use one generic material for a multi-material object).

### Stage 5 — Construct the Model in Python
Write a modular script under `tools/asset-foundry/models/<asset_name>.py` exposing `build_model(registry)` using the upgraded Asset Foundry backend (`foundry/mesh_ops.py` and `foundry/components.py`). Every component must have an independent node name matching `component_manifest.json`.

### Stage 6 — Apply Reference-Matched Textures
Use real AI-generated texture images (saved under `tools/asset-foundry/textures/`) where textured materials are needed. Match color, roughness, metallic finish, grain/weave, UV scale, and direction. **Maximum combined unique texture budget: 600 KB per asset.**

### Stage 6R — Near-Reference Reproduction Target (applies to every stage)

The goal is the **specific object in the original reference**, not another object of its category.
Preserve the distinctive silhouette, profiles, proportions, curvature, component dimensions and
placement, structural connections, small visible details, material distribution and surface
appearance. Mobile-level optimization is allowed only where it does not remove visual identity:
decimate invisible geometry first, never distinctive structural features. A generic box/cylinder
substitute for a curved, tapered or irregular component that is visible in the reference is a defect.

Insist on measured fidelity: derive the model's dimensions from measuring the reference image
(pixel ratios against a known dimension), write the numbers into the model file as named constants,
and keep them for the audit. Do not eyeball proportions.

### Stage 7 — Completion & Manifest Validation Before Export
Run `foundry/manifest_validator.py` against the exported GLB and manifests. Verify:
- Every required component in `component_manifest.json` exists in the GLB.
- Every material slot matches `material_manifest.json`.
- Zero inverted exterior faces (`hasInvertedFaces == False`).
- Zero degenerate triangles, zero non-manifold edges, zero `DoubleSide` workarounds.
- All parts have UVs and the asset is grounded at `Y = 0`.
- Total unique texture bytes `<= 600 KB`.

### Stage 7S — Spatial Integrity Validation (before export is complete)

Every component declares its spatial relationships in `component_manifest.json`:

```json
"spatial": {
  "relationships": [{"kind": "attached_to", "target": "countertop", "reference": "faucet bedded on the top"}],
  "orientation": {"longAxis": "y"},
  "envelope": false
}
```

Vocabulary: `rests_on`, `attached_to`, `supported_by`, `aligned_with`, `points_into`, `embedded_in`,
`connected_to`, `clearance_from`. Real construction overlaps go into `intentionalIntersections` (or
`embedded_in`) **with a reason read off the reference**; a component modelled as one solid proxy for
a hollow object may set `"envelope": true` + `envelopeReason`, and suppressed pairs are listed in the
spatial report. Semantic assembly checks (`spatialChecks`) cover cases a generic rule cannot express
(`outlet_over_opening`, `within_opening`, `rests_on`, `ground_contact`, `above_plane`, `clearance`,
`axis_aligned`).

`foundry/spatial.py` verifies all of it against the exported geometry: support/contact gaps,
floating parts, ground contact, long-axis orientation, alignment, clearances and intersection depth
(odd-parity ray containment; FCL/rtree are unavailable in this environment). Run:

```bash
python3 tools/asset-foundry/foundry.py spatial <glb> --manifest docs/pilot4/refs/<asset>/component_manifest.json
```

`build-model` runs the same diagnostics and exits non-zero on a major finding.

### Stage 8 — Visual Inspection & Correction
Inspect the exported GLB from all six directions, perspective, wireframe, and face-orientation debug mode (`tools/asset-foundry/viewer.html` and `foundry/renderer.py`). Return and fix any missing detail or geometry issue.

### Stage 8R — Independent Review & Correction Loop (mandatory, fresh context)

Two separate responsibilities: the **Modeling Agent** builds, exports and provides evidence but may
not approve its own model; the **Independent Reviewer** re-reads the original reference and inspects
the exported GLB without trusting the modeling agent's manifest or conclusions.

1. Render the exported GLB from all six reference viewpoints plus perspective close-ups
   (`preview tooling`), and build matched-camera evidence:
   `foundry.py compare <reference> <render-sheet> --out docs/pilot4/review/<asset>` →
   side-by-side, overlay, difference images, per-view silhouette IoU + aspect error.
2. Run `foundry.py review-model <asset> --glb <glb> --build-report <report.json>` in its own process.
   It re-audits geometry, manifests, materials, spatial integrity and the visual comparison, appends
   a round to `docs/pilot4/refs/<asset>/review.json` and exits non-zero while a major finding is open.
3. The reviewer answers explicitly: *"side by side from the same camera angle, do these depict
   essentially the same object design?"* One angle is never enough.
4. The modeling agent corrects the findings, rebuilds and re-exports; the reviewer inspects the new
   build (hash recorded) and repeats. Findings must end `resolved` or be declared as a limitation
   with `--accept "CODE:reason"`; limitations are stored in the review file, never dropped.
5. Only a reviewer `verdict: "approved"` allows Stage 9. Recognition, a successful export, texture
   loading or a complete manifest are never sufficient grounds for approval.

### Stage 9 — Actual Game Integration
Copy the verified GLB to `public/assets/models/<asset_name>.glb`, preserve scene placement, scale, floor/surface contact, and gameplay interactions in `src/game/HotelEngine.ts`, and do not modify unrelated room assets.
