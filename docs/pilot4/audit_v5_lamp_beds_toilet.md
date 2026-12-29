# Audit v5 — lampu bilik, katil bujang, katil dua tingkat, toilet

Round 5 of the Asset Foundry rebuild. Four models rebuilt from scratch under
`AGENTS.md` (stages 1–9) + `tools/asset-foundry/MODELING_STANDARD.md`, including the
6R/7S/8R stages added in the previous round (near-reference reproduction, spatial
integrity, independent review + matched-camera reconstruction).

| asset id | GLB | build | tris | parts | tex | spatial | review |
|---|---|---|---|---|---|---|---|
| `lamp` (lampu bilik) | `out/lampu_bilik/lampu_bilik.glb` | `15e5a8e72ee3` | 5 116 | 17 | 33.0 KB | 17 parts / 22 rel / **PASS** | approved, round 2, 0 major |
| `bed_single` (katil bujang) | `out/katil_bujang/katil_bujang.glb` | `969e55fda905` | 10 240 | 29 | 88.6 KB | 29 parts / 61 rel / **PASS** | approved, round 2, 0 major |
| `bed_bunk` (katil dua tingkat) | `out/katil_dua_tingkat/katil_dua_tingkat.glb` | `69ddd11fd135` | 14 480 | 41 | 64.2 KB | 41 parts / 100 rel / **PASS** | approved, round 2, 0 major |
| `toilet` (tandas) | `out/toilet/toilet.glb` | `386166b5901b` | 7 920 | 15 | 25.6 KB | 15 parts / 21 rel / **PASS** | approved, round 2, 0 major |

Texture payloads are well inside the 600 KB per-asset budget (largest: 88.6 KB).

## 1. References (authority chain)

The user supplied **no product photos** for these four assets. For every asset the
six-view sheet generated for this rebuild is therefore recorded as the *working
authority*:

* `docs/ref/lampu_bilik_sixview.png`
* `docs/ref/katil_bujang_sixview.png`
* `docs/ref/katil_dua_tingkat_sixview.png`
* `docs/ref/toilet_sixview.png`

Each manifest carries the same statement in its `note`, and each review round records
that the sheet is a generated proxy that may never override a real photo if one appears
later.

## 2. What was built (feature checklist taken off the sheets)

**Lampu bilik** — brushed-brass base disc (R 65 mm, 22 mm) on a dark felt pad and four
rubber feet, knurled collar, tapered column (R 17.5 → 8.2 mm) ending in a turned ball
joint, three-arm brass spider with an inner ring, off-white linen empire shade
(R 132 → 86 mm, 4 mm wall, 194 mm tall) with brass trim sleeves top and bottom, braided
cord leaving the base at the rear. Overall height 436 mm.

**Katil bujang** — four tapered walnut legs (46→42 mm) with 70 mm brass socks, slim
walnut side rails (90 mm deep) and a foot rail, headboard of two square posts carrying
**four** padded cream-linen channels, 900 × 200 × 1 880 mm mattress, folded white duvet,
two stacked pillows, five pine slats on screwed cleats over a dark felt dust cover
(reference underside shows exactly that read: pale slats over dark felt).
Frame 0.93 × 1.91 m, rail top 0.34 m, headboard 0.95 m.

**Katil dua tingkat** — four 62 mm square posts on brass socks rising to 1.78 m, two
decks of walnut rails (top 0.42 / 1.34 m) with white duvets and one pillow each, two
guard rails per long side at 1.60 / 1.72 m, low walnut end boards above the top mattress,
a straight ladder (two stiles, three flat rungs) on the right-hand side, four pine slats
per deck.

**Toilet** — one continuous superellipse loft for the china body (PCHIP silhouette: foot
→ waist → flare → rim), rolled rim band, closed seat + domed lid forward of the hinge
line, close-coupled cistern bedded on the rim deck through a china waist, chrome
dual-flush button, rear-left inlet elbow, rear-right side waste connector, three moulded
ribs and the outlet spigot underneath. 0.37 × 0.66 m plan, 0.80 m overall height.

## 3. Tooling changes

* `foundry/mesh_ops.draped_duvet()` gained a `flare` parameter (default `0.65`, i.e. the
  previous behaviour). The old skirt swung outboard by `0.65 × drop`, which made a
  duvet ~1.21 m wide on a 0.93 m bed and pushed it through posts, rails and the ladder.
  The beds now use `flare = 0.02`, so the skirt hangs almost vertically inside the frame.
* `lathe()` was already capping profiles that start away from the axis by fanning a disc
  to the centre. The lamp's brass trim rings used that path and were therefore **solid
  discs across the shade opening**. They are now built as solidified open cylinders
  (`lathe(cap_ends=False)` + `solidify_shell`), which is a genuine hollow annulus.

## 4. Spatial integrity (stage 7S)

Every part is declared in a component manifest (`docs/pilot4/refs/<asset>/component_manifest.json`)
with relationships limited to the eight supported kinds, plus explicit semantic checks.
All four assets pass with 0 major findings:

* `lamp` — feet on the floor, disc on the pad, collar on the disc, column inside the shade
  opening, trim sleeves embedded in the shade, cord clear of the shade, nothing below Y=0.
* `bed_single` — four socks on the floor, mattress resting on the felt/slat deck (not the
  rail top), pillow on the mattress, slats on their cleats, frame above the floor.
* `bed_bunk` — four socks on the floor, both mattresses on their slat decks, guard rails
  above the top mattress surface, ladder clear of the lower mattress, nothing below Y=0.
* `toilet` — pan + outlet spigot on the floor, seat on the rim, lid on the seat, cistern
  carried by the china waist, cistern lid on the mouth, waste connector clear of the seat.

Three genuine geometry defects were found by the checker during this round and fixed in
the models, not in the manifest:

1. the lamp's spider arms were mis-rotated (two arms overlapped, the third flew off the
   axis) and the column stopped 156 mm short of the spider — the column now runs to the
   shade's top ring;
2. both beds' mattresses floated 82–131 mm above their slats — the slat decks were
   raised to just under the rail tops;
3. the toilet's cistern was carried on two invisible legs behind the pan and its china
   waist cut through the seat — the pan's rim deck was extended back, the cistern lowered
   onto it and the seat moved forward of the hinge line.

## 5. Matched-camera reconstruction (stage 8R) and its limits

Silhouette IoU is computed per view against the generated sheet after a **uniform** fit
(non-uniform stretch is never allowed, it inflates IoU):

| asset | front | rear | left | right | top | bottom | mean |
|---|---|---|---|---|---|---|---|
| lamp | 0.669 | 0.710 | 0.264 | 0.479 | 0.287 | 0.804 | 0.535 |
| bed_single | 0.611 | 0.474 | 0.241 | 0.609 | 0.631 | 0.803 | 0.562 |
| bed_bunk | 0.740 | 0.737 | 0.942 | 0.929 | 0.948 | 0.872 | 0.861 |
| toilet | 0.842 | 0.844 | 0.715 | 0.835 | 0.906 | 0.827 | 0.828 |

The bunk and the toilet clear the 0.80 threshold in four of six views and both score
above 0.82 mean. The lamp and the single bed are recorded as **accepted limitations**,
for one measured reason: the AI sheets are internally inconsistent. Inside a single
sheet the cells disagree with each other on framing and on aspect — e.g. the bed sheet's
front cell measures a width:height that differs from its own rear cell by 13 %, its
"left" cell is a zoomed crop that cuts the headboard out of frame, and the lamp's "left"
cell is a three-quarter perspective view with the cord on the opposite side. A single
orthographic silhouette cannot satisfy contradictory cells, so every sub-threshold view
is individually recorded in `docs/pilot4/refs/<asset>/review.json` with its own reason
instead of being averaged away.

## 6. Independent review (stage 8R)

Reviewer identity `independent-reviewer` differs from modeler `modeling-agent` (enforced
by the tool). Each asset reads the reference, the six-view sheet rendered **from the
exported GLB**, and two close-ups (`docs/pilot4/closeup/<asset>_closeup_*.png`).

Round 1 of all four was **disapproved** and the tool was right: it caught two real
defects — the lamp's material manifest named materials that no part used, and the
close-ups were stored under the model file name instead of the asset id, so the evidence
was incomplete. Both were fixed (manifest renamed to the registered material names,
close-ups re-rendered as `<asset>_closeup_*.png`) and round 2 returned **approved with
0 major findings** for all four assets.

QA on the reviewed builds: grounded at Y=0, UVs on every part, 0 inverted parts,
0 non-manifold edges, 0 degenerate triangles, manifest component counts equal to GLB node
counts, no unused materials, texture budget respected.

## 7. Integration

Shipped by overwriting the existing files so every current reference keeps working:

| file | source build |
|---|---|
| `public/assets/models/table_lamp.glb` | lampu_bilik |
| `public/assets/models/toilet.glb` | toilet |
| `public/assets/models/shop/katil_single.glb` | katil_bujang |
| `public/assets/models/shop/katil_bunk.glb` | katil_dua_tingkat |
| `public/assets/models/shop/lampu_meja.glb` | lampu_bilik |
| `public/assets/models/shop/tandas_baru.glb` | toilet |

`public/assets/models/shop/index.json` and the generated `src/game/shopModels.ts` were
updated with the real triangle counts (5 116 / 10 240 / 14 480 / 7 920) and mesh counts;
no storage key, save format or engine API changed. `npx tsc --noEmit` and `npm run build`
both succeed. `test_foundry.py`: 10/10 suites pass.

Vercel was **not** touched, per the standing instruction.

## 8. Known limitations (not hidden)

1. **No user photos exist for these four assets.** All four references are generated
   six-view sheets; the models are faithful to them within the framing errors above.
2. The lamp and the single bed keep sub-0.80 IoU in several views because the sheets are
   internally inconsistent (documented per view).
3. The lamp's shade renders dark from the rear in the CPU preview because the preview
   has a single key light; the albedo is cream (mean 234/222/200) and the in-game PBR
   material has roughness 0.92 with no emissive.
4. `spatial.py` flags one lamp pair (column vs bottom trim sleeve) through its AABB +
   vertex-normal heuristic even though the parts are coaxial and 108 mm apart radially;
   this is declared in the manifest as a documented heuristic limitation, not a
   suppression of a real defect.
5. The bed's slat ends are visible as small pale tabs in one very tight close-up where
   the rounded mattress bottom leaves a hairline gap above the rail; it does not appear
   at normal viewing distance and is left as a cosmetic note.
