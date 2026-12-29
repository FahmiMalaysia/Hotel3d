# Penempatan: apa yang awak nampak = apa yang jatuh

Aduan pemilik: "update posisi objek yg di place sama posisi dengan demo visual" — objek yang
diletakkan tidak sama dengan preview ghost yang ditunjuk sebelum tekan E.

## Punca sebenar (tiga, semuanya berasingan)

1. **Dua formula posisi berbeza.**
   - Ghost: sinar silang bertemu lantai (`dist = -EYE_HEIGHT / sin(pitch)`), dihadkan
     **0.65 – 2.6 m**.
   - Unboxing: jarak tetap **1.5 m** (dengan fallback raycast 0.6–3.6 m).
   - Alih perabot: jarak tetap **1.4 m**, langsung tiada raycast.
   Jadi kalau awak dongak/telelek sikit, preview di satu tempat, objek jatuh di tempat lain.
2. **Ketinggian lukisan.** Ghost sentiasa di `y = 0`, tetapi lukisan diletakkan pada
   `y = 1.65` — jadi ghost nampak di lantai, gambar tergantung di dinding.
3. **Model berlainan.** Ghost dibina dengan `buildPropModel()` (model prosedur), sedangkan
   `syncWorldFromState()` menggunakan klon GLB bila ada (katil, meja, kerusi, lukisan, sofa,
   aircond, PC…). Bentuk dan titik asal (origin) dua model itu tak sama, jadi walaupun
   koordinatnya sama, objek kelihatan "bergeser".

## Pembaikan

Satu sumber kebenaran: `placementTargetFor(slotIndex)` mengembalikan
`{ x, y, z, rotX, rotY, rotZ, blocked }`, dan **ghost serta kedua-dua laluan penempatan**
memanggilnya:

| tempat | sebelum | sekarang |
|---|---|---|
| `updatePlacementGhostTransform()` | kira sendiri | `placementTargetFor()` |
| `placeHeldItem()` → unboxing | 1.5 m tetap + raycast | `placementTargetFor()` |
| `placeHeldItem()` → alih perabot | 1.4 m tetap | `placementTargetFor()` |
| Ketinggian | ghost 0 / lukisan 1.65 | `placementHeightFor()` → satu nilai (`WALL_MOUNT_Y`) |

Model preview juga disatukan: `futurePropFor()` membina `PlacedProp` **yang bakal lahir**
(kind, bilik sasaran, ketinggian, putaran), kemudian `modelForProp()` mengikut peraturan yang
sama seperti `syncWorldFromState()` — klon GLB kalau ada, kalau tidak model prosedur. Jadi
ghost untuk kotak pun memaparkan **perabot sebenar** (bukan kotak karton) di kedudukan
akhirnya. Kunci ghost menyertakan jenis + bilik + status GLB, jadi preview dibina semula bila
salah satu berubah (contoh: model GLB selesai dimuat, atau awak masuk Bilik 1 yang ada model
khasnya).

Kotak di tangan masih kekal sebagai kotak karton (`heldModelFor`) — hanya ghost yang
menunjukkan hasil akhir.

## Ujian

`npm run test:placement` — 13 semakan pada sumber enjin (bukan pada rasa): fungsi sasaran
tunggal wujud, ghost membaca `target.x/y/z` + `rotX/rotY/rotZ`, kedua-dua laluan penempatan
mengambil `spot`, tiada sisa formula 1.4/1.5 m, `1.65` tidak lagi bertaburan, dan model ghost
dibina melalui `modelForProp(futureProp)`.

`npm run test:perf` (16), `python3 tools/asset-foundry/tests/test_foundry.py` (10 suite),
`npx tsc --noEmit`, `npm run build` — semua hijau.
