# Hotel3D — AI Agent Instructions

## MANDATORY 3D MODELING RULE

**BEFORE creating, modifying, or replacing ANY 3D model in this repository, you MUST read:**

0. `docs/asset-ledger.md` — what already exists (never rebuild an existing object twice)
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

## MANDATORY ASSET LEDGER — READ THIS BEFORE MODELLING ANYTHING

**`docs/asset-ledger.md` is the list of every 3D asset this project already has. Read it first,
every session, before you create a single mesh.** It is generated from the repository itself:

```
python3 tools/asset-foundry/tools/asset_ledger.py          # rewrite the ledger
python3 tools/asset-foundry/tools/asset_ledger.py --check  # fail if it is stale
```

It lists, for every room and shop asset: the file, the engine kind, real dimensions, part count,
file size, which script built it, and its status. It also lists the assets that were **built but
never shipped** and the objects that were **built twice**.

Rules that follow from it:

1. **Never build the same object twice.** The chair and the desk were rebuilt from scratch as shop
   items (`kerusi_kayu`, `meja_tulis`) while a room version (`chair.glb`, `desk.glb`) already
   existed. Before starting, search the ledger for the object: if it exists, upgrade the existing
   file / extend the existing script instead of starting a parallel asset under a new name.
2. **Re-run the ledger after shipping a model** (`asset_ledger.py`) so the next session sees it.
3. **Room assets are not shop assets.** `public/assets/models/*.glb` are loaded by
   `HotelEngine.ts` → `glbMap` with the room's own placement transform; `public/assets/models/shop/*.glb`
   are the shop items. One object may legitimately exist in both places (e.g. the aircon: the shop
   box and the wall unit share one identical file) — record that in the ledger instead of forking.
4. **Files supplied or fixed by the project owner are the final authority.** They currently are
   `chair.glb`, `table_lamp.glb`, `sink.glb`, `toilet.glb`, `shop/katil_bunk.glb` and
   `shop/katil_single.glb` (from `Model3d.zip` on `main`). Never regenerate, "improve" or overwrite
   them; if a rebuild would change one, stop and ask. They are marked `user-fixed` in the ledger.
7. **Performance questions start at the pause screen.** ESC/P -> "Semakan Prestasi" shows
   live FPS, frame time, CPU/sim ms, GPU ms (when the browser exposes the timer query),
   draw calls, triangles, texture VRAM, per-room frame history and a one-line verdict. It is
   the only sanctioned way to claim something is slow or fast — quote its numbers, not a
   feeling. Bilik 1 is the heaviest room (only PBR surfaces, ~40 extra small meshes), so keep
   its decorations merged and its maps pre-warmed; see docs/pilot4/perf-panel.md.

6. **Compressed GLBs need the decoders.** Several shipped models are Draco/meshopt compressed
   with WebP textures (the owner re-exported them in `Download.zip`). They only load through
   `src/game/gltfLoader.ts` (`setDRACOLoader` + `setMeshoptDecoder`, decoder files in
   `public/draco/`). A plain `new GLTFLoader()` silently drops their geometry, so never create one
   by hand. `trimesh` cannot open the meshopt file either — `asset_ledger.py` has a documented
   `BOUNDS_OVERRIDE` for it.

5. **Built but not shipped is not done.** An asset that exists only under
   `tools/asset-foundry/out/` is invisible to the game. Either ship it (`integrate_rebuilt.py` for
   shop ids, a copy + `glbMap` entry for room assets) or record in the ledger why it is parked.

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

## MANDATORY INDEPENDENT MODEL REVIEWER

Every 3D modeling task has **two distinct responsibilities that must never be merged into one pass**.

**Modeling Agent** — builds the model from the original reference, produces the GLB and the required
evidence (six-view render, close-ups, manifests, spatial report). **It may not approve its own model.**

**Independent Reviewer** — re-examines the original reference images, inspects the **actual exported
GLB** from a fresh context, and reports missing components, simplified geometry, wrong proportions,
wrong shapes and misplaced details. It must not assume the modeling agent implemented its own
component manifest correctly. It produces its own discrepancy report.

- Use a separate agent/model for the review whenever one is available.
- With a single AI agent, the review is still a **separate audit stage with a fresh review context**:
  it loads the exported GLB (never the modeling script) and re-reads the reference. Prior modeling
  conclusions must not be reused.
- **Correction loop:** the modeling agent fixes the findings, rebuilds the affected geometry and
  exports a new GLB; the reviewer inspects the corrected result again. Repeat until every important
  discrepancy is resolved **or explicitly recorded with a valid technical limitation**.
- The reviewer must never approve a model because it is recognizable, because the GLB exports, or
  because the manifest is complete.

**Tooling (do not hand-roll this):**

```bash
python3 tools/asset-foundry/foundry.py build-model tools/asset-foundry/models/<asset>.py
python3 tools/asset-foundry/foundry.py review-model <asset> --glb <glb> --build-report <report.json>
```

`review-model` refuses to run when the reviewer identity equals the modeler, audits the GLB by hash,
runs geometry + manifest + spatial + matched-camera checks, appends one round to
`docs/pilot4/refs/<asset>/review.json` (findings classified, resolved round-over-round) and exits
non-zero while a major finding is open. Limitations are declared with `--accept "CODE:reason"` and
are recorded in the file — never silently dropped.

## NEAR-REFERENCE REPRODUCTION STANDARD

The target is to reproduce the **specific object in the original reference**, not another object of
the same category. Preserve its distinctive silhouette, garment-like profiles, proportions,
curvature, component dimensions and placement, structural connections, small visible details,
material distribution and surface appearance.

- Do not arbitrarily simplify distinctive geometry, and do not replace curved, tapered or irregular
  components with generic boxes, cylinders or flat surfaces when the real shape is visible.
- Mobile optimization is allowed **only** where it preserves visual identity: decimate invisible or
  visually insignificant geometry first, never distinctive structural features.
- From corresponding camera angles the model must look as close to the reference as practically
  achievable.

**Quality acceptance** — a model is never approved on the basis of object recognition, a successful
GLB export, texture loading, main-silhouette accuracy or a completed component manifest. Acceptance
requires an independent visual comparison of the **actual exported model** against the **original
reference**, including relevant close-ups, with remaining differences recorded honestly.

## MANDATORY SPATIAL INTEGRITY, ORIENTATION & ASSEMBLY VALIDATION

Correct components are not enough: every component must occupy the right position, orientation and
relationship. Detect and fix floating/suspended parts, parts offset from their parent, wrong
rotation or angle, parts pointing the wrong way, unintended intersections, unintended gaps,
surfaces passed through, wrong attachment points, and wrong floor/wall contact.

Every relevant component must declare an explicit spatial relationship in
`component_manifest.json` using this vocabulary (never applied blindly — read the relationship off
the reference): `rests_on`, `attached_to`, `supported_by`, `aligned_with`, `points_into`,
`embedded_in`, `connected_to`, `clearance_from`.

The validator **verifies these claims against the exported geometry**; a declared relationship is
not evidence. Real construction overlaps (tenons, mitres, laminate, wrapping upholstery, a solid
carcase proxy) must be declared in `intentionalIntersections` (or `embedded_in`) **with a reason
taken from the reference**, so suppression can never be silent.

**Critical example — sink faucet.** Geometry existing is not enough. Verify that the base is
attached to the countertop, the body is upright, the spout points the correct way, the outlet is
above the basin interior and its projection falls inside the basin opening, it never points at the
stone, it does not intersect the basin, and its height/curvature/position match the reference. The
same principle applies to every object (chair legs: correct splay and floor contact; rails: correct
joint positions).

Deterministic checks live in `foundry/spatial.py` and run automatically inside `build-model`,
`spatial` and `review-model` (support, ground contact, attachment, intersection depth via an
odd-parity ray test, gaps, relative positions, long-axis orientation, alignment). A model must not
pass while a visible component floats, is mis-oriented or is misplaced relative to the reference.
Intentional geometry must not be rejected: declare it with a reason.

## MANDATORY REFERENCE-TO-RENDER VISUAL RECONSTRUCTION

The final objective is to reconstruct the object shown in the original reference as closely as
practically possible — not a generic interpretation, not merely something recognizable.

Render the **actual exported GLB with its assigned materials** (never a separate illustration) from
the viewpoints the reference shows, at matching projection, framing and object scale, and place
reference and render side by side. Generate overlay/difference evidence where practical, inspect
every major component and visible detail, record discrepancies, correct, render again.

`foundry/compare.py` produces the evidence (`comparison_side_by_side.png`, `comparison_overlay.png`,
`comparison_diff.png`, `comparison_metrics.json`) with per-view silhouette IoU and aspect error, and
`review-model` folds those metrics into the verdict:

```bash
python3 tools/asset-foundry/foundry.py compare docs/ref/<asset>_sixview.png docs/pilot4/sixview/<asset>.png --out docs/pilot4/review/<asset>
```

**Screenshot acceptance question** the reviewer must answer explicitly: *"If the original reference
and the exported GLB render were shown side by side from the same camera angle, would they depict
essentially the same object design?"* If not — because of missing geometry, wrong shapes, floating
components, wrong angles or misplaced details — the model must be corrected. One angle is never
enough: all six views plus close-ups must be inspected.

The original user-provided reference remains the final authority; an AI-generated reference sheet
must never override visible information in the original image. (If a sheet is internally
inconsistent — measured views that disagree with each other — record that as a limitation instead
of silently choosing one view's proportions.)

See `tools/asset-foundry/MODELING_STANDARD.md` for the canonical staged procedure and
`MODEL_QUALITY_CHECKLIST.md` for the gate.
