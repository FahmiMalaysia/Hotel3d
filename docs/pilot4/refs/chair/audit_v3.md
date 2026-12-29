# Kerusi — reference-fidelity audit (v3)

Authority: `docs/ref/kerusi_sixview.png` (AGENTS.md §1). Independent audit per §6, corrections
classified per §7. Renders: `docs/pilot4/sixview/chair.png` (six ortho views) and
`docs/pilot4/closeup/chair_closeup_{crest,seat,leg,underside}.png` (close-ups per §5).

## v2 → v3 discrepancy register

| # | Component | Classification | Evidence in the reference | Fix |
| --- | --- | --- | --- | --- |
| 1 | Legs / back posts | incorrect geometry | square sawn sections with softened arrises that taper; v2 used round lathe turnings | rebuilt as `loft()`s through rounded-rectangle rings (`_tapered_member`) |
| 2 | Rear leg ↔ back post | incorrect structural connection | one continuous raked member (5°), not two stacked parts | single loft, ring centres sheared by `_rake_z(y)` |
| 3 | Crest rail | incorrect geometry | arches in elevation **and** bows in plan, ends socket into the posts | `loft` sweep (`_curved_plank`) along a 42-sample arch+bow curve, 44 × 30 mm section |
| 4 | Crest rail end bosses | incorrect geometry | v3a added ball bosses that the reference does not have | bosses deleted; the rail now dies into the post tops |
| 5 | Side stretchers | **missing geometry** | a stretcher runs front leg → rear leg on each side | added `stretcher_left/right`, square 24 × 22 mm, mitred to the rake |
| 6 | Seat cushion | incorrect proportions | ~90 mm crowned cushion overhanging ~20 mm, welt on the top edge | `sculpted_cushion` 442 × 88 × 442, roundness 0.20, piping loop on the welt line |
| 7 | Back panel | incorrect geometry | panel fills the frame, top edge follows the rail arch | width 356 mm (butts into both posts), arch 30 mm, `planar_uv` to kill banding |
| 8 | Seat deck | incorrect geometry | not visible below the cushion in the reference | deck reduced to 352 mm and dropped inside the aprons |
| 9 | Corner blocks | incorrect geometry | square brass plates with a screw head, one per corner | plates 48 × 7 × 48 + `corner_screw_*` revolved screw heads |
| 10 | Brass socks | incorrect geometry | ~62 mm polished socks wrapping the leg, octagon-free | sock lofted with 6 corner segments, 4 mm proud of the wood |
| 11 | Linen texture | incorrect texture | fine even weave, not noise | crop-derived `linen_weave.png`, uv 2.6 |
| 12 | Walnut tone | incorrect texture | satin mid-brown, not black | `walnut_satin.png` lifted to mean RGB 112 / 71 / 47 |

## Post-fix verification (every side, per §5/§8)

- **Front:** square taper, sock, stretcher, welt, framed panel, arched rail meeting both posts.
- **Rear:** continuous raked member foot→post, plain rear apron, stretcher ends.
- **Left / Right:** 5° rake, side apron, stretcher line, cushion overhang, rail bow.
- **Top:** crest rail plan bow (centre behind the ends), cushion covering the frame.
- **Bottom:** four brass corner plates **with screw heads**, felt dust cover, four glides.
- Close-ups: crest joint, leg/sock taper, cushion welt, underside hardware.

Remaining known limitation: the CPU verifier shades concave fabric bowls/panels with a single
directional light, so panel shading reads flatter than in-game (three.js PBR + env map).
