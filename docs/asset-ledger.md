# Asset ledger — every 3D asset this project already has

**Generated file. Do not edit by hand** — run `python3 tools/asset-foundry/tools/asset_ledger.py`.

Read this before modelling anything. If an object is listed here it already exists: extend it, do not rebuild it from scratch, and never build the same object twice under two names (see the duplicate table at the bottom).

## Room assets (loaded by `HotelEngine.ts` → `glbMap`)

| file | engine kind | dims W×H×D (m) | parts | size | built by | status |
|---|---|---|---|---|---|---|
| `aircond.glb` | aircond | 0.882 × 0.283 × 0.268 | 26 | 139 KB | foundry `out/aircond_unit` | live |
| `bedside_table.glb` | bedside_table | 0.0 × 0.0 × 0.0 | 2 | 12 KB | no script in repo | live |
| `chair.glb` | chair | 0.462 × 0.813 × 0.499 | 27 | 1563 KB | foundry `out/chair` | user-fixed 2026-12-29 (Model3d.zip: kerusi.glb) |
| `counter_pc.glb` | counter_pc | 0.56 × 0.439 × 0.352 | 28 | 197 KB | foundry `out/counter_pc` | live |
| `desk.glb` | desk | 1.2 × 0.756 × 0.6 | 31 | 326 KB | foundry `out/desk` | live |
| `hotel_bed_ref.glb` | bed_queen | 0.0 × 0.0 × 0.0 | 6 | 117 KB | script `models/hotel_bed_ref.py` (no current build output) | live |
| `painting.glb` | painting | 0.92 × 0.665 × 0.04 | 5 | 507 KB | no script in repo | live |
| `shower.glb` | shower | 0.94 × 1.976 × 0.488 | 24 | 200 KB | foundry `out/shower` | live |
| `sofa.glb` | sofa | 2.08 × 0.84 × 0.85 | 23 | 52 KB | script `models/sofa.py` (no current build output) | live |
| `table_lamp.glb` | table_lamp | 0.0 × 0.0 × 0.0 | 4 | 31 KB | script `models/table_lamp.py` (no current build output) | user-fixed 2026-12-29 (Model3d.zip: lampuBilik (1).glb) |
| `toilet.glb` | toilet | 0.422 × 0.762 × 0.657 | 15 | 292 KB | foundry `out/toilet` | user-fixed 2026-12-29 (Model3d.zip: toilet.glb, identical to the shipped file) |

## Shop assets (`public/assets/models/shop/`)

`rebuild` = reference-driven rebuild from `models/<id>.py`; `declarative` = built from `shop/build_shop.py` specs.

| id | label | kind | dims W×H×D (m) | parts | size | source | status |
|---|---|---|---|---|---|---|---|
| `almari_baju` | Almari Pakaian | wardrobe | 0.0 × 0.0 × 0.0 | 5 | 30 KB | rebuild `models/almari_baju.py` | live |
| `cat_biru` | Cat Dinding Biru Tenang | wall_paint | 0.184 × 0.204 × 0.178 | 6 | 19 KB | declarative | live |
| `cat_krim` | Cat Dinding Krim Hangat | wall_paint | 0.184 × 0.204 × 0.178 | 6 | 19 KB | declarative | live |
| `cat_putih_sage` | Cat Dinding Hijau Lembut | wall_paint | 0.184 × 0.204 × 0.178 | 6 | 19 KB | declarative | live |
| `cerek_elektrik` | Cerek Elektrik | kettle | 0.227 × 0.261 × 0.245 | 26 | 139 KB | rebuild `models/cerek_elektrik.py` | live |
| `cermin_bilik_air` | Cermin Dinding | mirror | 0.62 × 0.821 × 0.05 | 4 | 12 KB | declarative | live |
| `karpet_lantai` | Karpet Bilik | rug | 1.66 × 0.03 × 2.26 | 3 | 18 KB | declarative | live |
| `katil_bunk` | Katil Dua Tingkat | bed_bunk | 0.0 × 0.0 × 0.0 | 4 | 55 KB | declarative | user-fixed 2026-12-29 (Model3d.zip: katilDouble.glb) |
| `katil_single` | Katil Bujang | bed_single | 0.98 × 0.95 × 1.96 | 29 | 697 KB | declarative | user-fixed 2026-12-29 (Model3d.zip: katil_bujang.glb, identical) |
| `kipas_berdiri` | Kipas Berdiri | fan | 0.0 × 0.0 × 0.0 | 6 | 14 KB | rebuild `models/kipas_berdiri.py` | live |
| `lampu_siling` | Lampu Siling Baharu | ceiling_light | 0.47 × 0.108 × 0.47 | 9 | 287 KB | declarative | live |
| `laptop_kerja` | Laptop Kerja | laptop | 0.336 × 0.245 × 0.272 | 23 | 208 KB | rebuild `models/laptop_kerja.py` | live |
| `lukisan_dinding` | Gambar Hiasan Dinding | painting | 0.86 × 0.662 × 0.042 | 30 | 456 KB | rebuild `models/lukisan_dinding.py` | live |
| `mentol_led` | Mentol Lampu LED | lightbulb | 0.09 × 0.13 × 0.09 | 4 | 13 KB | declarative | live |
| `mikro_ketuhar` | Mikro Ketuhar | microwave | 0.52 × 0.317 × 0.42 | 51 | 123 KB | rebuild `models/mikro_ketuhar.py` | live |
| `penggera_asap` | Penggera Asap | smoke_alarm | 0.124 × 0.08 × 0.124 | 12 | 216 KB | declarative | live |
| `peti_sejuk_mini` | Peti Sejuk Mini | fridge | 0.517 × 0.852 × 0.594 | 30 | 90 KB | rebuild `models/peti_sejuk_mini.py` | live |
| `peti_selamat` | Peti Selamat Mini | safe_box | 0.4 × 0.41 × 0.414 | 10 | 25 KB | declarative | live |
| `rak_kayu` | Rak Barang | shelf | 0.844 × 1.502 × 0.404 | 24 | 385 KB | rebuild `models/rak_kayu.py` | live |
| `router_wifi` | Router WiFi | router | 0.22 × 0.21 × 0.173 | 10 | 19 KB | declarative | live |
| `set_mop_penyapu` | Set Penyapu & Mop | broom_mop | 0.5 × 1.1 × 0.217 | 6 | 18 KB | declarative | live |
| `tv_led` | TV Pintar 40" | tv | 0.94 × 0.67 × 0.2 | 24 | 64 KB | rebuild `models/tv_led.py` | live |

## Built but not shipped (check before rebuilding!)

| out/<id> | size | note |
|---|---|---|
| `aircond_unit` | 139 KB | — |
| `human_character` | 225 KB | — |
| `sink` | 804 KB | — |

## Built twice — do not repeat

| older | newer | note |
|---|---|---|
| `katil_bujang` | `katil_single` | single bed built as a room model and as a shop item |
| `katil_dua_tingkat` | `katil_bunk` | bunk bed built as a room model and as a shop item |
| `lampu_bilik` | `table_lamp` | room lamp: one procedural ceiling light, one table lamp GLB |

## Deleted duplicates (do not recreate)

| file | why it went |
|---|---|
| `shop/kerusi_kayu.glb` | shop id `kerusi_kayu` now uses `chair.glb` (the owner's own file) |
| `shop/meja_tulis.glb` | shop id `meja_tulis` now uses `desk.glb` |
| `hotel_bed.glb` | old bed, referenced by nothing; the room bed is `hotel_bed_ref.glb` |

## Files supplied or fixed by the project owner

These are the final authority. Never regenerate or overwrite them; if a rebuild would change the file, stop and ask.

| file | note |
|---|---|
| `chair.glb` | user-fixed 2026-12-29 (Model3d.zip: kerusi.glb) |
| `shop/katil_bunk.glb` | user-fixed 2026-12-29 (Model3d.zip: katilDouble.glb) |
| `shop/katil_single.glb` | user-fixed 2026-12-29 (Model3d.zip: katil_bujang.glb, identical) |
| `sink.glb` | user-fixed 2026-12-29 (Model3d.zip: sink (1).glb) |
| `table_lamp.glb` | user-fixed 2026-12-29 (Model3d.zip: lampuBilik (1).glb) |
| `toilet.glb` | user-fixed 2026-12-29 (Model3d.zip: toilet.glb, identical to the shipped file) |

## Source of truth for rules

Modelling rules live in `tools/asset-foundry/MODELING_STANDARD.md` (canonical), `TECHNIQUES.md` and `MODEL_QUALITY_CHECKLIST.md`; the verification workflow, review and spatial rules live in `AGENTS.md`.

