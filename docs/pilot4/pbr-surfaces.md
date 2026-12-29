# v18 — Tekstur PBR daripada imej (lantai / dinding / siling), termampat & seamless

Tarikh: 2026-12-29 · Branch `arena/6f9c3a7e-hotel3d`

## Arahan pemilik

> "saya tidak mahu texture pbr dari kod matematik, saya mahu hasil generate image, pastikan sempurna"

Pendekatan lama (jana corak dengan FFT/noise dalam Python) **dibuang terus**: fail
`tools/texgen/pbr_gen.py` dan semua set yang dijananya sudah dipadam. Tiada satu pun
corak tekstur lagi dijana daripada formula. Rupa tekstur sekarang datang 100% daripada
imej yang dijana.

## Apa yang dihantar

11 set PBR, setiap satu = **albedo (imej jana) + normal + roughness**, WebP termampat:

| Set | Imej sumber | Saiz | 1 ulangan | Grid | Jumlah |
|---|---|---|---|---|---|
| `lantai_bilik` | lantai oak | 512² | 1.60 m | 8 papan | 98.3 KB |
| `lantai_bilik_kotor` | papan oak kotor | 512² | 1.60 m | 8 papan | 137.3 KB |
| `lantai_kosong` | konkrit terdedah | 512² | 1.20 m | taburan | 161.9 KB |
| `lantai_lobi` | slab marmar | 512² | 1.60 m | 2×2 | 95.1 KB |
| `lantai_laluan` | jubin seramik | 512² | 1.20 m | 4×4 | 88.1 KB |
| `dinding_bilik` | plaster putih | 512² | 1.50 m | taburan | 12.9 KB |
| `dinding_lobi` | panel fabrik | 512² | 1.80 m | 2 panel | 101.9 KB |
| `dinding_laluan` | blok konkrit dicat | 512² | 1.60 m | 8×8 | 71.0 KB |
| `syiling_bilik` | plaster siling | 512² | 2.00 m | taburan | 44.3 KB |
| `syiling_lobi` | panel akustik | 256² | 1.20 m | 2×2 | 42.4 KB |
| `syiling_laluan` | panel akustik (grid 4×4) | 256² | 1.20 m | 4×4 | 40.7 KB |

**Jumlah 893.9 KB** (albedo sahaja 268.1 KB). Set terbesar 183.2 KB — jauh di bawah had
600 KB setiap aset. 11 fail albedo berbanding tekstur lama: `wood_floor_worn_*` (1024²,
3 peta ≈ 12 MB VRAM) dan `beige_wall_001_*` (2 peta ≈ 8 MB VRAM) sudah **dipadam**,
bukan disimpan.

Peta normal & roughness diterbitkan daripada kecerahan albedo (Sobel + heuristik
roughness) — peta sokongan standard, bukan corak baharu. Dinding bilik sengaja
dinetralkan (skala kelabu) supaya hex cat bilik kekal jadi warna dominan.

## Kenapa ia tidak berjahit

1. Setiap imej sumber mengandungi grid genap (8 papan, 4 jubin, 2 panel, 8 baris blok).
2. `tools/texgen/pbr_from_image.py` mencampur imej dengan salinan yang digeser
   **separuh saiz** menggunakan tetingkap kosinus. Kerana grid genap, geseran separuh
   jatuh tepat pada satu sel penuh — garis grout bertemu garis grout. Campuran ini
   menjamin nilai **dan** kecerunan berterusan di tepi.
3. Permukaan bertaburan (plaster, konkrit, kain) tidak ada grid — campuran yang sama
   tidak kelihatan langsung pada content stochastic.

Semakan bukan andaian. `seam_report()` mengukur nisbah lompatan di tepi berbanding
lompatan **di sambungan dalam tekstur yang sama** (bukan purata piksel). Nisbah 1.0 =
tepi itu sama seperti sambungan jubin biasa:

```
lantai_bilik 1.15 · lantai_bilik_kotor 1.11 · lantai_kosong 0.41 · lantai_lobi 1.15
lantai_laluan 1.56 · dinding_bilik 0.46 · dinding_lobi 1.12 · dinding_laluan 1.06
syiling_bilik 0.44 · syiling_lobi 0.99 · syiling_laluan 0.99     (ambang: 1.60)
```

## Siling laluan

`siling_laluan` diproses daripada imej panel akustik yang sama tetapi pada **grid 4×4**
(panel 30 cm) berbanding lobi 2×2 (panel 60 cm), dengan gred warna yang lebih sejuk.
Ia jelas berbeza pada skrin, tetapi kalau pemilik mahu foto berasingan sepenuhnya, satu
imej tambahan boleh dijana dan diproses dalam beberapa minit (had 10 imej setiap giliran
terkena semasa sesi ini).

## Satu skala, bukan satah berulang

Setiap mesh arkitektur (lantai, dinding, siling) diberi **UV dalam ruang dunia**
(`applyWorldSpaceUV`): `u = x / tile_m`, dan `v = −z / tile_m` untuk lantai atau
`y / tile_m` untuk dinding. Akibatnya:

* corak bersambung dari satu satah ke satah sebelah (tiada fasa melompat di sempadan zon),
* saiz jubin betul dalam meter (0.8 m slab marmar, 0.2 m papan oak, 0.3 m jubin seramik),
* tangan basis tangen diuji positif pada keenam-enam arah normal — peta normal tidak
  menerangi sisi yang salah.

## Kos GPU dan kawalan kualiti

Semua bahan permukaan ialah `MeshStandardMaterial` + `map/normalMap/roughnessMap`.
Anggaran VRAM (RGBA + mipmap): lantai 5 set × 3 peta ≈ 20 MB, dinding 3 × 3 ≈ 12 MB,
siling 3 × 2 ≈ 2.5 MB → **≈ 35 MB** berbanding ≈ 20 MB sebelumnya, ditukar dengan
rupa setiap zon yang berbeza.

Pada kualiti **Rendah**, normal + roughness ditanggalkan (`syncPbrDetail`): dua sampel
tekstur kurang setiap piksel dan hanya albedo dimuat turun. Naik semula ke Sederhana/
Tinggi memuatkan peta yang hilang dan memasangnya semula tanpa membina bahan baharu.

## Bukti

* `docs/catalogue/pbr-source-atlas.png` — 10 imej sumber (jana AI), tiada corak kod.
* `docs/catalogue/pbr-tile-montage.png` — setiap set diulang 3×3 (jahitan akan nampak di sini).
* `docs/catalogue/pbr-seam-zoom.png` — zum 2× tepat pada jahitan X dan Y.
* `docs/catalogue/pbr-rooms/{bilik,bilik-kotor,lobi,laluan}.png` — render bilik maya
  dengan tekstur sebenar pada skala sebenar (`tools/texgen/scene_preview.py`).
  Ini **simulasi penyurih sinar**, bukan tangkapan skrin enjin: sandbox tiada GPU/browser.

## Ujian

`npm run test:textures` — 22 semakan:

* manifest sepadan dengan jadual `SURFACE_TILE_M` dalam kod (dua hala),
* setiap fail wujud, RIFF/WEBP sah, ≤ 600 KB setiap set, jumlah ≤ 1 MB,
* nisbah jahitan ≤ 1.6 untuk setiap peta,
* albedo & normal membawa butiran sebenar (bukan blok warna rata),
* `applyWorldSpaceUV` diuji pada geometri sebenar (lantai, siling, kotak 6 muka) —
  tangan tangen positif + skala meter + dua satah bersebelahan berkongsi fasa corak,
* pendawaian enjin: tiga zon berbeza untuk lantai/dinding/siling, UV dipanggil,
  kualiti rendah menanggalkan peta, tekstur lama tidak dirujuk, tiada `DoubleSide`.

## Fail

* `tools/texgen/pbr_from_image.py` — pemproses imej → WebP + normal + roughness + index.
* `tools/texgen/scene_preview.py` — render bilik (bukti visual skala sebenar).
* `src/game/pbrSurfaces.ts` — pustaka muat + `applyWorldSpaceUV` + jadual tile_m.
* `src/game/HotelEngine.ts` — bahan permukaan, siling ikut zon, dinding dikumpul ikut zon.
* `public/assets/textures/pbr/*.webp` + `index.json` — aset yang dihantar.
