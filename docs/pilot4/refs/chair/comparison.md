# Kerusi — comparison log (six views vs `docs/ref/kerusi_sixview.png`)

Renderer: `python3 .tooling/texrender/texpreview.py --glb tools/asset-foundry/out/chair/chair.glb --sheet`
Sheet: `docs/pilot4/sixview/chair.png`

## Iteration 1 — defects found

| View | Defect | Reference expectation |
| :--- | :--- | :--- |
| Front | Two brass squares floating outside the seat frame | corner blocks sit inside the frame corners |
| Front | Crest rail arced above the post tops, leaving two knobs and a gap | rail ends socket into the posts |
| Front | Back panel too small, floating inside the opening | panel fills the frame between posts and crest rail |
| Front / Rear | Linen read as grey static, walnut almost black | visible weave, satin mid-brown walnut (reference tone) |
| Top | Cushion too oval, welt visible only at the front | square-ish plump cushion with a full welt |
| Side | Back panel edge streaked | flat panel needs a single-axis UV projection |

## Fixes applied

1. Corner blocks re-anchored to `(±(FRONT_X-0.022), LEG_TOP_Y-0.046, apron inner face)`.
2. `BACK_HEIGHT` 0.86 → 0.83, crest rail widened to ±0.219 with a +46 mm arch so it swallows the post tops.
3. Back panel 0.300×0.250 → 0.345×0.300 and moved to sit inside the opening.
4. New derived albedos (`walnut_satin.png` lifted to mean RGB 112/71/47, `linen_weave.png` cropped so weave cells read at 512 px) + uv_scale 2.6.
5. Cushion roundness 0.30 → 0.17, piping loop raised to the cushion's upper welt line.
6. Added `planar_uv()` in `foundry/mesh_ops.py` and applied it to the back panel → banding gone.

## Final check — every side

- **Front:** crest rail meets both posts, panel framed, two pulls… n/a; welt line continuous. ✔
- **Rear:** raked rear member continuous from foot to post top, panel visible through the frame. ✔
- **Left / Right:** 5° back rake, seat frame depth, ferrule socks. ✔
- **Top:** cushion covers the frame, crest rail arcs toward the viewer. ✔
- **Bottom:** 4 brass corner blocks inside the frame, dust cover closed, 4 glides. ✔
