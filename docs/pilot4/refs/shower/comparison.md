# Shower — comparison log (six views vs `docs/ref/shower_sixview.png`)

Sheet: `docs/pilot4/sixview/shower.png`

## Previous build — why it was replaced

The shipped `shower.glb` was a single opaque glass slab with a floating arm and a small mixer:
no riser, no escutcheons, no rain head nozzle plate, no dials, no hand wand, no hose. The
reference has all of them, so the model was rebuilt from the reference rather than patched.

## Iteration 1 — defects found in the rebuild

| View | Defect | Reference expectation |
| :--- | :--- | :--- |
| Front | Hose loop hugged the riser | wide loop hanging below the wand |
| Front | Glass rendered opaque, hiding the fittings | clear screen with slim chrome channels |
| Top | Head/arm crossed the top rail visually | arm sweeps forward, head clears the glass |

## Fixes applied

1. Hose path widened to x −0.16 with a 0.55 m drop loop, ending at the mixer outlet.
2. Glass given an alpha material (`screen_glass`, alpha 110) and the verification renderer now
   blends alpha surfaces instead of filling them opaque.
3. Arm re-pathed: riser → forward sweep → head at z = +0.29, 250 mm head clear of the glass.

## Final check — every side

- **Front:** centred riser, curved arm, Ø 250 rain head, mixer bar with two dials + lever, wand and hose. ✔
- **Rear:** glass back with the two wall escutcheons and standoffs, channels on both edges. ✔
- **Left / Right:** 45 mm riser standoff, arm reach ~0.30 m, mixer projection, hose loop depth. ✔
- **Top:** round head overhanging the riser, mixer bar across the riser, wand/ cradle to the left. ✔
- **Bottom:** perforated nozzle plate (texture reads), dials and lever from below, hose nut. ✔
