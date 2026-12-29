# Semakan Prestasi (panel jeda) + kenapa Bilik 1 rasa berat

## Guna

ESC / P → **Semakan Prestasi (CPU / GPU / Draw Call)**. Panel mengumpul sampel hanya
semasa ia dibuka (kos sifar bila tertutup). Butang **Salin laporan** menyalin laporan teks
penuh — tampal ke WhatsApp/e-mel kalau mahu saya tengok angka sebenar mesin awak.

Bacaan penting:

| bacaan | maksud | angka sihat |
|---|---|---|
| FPS / Bingkai | jarak antara bingkai yang benar-benar dilukis (bukan teori) | 60 FPS ≈ 16.7 ms |
| p95 / max | 5% bingkai paling lambat — di sinilah "rasa lag" | p95 < 20 ms |
| CPU / JS | masa JavaScript setiap bingkai; `sim` = bahagian simulasi (NPC, audit bilik, raycast) | < 8 ms |
| GPU | masa GPU sebenar — hanya jika browser dedahkan `EXT_disjoint_timer_query_webgl2` (Chrome mematikannya, jadi selalu "—") | < 12 ms |
| Draw call | berapa kali GPU dipanggil untuk melukis scene | < 200 |
| Triangle | triangle yang benar-benar dilukis (dah ditapis frustum) | < 300k |
| Tersekat / jank | bilangan bingkai > 33 ms / > 20 ms | 0 |
| Sejarah ikut bilik | purata & bingkai teruk bagi setiap bilik sejak panel dibuka | bandingkan antara bilik |
| Diagnosa | satu ayat: beban di simulasi, draw call, atau GPU | — |

Semasa jeda, simulasi berhenti (`sim ≈ 0`), jadi sejarah bilik tidak dikemas kini.
Sambung permainan untuk angka sebenar, atau buka panel bila rasa lag.

## Kenapa Bilik 1 (bukan bilik lain)

Bilik 1 satu-satunya bilik dalam hotel yang dibina sebagai "bilik contoh" penuh:

1. **Satu-satunya lantai/dinding PBR.** `MeshStandardMaterial` + albedo + normal + roughness
   (Poly Haven). Bilik 2–6 guna `MeshLambertMaterial`. Shader PBR lebih mahal per piksel,
   lebih-lebih lagi pada `pixelRatio 1.5`.
2. **Paling banyak mesh kecil.** Bilik 1 ada tambahan: 7 papan skirting, 6 keping architrave
   pintu, 2 suis dinding, 4 panel dinding bilik air, panel dinding bilik air menghadap bilik —
   setiap satu mesh berasingan = satu draw call.
3. **Hentakan bingkai pertama.** Peta 1024×1024 dimuatkan & shader PBR dikompil pada bingkai
   pertama bilik itu benar-benar dilukis — iaitu tepat bila pemain melangkah masuk pintu.
   Satu bingkai 100–300 ms itu yang dirasa sebagai "lag masuk bilik 1".

## Apa yang diubah (commit `perf panel`)

- **Pre-warm GPU** (`initBilik1Textures`): `renderer.initTexture()` untuk kelima-lima peta +
  semua klon peta dinding, kemudian `renderer.compile(scene, camera)`. Kos pindah ke skrin
  tajuk, bukan ke pintu bilik.
- **Gabung mesh statik:** 7 papan skirting → 1 mesh (`bilik1_skirting`), 6 keping architrave
  → 1 mesh (`bilik1_architrave`). Jumlah −11 draw call dalam bilik itu, rupa kekal sama
  (material & geometri sama, hanya transform dibakar ke dalam geometri).
- **Pemantau prestasi** `src/game/perfMonitor.ts` + panel `src/components/PerfPanel.tsx`.
  Bila panel tertutup, enjin hanya buat satu semakan boolean setiap bingkai.

Yang **tidak** dibuat (sengaja): menurunkan `pixelRatio`, mematikan antialias, atau menukar
lantai PBR ke Lambert — itu mengubah rupa. Kalau selepas ini masih lag, angka dalam panel
akan tunjuk sama ada perlu turun kualiti atau kurangkan objek.

## Ujian

`npm run test:perf` — 10 semakan pada pemantau (kiraan mesh/triangle, kumpulan bilik,
tekstur + anggaran VRAM, sejarah bilik, diagnosa, format laporan) tanpa perlu browser.
`npx tsc --noEmit`, `npm run build`, `python3 tools/asset-foundry/tests/test_foundry.py`
juga hijau.

## Laporan sebenar: Adreno 610 (telefon) — analisis

Laporan pertama dari mesin pemilik (ANGLE, Adreno 610, kanvas 609×1066 @ ratio 1.5):

```
FPS 41.7 | bingkai 24.0 ms (p95 47.6, max 51.6) | jank 59% | 9 bingkai tersekat
CPU/JS 12.8 ms — simulasi 0.2 ms, hantar render 12.6 ms
Draw call 142 | triangle dilukis 36,008 (scene 184,634) | program 16
Tekstur 88 dalam scene (~108 MB) | geometri 1189 | 1008 mesh dalam scene
```

Kesimpulan (berdasarkan angka, bukan andaian):

1. **Triangle & draw call bukan punca.** 36k triangle dan 142 draw call itu kecil; GPU moden
   telan 10× ganda. Jadi mengurangkan model lagi tidak akan naikkan FPS dengan banyak.
2. **Compress model ≠ FPS.** Draco/WebP mengecilkan *fail* (3.1 MB → 311 KB) dan menjimatkan
   RAM/CPU masa muat turun, tetapi GPU tetap menerima tekstur sebagai RGBA: satu peta 1024²
   = 4 MB dalam VRAM walau fail asalnya 54 KB. 88 tekstur = ~108 MB (belum kira mipmap +33%).
   Untuk turunkan itu, resolusi tekstur perlu diturunkan (1024 → 512) atau guna KTX2/Basis.
3. **"CPU hantar render 12.6 ms" untuk 142 draw call itu tidak masuk akal sebagai kerja JS.**
   Pada Android, `renderer.render()` **menunggu** bila baris gilir GPU penuh — jadi masa itu
   sebenarnya CPU tunggu GPU (back-pressure). Ertinya mesin ini *GPU/fill-bound*, bukan JS-bound.
4. Beban GPU di sini datang dari: `pixelRatio 1.5` × MSAA (2.25× piksel berbanding 1×),
   shader PBR bilik 1, 3 lampu per piksel (termasuk SpotLight yang padam tetapi masih dikira),
   dan 88 tekstur yang perlu di-sample.

Tindakan dalam commit ini:

- **Kualiti render (pixel ratio) jadi tetapan.** Lalai untuk GPU kelas rendah (Adreno 4xx–63x,
  Mali-G5x–G7x, PowerVR, SwiftShader) ialah **1×** — 2.25× kurang piksel untuk diisi; GPU kuat
  kekal 1.5×. Pemain boleh tukar Tinggi/Sederhana/Rendah dalam panel, pilihan disimpan
  (`localStorage: hotel3d_render_quality`).
- **Lampu suluh yang padam disorok** (`flashlight.visible = false`) supaya SpotLight keluar
  dari senarai lampu — setiap material tak lagi buat matematik spot light untuk semua piksel.
- Panel kini melapor **bilangan lampu** (dan berapa yang padam tetapi masih dalam adegan),
  **objek lutsinar** (overdraw), kos imbas scene, dan ada **Ujian A/B** (sorok bilik lain /
  sorok objek lutsinar) untuk mengesahkan punca dalam 30 saat.
- Sejarah ikut bilik kini direkod juga semasa jeda (dulu kosong bila panel dibuka dari menu
  jeda), dan bingkai imbas scene tidak lagi dikira sebagai "tersekat" — panel tak menunding
  jari pada dirinya sendiri.
