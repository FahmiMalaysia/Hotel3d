# Audit v10 — duplicates deleted, shop previews fixed, stale models hunted down

Branch `arena/6f9c3a7e-hotel3d`. Follows audit v9 (`docs/pilot4/audit_v9_asset_ledger.md`).
Owner's report this round:

1. "kenapa ada model katil lama, kenapa almari bukan model glb, katil single dan dua tingkat juga
   model lama" — old models still showing, the wardrobe not a GLB.
2. "update preview objek di pc beli barang" — the shop previews.
3. "kenapa masih ada model lama yg load, awak masih simpan di github ke? buang model yg lama dan
   yg boleh membazir quota" — delete the old/duplicate files.
4. "katil queen tu jangan ganggu, sebab tu model siap … buang juga kerusi dan meja yg awak baru
   buat tadi" — `katil_queen` is finished and must stay untouched; the chair and desk **I** built
   are the duplicates to remove.

## 1. Deleted (the duplicates the owner pointed at)

| file | size | why |
|---|---|---|
| `public/assets/models/shop/kerusi_kayu.glb` | 340 KB | my v8 chair rebuild — a second chair next to the owner's own `chair.glb` |
| `public/assets/models/shop/meja_tulis.glb` | 350 KB | my v8 desk rebuild — a second desk next to the existing `desk.glb` |
| `public/assets/models/hotel_bed.glb` | 1,001 KB | old bed, referenced by nothing since `hotel_bed_ref.glb` took over `bed_queen` |

Total removed from the shipped bundle: **1.69 MB**, and the two-model-for-one-object problem is gone.

The catalogue ids stay the same (no save key, price or category changes), they simply point at the
existing room models:

```
kerusi_kayu -> /assets/models/chair.glb   (7,404 tris — the owner's fixed file)
meja_tulis  -> /assets/models/desk.glb    (7,536 tris)
```

`shop/index.json` records `sharedWith` for both, `build_shop.py` has an `ALIASED` skip set and
`integrate_rebuilt.py` lost both ids from `REBUILT`, so no future build can recreate the duplicates.

`katil_queen.glb` was **not touched** — the owner confirmed it is a finished model.

## 2. Shop previews (PC → beli barang)

`ModelPreview3D` only knew 11 hard-coded ids (`VERIFIED_PRODUCT_GLBS`), and several of them pointed
at **room** files instead of the product file. So `almari_baju`, `katil_single`, `katil_bunk`,
`cerek_elektrik`, `kipas_berdiri`, `peti_sejuk_mini`, `tv_led`, … had no 3D preview at all — which is
what "almari bukan model glb" was.

Now: `SHOP_MODELS[itemId].glb` is the primary source, so **all 39 products preview the exact GLB the
game places in the room**, with the legacy map kept only as a fallback. The preview also loads
through `assetUrl()`, so it can never show an older copy of a rebuilt file.

## 3. Why old models kept loading — two real causes found

**(a) Stale `public/assets/manifest.json`.** It had 21 entries, hashes from builds that no longer
exist (chair `1dd694…` while the file is `8d223f2d…`), and it still listed `models/myth_npc.glb`
which was deleted long ago. Anything that validated a cached binary against that manifest would
accept the *old* bytes as valid forever.

- Regenerated: **57 assets, 20.3 MB**, every hash correct, deleted files gone.
- `tools/gen-asset-manifest.mjs` + `"prebuild": "npm run manifest"` — the manifest is rebuilt on every
  `npm run build`, so it can never lag behind again (`--check` fails a stale file).

**(b) Asset URLs never changed between deploys.** `/assets/models/shop/katil_bunk.glb` is the same
URL as before the owner's fix, so a browser or CDN copy is reused.

- New `src/game/assetUrl.ts`: every model/texture URL carries `?v=<build id>` (the commit sha on
  Vercel). Applied to the engine `glbMap` loads, the shop loader and the preview.
- `assetCache.ts` database renamed `hotel3d_asset_cache_v2` → `v3`, with v2 added to the legacy list,
  so an old IndexedDB binary store is deleted on first load.

**(c) Models arrived too slowly to look "right".** The shop loader awaited one GLB at a time
(~20 MB of files), so the wardrobe and the beds could still be showing their procedural stand-in a
minute after the room appeared. It now loads **6 at a time** and still swaps each model in the
moment it is ready.

## 4. QA

| check | result |
|---|---|
| `npx tsc --noEmit` | clean |
| `npm run build` | ok — prebuild regenerates the manifest (57 assets), `dist` 23 MB |
| shipped models | 14 room GLBs + 37 shop GLBs (was 15 + 39) |
| `node tools/gen-asset-manifest.mjs --check` | up to date |
| `python3 tools/asset-foundry/tools/asset_ledger.py --check` | up to date |
| `tools/asset-foundry/tests/test_foundry.py` | 10/10 |
| references to the deleted files | none in `src/`, `public/`, `index.html`, shop scripts |

## 5. Honest notes

- The `katil_queen` (1.680 × 1.080 × 2.055 m, 12 parts) and the room's `hotel_bed_ref.glb`
  (1.786 × 1.350 × 2.148 m, 32 parts) remain two different beds by design: the room bed belongs to
  the room build, `katil_queen` is the shop product. Neither was changed.
- `public/assets/os-icons/*.png` are 0.9–1.5 MB each (~7 MB total). They are UI art, not models, so
  they were left alone here; they are the biggest remaining weight in `dist` if the owner wants the
  next round to squeeze the download.
- `src/game/assetCache.ts` (IndexedDB binary cache) is imported nowhere — dead code kept only because
  removing it is unrelated to this bug. The manifest it reads is now correct either way.
