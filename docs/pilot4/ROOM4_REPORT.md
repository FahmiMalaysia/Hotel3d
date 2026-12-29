# Hotel3D — 4 model run (kerusi, meja, sinki, shower)

**Branch:** `arena/6f9c3a7e-hotel3d` · **Commit:** `0d00a44` · **No Vercel deployment** (as instructed).
**Method:** `AGENTS.md` → "MANDATORY VERIFICATION WORKFLOW" (saved this run) on top of
`tools/asset-foundry/MODELING_STANDARD.md`, using the existing Asset Foundry operators only.

## Result summary

| Asset | File | Dimensions (m) | Meshes (parts) | Tris | GLB | Textures | Inverted faces | Non-manifold | Degenerate | UV | Grounded | Manifest |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |
| Kerusi (chair) | `public/assets/models/chair.glb` | 0.470 × 0.887 × 0.497 | 26 | 6 440 | 744.4 KB | 108.7 / 600 KB (3) | 0 | 0 | 0 | all | yes | PASS 26/26 |
| Meja (desk) | `public/assets/models/desk.glb` | 1.200 × 0.756 × 0.600 | 31 | 7 536 | 325.7 KB | 36.5 / 600 KB (2) | 0 | 0 | 0 | all | yes | PASS 31/31 |
| Sinki (sink) | `public/assets/models/sink.glb` | 0.720 × 1.123 × 0.500 | 25 | 6 424 | 677.0 KB | 99.2 / 600 KB (4) | 0 | 0 | 0 | all | yes | PASS 25/25 |
| Shower | `public/assets/models/shower.glb` | 0.940 × 1.976 × 0.488 | 24 | 5 600 | 199.9 KB | 26.5 / 600 KB (2) | 0 | 0 | 0 | all | yes | PASS 24/24 |

`tools/asset-foundry/tests/test_foundry.py` → **ALL ASSET FOUNDRY TESTS PASSED (4/4 test suites)**.
`npm run build` (tsc + vite) → **passes**, so `HotelEngine.ts` still resolves all four GLB paths.

## What the verification loop changed (details in `docs/pilot4/refs/<asset>/comparison.md`)

- **Kerusi:** brass corner blocks were floating outside the frame → re-anchored inside; crest rail
  floated above the post tops → post height lowered and rail widened so it sockets into them;
  back panel enlarged to fill the frame; linen read as static → crop-derived `linen_weave.png`
  plus uv 2.6; banded panel UVs → new `planar_uv()` operator; cushion squared up (roundness 0.17).
- **Meja:** legs were stick-thin → thicker turned profile with a 46 mm brass cap; drawer fronts
  invisible → 3 mm recessed fronts with 6 mm reveals + centre stile; apron ends left a gap at the
  legs → apron widened into the legs; corner blocks floated → hung under the apron; escutcheons
  stuck out 15 mm → 2.5 mm.
- **Sinki:** bowl narrowed toward the top (upside-down) → vessel profile flaring to a rolled rim;
  faucet was a straight rod → collar + gooseneck spout, moved behind-right of the basin; drawer
  reveals invisible → recessed fronts; vertical-grain walnut map added.
- **Shower:** the shipped model was a bare glass slab → rebuilt with glass screen + channels, riser
  with two escutcheon standoffs, curved arm, Ø 250 rain head with a perforated nozzle plate,
  thermostatic bar with two dials + lever, hand wand, cradle and a hose loop; hose loop widened and
  glass given a real alpha material after the first comparison.

## Evidence in the repo

- Reference sheets: `docs/ref/{kerusi,meja,sinki,shower}_sixview.png`
- Six-view renders of the built GLBs: `docs/pilot4/sixview/{chair,desk,sink,shower}.png`
- Analysis + manifests + comparison logs: `docs/pilot4/refs/<asset>/`
- Foundry reports: `tools/asset-foundry/out/<asset>/<asset>_report.json`
- Renderer used for the comparison: `.tooling/texrender/texpreview.py`
