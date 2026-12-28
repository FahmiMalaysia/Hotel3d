# Hotel3D — Model Quality Checklist

## Pre-Modeling Checklist
- [ ] Six-view orthographic reference sheet generated (3x2 grid: Front, Rear, Left, Right, Top, Bottom).
- [ ] Reference sheet inspected visually.
- [ ] `reference_analysis.md` written with Level A, B, and C components.
- [ ] `component_manifest.json` created and populated.
- [ ] `material_manifest.json` created with distinct materials matching reference regions.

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
