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
