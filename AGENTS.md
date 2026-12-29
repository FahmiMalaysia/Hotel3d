# Hotel3D — AI Agent Instructions

## MANDATORY 3D MODELING RULE

**BEFORE creating, modifying, or replacing ANY 3D model in this repository, you MUST read:**

1. `tools/asset-foundry/MODELING_STANDARD.md`
2. `tools/asset-foundry/TECHNIQUES.md`
3. `tools/asset-foundry/MODEL_QUALITY_CHECKLIST.md`

Also inspect the existing Asset Foundry code under `tools/asset-foundry/foundry/` and reuse the existing Python modeling, material, inspection, manifest validation, and rendering utilities.

Do **NOT** copy different versions of these rules into multiple files — `tools/asset-foundry/MODELING_STANDARD.md` is the single source of truth.

Every 3D model must follow the mandatory pipeline:

`REFERENCE IMAGE -> SIX-VIEW SHEET -> COMPLETE VISUAL ANALYSIS -> COMPONENT CHECKLIST -> MATERIAL ANALYSIS -> PYTHON MODELING -> TEXTURING -> COMPONENT VALIDATION -> 3D INSPECTION -> HOTEL3D INTEGRATION`

Key non-negotiable constraints:
- Never globally set `DoubleSide` to hide inverted faces. Fix triangle winding & normals directly in geometry.
- Never omit small visible components (Level B/C details) simply because they are small.
- Keep combined unique texture payload `<= 600 KB` per asset.
- Always run `tools/asset-foundry/tests/test_foundry.py` and `manifest_validator.py` before marking any model complete.

## MANDATORY VERIFICATION WORKFLOW (per-model, no shortcuts)

This section records the project owner's standing instruction for verifying models. It adds
**verification procedure** only — all modeling rules stay in
`tools/asset-foundry/MODELING_STANDARD.md` (single source of truth) and are referenced, never copied.

1. **Compare against the reference sheet, part by part.** For every asset, put the built GLB next to
   the Stage-1 six-view reference sheet and check each component's **position, size and orientation**.
   The placement of every small part (handles, escutcheons, hinges, dials, glides, screws, drains,
   spouts, feet, trims) must sit where the reference puts it — not merely exist somewhere on the model.
2. **Try, fail, fix, retry.** A first build is a hypothesis. Render it, find what is wrong, change the
   geometry, rebuild, and render again until the render matches the reference. Do not report an asset
   as finished on the first pass.
3. **Inspect every side.** Each asset must be rendered from all six orthographic directions
   (front, rear, left, right, top, bottom) plus perspective, with real textures. A defect that is only
   visible from the rear, the underside or the top still counts as a defect.
4. **Evidence only.** Keep the six-view comparison images in the repo (`docs/pilot4/sixview/<asset>.png`)
   and the written comparison notes next to the analysis (`docs/pilot4/refs/<asset>/comparison.md`).
   Never claim a view was checked without the rendered image that shows it.

Helper: `python3 .tooling/texrender/texpreview.py --sheet <id> ...` renders the textured six-view
sheet (3 columns × 2 rows, same layout as the reference) for the comparison above.

## MANDATORY REFERENCE FIDELITY RULE

### 1. Original Reference Authority

The original user-provided reference image is the highest authority.

AI-generated six-view sheets are supplementary modeling references, not replacements for the
original image. Never silently change the original design.

### 2. Geometric Fidelity

Do not substitute complex visible geometry with generic primitive shapes when the reference
clearly shows a specific profile.

Examples:

- Curved wooden members must retain their curvature.
- Tapered legs must preserve their taper.
- Rounded upholstery must not become rectangular boxes.
- Recessed components must have actual depth.
- Curved faucet spouts must retain their actual profile.
- Separate drawer fronts must not become painted lines.

### 3. Component Fidelity

For every component, verify: existence, count, shape, dimensions, position, orientation, and
connection to adjacent components. A component that exists but has an incorrect shape or
position must NOT be marked verified.

### 4. Geometry Fidelity

Compare actual mesh geometry against the reference: silhouette, cross-sectional profiles,
curvature, thickness, relative proportions, surface transitions, joint construction. Do not
treat object recognition as successful modeling.

### 5. Reference Comparison

Render the actual exported GLB. Compare against the original reference using matching
orthographic views, camera framing and scale. Perform additional close-up comparisons for small
details. Never validate only from a distant full-object render.

### 6. Independent Visual Audit

After the modeling pass, perform a separate verification pass. Do not assume that previous
modeling decisions were correct. Reinspect the original reference and independently identify
missing, simplified or incorrectly shaped geometry.

### 7. Mandatory Correction

Every identified discrepancy must be recorded and classified as: missing geometry, incorrect
geometry, incorrect proportions, incorrect positioning, missing material, incorrect texture, or
incorrect structural connection. Fix the issue and render again.

### 8. Completion Gate

A model is not complete merely because its GLB exports successfully, its silhouette is
recognizable, its materials load, or its main components exist. Every important
reference-visible feature must be individually accounted for and visually verified. No
unexplained missing or simplified components.
