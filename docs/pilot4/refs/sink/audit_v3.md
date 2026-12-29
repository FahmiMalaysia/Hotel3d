# Sinki — reference-fidelity audit (v3)

Authority: `docs/ref/sinki_sixview.png` (AGENTS.md §1). Independent audit per §6, corrections
classified per §7. Renders: `docs/pilot4/sixview/sink.png` and
`docs/pilot4/closeup/sink_closeup_{drawers,faucet}.png`.

## v2 → v3 discrepancy register

| # | Component | Classification | Evidence in the reference | Fix |
| --- | --- | --- | --- | --- |
| 1 | Cabinet face | incorrect geometry | a **face frame** with vertical stiles and top/bottom rails, drawer fronts set *into* it | added `face_frame_stile_left/right`, `face_frame_rail_top/bottom` (30 mm) |
| 2 | Drawer fronts | incorrect geometry | separate fronts with 5–7 mm shadow reveals, not painted lines | fronts inset 6.5 mm behind the frame face with 7 mm gaps |
| 3 | Bar pulls | incorrect geometry | wide flat brass bars (~330 mm) on two Ø 11 mm posts | `_bar_pull` rebuilt: flat 330 × 15 × 11 mm bar + two Ø 11 mm posts |
| 4 | Basin size | incorrect proportions | bowl spans ~45 % of the cabinet width, shallow | Ø 0.30 m, 124 mm high (was Ø 0.38) |
| 5 | Basin shape | incorrect geometry | vessel bowl flaring to a rolled rim with a narrow foot | profile flared 0.56 R foot → 1.0 R rim, separate rolled rim ring |
| 6 | Basin position | incorrect positioning | bowl offset to the LEFT of centre | `BASIN_X = -0.055` |
| 7 | Faucet spout | incorrect geometry | tall U gooseneck reaching out over the bowl | `curved_spout(height=0.30, reach=0.205)` replace the short 0.25/0.15 arc |
| 8 | Faucet lever | missing geometry | a lever handle on the right of the body near the base | `faucet_lever_base` collar + `lever_handle(l=0.072)` |
| 9 | Faucet position | incorrect positioning | behind-right of the bowl, clear of the upstand | `FAUCET_X/Z = 0.135, -0.140` |
| 10 | Drain | incorrect proportions | compact chrome flange in the bowl centre | `drain_ring(0.026, 0.016)` |
| 11 | Cabinet grain | incorrect texture | fine **vertical** grain, no visible tiling seams | dedicated `walnut_vertical_src.png` → `walnut_satin_vertical.png` (256 × 512), planar UV at 1.4 |
| 12 | Plinth | correct — verified | recessed shadow line 30 mm inset | unchanged |

## Post-fix verification

- **Front:** face frame + two inset drawer fronts + 330 mm flat pulls, recessed plinth.
- **Rear:** plain back panel, four fixing screws, countertop overhang.
- **Left / Right:** upstand at the back, 30 mm front overhang, drawer reveal depth, spout arc.
- **Top:** bowl left of centre with drain + overflow, gooseneck behind-right with lever, quartz speckle.
- **Bottom:** recessed plinth and mounting blocks (hidden by the countertop, as in the reference).
- Close-ups: drawer/frame reveals, pull standoffs, gooseneck profile, lever.

Known limitation: CPU verifier ambient makes the bowl interior read grey; in-game PBR + env map
will show the white glaze.
