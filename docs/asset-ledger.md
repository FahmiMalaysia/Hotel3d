# Asset ledger — every 3D asset this project already has

**Generated file. Do not edit by hand** — run `python3 tools/asset-foundry/tools/asset_ledger.py`.

Read this before modelling anything. If an object is listed here it already exists: extend it, do not rebuild it from scratch, and never build the same object twice under two names (see the duplicate table at the bottom).

## Room assets (loaded by `HotelEngine.ts` → `glbMap`)

| file | engine kind | dims W×H×D (m) | parts | size | built by | status |
|---|---|---|---|---|---|---|
| `aircond.glb` | aircond | 0.882 × 0.283 × 0.268 | 26 | 139 KB | foundry `out/aircond_unit` | live |
| `bedside_table.glb` | bedside_table | 0.52 × 0.54 × 0.453 | 13 | 183 KB | no script in repo | live |
| `chair.glb` | chair | 0.462 × 0.813 × 0.499 | 27 | 1563 KB | foundry `out/chair` | user-fixed 2026-12-29 (Model3d.zip: kerusi.glb) |
| `counter_pc.glb` | counter_pc | 0.56 × 0.439 × 0.352 | 28 | 197 KB | foundry `out/counter_pc` | live |
| `desk.glb` | desk | 1.2 × 0.756 × 0.6 | 31 | 326 KB | foundry `out/desk` | live |
| `hotel_bed_ref.glb` | bed_queen | 1.786 × 1.35 × 2.148 | 32 | 1056 KB | script `models/hotel_bed_ref.py` (no current build output) | live |
| `human_character.glb` | human_character | 0.676 × 1.756 × 0.462 | 13 | 594 KB | foundry `out/human_character` | live |
| `mirror.glb` | mirror | 0.68 × 0.9 × 0.042 | 2 | 8 KB | no script in repo | live |
| `painting.glb` | painting | 0.92 × 0.665 × 0.04 | 5 | 507 KB | no script in repo | live |
| `shower.glb` | shower | 0.94 × 1.976 × 0.488 | 24 | 200 KB | foundry `out/shower` | live |
| `sink.glb` | sink | 0.674 × 1.117 × 0.473 | 35 | 2097 KB | foundry `out/sink` | user-fixed 2026-12-29 (Model3d.zip: sink (1).glb) |
| `sofa.glb` | sofa | 2.08 × 0.84 × 0.85 | 23 | 733 KB | script `models/sofa.py` (no current build output) | live |
| `table_lamp.glb` | table_lamp | 0.268 × 0.436 × 0.268 | 16 | 720 KB | script `models/table_lamp.py` (no current build output) | user-fixed 2026-12-29 (Model3d.zip: lampuBilik (1).glb) |
| `toilet.glb` | toilet | 0.422 × 0.762 × 0.657 | 15 | 292 KB | foundry `out/toilet` | user-fixed 2026-12-29 (Model3d.zip: toilet.glb, identical to the shipped file) |

## Shop assets (`public/assets/models/shop/`)

`rebuild` = reference-driven rebuild from `models/<id>.py`; `declarative` = built from `shop/build_shop.py` specs.

| id | label | kind | dims W×H×D (m) | parts | size | source | status |
|---|---|---|---|---|---|---|---|
| `aircond_unit` | Aircond Inverter 1.0HP | aircond | 0.882 × 0.283 × 0.268 | 26 | 139 KB | rebuild `models/aircond_unit.py` | live |
| `almari_baju` | Almari Pakaian | wardrobe | 1.25 × 2.057 × 0.634 | 38 | 323 KB | rebuild `models/almari_baju.py` | live |
| `cadar_baru` | Cadar Kapas | bedsheet | 0.52 × 0.18 × 0.37 | 4 | 19 KB | declarative | live |
| `cat_biru` | Cat Dinding Biru Tenang | wall_paint | 0.184 × 0.204 × 0.178 | 6 | 19 KB | declarative | live |
| `cat_krim` | Cat Dinding Krim Hangat | wall_paint | 0.184 × 0.204 × 0.178 | 6 | 19 KB | declarative | live |
| `cat_putih_sage` | Cat Dinding Hijau Lembut | wall_paint | 0.184 × 0.204 × 0.178 | 6 | 19 KB | declarative | live |
| `cerek_elektrik` | Cerek Elektrik | kettle | 0.227 × 0.261 × 0.245 | 26 | 139 KB | rebuild `models/cerek_elektrik.py` | live |
| `cermin_bilik_air` | Cermin Dinding | mirror | 0.62 × 0.821 × 0.05 | 4 | 12 KB | declarative | live |
| `cermin_ganti` | Cermin Ganti (Anti Pecah) | mirror_replace | 0.66 × 0.86 × 0.057 | 6 | 17 KB | declarative | live |
| `karpet_lantai` | Karpet Bilik | rug | 1.66 × 0.03 × 2.26 | 3 | 18 KB | declarative | live |
| `katil_bunk` | Katil Dua Tingkat | bed_bunk | 1.009 × 1.84 × 2.019 | 44 | 2051 KB | declarative | user-fixed 2026-12-29 (Model3d.zip: katilDouble.glb) |
| `katil_queen` | Katil Queen | bed_queen | 1.68 × 1.08 × 2.055 | 12 | 39 KB | declarative | live |
| `katil_single` | Katil Bujang | bed_single | 0.98 × 0.95 × 1.96 | 29 | 697 KB | declarative | user-fixed 2026-12-29 (Model3d.zip: katil_bujang.glb, identical) |
| `kipas_berdiri` | Kipas Berdiri | fan | 0.698 × 1.369 × 0.42 | 47 | 219 KB | rebuild `models/kipas_berdiri.py` | live |
| `lampu_meja` | Lampu Meja | table_lamp | 0.268 × 0.436 × 0.445 | 17 | 305 KB | declarative | live |
| `lampu_siling` | Lampu Siling Baharu | ceiling_light | 0.47 × 0.108 × 0.47 | 9 | 287 KB | declarative | live |
| `laptop_kerja` | Laptop Kerja | laptop | 0.336 × 0.245 × 0.272 | 23 | 208 KB | rebuild `models/laptop_kerja.py` | live |
| `lukisan_dinding` | Gambar Hiasan Dinding | painting | 0.86 × 0.662 × 0.042 | 30 | 456 KB | rebuild `models/lukisan_dinding.py` | live |
| `meja_sisi` | Meja Sisi Katil | bedside_table | 0.5 × 0.587 × 0.492 | 8 | 21 KB | declarative | live |
| `mentol_led` | Mentol Lampu LED | lightbulb | 0.09 × 0.13 × 0.09 | 4 | 13 KB | declarative | live |
| `mikro_ketuhar` | Mikro Ketuhar | microwave | 0.52 × 0.317 × 0.42 | 51 | 123 KB | rebuild `models/mikro_ketuhar.py` | live |
| `pancuran_baru` | Pancuran Mandian | shower | 0.23 × 1.08 × 0.35 | 7 | 22 KB | declarative | live |
| `pc_bilik_khas` | Set PC Meja | pc_setup | 0.914 × 0.685 × 0.51 | 8 | 29 KB | declarative | live |
| `penggera_asap` | Penggera Asap | smoke_alarm | 0.124 × 0.08 × 0.124 | 12 | 216 KB | declarative | live |
| `peti_sejuk_mini` | Peti Sejuk Mini | fridge | 0.517 × 0.852 × 0.594 | 30 | 90 KB | rebuild `models/peti_sejuk_mini.py` | live |
| `peti_selamat` | Peti Selamat Mini | safe_box | 0.4 × 0.41 × 0.414 | 10 | 25 KB | declarative | live |
| `pokok_hiasan` | Pokok Pasu Hiasan | plant | 0.586 × 0.98 × 0.459 | 7 | 32 KB | declarative | live |
| `rak_kayu` | Rak Barang | shelf | 0.844 × 1.502 × 0.404 | 24 | 385 KB | rebuild `models/rak_kayu.py` | live |
| `router_wifi` | Router WiFi | router | 0.22 × 0.21 × 0.173 | 10 | 19 KB | declarative | live |
| `selimut_tebal` | Selimut Hotel | blanket | 1.76 × 0.325 × 2.12 | 2 | 37 KB | declarative | live |
| `set_bantal` | Set Bantal Empuk | pillow_set | 0.6 × 0.37 × 0.4 | 3 | 16 KB | declarative | live |
| `set_mop_penyapu` | Set Penyapu & Mop | broom_mop | 0.5 × 1.1 × 0.217 | 6 | 18 KB | declarative | live |
| `set_tuala` | Set Tuala Mandi | towel_set | 0.56 × 0.14 × 0.34 | 4 | 21 KB | declarative | live |
| `sinki_baru` | Sinki Bilik Air | sink | 0.56 × 1.07 × 0.42 | 7 | 23 KB | declarative | live |
| `suis_dinding` | Suis & Soket Baharu | wall_switch | 0.15 × 0.16 × 0.061 | 13 | 176 KB | declarative | live |
| `tandas_baru` | Mangkuk Tandas | toilet | 0.422 × 0.762 × 0.657 | 15 | 292 KB | declarative | live |
| `tv_led` | TV Pintar 40" | tv | 0.94 × 0.67 × 0.2 | 24 | 64 KB | rebuild `models/tv_led.py` | live |

## Built but not shipped (check before rebuilding!)

| out/<id> | size | note |
|---|---|---|
| `hotel_bed` | 1001 KB | old bed, deleted from `public/` — the room bed is `hotel_bed_ref.glb` |
| `human_character_v5` | 594 KB | NPC experiment; not wired into the game |
| `katil_bujang` | 697 KB | same bytes as the shipped `shop/katil_single.glb` |
| `katil_dua_tingkat` | 570 KB | superseded by the user-fixed `shop/katil_bunk.glb` |
| `kerusi_kayu` | 340 KB | shop GLB deleted as a duplicate — the catalogue uses `chair.glb` |
| `lampu_bilik` | 305 KB | ceiling light GLB; the engine still builds the ceiling light procedurally (`buildCeilingLight`) |
| `meja_tulis` | 350 KB | shop GLB deleted as a duplicate — the catalogue uses `desk.glb` |
| `roblox_npc` | 80 KB | NPC experiment; not wired into the game |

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

