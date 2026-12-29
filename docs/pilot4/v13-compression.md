# v13 — model compress dari `Download.zip` (owner)

Sumber: `Download.zip` di `origin/main` (commit `2ee06b7`). Tujuh fail, semua hasil eksport
glTF-Transform oleh tuan punya. Fail lama (tak compress) **diganti di tempat dan dibuang** —
tiada folder arkib, tiada salinan pendua (arahan: "buang jangan simpan langsung").

| fail dalam zip | fail dalam repo | KB sebelum | KB sekarang | format | tri / part |
|---|---|---|---|---|---|
| `bedside_table_optimized.glb` | `public/assets/models/bedside_table.glb` | 183.1 | 11.9 | Draco + WebP | 406 / 2 |
| `hotel_bed_ref_optimized.glb` | `public/assets/models/hotel_bed_ref.glb` | 1056.0 | 117.3 | Draco + WebP | 1940 / 6 |
| `table_lamp_optimized.glb` | `public/assets/models/table_lamp.glb` | 720.4 | 31.1 | Draco + WebP | 1430 / 4 |
| `sofa-compressed.glb` | `public/assets/models/sofa.glb` | 732.8 | 52.0 | meshopt + quantisasi | (tak boleh dibaca trimesh) |
| `almari_baju_optimized.glb` | `public/assets/models/shop/almari_baju.glb` | 323.1 | 29.6 | Draco + WebP | 1162 / 5 |
| `kipas_berdiri_optimized.glb` | `public/assets/models/shop/kipas_berdiri.glb` | 218.8 | 14.2 | Draco + WebP | 2902 / 6 |
| `katilDouble_optimized.glb` | `public/assets/models/shop/katil_bunk.glb` (**baru**) | 2051.0 | 54.5 | Draco + WebP | 3759 / 4 |

Jumlah 7 model: 5.29 MB → 311 KB (94% kecil), saiz geometri sama (disemak dengan DracoPy +
trimesh selepas decode: dimensi tidak berubah, `minY = 0`, tiada muka terbalik).

## Perubahan kod

- `src/game/gltfLoader.ts` — satu kilang loader: `GLTFLoader` + `DRACOLoader`
  (`public/draco/`, disalin dari `three/examples/jsm/libs/draco/gltf`) + `MeshoptDecoder`.
  `HotelEngine.ts`, `shopModelLoader.ts` dan `ModelPreview3D.tsx` semua guna ini. Tanpa decoder,
  three.js buang geometri dan model hilang senyap.
- `public/draco/` — `draco_decoder.wasm`, `draco_wasm_wrapper.js`, `draco_decoder.js` (mesti
  dihantar bersama build; disemak 200 + `application/wasm` melalui `vite preview`).
- `EXT_texture_webp` disokong asli oleh three.js (tiada kod tambahan).
- `katil_bunk` masuk balik: kedai **26 barang** (Katil Dua Tingkat, RM290). `catalog.ts`,
  `shopModels.ts`, `public/assets/models/shop/index.json` dikemas kini; `compressed: true` +
  nota `compressed:` dicatat pada setiap 7 fail.
- `tools/asset-foundry/tools/asset_ledger.py` — `_bounds()` dibalut `try/except`; GLB meshopt
  guna `BOUNDS_OVERRIDE` (trimesh tak boleh buka `EXT_meshopt_compression`).
- `public/assets/manifest.json` dijana semula: 39 aset / 11.7 MB. `dist` 16 MB (dulu 23 MB).
- `vite.config.ts` — `server.allowedHosts` / `preview.allowedHosts` `.e2b.app` supaya preview
  sandbox boleh dibuka.

## Masih belum compress (26 fail, 5.9 MB) — dihantar ke e-mel

`models/`: chair 1563, painting 507, desk 326, toilet 292, shower 200, aircond 139 KB.
`shop/`: katil_single 697, lukisan_dinding 456, rak_kayu 385, lampu_siling 287,
penggera_asap 216, laptop_kerja 208, counter_pc 197, cerek_elektrik 139, mikro_ketuhar 123,
peti_sejuk_mini 90, tv_led 64, peti_selamat 25, router_wifi 19, cat_biru/cat_krim/
cat_putih_sage 19 setiap satu, karpet_lantai 18, set_mop_penyapu 18, mentol_led 13,
cermin_bilik_air 12 KB.

Senarai penuh (dimensi, part, triangle, sha256): `docs/pilot4/uncompressed_models.md`.
Zip yang dihantar: `build/belum-compress-v13.zip` (4.4 MB, 26 GLB + `BACA-DULU.md`).

## Semakan

`npx tsc --noEmit` bersih · `npm run build` ok · `gen-asset-manifest.mjs` ok ·
`asset_ledger.py --check` ok · `test_foundry.py` lulus · `vite preview` menyajikan
`/draco/draco_decoder.wasm` (200, `application/wasm`) dan ketujuh-tujuh GLB.
Vercel **tidak** di-deploy (arahan tuan punya).

## Tekstur lantai Bilik 1 (diminta berasingan)

Lantai Bilik 1 satu-satunya permukaan dalam game yang guna set PBR Poly Haven
(`wood_floor_worn_*`, 1024×1024, ulangan 1 jubin = 2 m). Ketiga-tiga peta dikod semula
sebagai **WebP** pada resolusi yang sama, dan fail `.jpg` lama **dibuang** (tiada salinan):

| peta | sebelum (jpg) | sekarang (webp) | tetapan | PSNR |
|---|---|---|---|---|
| albedo `wood_floor_worn_diff` | 91.8 KB | **59.4 KB** | q82, 1024² | 40.20 dB |
| normal `wood_floor_worn_nor_gl` | 73.1 KB | **53.9 KB** | q85, 1024² | 42.36 dB (ralat sudut min 1.09°) |
| roughness `wood_floor_worn_rough` | 283.8 KB | **8.9 KB** | q82, 1024² | 45.84 dB |
| **jumlah** | **448.7 KB** | **122.1 KB** | — | −73% |

- `src/game/textures.ts` (`loadBilik1PBRTextures`) kini memuatkan tiga fail `.webp` itu.
- Resolusi tak diturunkan: 1024² kekal, jadi ketajaman lantai masa kamera dekat sama.
- Peta roughness paling banyak dijimatkan sebab isinya hampir rata — 283.8 → 8.9 KB.
- Perbandingan visual (crop 280×280 @ 2×): `docs/catalogue/tex-floor-compare-v13.png`.
- `vite preview` menyajikan ketiga-tiganya sebagai `image/webp`; fail `.jpg` lama sudah tiada
  dalam `dist`.
- Peta dinding (`beige_wall_001_*`, 186 KB) belum disentuh — boleh dibuat sama bila diminta.

## Kelompok kedua — `Download.zip` (commit `44c72f1`, 29 Dis 2026)

14 model lagi ditukar ganti di tempat; fail lama (tak compress) **dibuang**, tiada salinan.
Semua guna `KHR_draco_mesh_compression` (+ `EXT_texture_webp` bila ada tekstur).

| fail | KB sebelum | KB sekarang | triangle sebelum → sekarang |
|---|---|---|---|
| `chair.glb` | 1563.1 | 82.1 | 7404 → 1845 |
| `shop/katil_single.glb` | 696.8 | 66.5 | 10240 → 2557 |
| `shop/lukisan_dinding.glb` | 456.3 | 50.8 | 3520 → 878 |
| `desk` — tiada dalam kelompok ini | — | — | — |
| `toilet.glb` | 292.2 | 22.5 | 7920 → 2048 |
| `shop/lampu_siling.glb` | 287.0 | 10.9 | 1188 → 753 |
| `counter_pc.glb` | 197.0 | 21.9 | 2236 → 774 |
| `shop/cerek_elektrik.glb` | 138.7 | 10.7 | 5512 → 1729 |
| `shop/mikro_ketuhar.glb` | 123.1 | 11.1 | 5296 → 1374 |
| `shop/peti_sejuk_mini.glb` | 90.1 | 8.5 | 4384 → 1095 |
| `shop/tv_led.glb` | 64.3 | 6.5 | 3040 → 752 |
| `shop/peti_selamat.glb` | 25.0 | 3.5 | 1584 → 532 |
| `shop/cat_biru.glb` | 18.7 | 3.5 | 972 → 420 |
| `shop/mentol_led.glb` | 13.3 | 3.5 | 488 → 368 |
| `shop/cermin_bilik_air.glb` | 11.7 | 2.1 | 504 → 122 |
| **jumlah 14 fail** | **3977.3** | **304.1** | −92% |

Disemak selepas decode (DracoPy + trimesh): dimensi sama dengan fail lama (±2 mm), semua
`minY = 0` (duduk atas lantai), tiada part terbalik, dan setiap primitif bertekstur masih ada
`TEXCOORD_0` (UV tak hilang). Metadata `index.json` (triangle/meshes/kb/uvs/grounded) dan
`triangles` dalam `shopModels.ts` dijana semula dari fail sebenar, bukan diisi tangan.

Status keseluruhan: **21 daripada 33 GLB** kini compress (8.1 MB → 39 aset dalam manifest).
Yang tinggal **12 fail / 2.0 MB**: `painting`, `desk`, `rak_kayu`, `penggera_asap`,
`laptop_kerja`, `shower`, `aircond`, `router_wifi`, `cat_krim`, `cat_putih_sage`,
`karpet_lantai`, `set_mop_penyapu` — senarai penuh dengan dimensi/hash dalam
`docs/pilot4/uncompressed_models.md`.

### `asset_ledger.py` kini faham GLB Draco

Sebelum ini fail Draco memunculkan `0.0 × 0.0 × 0.0` dalam ledger (trimesh tidak decode dan
tidak pula membaling ralat — ia pulangkan geometri kosong). Sekarang `_bounds()` mengesan
kes itu dan membaca saiz dari chunk JSON GLB sendiri (aksesor POSITION `min`/`max` ×
transform nod), jadi ledger kekal tepat tanpa perlu decoder. Fail meshopt (`sofa.glb`)
kekal guna `BOUNDS_OVERRIDE` sebab kedudukan terkuantisasi.
