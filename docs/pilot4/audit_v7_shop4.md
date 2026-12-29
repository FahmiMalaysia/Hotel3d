# Audit v7 — four more shop items rebuilt from reference (cerek, mikro ketuhar, laptop, lukisan)

Branch `arena/6f9c3a7e-hotel3d`. Same nine-stage pipeline as audit v6 (reference sheet →
measurement → manifests → code → build → spatial integrity → independent review →
matched-camera comparison → integration). Vercel was **not** touched.

## 1. What was chosen and why

After audit v6 the shop still had 35 declarative models. These four were picked because they
are seen constantly (kitchenette, work desk and wall) and were still flat blockouts with a
shared colour palette:

| shop id | shipped before | shipped after |
|---|---|---|
| `cerek_elektrik` (kettle) | 1,128 tris / 7 meshes / 27.3 KB | 5,512 tris / 26 meshes / 138.7 KB |
| `mikro_ketuhar` (microwave) | 1,296 tris / 8 meshes / 21.1 KB | 5,296 tris / 51 meshes / 123.1 KB |
| `laptop_kerja` (laptop) | 1,152 tris / 6 meshes / 18.7 KB | 9,424 tris / 23 meshes / 208.3 KB |
| `lukisan_dinding` (framed print) | 864 tris / 6 meshes / 16.8 KB | 3,520 tris / 30 meshes / 456.3 KB |

Two of the old models were also wrong beyond being simple: the laptop was a closed slab
0.144 m tall (an open laptop is ~0.24 m) with its "screen" facing sideways, and the painting
had no mount, no slip and a wire that did not reach the D-rings.

## 2. Reference authority

No user photo exists for these four items, so one six-view sheet per item was generated and
recorded **as the working authority** in each component manifest:

- `docs/ref/cerek_elektrik_sixview.png`
- `docs/ref/mikro_ketuhar_sixview.png`
- `docs/ref/laptop_kerja_sixview.png`
- `docs/ref/lukisan_dinding_sixview.png`

The painting's artwork is a texture, not geometry: it was generated as
`textures/room/art_landscape_src.png` and is derived to `textures/room/art_landscape.png`
(384 × 269) by `textures/room/prepare_textures.py`, the same route as the walnut/brass/chrome
maps. It is applied with single-tile UVs (`_fit_uv`), so the print does not repeat.

## 3. Result per asset

| asset | dims (W × H × D, m) | tris | parts | GLB | textures | spatial | review |
|---|---|---|---|---|---|---|---|
| `cerek_elektrik` | 0.227 × 0.261 × 0.245 | 5,512 | 26 | 138.70 KB | 4.49 KB | 26/26 PASS, 0 major | approved, round 1 |
| `mikro_ketuhar` | 0.520 × 0.317 × 0.420 | 5,296 | 51 | 123.14 KB | 9.00 KB | 51/51 PASS, 0 major | approved, round 1 |
| `laptop_kerja` | 0.337 × 0.245 × 0.272 | 9,424 | 23 | 208.28 KB | 0.00 KB | 23/23 PASS, 0 major | approved, round 1 |
| `lukisan_dinding` | 0.860 × 0.662 × 0.042 | 3,520 | 30 | 456.30 KB | 72.00 KB | 30/30 PASS, 0 major | approved, round 1 |

Shipped GLB sha256 (first 12): `65abb6e89303`, `4af11c476ffa`, `485fd82ef1db`, `69293c691961` —
identical to `reviewedBuildSha256` in each `review.json`, so the reviewed artefact is exactly
the shipped artefact.

Every asset: UVs on all parts, grounded at Y = 0, 0 degenerate triangles, 0 inverted faces, no
global `DoubleSide`, texture payload far inside the 600 KB budget.

## 4. Reference features reproduced

**Kettle** — brushed body with a shoulder taper, white lower shell, flat power base with six
locating slots and a centred connector, hinged dome lid with a black knob, conical spout with a
filter lip, chunky D-handle on pads with a translucent water window and level ticks behind it,
illuminated amber rocker, and a cord leaving the underside.

**Microwave** — stainless cabinet with broken vertical edges, drop-down door with rails that
overlay the cabinet face, tinted window with a welded 11 × 7 shielding grid, chrome bar handle
on two standoffs, black control column with an LED window and six membrane buttons, vented
rear panel with louvres, cord and plug, four feet over a recessed base plate.

**Laptop** — 14-inch chassis built as a three-ring rounded-rect loft, five-row keycap grid
joined into one component, spacebar, trackpad with a hairline gap ring, hinge barrel with
chrome caps, lid tipped open 100° by a single transform (the screen faces down when flat, so it
faces the user when open), slim bezel with camera dot, six recessed side ports, rear and
underside vents, four rubber feet.

**Framed print** — walnut rails with mitred corners and a stepped front lip, gold slip let into
the rabbit, linen mount, landscape print, kraft backing board, two D-rings with a sagging
wire, eight retaining clips and four frame screws. Built with its bottom edge on Y = 0 and its
back on Z = 0 so the game can hang it at any height, exactly like the shipped model.

## 5. Spatial integrity

`foundry.py spatial` on the exported GLB with declared relationships: **0 open findings on all
four assets**. The validator drove real changes before that:

- kettle: the water window and level ticks were buried in the lower shell, and the switch
  collided with the lower handle pad — both re-positioned.
- microwave: the brand plate passed through the top door rail; the cord and plug first added
  12 cm of depth to the placement box, then were re-routed along the floor.
- laptop: the screen, bezel and camera were rotated with the wrong axis and ended up as
  horizontal flaps; the lid assembly is now built flat with the hinge at the local origin and
  tipped open by one transform. The hinge barrel also stuck 30 cm out of the side.
- print: the print texture tiled twice across the panel; single-tile UVs fix it.

Correct shared-volume joints (handle mortised into a kettle body, door rails overlaying a
cabinet, welded shielding grid on the window, slip let into the frame rabbit, wire threaded
through the D-rings …) are declared in each manifest's `intentionalIntersections` with a
written reason.

## 6. Independent review

`foundry.py review-model --reviewer independent-reviewer --modeler modeling-agent` with the
reference sheet, six-view render and three close-ups per asset:

| asset | mean IoU | best view | findings open | status |
|---|---|---|---|---|
| `cerek_elektrik` | 0.628 | right 0.739 | 0 | approved round 1 |
| `mikro_ketuhar` | 0.797 | right 0.947 / bottom 0.942 / top 0.921 | 0 | approved round 1 |
| `laptop_kerja` | 0.614 | top 0.921 / front 0.906 / bottom 0.907 | 0 | approved round 1 |
| `lukisan_dinding` | 0.445 | front 0.860 | 0 | approved round 1 |

Every sub-threshold view is accepted individually in `review.json` with its reason (§7).

## 7. Honest limitations

1. **No user photo.** The AI sheets are the working authority; they cannot override a real
   photo if one is supplied later.
2. **The sheets are not orthographic.** The kettle sheet draws every cell from a
   three-quarter angle, and the laptop sheet draws its side cells with a perspective camera.
   An orthographic render therefore cannot coincide with those masks; the measured
   proportions were taken off the sheet and the shipped placement boxes preserved.
3. **Contact shadows and crop margins.** The microwave and kettle cells sit on a gradient
   background with a soft shadow, which the mask extraction reads as extra silhouette. That is
   why the microwave front/rear cells score 0.66 while the right/top/bottom cells of the same
   body score 0.92–0.95.
4. **A framed print is a 42 mm slab.** Its side/top/bottom silhouettes are thin bars while the
   sheet draws those cells overscaled and cropped against the cell edge (the right cell runs
   out of frame, giving IoU 0.000). Front view 0.860 is the meaningful number.
5. **The print's artwork is generated.** It is a texture, not a reproduction of a real
   painting; it reads correctly at game distance but it is not a copy of any specific artwork.
6. **Preview tone.** The CPU preview has no image-based lighting, so the dark plastics read
   darker than they will in game; shape and placement are judged from it, not tone.
7. **Stale spec files.** The four old `specs/shop/shop_<id>.json` files remain as history;
   `build_shop.py` now skips all eight reference-rebuilt ids.

## 8. Integration

- `tools/asset-foundry/models/{cerek_elektrik,mikro_ketuhar,laptop_kerja,lukisan_dinding}.py`
- `tools/asset-foundry/textures/room/prepare_textures.py` — new `art_landscape` derivation
- `tools/asset-foundry/tools/make_manifests.py` — the four asset/material/technique tables and
  their `intentionalIntersections` registers
- `tools/asset-foundry/shop/integrate_rebuilt.py` — now ships all eight rebuilt ids
- `tools/asset-foundry/shop/build_shop.py` — skips the same eight ids

No store keys, save schema or storage naming changed (`hotel_pengurus_save_v2`,
`hotel3d_asset_cache_v2`, `hotel3d_build_id`, `hotel3d_build_reloaded`, `window.hotelBuild`).

## 9. QA

- `python3 tools/asset-foundry/tests/test_foundry.py` → ALL ASSET FOUNDRY TESTS PASSED (10/10)
- `npx tsc --noEmit` → clean
- `npm run build` → ok
- `foundry.py spatial` → 4/4 pass, 0 findings
- `foundry.py review-model` → 4/4 approved
- shipped GLB sha256 == `reviewedBuildSha256` for all four

## 10. Evidence

- `docs/pilot4/sixview/<id>.png` — ortho sheets rendered from the shipped GLBs
- `docs/pilot4/closeup/<id>_closeup_*.png` — 3 detail views per asset
- `docs/pilot4/review/<id>/comparison_{side_by_side,overlay,diff}.png`
- `docs/pilot4/refs/<id>/{component_manifest,material_manifest,review}.json`
