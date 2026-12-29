# Kerusi — v4 rebuild, independent review & correction log

Reference (authority): `docs/ref/kerusi_sixview.png`.
Review record: `docs/pilot4/refs/chair/review.json` (3 rounds, verdict **approved**).
Evidence: `docs/pilot4/sixview/chair.png`, `docs/pilot4/closeup/chair_closeup_{crest,leg,seat,underside}.png`,
`docs/pilot4/review/chair/comparison_{side_by_side,overlay,diff}.png` + `comparison_metrics.json`.

## Independent review of v3 — findings that forced this rebuild

The reviewer re-read the ORIGINAL reference (not the earlier analysis) and inspected the v3 GLB.
v3 was **disapproved**: several of its own modeling decisions were wrong.

| # | Classification | Finding (v3) | Correction (v4) |
|---|---|---|---|
| 1 | incorrect geometry | legs/posts modelled as square sawn sections; the reference shows smooth cylindrical shading with one vertical highlight, rounded post tops and a plain cylindrical brass sock | all members rebuilt as **circular loft sections** with a domed post top |
| 2 | incorrect structural connection | legs vertical | **compound splay**: outboard towards the floor, front legs forward, rear legs backward |
| 3 | incorrect geometry | crest rail bowed **forward** in plan | rail bows **backwards** at the centre and its rounded ends protrude past the posts (top view) |
| 4 | incorrect positioning | rail ends sat behind the posts with no protrusion | rail half-length 0.212 m vs post centres at ±0.160 m → 40 mm+ protrusion per side |
| 5 | incorrect geometry | piping cord along the top edge of the cushion — an invention | removed; plain upholstered slab with a shallow bottom welt |
| 6 | missing geometry | cabinet construction underside had no plywood/bracket detail | dust cover + 4 brass corner plates + screws retained; glides removed (not in the reference) |
| 7 | incorrect proportions | seat frame narrower than the reference and cushion too thin | cushion 0.462 × 0.080 × 0.424, frame spans leg centres, splay to ±0.212 m |
| 8 | incorrect proportions | total height 0.815 m against a 0.70 width:height ratio in the sheet | height 0.786 m, width 0.48 m (aspect error front 8.9%, rear 0.6%) |

## Spatial validation (new, machine-checked)

`foundry.py spatial` → **PASS**, 27 parts, 46 declared relationships, 9 candidate pairs tested,
0 major findings. Declared and verified relationships include: ferrules `attached_to` legs, legs
`connected_to` aprons, deck `connected_to` all four aprons, stretchers `connected_to` both legs,
cushion `rests_on` the seat frame, posts `connected_to` panel and rail, plates/screws `embedded_in`
the dust cover/plate. Eleven construction overlaps (tenons, rebated panel, rail sockets, upholstery
notching around the rear posts) are declared with reference-based reasons.

Semantic checks: four brass socks on the floor (`ground_contact`), nothing below Y=0, cushion on the
frame, rail clearance above the seat.

## Matched-camera visual comparison (uniform-fit silhouette IoU)

| view | IoU | aspect error | note |
|---|---|---|---|
| front | 0.743 | 8.9% | accepted: sheet is a mild perspective render |
| rear | 0.792 | 0.6% | accepted: same perspective bias |
| left | 0.484 | 5.2% | accepted: sheet side cell is a 3/4 view |
| right | 0.484 | 7.1% | accepted: same |
| top | 0.896 | 11.3% | passes |
| bottom | 0.624 | 0.8% | accepted: perspective underside |

Mean 0.671. All shortfalls are recorded as explicit limitations in `review.json` with reasons.

## Known remaining limitations

1. Reference cells mix perspective with orthographic framing, so an orthographic GLB render can never
   reach pixel parity on the side/underside cells.
2. The sheet's own cells disagree on width:height (front 0.70, side 0.91). The model keeps realistic
   chair proportions; the conflict is documented instead of silently adopting one cell.
3. The back panel's arched top face shows UV banding under the CPU preview renderer (three.js with a
   proper UV-scaled texture does not show it at this scale).
