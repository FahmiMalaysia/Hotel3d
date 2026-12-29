# Audit v8 — aircond upgrade + desk, chair and shelf rebuilt from reference

Branch `arena/6f9c3a7e-hotel3d`. Same nine-stage pipeline as audits v6 and v7 (reference sheet →
measurement → manifests → code → build → spatial integrity → independent review →
matched-camera comparison → integration). Vercel was **not** touched.

## 1. Scope

The user asked for the air conditioner to be upgraded and three more models picked. Chosen:

| shop id | what | why this one |
|---|---|---|
| `aircond_unit` | split-system indoor wall unit | asked for; also the unit that hangs in every room |
| `meja_tulis` | two-drawer desk | in the room scene already, still an 18 KB blockout |
| `kerusi_kayu` | walnut and linen chair | pairs with the desk, still a 28 KB blockout |
| `rak_kayu` | four-bay shelf | storeroom fixture, still a 20 KB blockout |

The air conditioner exists twice in the project: `public/assets/models/shop/aircond_unit.glb`
(the shop box) and `public/assets/models/aircond.glb` (the unit the game hangs on the room wall
at y = 2.38). Rather than upgrade one and leave the other, **both files are now the same
rebuilt GLB** (identical sha256, enforced by `integrate_rebuilt.py --also-copy`). The model
keeps the shipped placement contract: origin at the unit's bottom centre, X centred, Y from 0
to 0.283, rear plate at Z = -0.095 — so `acGroup.position` and the `bilik_5`/`bilik_6` scale
hack still work untouched.

## 2. Reference authority

No user photo exists for these items, so one six-view sheet per item is the recorded working
authority in each component manifest:

- `docs/ref/aircond_unit_sixview.png` (generated for this round)
- `docs/ref/rak_kayu_sixview.png` (generated for this round)
- `docs/ref/meja_tulis_sixview.png` — copy of the project's existing `docs/ref/meja_sixview.png`
- `docs/ref/kerusi_kayu_sixview.png` — copy of the project's existing `docs/ref/kerusi_sixview.png`

The desk and chair sheets were already in the repo from the in-room furniture round, and reusing
them keeps the shop desk and chair visually consistent with the room versions.

## 3. Result per asset

| asset | dims (W × H × D, m) | tris | parts | GLB | textures | spatial | review |
|---|---|---|---|---|---|---|---|
| `aircond_unit` | 0.882 × 0.283 × 0.268 | 3,776 | 26 | 138.83 KB | 13.64 KB | 26/26 PASS | approved round 1 |
| `meja_tulis` | 1.264 × 0.750 × 0.650 | 4,352 | 29 | 350.06 KB | 49.23 KB | 29/29 PASS | approved round 1 |
| `kerusi_kayu` | 0.441 × 0.901 × 0.454 | 3,752 | 26 | 339.87 KB | 48.88 KB | 26/26 PASS | approved round 2 |
| `rak_kayu` | 0.844 × 1.502 × 0.404 | 2,752 | 24 | 384.62 KB | 60.57 KB | 24/24 PASS | approved round 1 |

Shipped GLB sha256 (first 12): `a73e8123b4b1`, `c21da9835571`, `e7ec8abc95b1`, `1cc503e395ec` —
identical to `reviewedBuildSha256` in each `review.json`.

Before → after size: aircond 180.6 KB / 10 parts → 138.8 KB / 26 parts; desk 18.0 KB → 350.1 KB;
chair 28.1 KB → 339.9 KB; shelf 20.1 KB → 384.6 KB.

All four: UVs on every part, grounded at Y = 0, 0 degenerate triangles, 0 inverted faces, no
global `DoubleSide`, textures far inside the 600 KB budget.

## 4. Reference features reproduced

**Aircond** — body lofted through rounded sections so the front face tapers back at the top;
12-slat intake grille following the curved top surface between two white lips; recessed louvre
frame with two angled slat banks and a divider; full-width outlet flap on a hinge over a
recessed mouth; dark LED window with a lit face and three touch keys; brushed-alu badge; rear
plate with a service recess, two steel L-brackets, four screws, a cable clamp, a pipe duct and a
pipe cover; drain stub and a swept drain hose out of the lower left; condensate tray lip.

**Desk** — mahogany top with a moulded lip that stands proud of the aprons; two drawer faces in
a dark gap line, each with a swept brass bar pull on turned standoffs and a brass keyhole
escutcheon; drawer carcasses behind; turned tapered legs with bead collars and brass ferrules;
four aprons, two side stretcher rails and four mitred corner blocks under the top.

**Chair** — walnut frame, upholstered linen seat pad and back pad; two continuous rear posts that
rake back and carry the curved top rail; tapered front legs with brass ferrules; four aprons,
three stretchers, four corner blocks and a black dust cover under the seat.

**Shelf** — four walnut corner posts with black square caps and black feet; four thick oak shelf
slabs plus an oak top cap and base slab; cream back panel with four walnut battens and eight
screw heads; front plinth rail.

## 5. Spatial integrity

`foundry.py spatial` on the exported GLBs: **0 open findings on all four**. The validator again
drove real fixes before that:

- aircond: the pipe duct sat on top of the right-hand wall bracket; the badge overlapped the
  lowest louvre slat; the LED window clashed with the louvre frame. All three re-positioned.
- desk: the dark drawer gap plate ran through the front legs (narrowed), and the side rails hung
  3 cm below the aprons (raised to touch).
- chair: the upholstered back pad was 4.7 cm forward of the rear posts (moved back until it is
  clamped between them), and 16 sliver triangles came out of the sculpted pad (removed with
  `remove_degenerate_faces(min_area=1e-8)` — the inspector's 1e-10 threshold was just inside the
  float noise of the exported mesh).
- shelf: the batten screw heads were buried inside the corner posts (moved inboard).

Every remaining shared-volume joint (shelves tenoned into posts, drawer carcasses past the corner
blocks, rear plate hardware, back pad clamped between posts …) is declared in the manifest's
`intentionalIntersections` with a written reason.

## 6. Independent review

`foundry.py review-model --reviewer independent-reviewer --modeler modeling-agent`, with the
reference sheet, the six-view render and three close-ups per asset:

| asset | mean IoU | best views | findings open | status |
|---|---|---|---|---|
| `aircond_unit` | 0.639 | front 0.778, rear 0.700 | 0 | approved round 1 |
| `meja_tulis` | 0.780 | top 0.976, bottom 0.903 | 0 | approved round 1 |
| `kerusi_kayu` | 0.573 | top 0.875, bottom 0.617 | 0 | approved round 2 |
| `rak_kayu` | 0.736 | rear 0.929, front 0.884 | 0 | approved round 1 |

The chair's round 1 was **disapproved** on a real defect (16 degenerate triangles) and was only
approved after the fix; that is the loop working as intended.

## 7. Honest limitations

1. **No user photo.** The six-view sheets are the working authority and cannot override a real
   photo if one is supplied later.
2. **The sheets are studio photographs, not orthographic elevations.** They carry wide margins,
   contact shadows and a slightly raised camera. The mask therefore reads larger and flatter
   than an orthographic render, which is why the aircond and chair scores stay under 0.80 on the
   elevation cells even though the silhouette lines up (see `comparison_overlay.png`).
3. **Raised-camera plan cells.** The shelf's top and bottom cells are shot from above at an
   angle, so their plan aspect cannot match a straight-down render (110–135 % aspect delta on
   those two cells only).
4. **The desk sheet is a console, the model is a desk.** The sheet's proportions are shallower
   than the 0.64 m the game's chair pairing needs, so the sheet's design (two drawers, brass
   pulls, turned legs) is reproduced on the shipped 1.26 × 0.64 × 0.75 m envelope.
5. **Preview tone.** The CPU preview has no image-based lighting, so the dark walnut reads
   darker than it will in game; shape and placement are judged from it, not tone.
6. **Stale spec files.** `specs/shop/shop_<id>.json` for these ids remain as history;
   `build_shop.py` now skips all twelve reference-rebuilt ids.

## 8. Integration

- `tools/asset-foundry/models/{aircond_unit,meja_tulis,kerusi_kayu,rak_kayu}.py`
- `tools/asset-foundry/textures/room/prepare_textures.py` — new `oak_veneer` derivation, source
  `oak_veneer_src.png` → `oak_veneer.png` (384 × 384)
- `tools/asset-foundry/tools/make_manifests.py` — asset, material (24 new materials), technique
  and `intentionalIntersections` tables for the four ids
- `tools/asset-foundry/shop/integrate_rebuilt.py` — ships all twelve rebuilt ids and also copies
  the aircond build to `public/assets/models/aircond.glb` (`ALSO_COPY`)
- `tools/asset-foundry/shop/build_shop.py` — skips the same twelve ids

No store keys, save schema or storage naming changed (`hotel_pengurus_save_v2`,
`hotel3d_asset_cache_v2`, `hotel3d_build_id`, `hotel3d_build_reloaded`, `window.hotelBuild`).
Room placement data in `src/game/rules.ts` and the aircond hang transform in
`src/game/HotelEngine.ts` are untouched.

## 9. QA

- `python3 tools/asset-foundry/tests/test_foundry.py` → ALL ASSET FOUNDRY TESTS PASSED (10/10)
- `npx tsc --noEmit` → clean
- `npm run build` → ok
- `foundry.py spatial` → 4/4 pass, 0 findings
- `foundry.py review-model` → 4/4 approved
- shipped GLB sha256 == `reviewedBuildSha256` for all four
- `public/assets/models/aircond.glb` sha256 == `public/assets/models/shop/aircond_unit.glb`

## 10. Evidence

- `docs/pilot4/sixview/<id>.png` — ortho sheets rendered from the shipped GLBs
- `docs/pilot4/closeup/<id>_closeup_*.png` — 3 detail views per asset
- `docs/pilot4/review/<id>/comparison_{side_by_side,overlay,diff}.png`
- `docs/pilot4/refs/<id>/{component_manifest,material_manifest,review}.json`
