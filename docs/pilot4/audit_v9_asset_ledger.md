# Audit v9 — owner's fixed GLBs shipped, Vercel updated, asset ledger written

Branch `arena/6f9c3a7e-hotel3d`, HEAD `7017aa1` (asset commit) + this docs commit.
Production deployment: `dpl_5zBkjdirLjENKMi4Ni6rMCMR15z` → `https://hotel3d-game.vercel.app`.

## 1. Scope

The owner asked for three things:

1. **"nampak awak pelupa, awak perlu tambah catat di agent"** — write down what has already been
   built so it cannot be forgotten again.
2. **"kalini nak awak update vercel guna model glb baharu"** — the live Vercel site has to use the
   new GLBs.
3. **"ada beberapa file glb yg saya baiki, ada di dalam zip … model yg awak buat sebelum ni perlu
   awak cari semula"** — the hand-fixed files are in `Model3d.zip` on `main`; every model the
   owner listed that is *not* in that zip has to be located and accounted for.

## 2. The owner's zip, file by file

`Model3d.zip` (commit `871ea06` on `main`) holds six GLBs. Four differ from what was shipped and
now replace it; two are byte-identical to the shipped file, so nothing changed there.

| zip file | project file | shipped before (sha256/12) | shipped now | verdict |
|---|---|---|---|---|
| `kerusi.glb` | `public/assets/models/chair.glb` | `eddfe84bee24` | `8d223f2d92c8` | replaced (owner's file) |
| `lampuBilik (1).glb` | `public/assets/models/table_lamp.glb` | `15e5a8e72ee3` | `4bd45dffdaad` | replaced (owner's file) |
| `sink (1).glb` | `public/assets/models/sink.glb` | `1a606689d418` | `cac5d6e84857` | replaced (owner's file) |
| `katilDouble.glb` | `public/assets/models/shop/katil_bunk.glb` | `69ddd11fd135` | `8a1ccad89e28` | replaced (owner's file) |
| `toilet.glb` | `public/assets/models/toilet.glb` | `386166b5901b` | `386166b5901b` | identical — no change |
| `katil_bujang.glb` | `public/assets/models/shop/katil_single.glb` | `969e55fda905` | `969e55fda905` | identical — no change |

`katilDouble.glb` is a **two-tier bunk bed with a ladder** (measured 1.009 × 1.840 × 2.019 m,
44 parts, 15,056 tris), so it is the *katil dua tingkat*, not the double bed. It ships as
`katil_bunk`.

All six were checked with `trimesh.load(..., force='scene').bounds` (raw accessor min/max gives
bogus numbers because the node transforms are not applied), six-view sheets were rendered with
`.tooling/texrender/texpreview.py --sheet --size 600` before copying, and each is a clean glTF
2.0 export from `THREE.GLTFExporter r170` with no extensions and embedded PNG textures, so
`GLTFLoader` reads them unchanged.

`public/assets/models/shop/index.json` records the bunk as `userFixed` (15,056 tris / 44 meshes /
2,050.99 KB) and `src/game/shopModels.ts` carries the new triangle count. `build_shop.py` now has
a `USER_FIXED = {katil_bunk, katil_single}` skip list, so a full shop rebuild can never overwrite
an owner file again.

## 3. The models that were **not** in the zip — found

Every item on the owner's list, with the file it lives in today and the evidence that it is real
(measured on the shipped GLB, not on a build folder):

| owner's item | shipped file | dims W × H × D (m) | parts | tris | size | sha256/12 | origin |
|---|---|---|---|---|---|---|---|
| shower | `shower.glb` | 0.940 × 1.976 × 0.488 | 24 | 5,600 | 199.9 KB | `ab555ff6dc1f` | reference rebuild (v4 pipeline) |
| katil single | `shop/katil_single.glb` | 0.980 × 0.950 × 1.960 | 29 | 10,240 | 696.8 KB | `969e55fda905` | owner zip (`katil_bujang.glb`), identical |
| katil double | `shop/katil_queen.glb` | 1.680 × 1.080 × 2.055 | 12 | 2,336 | 38.6 KB | `8555b8160f10` | still the older declarative build — see §7.1 |
| katil double (room) | `hotel_bed_ref.glb` (engine `bed_queen`) | 1.786 × 1.350 × 2.148 | 32 | 7,576 | 1,056.0 KB | `3cd503d398c3` | reference rebuild (bed round) |
| katil dua tingkat | `shop/katil_bunk.glb` | 1.009 × 1.840 × 2.019 | 44 | 15,056 | 2,051.0 KB | `8a1ccad89e28` | **owner zip** |
| sinki | `sink.glb` | 0.674 × 1.117 × 0.473 | 35 | 11,731 | 2,096.5 KB | `cac5d6e84857` | **owner zip** |
| toilet | `toilet.glb` | 0.422 × 0.762 × 0.657 | 15 | 7,920 | 292.2 KB | `386166b5901b` | **owner zip** (identical) |
| hiasan dinding | `painting.glb` | 0.920 × 0.665 × 0.040 | 5 | 448 | 507.0 KB | `a4d0cd3c0b71` | room painting |
| hiasan dinding (shop) | `shop/lukisan_dinding.glb` | 0.860 × 0.662 × 0.042 | 30 | 3,520 | 456.3 KB | `69293c691961` | v7 rebuild |
| aircond | `aircond.glb` + `shop/aircond_unit.glb` | 0.882 × 0.283 × 0.268 | 26 | 3,776 | 138.8 KB | `a73e8123b4b1` | v8 rebuild, one file for both slots |
| almari | `shop/almari_baju.glb` | 1.250 × 2.057 × 0.634 | 38 | 4,512 | 323.1 KB | `1901ba8e649a` | v7 rebuild |
| laptop | `shop/laptop_kerja.glb` | 0.336 × 0.245 × 0.272 | 23 | 9,424 | 208.3 KB | `485fd82ef1db` | v7 rebuild |
| cerek elektrik | `shop/cerek_elektrik.glb` | 0.227 × 0.261 × 0.245 | 26 | 5,512 | 138.7 KB | `65abb6e89303` | v7 rebuild |
| ketuhar | `shop/mikro_ketuhar.glb` | 0.520 × 0.317 × 0.420 | 51 | 5,296 | 123.1 KB | `4af11c476ffa` | v7 rebuild |
| kipas berdiri | `shop/kipas_berdiri.glb` | 0.698 × 1.369 × 0.420 | 47 | 11,140 | 218.8 KB | `e000aa27ef4c` | v7 rebuild |
| peti mini | `shop/peti_sejuk_mini.glb` | 0.517 × 0.852 × 0.594 | 30 | 4,384 | 90.1 KB | `d6cdfbd30282` | v7 rebuild |
| tv led | `shop/tv_led.glb` | 0.940 × 0.670 × 0.200 | 24 | 3,040 | 64.3 KB | `ede65b458fbc` | v7 rebuild |

Result: **15 of 15 found.** Nothing on the list is missing and nothing had to be rebuilt from
scratch — the earlier work was in the repository, it simply was not written down anywhere.

The two objects that were built twice by mistake — `kerusi` and `meja tulis` — exist in both
slots, which is why they looked duplicated:

| object | room file | shop id | note |
|---|---|---|---|
| kerusi | `chair.glb` 0.462 × 0.813 × 0.499, 27 parts, `8d223f2d92c8` (**owner zip**) | `kerusi_kayu` 0.441 × 0.901 × 0.454, 26 parts, `e7ec8abc95b1` (v8) | the room chair is now the owner's file; the shop chair is the newer reference rebuild |
| meja tulis | `desk.glb` 1.200 × 0.756 × 0.600, 31 parts, `53168b9e9a7d` | `meja_tulis` 1.264 × 0.750 × 0.650, 29 parts, `c21da9835571` (v8) | same story |

"The other models" (`model yg lain-lain`) are counted too: **15 room GLBs + 39 shop GLBs = 54
shipped models**, plus 5 that exist only as build output (`katil_bujang`, `katil_dua_tingkat`,
`lampu_bilik`, `human_character_v5`, `roblox_npc`).

## 4. The ledger — the record that was missing

- `docs/asset-ledger.md` — generated inventory: every room asset (file, engine kind, real
  dimensions, part count, size, which script built it, live/user-fixed status) and every shop
  asset (id, label, kind, dims, parts, size, rebuild vs declarative), then the
  built-but-not-shipped list, the built-twice list and the owner-supplied file list.
- `tools/asset-foundry/tools/asset_ledger.py` — regenerates it from the repository
  (`models/*.py`, `out/*_report.json`, `public/assets/models/**`, `catalog.ts`,
  `HotelEngine.ts`), so it cannot drift; `--check` fails when it is stale.
- `AGENTS.md` — new section **MANDATORY ASSET LEDGER** placed before the verification workflow,
  and `docs/asset-ledger.md` added as item 0 of the mandatory reading list. It states: read the
  ledger first; never build the same object twice under two names; room assets are not shop
  assets; owner-fixed files are the final authority and must never be regenerated; built-but-not-
  shipped is not done.

## 5. Vercel

Production `https://hotel3d-game.vercel.app` was serving a build of `main` (`871ea06`) —
`main` is a **partial snapshot with unrelated history** (`git merge-base` is empty, 39 files, no
`public/assets/models`), so that build had no models at all. It now serves this branch:

| | |
|---|---|
| final deployment | `dpl_J6J9ZPus1DBxkhc1Qsh4i3npmJnE` (target `production`, `PROMOTED`, `READY`) |
| built from | `arena/6f9c3a7e-hotel3d` @ `c34e4a6207ce9bbbc120d6b8b2eb6347e07e3600` |
| first promotion | `dpl_5zBkjqdirLjENKMi4Ni6rMCMR15z` — redeploy of `dpl_89TuxRNpfvxuvWtBu5AW68rfe8Uv` @ `7017aa1`, the asset commit, made as soon as the owner's GLBs were pushed |
| aliases | `hotel3d-game.vercel.app`, `hotel3d-game-zzfahmi499-4284.vercel.app`, `…-git-arena-6f9c3a7e-hotel3d-…` |
| build | `npm install --legacy-peer-deps` → `npm run build` (vite) → `dist`, 21 s |
| live build stamp | the title screen prints `build c34e4a6207ce` (`hotel3d_build_id`), i.e. the deployed commit |

Commits after `c34e4a6` in this branch touch only `docs/` and the foundry build
reports, which are not part of `dist`, so the deployed output equals the branch head.

Verified live, not assumed: `GET https://hotel3d-game.vercel.app/assets/models/shop/index.json`
returns `katil_bunk` with `"triangles": 15056, "meshes": 44, "kb": 2050.99,
"userFixed": "2026-12-29 Model3d.zip katilDouble.glb"` — the owner's bunk bed is being served.

Note for the owner: `main` cannot deploy the game (39 files, no models). Until `main` is filled
in, production should be promoted from this branch, or `main` should be brought in line.

## 6. QA

| check | result |
|---|---|
| `npx tsc --noEmit` | clean |
| `npm run build` | ok, `dist` 24 MB (models copied) |
| `python3 tools/asset-foundry/tools/asset_ledger.py --check` | up to date |
| `python3 tools/asset-foundry/tests/test_foundry.py` | 10/10 suites |
| live production `index.json` | owner bunk served (see §5) |
| `build_shop.py` full run | skips 12 rebuilt + 2 owner-fixed ids, no owner file touched |

## 7. Honest limitations

1. **`katil_queen` (the "katil double") is still the old declarative build** — 2,336 tris, 38.6
   KB, 12 parts, never reference-rebuilt. The owner's zip does not contain it, and the room's
   double bed (`hotel_bed_ref.glb`, 32 parts, 7,576 tris) is a different envelope
   (1.786 × 1.350 vs 1.680 × 1.080), so it cannot simply be copied into the shop slot without
   changing the placement contract. This is the one remaining quality gap on the 15-item list and
   is queued as the next modelling job; it is recorded in the ledger rather than hidden.
2. **Owner GLBs are heavier than the ones they replaced**: sink 2.0 MB (was 0.8), chair 1.5 MB
   (was 0.76), lamp 0.72 MB, bunk 2.0 MB (was 0.57). They are the owner's files, so they were not
   re-encoded; the 600 KB per-asset texture rule cannot be applied retroactively without touching
   their export.
3. **No texture-budget audit of the owner's exports.** The embedded PNGs are their own; each file
   was only checked for validity, extension-free glTF 2.0 and correct world bounds.
4. **Ledger dimensions are scene bounds**, so a wall item's depth includes whatever mounting
   hardware is modelled behind it (e.g. `aircond.glb` 0.268 deep).
5. **Nothing was rebuilt this round**, so no new reference sheets, spatial runs or independent
   reviews were produced — the v7/v8 review records remain the authority for the models they
   cover.

## 8. Files

- `docs/asset-ledger.md` (new, generated), `tools/asset-foundry/tools/asset_ledger.py` (new)
- `AGENTS.md` — ledger section + reading list
- `public/assets/models/{chair,sink,table_lamp}.glb`, `public/assets/models/shop/katil_bunk.glb`
- `public/assets/models/shop/index.json`, `src/game/shopModels.ts`
- `tools/asset-foundry/shop/build_shop.py` — `USER_FIXED` skip list
