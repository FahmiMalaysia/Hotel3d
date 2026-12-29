# Meja — comparison log (six views vs `docs/ref/meja_sixview.png`)

Sheet: `docs/pilot4/sixview/desk.png`

## Iteration 1 — defects found

| View | Defect | Reference expectation |
| :--- | :--- | :--- |
| Front | Legs read as thin sticks (~27 mm at the collar) | chunky turned legs (~48 mm) tapering to a brass cap |
| Front | Drawer fronts invisible — apron read as one flat band | two drawer fronts with visible reveals and a centre stile |
| Front | Brass nubs at both apron ends | apron must run into the legs, no corner gap |
| Front | Corner blocks hanging in mid-air below the apron | blocks sit under the apron corners |
| Side | Escutcheon protruding ~15 mm | escutcheon near-flush on the drawer face |

## Fixes applied

1. Leg profile thickened (top r 0.0246, taper to r 0.0145) and the brass cap enlarged to 46 mm.
2. Drawer fronts recessed 3 mm with 6 mm reveals plus a centre stile; pulls and escutcheons repositioned onto them.
3. Apron widths changed to `2*LEG_X - 0.010` / `2*LEG_Z - 0.010` so they meet the legs.
4. Corner blocks moved to `apron_y - APRON_H/2 - 0.044` and inset from the legs.
5. Escutcheon proudness reduced to 2.5 mm.

## Final check — every side

- **Front:** two drawer fronts, four brass pulls, two keyhole escutcheons, moulded top edge. ✔
- **Rear:** plain apron, turned legs at the corners, no floating hardware. ✔
- **Left / Right:** top overhang + under-lip, drawer reveal step, thick turned legs, brass caps. ✔
- **Top:** single continuous walnut top. ✔
- **Bottom:** four brass corner blocks inside the apron, four brass caps + glides. ✔
