# Hotel3D — Complete Asset Upgrade & Performance Tracker

## Asset Inventory & Separate Verification Statuses

| Asset ID | Location | Model Generated | Technical QA Passed | Runtime Integration Verified | Actual In-Game Screenshot Captured | Visual QA Passed | Corrections Completed | Notes |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `hotel_bed_ref` | Rooms (bedrooms) | Yes (`models/hotel_bed_ref.py`) | Yes (`0/0/0/0`, `148.55 KB` tex) | Yes (`glbMap`) | Pending (no browser in sandbox) | Pending | Yes (inverted normals fixed) | 32 meshes, 4,023 verts, 7,576 tris |
| `bedside_table` | Rooms (bedrooms) | Yes (`specs/bedside_table.json`) | Yes | Yes (`glbMap`) | Pending | Pending | Yes (ref walnut tex) | 13 meshes, 810 verts, 1,296 tris |
| `table_lamp` | Rooms (bedrooms) | Yes (`models/table_lamp.py`) | Yes (`0/0/0/0`, `30.56 KB` tex) | Yes (`glbMap`) | Pending | Pending | Yes (full replacement) | 12 meshes, 1,481 verts, 2,832 tris |
| `desk` | Rooms (bedrooms) | Yes (`specs/desk.json`) | Yes | Yes (`glbMap`) | Pending | Pending | Yes (ref walnut tex) | 14 meshes, 860 verts, 1,392 tris |
| `chair` | Rooms (bedrooms) | Yes (`models/chair.py`) | Yes (`0/0/0/0`, `94.77 KB` tex) | Yes (`glbMap`) | Pending | Pending | Yes (rebuilt + fixed normals) | 22 meshes, 1,642 verts, 3,024 tris |
| `painting` | Rooms (walls) | Yes (`specs/painting.json`) | Yes | Yes (`glbMap`) | Pending | Pending | N/A | 5 meshes |
| `sink` | Rooms (bathrooms) | Yes (`models/sink.py`) | Yes (`0/0/0/0`, `20.13 KB` tex) | Yes (`glbMap`) | Pending | Pending | Yes (rebuilt w/ faucet, drain, P-trap) | 19 meshes, 1,702 verts, 3,260 tris |
| `mirror` | Rooms (bathrooms) | Yes (`specs/mirror.json`) | Yes | Yes (`glbMap`) | Pending | Pending | N/A | 2 meshes |
| `toilet` | Rooms (bathrooms) | Yes (`specs/toilet.json`) | Yes | Yes (`glbMap`) | Pending | Pending | N/A | 5 meshes |
| `shower` | Rooms (bathrooms) | Yes (`models/shower.py`) | Yes (`0/0/0/0`, `0 KB` tex) | Yes (`glbMap`) | Pending | Pending | Yes (rebuilt from 17 KB v1) | 12 meshes, 755 verts, 1,416 tris |
| `counter_pc` | Reception counter | Yes (`models/counter_pc.py`, `967163a`) | Yes (`0/0/0/0`, `24.71 KB` tex) | Yes (`glbMap`, `56a08e5`) | Pending | Pending | Yes (28/28 manifest components) | 28 meshes, 1,221 verts, 2,236 tris |
| `sofa` | Lobby common area | Yes (`models/sofa.py`) | Yes (`0/0/0/0`, `120.98 KB` tex) | Yes (`glbMap`, `56a08e5`) | Pending | Pending | Yes (rebuilt from `buildSofa()`) | 23 meshes, 2,562 verts, 4,520 tris |
| `aircond` | All rooms (north wall) | Yes (`models/aircond.py`) | Yes (`0/0/0/0`, `0 KB` tex) | Yes (`glbMap`, `56a08e5`) | Pending | Pending | Yes (rebuilt from `buildAircond()`) | 10 meshes, 600 verts, 1,152 tris |

## Explicit Blockers (Honest Status)
1. **No headless browser in sandbox**: `chromium`, `google-chrome`, and `playwright` are not installed in `/home/user/Hotel3d`, so real in-game WebGL screenshots and live `renderer.info` frame-time measurements cannot be captured inside this sandbox.
2. **Software previews only**: Backface-culled renders exist under `tools/asset-foundry/out/` and are **not** substitutes for real in-game screenshots.
