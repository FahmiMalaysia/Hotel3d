# Sinki — v4 rebuild, independent review & correction log

Reference (authority): `docs/ref/sinki_sixview.png`.
Review record: `docs/pilot4/refs/sink/review.json` (3 rounds, verdict **approved**).
Evidence: `docs/pilot4/sixview/sink.png`, `docs/pilot4/closeup/sink_closeup_{drawers,faucet}.png`,
`docs/pilot4/review/sink/comparison_{side_by_side,overlay,diff}.png` + `comparison_metrics.json`.

## Independent review of v3 — findings that forced this rebuild

| # | Classification | Finding (v3) | Correction (v4) |
|---|---|---|---|
| 1 | incorrect geometry | 30 mm face frame with stiles — the reference front is frameless: two drawer fronts inside the case edges | face frame removed; drawer fronts sit in the case opening with 4 mm reveals against the case sides |
| 2 | incorrect proportions | cabinet modelled 45 mm quartz top, 0.80 m case | 22 mm top slab, low back upstand 65 mm, thin front overhang |
| 3 | incorrect proportions | basin Ø 0.30 m | Ø 0.335 m, 0.128 m high, near-centre (29 mm left) as measured on the sheet |
| 4 | incorrect geometry | basin flared like a wok | near-cylindrical vessel profile with a small foot and a rolled rim |
| 5 | **incorrect positioning** | faucet spout swept toward +Z and passed over the bowl by accident; the outlet was 0.19 m from the bowl axis and behind the rim | faucet moved behind the bowl (x +0.183, z −0.175); spout yawed −55° so the outlet projects **inside** the basin opening, 50 mm above the rim — now machine-verified |
| 6 | incorrect structural connection | lever housing overlapped the flange and the spout | lever lowered onto the body below the gooseneck's springing point, pointing away from the arc |
| 7 | missing geometry | solid carcase block, so the reference's open underside with plywood bottom and brass brackets was invisible | carcase rebuilt as 18 mm boards (sides/back/top), real toe-kick board set, plywood bottom board, four brass brackets with screw heads |
| 8 | missing material | no light plywood or brass-pull material; brackets reused chrome | added `plywood_bottom` and `brass_pull` materials |
| 9 | incorrect positioning | bracket screws buried in a solid plinth | plinth replaced by four toe-kick boards, so the underside void is real |

## Spatial validation (new, machine-checked)

`foundry.py spatial` → **PASS**, 36 parts, 47 declared relationships, 9 candidate pairs tested,
0 major findings.

Key semantic check (`spatialChecks.outlet_over_opening`): the spout outlet must project inside the
basin's opening and hang above the rim. Measured after correction: outlet inside the opening,
~50 mm above the rim. The pre-correction build failed this check by 182 mm — the exact defect the new
rule is meant to catch.

Also verified: basin `rests_on` the countertop, fully inside the countertop footprint, faucet flange
`rests_on` the countertop, toe-kick boards on the floor, nothing below Y=0, and no unintended
intersections (11 declared construction overlaps: mitres, case joints, brazed spout, groove joints).

## Matched-camera visual comparison (uniform-fit silhouette IoU)

| view | IoU | aspect error | note |
|---|---|---|---|
| front | 0.811 | 17.4% | accepted: sheet renders the unit taller/narrower than a real vanity |
| rear | 0.811 | 16.0% | accepted: same |
| left | 0.697 | 26.3% | accepted: side cell is a 3/4 perspective view |
| right | 0.694 | 56.5% | accepted: 'right' cell is a 3/4 view from the other front corner |
| top | 0.791 | 29.7% | accepted: perspective top cell |
| bottom | 0.916 | 12.8% | passes |

Mean 0.787.

## Known remaining limitations

1. The reference sheet is internally inconsistent: its front cell implies height:width 0.86 and its
   side cell implies depth:height 0.41 — together they describe a 0.56 m-high, 0.23 m-deep unit. The
   model keeps realistic vanity proportions (0.66 × 0.44 m, 0.82 m counter) and the conflict is
   recorded in the review file rather than silently copying one cell.
2. The sheet's side/top cells are perspective renders, so orthographic renders cannot match them
   pixel-wise.
3. CPU preview renderer leaves the bowl interior in shadow; in-engine PBR with an environment map
   shows the white glaze.
