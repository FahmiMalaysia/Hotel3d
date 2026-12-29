# v20 — Meja kaunter resepsi sebenar + lobi/laluan tidak lagi kosong

Tarikh: 2026-12-28 · Cawangan: `arena/6f9c3a7e-hotel3d`

Tindakan pengguna: **"buang golden hour"**, kaunter perlu **dimodel** (bukan kotak
bertekstur), **PBR guna tekstur bukan matematik**, papan atas kaunter mesti seperti
**papan sebenar**, "tali" terlalu tebal, dan lobi/laluan **rasa kosong dan bosan**.

---

## 1. Golden hour dibuang

`git revert 2fb76e9` — `src/game/goldenHour.ts`, `tests/lighting/`, kotak semak dalam
`PerfPanel`, kunci `localStorage` `hotel3d_golden_hour` dan palet dalam
`tools/texgen/scene_preview.py` semuanya hilang. Enjin kembali kepada palet siang asal
(1 Hemisphere + 1 Directional, kabus `0xdfd8cd` 16→40).

## 2. Kaunter lama vs baharu

| Perkara | v19 (prosedur dalam enjin) | v20 (`kaunter.glb`) |
| --- | --- | --- |
| Papan atas | satu kotak putih `0xf6f2ea` (nampak macam marble murah) | **5 papan oak sebenar**, 42 mm tebal, sendi 2.5 mm, tepi hadapan dibulat |
| Hadapan | 11 selat, celah **180 mm** ("tali tebal") | **27 papan walnut**, celah **4 mm** di atas papan bayang gelap |
| Tekstur | warna rata Lambert (`0x885a38`) | tekstur **foto** + normal + roughness (PBR) |
| Hujung | tiada | panel hujung walnut penuh ke bawah papan atas |
| Bawah | kotak duduk atas lantai | tendangan kaki masuk 90 mm + jalur loyang |
| Belakang | tiada | permukaan kerja staf 0.886 m + panel belakang |
| Draw call | ~1 kotak + 11 selat + 15 objek | **4** (satu mesh setiap bahan) |
| Segi tiga | — | 3 520 |

### Dimensi (dipadankan dengan `STATIC_OBSTACLES` id `kaunter`)

4.104 × 1.05 × 0.90 m — kotak perlanggaran tidak berubah, jadi tiada apa-apa yang
bergerak dalam permainan. Kaunter berada di `(-7.0, 0, 0.1)`, hadapan menghadap
pelanggan (+z).

| Komponen | Ukuran |
| --- | --- |
| Papan atas | 5 × (4.10 × 0.042 × 0.178) oak, sendi 2.5 mm, juraian 30 mm |
| Papan hadapan | 27 × (0.145 × 0.825 × 0.018) walnut, celah 4 mm |
| Kabinet | 4.06 × 0.785 × 0.82 walnut, berundur 20 mm dari papan hadapan |
| Tendangan kaki | 4.00 × 0.10 × 0.73, masuk 90 mm |
| Lip acuan | 4.076 × 0.014 × 0.888, masuk 12 mm di bawah papan atas |
| Jalur loyang | tendangan 4.04 × 0.05, inlay 4.04 × 0.018 di bawah papan atas |
| Panel hujung | 2 × (0.022 × 0.99 × 0.80) |
| Permukaan kerja staf | 4.05 × 0.028 × 0.30 pada 0.886 m |

### Tekstur: imej, bukan kod

| Set | Sumber | Saiz | Nota |
| --- | --- | --- | --- |
| `kayu_kaunter` | imej oak jana AI (grain mendatar) | 384² · 53.5 KB | papan atas; UV = meter, jubin 1.20 m |
| `kayu_kaunter_panel` | imej walnut jana AI (grain menegak, cathedral) | 512² · 65.9 KB | papan hadapan; jubin 0.90 m |

Sumber asal: `docs/catalogue/texgen-src/kayu_kaunter.png`,
`…_panel.png` → `tools/texgen/pbr_from_image.py` (albedo + normal + roughness WebP).
Salinan 512² disimpan dalam `tools/asset-foundry/textures/room/` supaya binaan model
foundry dan tekstur permainan datang dari **imej yang sama** (ujian
`scene_preview`-style drift tidak lagi relevan; yang tinggal ialah flat-field).

`tools/texgen/flatfield.py` (baharu) meratakan *kecerahan purata* imej sumber
(gain = min/median kabur, klip ±18%) supaya lima papan tidak nampak seperti tampalan
nada. Grain kekal 100% daripada imej — tiada corak dilukis oleh kod.

Bajet tekstur keseluruhan: **1 013.3 KB** daripada 1 024 KB (22 semakan `test:textures`
lulus).

### Cara ia masuk ke permainan

1. `buildReceptionCounter()` masih membina versi prosedur (kini 5 papan + 27 papan,
   bukan 11 selat) sebagai ganti sementara — kaunter tidak pernah "hilang".
2. `HotelEngine` memuatkan `/assets/models/kaunter.glb` bersama GLB lain.
3. Bila tiba, `syncWorldFromState()` menyembunyikan `bodyGroup` prosedur dan menambah
   klon GLB, kemudian `applyKaunterSurfaces()`:
   * `kaunter_oak` → set `kayu_kaunter`, `kaunter_walnut` → `kayu_kaunter_panel`,
   * UV GLB dalam **meter**, jadi UV dibahagi dengan `SURFACE_TILE_M` (1.20 / 0.90) —
     tekstur dikongsi dengan dinding, tiada salinan VRAM tambahan,
   * `kaunter_brass` dan `kaunter_reveal` kekal bahan GLB (logam + alas gelap).
4. PC, loceng, kerusi dan kotak raycast kekal dalam enjin (bukan sebahagian GLB).

## 3. Lobi & laluan tidak lagi kosong (`src/game/lobbyDressing.ts`)

| Hiasan | Lokasi | Kos |
| --- | --- | --- |
| Dinding belakang kaunter (niche resepsi, walnut PBR + jalur loyang) | `(-7.0, 0, -1.35)`, 4.72 × 2.45 | 2 mesh |
| Rak kunci 4×5 petak + 20 cangkuk loyang | dinding belakang, `y 1.62` | 1 grup, 11 bongkah |
| 3 lampu gantung loyang di atas kaunter + halo aditif | `x -8.15 / -7.0 / -5.85` | 3 grup, tiada lampu sebenar |
| Troli bagasi (dek, rangka loyang, 3 beg) | `(-8.55, 0, 9.35)` | 1 grup |
| 2 permaidani laluan atas | `z -4.8`, x −4.6 dan 4.9 | 2 grup |
| Plat nombor bilik di sebelah setiap pintu | ikut `DOORS` | 8 plat |
| 4 sconce dinding laluan | `x -9.2 / -1.6 / 3.6 / 8.6`, `y 1.72` | 4 grup |

Semua prop guna bahan Lambert sedia ada; yang "menyala" guna `MeshBasicMaterial`
beremisi + satu `Sprite` halo (`tex.lampGlow`) — **tiada PointLight/SpotLight baharu,
tiada shadow map**. Dua kotak perlanggaran baharu: `belakang_kaunter` dan
`troli_bagasi`.

## 4. Pengesahan

```
npx tsc --noEmit                → bersih
npx vite build                  → ✓
npm run test:models             → 9 lulus, 0 gagal      (baharu)
npm run test:textures           → 22 lulus, 0 gagal     (1 013.3 KB)
npm run test:placement          → SEMUA SEMAKAN PENEMPATAN LULUS
npm run test:perf               → 0 gagal               (dua semakan lapuk dibetulkan)
npm run test:lighting           → dibuang bersama golden hour
python3 tools/asset-foundry/tools/asset_ledger.py --check → up to date
node tools/gen-asset-manifest.mjs → 40 aset, 8.8 MB
```

`tests/perf-monitor/run.mjs` mempunyai dua semakan yang **sudah gagal di HEAD**
sebelum kerja ini: ia menjangka 3 × 1024² (12 MB) sedangkan adegan ujian membina
tekstur 512². Semakan dibetulkan kepada 512²/3 MB — nilai sebenar yang diukur.

`tests/models/run.mjs` (baharu) mengunci kontrak GLB ↔ enjin: nama bahan
(`kaunter_oak`, `kaunter_walnut`, `kaunter_brass`, `kaunter_reveal`), tekstur tertanam,
4 mesh, UV dalam meter, dan penjajaran dengan `applyKaunterSurfaces()`.

## 5. Bukti visual

Sandbox tiada GPU/WebGL. Untuk melihat model sebenar (bukan andaian),
`tools/preview/textured_render.py` (baharu) meraster GLB pada CPU dengan albedo
tekstur, cahaya lambert + ambien hemisfera, dan lantai maya:

| Fail | Saiz |
| --- | --- |
| `docs/pilot4/kaunter-hero.png` | 284 KB |
| `docs/pilot4/kaunter-detail.png` (dekat: papan atas, sendi, inlay loyang, papan hadapan) | 764 KB |

Render foundry dua pandangan penuh juga dijana semula di
`tools/asset-foundry/out/kaunter_resepsi/renders/` (tidak di-commit, boleh dijana
semula dengan `foundry.py build-model`).

Had yang jujur: render ini ialah semakan **bentuk + tekstur**. Rupa akhir dalam
permainan (peta normal/roughness, `envMap`, anti-aliasing) hanya boleh disahkan pada
peranti sebenar — sila lihat pralihat selepas muat semula.
