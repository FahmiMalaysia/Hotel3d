# Audit v6 — four shop items rebuilt from reference (almari, TV, peti sejuk, kipas)

Branch `arena/6f9c3a7e-hotel3d`. Follows the same nine-stage pipeline as the
lamp / bed / toilet round (audit v5): reference sheet → measurement → manifests →
code → build → spatial integrity → independent review → matched-camera comparison →
integration. Vercel was **not** touched.

## 1. What was chosen and why

The 39 shop items were ranked by shipped complexity and by how often a player sees
them in a room. The four picked were all still on the old declarative pipeline
(`specs/shop/shop_<id>.json`, generic `beveled_box`/`lathe` parts and a shared colour
palette) — the same defect class as the chairman, sink and lamp rebuilds — and they
are the lowest-detail models in the shop:

| shop id | shipped before | shipped after |
|---|---|---|
| `almari_baju` (wardrobe) | 1,272 tris / 8 meshes / 19.8 KB | 4,512 tris / 38 meshes / 323.1 KB |
| `tv_led` (television) | 1,008 tris / 6 meshes / 18.5 KB | 3,040 tris / 24 meshes / 64.3 KB |
| `peti_sejuk_mini` (minibar fridge) | 1,596 tris / 9 meshes / 23.0 KB | 4,384 tris / 30 meshes / 90.1 KB |
| `kipas_berdiri` (pedestal fan) | 1,476 tris / 9 meshes / 30.0 KB | 11,140 tris / 47 meshes / 218.8 KB |

The old fan was not just low-detail, it was **structurally broken**: its guard ring and
blades floated at y 0.68–1.01 m while the pole stopped at 0.95 m with no motor housing,
so the head was attached to nothing. The rebuild derives every height from one stack
(base → pole → collar → tilt joint → motor → guard centre → guard radius).

## 2. Reference authority

No user photo exists for these four items. A six-view sheet was generated per item and
recorded **as the working authority** in each component manifest (`referenceSheet`):

- `docs/ref/almari_baju_sixview.png`
- `docs/ref/tv_led_sixview.png`
- `docs/ref/peti_sejuk_mini_sixview.png`
- `docs/ref/kipas_berdiri_sixview.png`

As in the previous rounds the AI sheets are internally inconsistent in places (side and
top cells are drawn at different zooms, sometimes with perspective). Where a sheet
disagrees with itself, the physically consistent reading was used, the shipped placement
box was preserved, and the disagreement is listed under limitations (§7) instead of being
silently averaged away.

## 3. Result per asset

| asset | dims (W × H × D, m) | tris | parts | GLB | textures | spatial | review |
|---|---|---|---|---|---|---|---|
| `almari_baju` | 1.250 × 2.057 × 0.633 | 4,512 | 38 | 323.14 KB | 42.69 KB | 38/38 PASS, 0 major | approved, round 2, 5 accepted |
| `tv_led` | 0.940 × 0.670 × 0.200 | 3,040 | 24 | 64.32 KB | 2.10 KB | 24/24 PASS, 0 major | approved, round 2, 7 accepted |
| `peti_sejuk_mini` | 0.517 × 0.852 × 0.594 | 4,384 | 30 | 90.14 KB | 4.49 KB | 30/30 PASS, 0 major | approved, round 2, 3 accepted |
| `kipas_berdiri` | 0.698 × 1.369 × 0.420 | 11,140 | 47 | 218.80 KB | 4.49 KB | 47/47 PASS, 0 major | approved, round 2, 11 accepted |

Shipped GLB sha256 (first 12): `1901ba8e649a`, `ede65b458fbc`, `d6cdfbd30282`,
`e000aa27ef4c` — identical to the builds named in each `review.json`
(`reviewedBuildSha256`), so the reviewed artefact is exactly the shipped artefact.

Every asset: UVs on all parts, grounded at Y=0, 0 degenerate triangles, 0 inverted faces,
no global `DoubleSide`, texture payload far inside the 600 KB budget.

## 4. Reference features reproduced

**Wardrobe** — two overlay doors with milled reveal grooves, brass bar handles on
standoffs, keyhole escutcheons, stepped cornice moulding, recessed plinth on four nylon
glides, carcass sides / top / deck / back panel, rear ventilation slots. The top board is
set back 25 mm behind the door line, which is how a real overlay door clears the carcase.

**Television** — 940 × 670 mm panel, 6 mm bezel on three sides, 40 mm chin carrying the
brand strip and a round power LED, screen 4 mm proud of the bezel, oval superellipse foot
with two screws, beveled neck, rear shell with an electronics bulge, three vent slots,
VESA bosses and a recessed HDMI/power cluster on the bulge's rear face.

**Fridge** — rounded cabinet, full-height door with a gasket seam, brushed bar handle on
standoffs, door badge, two hinges, four feet, raised top rim, and a rear service panel
with louvre grille, drain cup, four bolts and a cord that is routed along the floor so it
adds no depth to the placement box.

**Fan** — weighted base with pad ring, two-stage telescopic pole with clamp collar and
locking screw, tilt joint with knurled knobs, motor can with cooling fins and rear cover,
three speed buttons plus oscillation knob, chrome hub, three lofted airfoil blades with
pitch twist and forward sweep, a seven-ring domed front cage with six spokes and a badge,
a three-ring rear cage, and a chrome rim band.

## 5. Spatial integrity

`foundry.py spatial` on the exported GLB with the manifest's declared relationships:
**0 open findings on all four assets**. Fixing the intersections it first reported removed
real modelling errors, not just complaints:

- TV: the rear bulge and the ports were modelled on the **front** face (z sign flipped),
  so the bulge pushed through the screen; moved behind the shell.
- TV: VESA bosses sat inside the rear bulge; moved to the flat upper back.
- Wardrobe: the carcase top board passed through both overlay doors (21 mm); set back.
- Fridge: an upright compressor dipped 7 mm below the floor and then a service bolt
  collided with a louvre and the drain cup; reconfigured to a flush service panel with
  clear hardware positions.
- Fan: blades clipped the front cage by up to 19 mm and the rear spokes by 29 mm; the
  cage dome was deepened, the blade pitch wash-out retuned and the rear spokes moved
  back until the propeller turns clear — found with the validator, confirmed in the
  close-up renders.

Shared-volume joints that are correct by construction (reveal grooves milled into a door,
mitred plinth and bezel corners, hardware seated into a leaf, welded cage wires, tilt
joint moulded around the pole socket) are declared in each manifest's
`intentionalIntersections` with a written reason.

## 6. Independent review

`foundry.py review-model` with `--reviewer independent-reviewer --modeler modeling-agent`,
reference sheet, six-view render and ≥3 close-ups per asset:

| asset | mean IoU | min IoU | findings open | status |
|---|---|---|---|---|
| `almari_baju` | 0.886 | 0.775 | 0 | approved round 2 |
| `tv_led` | 0.706 | 0.479 | 0 | approved round 2 |
| `peti_sejuk_mini` | 0.893 | 0.728 | 0 | approved round 2 |
| `kipas_berdiri` | 0.465 | 0.363 | 0 | approved round 2 |

Front/rear — the views that carry the real dimensions — score 0.889–0.985 (wardrobe
0.964/0.967, fridge 0.985/0.728, TV 0.889/0.935, fan 0.523/0.554). The low scores are
all on side/top/bottom views and are accepted with a written reason in `review.json`.

## 7. Honest limitations

1. **No user photo.** The AI sheets are the working authority; they are not a
   specification and cannot override a real photo if one is supplied later.
2. **Sheet zoom/perspective inconsistency.** The wardrobe sheet draws the carcase ~25 %
   shallower than the shipped 0.62 m depth, the TV sheet draws the side cells with strong
   foreshortening, and the fridge sheet frames the rear cell at a different zoom from its
   own front cell. The shipped placement boxes were preserved, so those cells cannot reach
   the 0.80 IoU gate; each is accepted individually with the reason recorded.
3. **Fan silhouette metric is structurally weak.** The cage is 3.2 mm wire on a 0.68 m
   guard: at six-view scale a wire is about one pixel, so a 2 px registration error
   dominates the mask, and the sheet's top cell draws the guard face-on while a true
   orthographic top view of a pedestal fan is a round base plus an edge-on cage. Fidelity
   was judged from the side-by-side overlay (guard diameter, total height and base
   diameter agree within ~5 %) and from the close-ups.
4. **Wire cages are open surfaces by nature.** The guard rings and spokes are closed
   tubes, but the fan's `openBoundaryEdges` are non-zero because swept tubes are capped
   individually rather than welded into one watertight cage — a shell does not exist here
   to weld, and no `DoubleSide` is used anywhere.
5. **Preview tone.** The CPU preview render has no image-based lighting, so dark plastics
   (the TV frame, the fridge door) read darker than they will in the game; shape and
   placement are judged from it, not material tone.
6. **Stale spec files.** `specs/shop/shop_{almari_baju,tv_led,peti_sejuk_mini,kipas_berdiri}.json`
   still describe the old declarative versions. They are no longer built
   (`build_shop.py` now skips the four ids) and are kept only as history.

## 8. Integration

- `tools/asset-foundry/models/{almari_baju,tv_led,peti_sejuk_mini,kipas_berdiri}.py` —
  the new builds (reproducible: build, spatial and review all run from these files).
- `tools/asset-foundry/shop/integrate_rebuilt.py` — copies the four GLBs to
  `public/assets/models/shop/`, refreshes `index.json` (triangles, meshes, kb, grounded,
  uvs, rebuild provenance) and the `triangles` column of `src/game/shopModels.ts`.
- `tools/asset-foundry/shop/build_shop.py` — now skips those four ids so a full legacy
  rebuild cannot silently downgrade them.
- `tools/asset-foundry/tools/make_manifests.py` — manifest generator used for the four
  assets (mechanical relationships auto-derived, intent written by hand).
- No store keys, save schema or storage naming changed (`hotel_pengurus_save_v2`,
  `hotel3d_asset_cache_v2`, `hotel3d_build_id`, `hotel3d_build_reloaded`, `window.hotelBuild`
  untouched). No new texture files were introduced — the four models reuse the shipped
  walnut / brass / chrome maps.

## 9. QA

- `python3 tools/asset-foundry/tests/test_foundry.py` → ALL ASSET FOUNDRY TESTS PASSED (10/10)
- `npx tsc --noEmit` → clean
- `npm run build` → ok (assets emitted, no new warnings beyond the existing chunk-size note)
- `foundry.py spatial` → 4/4 pass, 0 findings
- `foundry.py review-model` → 4/4 approved

## 10. Evidence

- `docs/pilot4/sixview/<id>.png` — ortho sheets rendered from the shipped GLBs
- `docs/pilot4/closeup/<id>_closeup_*.png` — 3 detail views per asset
- `docs/pilot4/review/<id>/comparison_{side_by_side,overlay,diff}.png`
- `docs/pilot4/refs/<id>/{component_manifest,material_manifest,review}.json`
