# Katalog model Hotel3D — semua model yang ada

Dijana 2026-12-29. Setiap baris ada render 6-pandangan sendiri (fail `images/<id>.png`) dalam zip yang sama. Render dibuat dengan `.tooling/texrender/texpreview.py --sheet --size 480` daripada fail GLB sebenar yang dipasang/dibina, bukan lakaran.

**Jumlah: 61 model** — 14 model bilik, 39 model kedai, 8 model dalam folder build (tak dipasang).

`kerusi_kayu` dan `meja_tulis` (model kedai) berkongsi fail dengan `chair.glb` dan `desk.glb`, jadi bilangannya berasingan tetapi failnya satu — ditanda *sama fail*.


## MODEL BILIK (14)

| # | nama | id | fail | saiz W×H×D (m) | part | triangle | KB | sha256/12 | nota |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Penghawa Dingin (dinding bilik) | `aircond` | `public/assets/models/aircond.glb` | 0.882 × 0.283 × 0.268 | 26 | 3,776 | 138.8 | `a73e8123b4b1` |  |
| 2 | Meja Sisi Katil | `bedside_table` | `public/assets/models/bedside_table.glb` | 0.52 × 0.54 × 0.453 | 13 | 1,296 | 183.1 | `8ae0b851ae6d` |  |
| 3 | Kerusi (fail awak) | `chair` | `public/assets/models/chair.glb` | 0.462 × 0.813 × 0.499 | 27 | 7,404 | 1563.1 | `8d223f2d92c8` |  |
| 4 | Kaunter PC | `counter_pc` | `public/assets/models/counter_pc.glb` | 0.56 × 0.439 × 0.352 | 28 | 2,236 | 197.0 | `82f51744c158` |  |
| 5 | Meja Tulis (bilik) | `desk` | `public/assets/models/desk.glb` | 1.2 × 0.756 × 0.6 | 31 | 7,536 | 325.7 | `53168b9e9a7d` |  |
| 6 | Katil Double (bilik) | `hotel_bed_ref` | `public/assets/models/hotel_bed_ref.glb` | 1.786 × 1.35 × 2.148 | 32 | 7,576 | 1056.0 | `3cd503d398c3` |  |
| 7 | Watak Manusia | `human_character` | `public/assets/models/human_character.glb` | 0.676 × 1.756 × 0.462 | 13 | 32,876 | 593.6 | `4cf683a50a10` |  |
| 8 | Cermin Dinding | `mirror` | `public/assets/models/mirror.glb` | 0.68 × 0.9 × 0.042 | 2 | 392 | 8.2 | `e17ac9d259a9` |  |
| 9 | Hiasan Dinding (lukisan) | `painting` | `public/assets/models/painting.glb` | 0.92 × 0.665 × 0.04 | 5 | 448 | 507.0 | `a4d0cd3c0b71` |  |
| 10 | Pancuran Mandi | `shower` | `public/assets/models/shower.glb` | 0.94 × 1.976 × 0.488 | 24 | 5,600 | 199.9 | `ab555ff6dc1f` |  |
| 11 | Sinki (fail awak) | `sink` | `public/assets/models/sink.glb` | 0.674 × 1.117 × 0.473 | 35 | 11,731 | 2096.5 | `cac5d6e84857` |  |
| 12 | Sofa Lobi | `sofa` | `public/assets/models/sofa.glb` | 2.08 × 0.84 × 0.85 | 23 | 4,520 | 732.8 | `2388d1eadd9a` |  |
| 13 | Lampu Meja (fail awak) | `table_lamp` | `public/assets/models/table_lamp.glb` | 0.268 × 0.436 × 0.268 | 16 | 4,976 | 720.4 | `4bd45dffdaad` |  |
| 14 | Tandas (fail awak) | `toilet` | `public/assets/models/toilet.glb` | 0.422 × 0.762 × 0.657 | 15 | 7,920 | 292.2 | `386166b5901b` |  |

## MODEL KEDAI (39)

| # | nama | id | fail | saiz W×H×D (m) | part | triangle | KB | sha256/12 | nota |
|---|---|---|---|---|---|---|---|---|---|
| 15 | Aircond Inverter 1.0HP | `aircond_unit` | `public/assets/models/shop/aircond_unit.glb` | 0.882 × 0.283 × 0.268 | 26 | 3,776 | 138.8 | `a73e8123b4b1` | sama fail #1 |
| 16 | Almari Pakaian | `almari_baju` | `public/assets/models/shop/almari_baju.glb` | 1.25 × 2.057 × 0.634 | 38 | 4,512 | 323.1 | `1901ba8e649a` |  |
| 17 | Cadar Kapas | `cadar_baru` | `public/assets/models/shop/cadar_baru.glb` | 0.52 × 0.18 × 0.37 | 4 | 1,152 | 19.0 | `e05b397203e3` |  |
| 18 | Cat Dinding Biru Tenang | `cat_biru` | `public/assets/models/shop/cat_biru.glb` | 0.184 × 0.204 × 0.178 | 6 | 972 | 18.7 | `87ed235906c6` |  |
| 19 | Cat Dinding Krim Hangat | `cat_krim` | `public/assets/models/shop/cat_krim.glb` | 0.184 × 0.204 × 0.178 | 6 | 972 | 18.7 | `bb5bf9255012` |  |
| 20 | Cat Dinding Hijau Lembut | `cat_putih_sage` | `public/assets/models/shop/cat_putih_sage.glb` | 0.184 × 0.204 × 0.178 | 6 | 972 | 18.7 | `3ead58cabfae` |  |
| 21 | Cerek Elektrik | `cerek_elektrik` | `public/assets/models/shop/cerek_elektrik.glb` | 0.227 × 0.261 × 0.245 | 26 | 5,512 | 138.7 | `65abb6e89303` |  |
| 22 | Cermin Dinding | `cermin_bilik_air` | `public/assets/models/shop/cermin_bilik_air.glb` | 0.62 × 0.821 × 0.05 | 4 | 504 | 11.7 | `03ae865ede19` |  |
| 23 | Cermin Ganti (Anti Pecah) | `cermin_ganti` | `public/assets/models/shop/cermin_ganti.glb` | 0.66 × 0.86 × 0.057 | 6 | 1,152 | 17.2 | `27a905b03c97` |  |
| 24 | Karpet Bilik | `karpet_lantai` | `public/assets/models/shop/karpet_lantai.glb` | 1.66 × 0.03 × 2.26 | 3 | 832 | 18.4 | `491155696e07` |  |
| 25 | Katil Dua Tingkat | `katil_bunk` | `public/assets/models/shop/katil_bunk.glb` | 1.009 × 1.84 × 2.019 | 44 | 15,056 | 2051.0 | `8a1ccad89e28` |  |
| 26 | Katil Queen | `katil_queen` | `public/assets/models/shop/katil_queen.glb` | 1.68 × 1.08 × 2.055 | 12 | 2,336 | 38.6 | `8555b8160f10` |  |
| 27 | Katil Bujang | `katil_single` | `public/assets/models/shop/katil_single.glb` | 0.98 × 0.95 × 1.96 | 29 | 10,240 | 696.8 | `969e55fda905` |  |
| 28 | Kerusi | `kerusi_kayu` | `public/assets/models/chair.glb` | 0.462 × 0.813 × 0.499 | 27 | 7,404 | 1563.1 | `8d223f2d92c8` | sama fail #3 |
| 29 | Kipas Berdiri | `kipas_berdiri` | `public/assets/models/shop/kipas_berdiri.glb` | 0.698 × 1.369 × 0.42 | 47 | 11,140 | 218.8 | `e000aa27ef4c` |  |
| 30 | Lampu Meja | `lampu_meja` | `public/assets/models/shop/lampu_meja.glb` | 0.268 × 0.436 × 0.445 | 17 | 5,116 | 305.0 | `15e5a8e72ee3` |  |
| 31 | Lampu Siling Baharu | `lampu_siling` | `public/assets/models/shop/lampu_siling.glb` | 0.47 × 0.108 × 0.47 | 9 | 1,188 | 287.0 | `93a2eea1101a` |  |
| 32 | Laptop Kerja | `laptop_kerja` | `public/assets/models/shop/laptop_kerja.glb` | 0.336 × 0.245 × 0.272 | 23 | 9,424 | 208.3 | `485fd82ef1db` |  |
| 33 | Gambar Hiasan Dinding | `lukisan_dinding` | `public/assets/models/shop/lukisan_dinding.glb` | 0.86 × 0.662 × 0.042 | 30 | 3,520 | 456.3 | `69293c691961` |  |
| 34 | Meja Sisi Katil | `meja_sisi` | `public/assets/models/shop/meja_sisi.glb` | 0.5 × 0.587 × 0.492 | 8 | 1,416 | 20.8 | `dc7b5db6291d` |  |
| 35 | Meja Bilik | `meja_tulis` | `public/assets/models/desk.glb` | 1.2 × 0.756 × 0.6 | 31 | 7,536 | 325.7 | `53168b9e9a7d` | sama fail #5 |
| 36 | Mentol Lampu LED | `mentol_led` | `public/assets/models/shop/mentol_led.glb` | 0.09 × 0.13 × 0.09 | 4 | 488 | 13.3 | `1103d3928fdb` |  |
| 37 | Mikro Ketuhar | `mikro_ketuhar` | `public/assets/models/shop/mikro_ketuhar.glb` | 0.52 × 0.317 × 0.42 | 51 | 5,296 | 123.1 | `4af11c476ffa` |  |
| 38 | Pancuran Mandian | `pancuran_baru` | `public/assets/models/shop/pancuran_baru.glb` | 0.23 × 1.08 × 0.35 | 7 | 912 | 22.3 | `86532c1d6455` |  |
| 39 | Set PC Meja | `pc_bilik_khas` | `public/assets/models/shop/pc_bilik_khas.glb` | 0.914 × 0.685 × 0.51 | 8 | 1,632 | 29.1 | `69918acf04d6` |  |
| 40 | Penggera Asap | `penggera_asap` | `public/assets/models/shop/penggera_asap.glb` | 0.124 × 0.08 × 0.124 | 12 | 2,176 | 216.2 | `dc1992fe1fa1` |  |
| 41 | Peti Sejuk Mini | `peti_sejuk_mini` | `public/assets/models/shop/peti_sejuk_mini.glb` | 0.517 × 0.852 × 0.594 | 30 | 4,384 | 90.1 | `d6cdfbd30282` |  |
| 42 | Peti Selamat Mini | `peti_selamat` | `public/assets/models/shop/peti_selamat.glb` | 0.4 × 0.41 × 0.414 | 10 | 1,584 | 25.0 | `19beae683d3a` |  |
| 43 | Pokok Pasu Hiasan | `pokok_hiasan` | `public/assets/models/shop/pokok_hiasan.glb` | 0.586 × 0.98 × 0.459 | 7 | 1,572 | 32.2 | `7f128cb1bbe3` |  |
| 44 | Rak Barang | `rak_kayu` | `public/assets/models/shop/rak_kayu.glb` | 0.844 × 1.502 × 0.404 | 24 | 2,752 | 384.6 | `1cc503e395ec` |  |
| 45 | Router WiFi | `router_wifi` | `public/assets/models/shop/router_wifi.glb` | 0.22 × 0.21 × 0.173 | 10 | 1,056 | 19.2 | `34886af0e973` |  |
| 46 | Selimut Hotel | `selimut_tebal` | `public/assets/models/shop/selimut_tebal.glb` | 1.76 × 0.325 × 2.12 | 2 | 1,608 | 37.3 | `a058b269a0d9` |  |
| 47 | Set Bantal Empuk | `set_bantal` | `public/assets/models/shop/set_bantal.glb` | 0.6 × 0.37 × 0.4 | 3 | 800 | 16.1 | `058b568800ff` |  |
| 48 | Set Penyapu & Mop | `set_mop_penyapu` | `public/assets/models/shop/set_mop_penyapu.glb` | 0.5 × 1.1 × 0.217 | 6 | 804 | 18.4 | `643c96250e3f` |  |
| 49 | Set Tuala Mandi | `set_tuala` | `public/assets/models/shop/set_tuala.glb` | 0.56 × 0.14 × 0.34 | 4 | 928 | 21.3 | `8e3fbc22cdbc` |  |
| 50 | Sinki Bilik Air | `sinki_baru` | `public/assets/models/shop/sinki_baru.glb` | 0.56 × 1.07 × 0.42 | 7 | 1,056 | 22.7 | `667ed79cd7ce` |  |
| 51 | Suis & Soket Baharu | `suis_dinding` | `public/assets/models/shop/suis_dinding.glb` | 0.15 × 0.16 × 0.061 | 13 | 1,800 | 175.5 | `753dae63fce5` |  |
| 52 | Mangkuk Tandas | `tandas_baru` | `public/assets/models/shop/tandas_baru.glb` | 0.422 × 0.762 × 0.657 | 15 | 7,920 | 292.2 | `386166b5901b` | sama fail #14 |
| 53 | TV Pintar 40" | `tv_led` | `public/assets/models/shop/tv_led.glb` | 0.94 × 0.67 × 0.2 | 24 | 3,040 | 64.3 | `ede65b458fbc` |  |

## MODEL DALAM FOLDER BUILD (TAK DIPASANG) (8)

| # | nama | id | fail | saiz W×H×D (m) | part | triangle | KB | sha256/12 | nota |
|---|---|---|---|---|---|---|---|---|---|
| 54 | Katil Single (fail awak, sama dgn kedai) | `katil_bujang` | `tools/asset-foundry/out/katil_bujang/katil_bujang.glb` | 0.98 × 0.95 × 1.96 | 29 | 10,240 | 696.8 | `969e55fda905` | sama fail #27 |
| 55 | Katil Dua Tingkat (lama) | `katil_dua_tingkat` | `tools/asset-foundry/out/katil_dua_tingkat/katil_dua_tingkat.glb` | 1.025 × 1.805 × 2.019 | 41 | 14,480 | 569.8 | `69ddd11fd135` |  |
| 56 | Katil lama (dibuang) | `hotel_bed` | `tools/asset-foundry/out/hotel_bed/hotel_bed.glb` | 1.786 × 1.32 × 2.148 | 13 | 4,560 | 1000.8 | `83fa67f99e93` |  |
| 57 | Lampu Siling (tak dipasang) | `lampu_bilik` | `tools/asset-foundry/out/lampu_bilik/lampu_bilik.glb` | 0.268 × 0.436 × 0.445 | 17 | 5,116 | 305.0 | `15e5a8e72ee3` | sama fail #30 |
| 58 | NPC v5 (eksperimen) | `human_character_v5` | `tools/asset-foundry/out/human_character_v5/human_character_v5.glb` | 0.676 × 1.756 × 0.462 | 13 | 32,876 | 593.6 | `4cf683a50a10` | sama fail #7 |
| 59 | NPC Roblox (eksperimen) | `roblox_npc` | `tools/asset-foundry/out/roblox_npc/roblox_npc.glb` | 1.016 × 1.732 × 0.594 | 1 | 592 | 79.6 | `dd474d9cb6c4` |  |
| 60 | Kerusi v8 saya (dibuang) | `kerusi_kayu` | `tools/asset-foundry/out/kerusi_kayu/kerusi_kayu.glb` | 0.441 × 0.901 × 0.454 | 26 | 3,752 | 339.9 | `e7ec8abc95b1` |  |
| 61 | Meja v8 saya (dibuang) | `meja_tulis` | `tools/asset-foundry/out/meja_tulis/meja_tulis.glb` | 1.264 × 0.75 × 0.65 | 29 | 4,352 | 350.1 | `c21da9835571` |  |

## Fail yang dibuang (jangan cari lagi)

| fail | saiz | sebab |
|---|---|---|
| `public/assets/models/shop/kerusi_kayu.glb` | 340 KB | kerusi v8 saya — pendua kepada `chair.glb` awak |
| `public/assets/models/shop/meja_tulis.glb` | 350 KB | meja v8 saya — pendua kepada `desk.glb` |
| `public/assets/models/hotel_bed.glb` | 1,001 KB | katil lama, tiada rujukan (katil bilik = `hotel_bed_ref.glb`) |

`katil_queen.glb` (Katil Queen, #26) tidak disentuh — model siap.


## Nama pendek untuk rujukan cepat

Bilik: Penghawa Dingin (dinding bilik) (`aircond`), Meja Sisi Katil (`bedside_table`), Kerusi (fail awak) (`chair`), Kaunter PC (`counter_pc`), Meja Tulis (bilik) (`desk`), Katil Double (bilik) (`hotel_bed_ref`), Watak Manusia (`human_character`), Cermin Dinding (`mirror`), Hiasan Dinding (lukisan) (`painting`), Pancuran Mandi (`shower`), Sinki (fail awak) (`sink`), Sofa Lobi (`sofa`), Lampu Meja (fail awak) (`table_lamp`), Tandas (fail awak) (`toilet`).


Kedai: Aircond Inverter 1.0HP (`aircond_unit`), Almari Pakaian (`almari_baju`), Cadar Kapas (`cadar_baru`), Cat Dinding Biru Tenang (`cat_biru`), Cat Dinding Krim Hangat (`cat_krim`), Cat Dinding Hijau Lembut (`cat_putih_sage`), Cerek Elektrik (`cerek_elektrik`), Cermin Dinding (`cermin_bilik_air`), Cermin Ganti (Anti Pecah) (`cermin_ganti`), Karpet Bilik (`karpet_lantai`), Katil Dua Tingkat (`katil_bunk`), Katil Queen (`katil_queen`), Katil Bujang (`katil_single`), Kerusi (`kerusi_kayu`), Kipas Berdiri (`kipas_berdiri`), Lampu Meja (`lampu_meja`), Lampu Siling Baharu (`lampu_siling`), Laptop Kerja (`laptop_kerja`), Gambar Hiasan Dinding (`lukisan_dinding`), Meja Sisi Katil (`meja_sisi`), Meja Bilik (`meja_tulis`), Mentol Lampu LED (`mentol_led`), Mikro Ketuhar (`mikro_ketuhar`), Pancuran Mandian (`pancuran_baru`), Set PC Meja (`pc_bilik_khas`), Penggera Asap (`penggera_asap`), Peti Sejuk Mini (`peti_sejuk_mini`), Peti Selamat Mini (`peti_selamat`), Pokok Pasu Hiasan (`pokok_hiasan`), Rak Barang (`rak_kayu`), Router WiFi (`router_wifi`), Selimut Hotel (`selimut_tebal`), Set Bantal Empuk (`set_bantal`), Set Penyapu & Mop (`set_mop_penyapu`), Set Tuala Mandi (`set_tuala`), Sinki Bilik Air (`sinki_baru`), Suis & Soket Baharu (`suis_dinding`), Mangkuk Tandas (`tandas_baru`), TV Pintar 40" (`tv_led`).

