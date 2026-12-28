# Hotel3D — Complete Asset Upgrade & Performance Tracker

## Asset Inventory & Status

| Asset ID | Location | Old Source | New GLB Path | Verts / Tris | Textures (≤ 600 KB) | QA (Inverted / Degen / NM / DS) | Status |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `hotel_bed_ref` | Rooms (bedrooms) | `hotel_bed_ref.glb` (v1, inverted pillows/mattress/legs) | `/assets/models/hotel_bed_ref.glb` | 4,023 / 7,576 | 148.55 KB | `0 / 0 / 0 / 0` | Complete (code-verified) |
| `bedside_table` | Rooms (bedrooms) | procedural | `/assets/models/bedside_table.glb` | 810 / 1,296 | 21.84 KB | `0 / 0 / 0 / 0` | Complete |
| `table_lamp` | Rooms (bedrooms) | `table_lamp.glb` (v1, open shells & 80 degen tris) | `/assets/models/table_lamp.glb` | 1,481 / 2,832 | 30.56 KB | `0 / 0 / 0 / 0` | Complete (full replacement) |
| `desk` | Rooms (bedrooms) | procedural | `/assets/models/desk.glb` | 860 / 1,392 | 21.84 KB | `0 / 0 / 0 / 0` | Complete |
| `chair` | Rooms (bedrooms) | `chair.glb` (v1, inverted cushions/legs) | `/assets/models/chair.glb` | 1,642 / 3,024 | 94.77 KB | `0 / 0 / 0 / 0` | Complete |
| `painting` | Rooms (walls) | procedural | `/assets/models/painting.glb` | — | ≤ 600 KB | verified | Complete |
| `sink` | Rooms (bathrooms) | `sink.glb` (v1, open basin/faucet) | `/assets/models/sink.glb` | 1,702 / 3,260 | 20.13 KB | `0 / 0 / 0 / 0` | Complete |
| `mirror` | Rooms (bathrooms) | procedural | `/assets/models/mirror.glb` | — | ≤ 600 KB | verified | Complete |
| `toilet` | Rooms (bathrooms) | procedural | `/assets/models/toilet.glb` | — | ≤ 600 KB | verified | Complete |
| `shower` | Rooms (bathrooms) | `shower.glb` (v1, 17 KB basic) | `/assets/models/shower.glb` | 755 / 1,416 | 0 KB | `0 / 0 / 0 / 0` | Complete |
| `counter_pc` | Reception counter | procedural box PC | `/assets/models/counter_pc.glb` | 1,221 / 2,236 | 24.71 KB | `0 / 0 / 0 / 0` | Complete (wired in `glbMap`) |
| `sofa` | Lobby common area | procedural box `buildSofa()` | `/assets/models/sofa.glb` | 2,562 / 4,520 | 120.98 KB | `0 / 0 / 0 / 0` | Complete (wired in `glbMap`) |
| `aircond` | All rooms (north wall) | procedural box `buildAircond()` | `/assets/models/aircond.glb` | 600 / 1,152 | 0 KB | `0 / 0 / 0 / 0` | Complete (wired in `glbMap`) |

## Excluded Store-Only Catalogue Items
Items that exist only in `src/game/catalog.ts` and are not placed in the default hotel world were intentionally excluded from asset generation per scope rules. Their PC store preview areas remain cleanly empty (`ModelPreview3D.tsx`).

## Phase 2 — Performance Audit Notes
- **Texture budget**: Every upgraded GLB uses ≤ 150 KB combined unique compressed JPEG textures (strictly under the 600 KB budget).
- **PC 3D previews (`ModelPreview3D.tsx`)**: Lazy-loaded via `IntersectionObserver`, single static render frame (no idle animation loop), and full `geometry`/`material`/`texture`/`renderer` disposal on unmount.
- **Asset caching (`HotelEngine.ts`)**: `glbTemplates` caches each loaded GLB once and clones it (`glbTpl.clone(true)`) per instance, avoiding repeated network/decode stalls when entering rooms.
- **Note on live browser screenshots**: Headless Chromium / `node_modules` are not installed in this sandbox; all geometry QA is verified via `foundry/inspector.py`, `foundry/tests/test_foundry.py`, and software-rendered backface-culled previews under `tools/asset-foundry/out/`.
