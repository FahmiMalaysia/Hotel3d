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
