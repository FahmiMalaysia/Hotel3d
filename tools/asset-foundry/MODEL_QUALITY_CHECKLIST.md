# Hotel3D — Model Quality Checklist

## Pre-Modeling Checklist
- [ ] Six-view orthographic reference sheet generated (3x2 grid: Front, Rear, Left, Right, Top, Bottom).
- [ ] Reference sheet inspected visually.
- [ ] `reference_analysis.md` written with Level A, B, and C components.
- [ ] `component_manifest.json` created and populated.
- [ ] `material_manifest.json` created with distinct materials matching reference regions.

## Near-Reference Reproduction Checklist
- [ ] Target declared as the **specific object** in the original reference, not a category look-alike.
- [ ] Model dimensions measured from the reference (pixel ratios against a known dimension) and kept
      as named constants.
- [ ] Every distinctive curve, taper, irregular profile and recess is real geometry — no
      box/cylinder/flat substitute where the reference shows the actual shape.
- [ ] Polygon budget spent on invisible/insignificant geometry first; distinctive features intact.
- [ ] Material distribution and surface appearance match the reference regions.

## Spatial Integrity Checklist
- [ ] Every component declares `spatial.relationships` from the reference-derived vocabulary
      (`rests_on`, `attached_to`, `supported_by`, `aligned_with`, `points_into`, `embedded_in`,
      `connected_to`, `clearance_from`).
- [ ] Deliberate overlaps are declared in `intentionalIntersections`/`embedded_in` **with a reason**;
      a solid-proxy component uses `envelope: true` + `envelopeReason`.
- [ ] `foundry.py spatial` reports `passed: true` (no floating parts, no unsupported parts, no
      unintended intersections, correct long-axis orientation, floor contact verified).
- [ ] Semantic assembly checks pass — e.g. the faucet outlet projects **inside the basin opening**
      and hangs above the rim; chair legs have the correct splay and floor contact; rails land on
      their joints.

## Independent Review Checklist
- [ ] The reviewer is a different agent/context from the modeling agent (never self-approved).
- [ ] Reviewer re-read the **original reference** and inspected the exported GLB — not the modeling
      script, not the modeling agent's conclusions.
- [ ] Matched-camera evidence built (`foundry.py compare`): side-by-side, overlay, difference and
      per-view silhouette IoU/aspect metrics for all six views.
- [ ] Close-ups inspected for small details (crest joint, drawer reveals, spout, ferrules, drains).
- [ ] Reviewer answered: *"side by side from the same camera angle, do these depict essentially the
      same object design?"*
- [ ] `review.json` shows `verdict: approved`, zero open major findings, and either zero unresolved
      discrepancies or explicitly accepted limitations with reasons.

## Post-Modeling & Pre-Integration Checklist
- [ ] Every required component in `component_manifest.json` is present as a named mesh in the GLB.
- [ ] No Level B/C visible details were silently omitted.
- [ ] Distinct materials assigned per `material_manifest.json` (no single generic material).
- [ ] All meshes have valid UV coordinates (`allPartsHaveUV == true`).
- [ ] `hasInvertedFaces == false` (0 inverted parts).
- [ ] `degenerateTriangles == 0`.
- [ ] `nonManifoldEdges == 0`.
- [ ] `doubleSidedParts == []` (no global `DoubleSide` workaround).
- [ ] Unique combined texture payload `<= 600 KB`.
- [ ] Asset grounded at `Y = 0` (`groundedAtY0 == true`).
- [ ] Inspected visually from Front, Rear, Side, Top, Perspective, Wireframe, and Face Orientation debug views.
- [ ] Integrated in Hotel3D with correct scale, position, orientation, and preserved interactions.
