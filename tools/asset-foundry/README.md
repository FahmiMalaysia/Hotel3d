# Hotel3D Asset Foundry

AI-controllable 3D modeling, PBR texturing, QA inspection, texture-budget enforcement, and GLB export pipeline for **Hotel3D**.

## Environment & Technology Decision

- **Blender:** Not installed in this sandbox environment.
- **Selected Backend:** Python 3.11 + `trimesh` (`5.2.6`) + `numpy` (`2.4.6`) + `scipy` (`1.17.1`) + `Pillow` (`13.0.0`).
- **Format:** Self-contained **GLB (glTF 2.0)** with embedded compressed JPEG PBR textures, directly compatible with Three.js `GLTFLoader` in Hotel3D.
- **Strict Texture Budget:** Combined unique texture payload per asset MUST NOT exceed **600 KB** (`foundry/materials.py` enforces and reports this automatically).

## Installation

```bash
python3 -m pip install numpy scipy pillow trimesh
```

## CLI Usage (AI-Controllable Interface)

```bash
# Build GLB, compress textures, run QA audit, and render 5 preview views
python3 tools/asset-foundry/foundry.py build tools/asset-foundry/specs/hotel_bed.json

# Inspect geometry statistics of any GLB
python3 tools/asset-foundry/foundry.py inspect tools/asset-foundry/out/hotel_bed/hotel_bed.glb

# Render headless multi-angle preview PNGs (no GPU required)
python3 tools/asset-foundry/foundry.py render tools/asset-foundry/out/hotel_bed/hotel_bed.glb

# Verify 600 KB texture budget and UV/grounding QA
python3 tools/asset-foundry/foundry.py verify tools/asset-foundry/out/hotel_bed/hotel_bed.glb
```

## Visual Workbench

Open `tools/asset-foundry/viewer.html` in a browser (supports drag/file upload or `?glb=/assets/models/hotel_bed.glb`) for interactive orbit/pan/zoom, Front/Rear/Side/Top views, Wireframe, Normal visualization, Grid, and live mesh statistics.

## Supported Modeling Operations (`foundry/mesh_ops.py`)

| Op | Description |
|----|-------------|
| `beveled_box` | Chamfered/rounded rectangular solid with configurable bevel radius & segments |
| `lathe` | Rotational turning around Y-axis from 2D `[(r, y), ...]` profile (legs, finials, lamps) |
| `curved_headboard` | Arched, beveled upholstered headboard panel |
| `sculpted_cushion` | Smoothly subdivided superellipsoid cushion/pillow/mattress with optional pinched edge seam |
| `draped_duvet` | Solidified draped bedding shell with organic folds and side overhang |
| `mirror` | Mirror any component across `x`, `y`, or `z` with outward normals preserved |
| `compute_box_uvs` | Tri-planar real-world meter-scaled UV projection |

## Material Presets (`foundry/materials.py`)

`wood`, `fabric`, `mattress`, `bedding`, `ceramic`, `porcelain`, `metal`, `paint`, `plaster`, `glass`, `leather`.

## Vertical Slice Proof — `hotel_bed`

- **Output GLB:** `public/assets/models/hotel_bed.glb` (`1000.78 KB`)
- **Geometry:** 13 meshes | 2,420 vertices | 4,560 triangles | Dimensions: `1.786 × 1.32 × 2.149 m` | Grounded Y=0: `True` | UVs OK: `True`
- **Texture Payload:** `148.55 KB / 600.0 KB` (**PASS** — 4 unique real AI-generated JPEG textures):
  - `walnut_wood_albedo_512.jpg` (`512×341`): `22.35 KB`
  - `headboard_fabric_albedo_512.jpg` (`512×501`): `71.11 KB`
  - `mattress_ticking_albedo_512.jpg` (`512×505`): `30.53 KB`
  - `linen_bedding_albedo_512.jpg` (`512×500`): `24.55 KB`


## Skinned / Animated Characters — `myth_npc` (Bunian Kecil)

The game's mythological NPC is **not** a low-poly primitive assembly. It is one
continuous organic surface with a real skeleton and baked animation clips.

| Stage | Script | What it does |
|-------|--------|--------------|
| Model | `models/myth_npc.py` | Describes the creature as signed-distance primitives that are **smooth-unioned**, polygonises with marching cubes, Laplacian + Humphrey smoothing, then paints every feature (iris/pupil/catch-lights, lids, blush, brows, smile, horn tips, moss hair, leaf tunic, belt buckle, tail leaf) into a dense vertex-colour buffer with soft anti-aliased masks. |
| Rig | `models/myth_npc.py` | 23 bones; each SDF primitive carries a bone name, so skin weights fall out of the same distance field and are then smoothed over the mesh. |
| Animation | `models/myth_npc.py` | Four baked clips at 30 fps: `idle`, `walk`, `wave`, `enter` (duck-and-push through a doorway). |
| Export | `gltf_skin.py` | Minimal glTF 2.0 writer with skinning + animation support (trimesh cannot do either). Emits `JOINTS_0`/`WEIGHTS_0`, inverse bind matrices, and one sampler set per bone per clip. |
| Verify | `verify_npc_glb.mjs` | Loads the GLB with the real three.js GLTFLoader, asserts skeleton/skin/clip integrity, clones via `SkeletonUtils`, and proves the walk clip actually moves the arm and leg bones. |

```bash
python3 tools/asset-foundry/models/myth_npc.py            # full quality (~15 s)
python3 tools/asset-foundry/models/myth_npc.py --fast     # coarse shape check
node tools/asset-foundry/verify_npc_glb.mjs public/assets/models/myth_npc.glb
```

**Gotcha that cost an hour:** glTF matrices are *column-major*. Writing the
inverse bind matrices row-major leaves the bind pose warped (the mesh inflates
~20 % and floats above the floor) even though every accessor looks valid.

**In-engine readability:** the game uses ACES filmic tone mapping, which lifts
and desaturates mid-tones. Swatches go through `pal()` (saturation ×1.32,
exposure ×0.90) before linearisation so the creature does not render pastel.

Visual QA target `myth_npc` captures `wide` / `medium` / `close` / `gameplay`
views plus a clip strip (`myth_npc__clip_{idle,walk,wave,enter}__{medium,close}`)
and fails the run if the clip clock or the skeleton ever stops moving.
