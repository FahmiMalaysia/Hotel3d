# v19 — Golden hour murah: palet, grade gelap, sumber cahaya palsu

Tarikh: 2026-12-28 · Cawangan: `arena/6f9c3a7e-hotel3d`

Permintaan: *"buatkan grafik golden hour, tambah dark shader, tambah fake sumber cahaya,
jangan guna lighting yg berat"*.

Keputusan reka bentuk: **tiada satu pun lampu baharu**. Semua kesan dibuat dengan
menukar palet lampu sedia ada, menyuntik beberapa operasi ALU ke dalam shader bahan
yang sudah ada, dan melukis cahaya palsu sebagai quad aditif. Ini penting kerana
laporan peranti Adreno 610 (v15) menunjukkan bingkai **terikat pada fill**, bukan pada
geometri: 142 draw call / 36k segi tiga tetapi 24 ms setiap bingkai.

---

## 1. Kos: apa yang TIDAK ditambah

| Perkara | Sebelum | Selepas v19 |
| --- | --- | --- |
| Lampu masa nyata | 1 Hemisphere + 1 Directional (+ lampu suluh pemain) | **sama** |
| Bayang (`shadowMap`) | mati | **mati** (`key.castShadow = false`) |
| Post-process pass / render target | tiada | **tiada** (`EffectComposer`, `RenderPass`, bloom: sifar) |
| Draw call tambahan | — | **~3** (1 InstancedMesh kolam + 1 grup limpahan matahari + halo) |
| Tekstur baharu | — | 1 tekstur glow 128² yang dikongsi semua kolam |
| Kompil semula shader semasa A/B | — | **tiada** (satu uniform dikongsi) |
| Vignette | — | **CSS** `radial-gradient` + `mix-blend-mode: multiply`, kos GPU 0 |

Grade berjalan di dalam fragment shader `MeshStandardMaterial`/`MeshLambertMaterial`
yang sudah wujud — tiada pass tambahan, tiada sampel tekstur baharu, hanya ~12 operasi
ALU setiap piksel.

## 2. Palet (`src/game/goldenHour.ts`)

| Medan | Siang (`DAYLIGHT_PALETTE`) | Golden hour (`GOLDEN_PALETTE`) |
| --- | --- | --- |
| `sunColor` | `0xfff1dd` | `0xffb070` (jingga rendah) |
| `sunIntensity` | 1.2 | 1.8 |
| `sunPosition` | `[-6, 12, 8]` | `[-17, 4.5, 15]` → elevasi **13.4°** |
| `hemiSky` / `hemiGround` | `0xfff4e6` / `0x5a4a3a` | `0xffd6a3` / `0x241811` |
| `hemiIntensity` | 0.6 | 0.50 |
| `exposure` | 1.0 | 0.9 |
| `envIntensity` | 0.5 | 0.30 |
| `background` / `fog` | `0xdfd8cd` / `0xdfd8cd` 16→40 | `0x120c08` / `0x1d130c` 18→52 |
| `lampGlow` / `sunWash` | `0xfff2c8` | `0xffc271` / `0xffd9a0` |

`DAYLIGHT_PALETTE.fog` sengaja disamakan dengan kabus asal enjin, jadi mematikan
golden hour benar-benar memulihkan rupa siang (tiada "sisa hangat").

## 3. Dark shader (grade) — `applyGoldenGrade`

Disuntik melalui `onBeforeCompile`, sejurus sebelum `#include <dithering_fragment>`:

```glsl
uniform float uGoldenOn;
vec3 goldenGrade(vec3 c) {
  if (uGoldenOn < 0.5) return c;
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = clamp((c - 0.5) * 1.18 + 0.5, 0.0, 4.0);   // kontras S
  c = c * 0.95 + 0.018;                          // angkat hitam gaya filem
  c *= mix(vec3(0.93, 0.955, 1.03),              // bayang sejuk-coklat
           vec3(1.10, 0.985, 0.82),              // highlight hangat
           smoothstep(0.05, 0.62, l));
  float l2 = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = mix(vec3(l2), c, mix(0.78, 1.0, smoothstep(0.0, 0.42, l2))); // bayang kurang tepu
  return c;
}
```

Nota pelaksanaan:

- **Idempotent** — ditanda `material.userData.golden_grade`, jadi `gradeScene()` boleh
  dipanggil setiap kali dunia dibina semula tanpa menyuntik dua kali.
- **Kunci program** — `customProgramCacheKey()` ditokok dengan `|golden`, kalau tidak
  three akan guna semula program tanpa grade untuk bahan yang serupa.
- **Satu uniform dikongsi** (`goldenUniforms.uGoldenOn`) — menghidup/mematikan grade
  ialah satu tulisan nilai, bukan lawatan ke setiap bahan dan bukan kompil semula.
- **Bahan asas dilangkau** — `MeshBasicMaterial` (halo lampu, kolam, limpahan matahari)
  dan semua bahan `transparent` tidak di-grade supaya sumber cahaya palsu kekal terang
  dan kaca tidak menjadi kelabu.

## 4. Sumber cahaya palsu

| Objek | Geometri | Draw call | Catatan |
| --- | --- | --- | --- |
| Kolam cahaya lantai | 1 `InstancedMesh` (quad mendatar, y = 0.012) | 1 untuk ~17 kolam | 6 di lobi/laluan + 1 setiap bilik; `depthWrite: false`, `fog: false`, `toneMapped: false`, aditif |
| Limpahan matahari pintu masuk | 2 quad (jalur lantai 3.8 × 6.5 m + pane kaca) | 1 grup | di `x = -7.2, z = 12` |
| Halo lampu | sprite aditif sedia ada | sedia ada | diwarnakan `lampGlow` |

Kolam bilik **dimalapkan** (`0x14100a`) apabila bilik tiada mentol siling atau lampu
rosak — cahaya palsu ikut keadaan permainan tanpa satu pun lampu sebenar.

## 5. Kawalan pengguna

- `PerfPanel` → kotak semak **"Golden hour (palet hangat + cahaya palsu)"**
  (`data-role="perf-golden-hour"`), lalai **hidup**.
- Disimpan dalam `localStorage` kunci `hotel3d_golden_hour` (`'0'` = mati).
- API: `perfMonitor.setGoldenHour(on)`, `engine.setGoldenHour(on)`, `engine.isGoldenHour()`.
- Vignette ialah `<div data-role="golden-vignette">` di dalam bekas kanvas dan dibuang
  semasa `dispose()`.

## 6. Pengesahan

```
npx tsc --noEmit                     → bersih
npx vite build                       → ✓ 656 ms
npm run test:lighting                → 15 lulus, 0 gagal     (baru)
npm run test:textures                → 22 lulus, 0 gagal
npm run test:placement               → SEMUA SEMAKAN PENEMPATAN LULUS
npm run test:perf                    → OK, diagnosa "Sihat — bingkai di bawah 18 ms"
```

`tests/lighting/run.ts` menguji pada objek three sebenar, bukan dengan mengira teks:

1. tiada `PointLight`, `buildGoldenFakes` tidak menambah lampu, jumlah lampu ≤ 3;
2. `shadowMap.enabled = false` dan `key.castShadow = false`;
3. tiada `EffectComposer`/`RenderPass`/bloom, tiada render target baharu dalam enjin;
4. vignette CSS + dibuang semasa dispose;
5. `applyGoldenGrade` benar-benar menulis `vec3 goldenGrade(vec3 c)`, `uniform float uGoldenOn`
   dan panggilan `goldenGrade(gl_FragColor.rgb)` ke dalam fragment shader;
6. kunci program bertukar (`|golden`), suntikan idempotent;
7. `MeshBasic` dan bahan lutsinar tidak di-grade (1 daripada 3 bahan dalam scene ujian);
8. satu uniform mengawal dua bahan berbeza sekali gus;
9. kolam = satu `InstancedMesh` aditif tanpa `depthWrite`, limpahan matahari = 2 quad;
10. matahari golden hour < 0.35 elevasi, `r > g > b`, lebih terang tetapi lebih gelap
    exposure/hemi/env daripada siang;
11. pendawaian enjin: palet dipakai, `gradeScene` dipanggil, A/B didedahkan ke panel;
12. palet `tools/texgen/scene_preview.py` sama dengan `goldenHour.ts` (tiada hanyut).

## 7. Bukti visual (simulasi CPU, bukan tangkapan skrin GPU)

Sandbox ini tiada GPU/Chrome, jadi rupa golden hour disahkan dengan pelukis sinar
perisian `tools/texgen/scene_preview.py`, yang kini menggunakan **palet dan fungsi grade
yang sama** (disemak oleh ujian no. 12), kolam cahaya palsu dan vignette CSS:

```
python3 tools/texgen/scene_preview.py --golden-only   # 4 render golden hour
```

| Fail | Saiz |
| --- | --- |
| `docs/catalogue/pbr-rooms/bilik-golden.png` | 383 KB |
| `docs/catalogue/pbr-rooms/bilik-kotor-golden.png` | 424 KB |
| `docs/catalogue/pbr-rooms/lobi-golden.png` | 614 KB |
| `docs/catalogue/pbr-rooms/laluan-golden.png` | 592 KB |
| `docs/pilot4/golden-hour-compare.png` (siang vs golden, 4 bilik) | 949 KB |

`docs/catalogue/` di-gitignore (boleh dijana semula); lembar perbandingan disalin ke
`docs/pilot4/` supaya ia kekal dalam repo.

Risiko yang tinggal: suntikan GLSL hanya boleh diuji sepenuhnya pada GPU. Ujian
memastikan teks shader betul dan `tsc` bersih, tetapi jika pemampat shader menolak
sintaks, ralat hanya akan muncul di konsol pelayar — semak konsol pada muat pertama.
