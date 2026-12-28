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

### Stage 7 — Completion & Manifest Validation Before Export
Run `foundry/manifest_validator.py` against the exported GLB and manifests. Verify:
- Every required component in `component_manifest.json` exists in the GLB.
- Every material slot matches `material_manifest.json`.
- Zero inverted exterior faces (`hasInvertedFaces == False`).
- Zero degenerate triangles, zero non-manifold edges, zero `DoubleSide` workarounds.
- All parts have UVs and the asset is grounded at `Y = 0`.
- Total unique texture bytes `<= 600 KB`.

### Stage 8 — Visual Inspection & Correction
Inspect the exported GLB from all six directions, perspective, wireframe, and face-orientation debug mode (`tools/asset-foundry/viewer.html` and `foundry/renderer.py`). Return and fix any missing detail or geometry issue.

### Stage 9 — Actual Game Integration
Copy the verified GLB to `public/assets/models/<asset_name>.glb`, preserve scene placement, scale, floor/surface contact, and gameplay interactions in `src/game/HotelEngine.ts`, and do not modify unrelated room assets.
