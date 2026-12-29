# Set Shower Hujan (Exposed Rain Shower Set) — Reference Analysis

**Asset:** `shower` (Set Shower) · **Reference sheet:** `docs/ref/shower_sixview.png`
**Pipeline stage:** 2–4 of `tools/asset-foundry/MODELING_STANDARD.md`

## Six-view reading

| View | What it fixes |
| :--- | :--- |
| Front | Vertical riser dead centre, wide round rain head on a curved arm at the top, thermostatic mixer bar low with **two round dials** and a centre diverter, hand wand docked left of the riser with the hose looping down, frameless glass screen with a slim channel on each vertical edge |
| Rear | Plain glass back, wall standoffs and escutcheons at the two riser mounting heights |
| Left / Right | Glass thickness, riser standoff distance from the wall, arm reach (~300 mm), mixer bar projection |
| Top | Round rain head Ø 250 mm overhanging the riser, arm sweeping forward, mixer bar horizontal across the riser |
| Bottom | Perforated nozzle face (dark silicone plate), hose loop, mixer dials and lever from below |

## Overall proportions (metres)

2.05 H × 0.92 W × 0.42 D (head overhang) · glass 0.88 × 1.95 × 0.008 with 30 mm
chrome channels · riser Ø 26 mm from y 0.18 to 1.92, 70 mm off the wall ·
rain head Ø 0.25 with a Ø 0.21 nozzle plate · mixer bar Ø 34 mm at y 0.90, 0.24 long ·
dials Ø 0.062 · hand wand 0.20 long · hose Ø 0.014 looping to y 0.42.

## Level A — Primary components

- Frameless glass screen.
- Vertical riser pipe.
- Rain shower head + curved arm.
- Thermostatic mixer bar.

## Level B — Secondary components

- Wall channels for the glass (left/right) + top rail.
- Two riser escutcheons with standoffs.
- Two mixer dials + centre diverter lever.
- Hand wand + cradle.
- Flexible hose loop.

## Level C — Micro-details

- Perforated nozzle plate under the rain head.
- Head connector collar between arm and head.
- Mixer escutcheons behind each dial.
- Wand face/nozzle rings and the hose nut.
- Arm elbow radius and pipe end caps.

## Material analysis

| Region | Material ID | Surface |
| :--- | :--- | :--- |
| Pipes, arm, mixer, dials, channels, cradle | `chrome_fitting` | brushed stainless / chrome (roughness 0.22, metallic 0.95) |
| Rain head body, wand body | `chrome_fitting` (same alloy, satin) | — |
| Nozzle plate | `nozzle_silicone` | dark perforated silicone (roughness 0.55) |
| Glass screen | `screen_glass` | clear tempered glass with a faint cool tint (alpha 0.42) |

Textures: `textures/room/chrome_satin.png`, `textures/pilot/grille_perf.png`.
