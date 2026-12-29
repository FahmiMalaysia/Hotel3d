# Shop catalogue models (39 items)

Every object sold in the in-game shop (`src/game/catalog.ts` → `SHOP_ITEMS`) is modelled
through the mandated Asset Foundry pipeline. One GLB per shop item id.

```bash
python3 tools/asset-foundry/shop/build_shop.py            # build all 39 + renders
python3 tools/asset-foundry/shop/build_shop.py --only katil_queen --no-render
python3 tools/asset-foundry/tests/test_foundry.py         # mandated test suite
```

Pipeline per item (`AGENTS.md` → `MODELING_STANDARD.md`):

| Stage | Artifact |
| :-- | :-- |
| Analysis + component manifest | `out/shop/<id>/reference_analysis.md`, `component_manifest.json` |
| Material manifest | `out/shop/<id>/material_manifest.json` (distinct material per region) |
| Spec (foundry JSON) | `specs/shop/shop_<id>.json` |
| Geometry + export | `out/shop/<id>/shop_<id>.glb` → `public/assets/models/shop/<id>.glb` |
| QA (Stage 7) | `out/shop/<id>/report.json` — grounded Y=0, UVs, degenerate/inverted faces, manifest validation |
| Visual inspection (Stage 8) | `out/shop/<id>/renders/{front,rear,side,top,perspective,wireframe,orientation_debug}.png` |

Integration:

- `public/assets/models/shop/index.json` — id → glb, triangles, meshes, KB.
- `src/game/shopModels.ts` — typed registry generated from that index.
- `software/model-studio` → **Katalog Kedai** button browses all 39 GLBs
  (studio `public/assets/models/shop/` holds a copy).

```
39/39 models · 1,008–2,336 tris each · GLB 11–39 KB · total texture payload 0 KB
```

## Runtime integration (in-game)

`src/game/shopModelLoader.ts` loads the shop GLBs **one model at a time** with the same
`GLTFLoader` the game uses, then hands each template to `HotelEngine.glbTemplates`:

- `buildPropModel()` output is replaced by the GLB for every `PropKind` that has one
  (37 of 38 kinds; `trash_bag` stays procedural because it is a junk bag, not a shop item).
- Static lobby / bilik-air / stor fixtures (`shopFixtures`) are swapped too, keeping
  their original position, rotation and scale.
- Wall/ceiling kinds (`painting, mirror, mirror_replace, ceiling_light, lightbulb,
  aircond, wall_switch, smoke_alarm`) are re-centred on their own origin so the prop's
  stored `y` (1.7 m for a painting…) still lands the model on the wall.
- A failed download keeps the procedural stand-in, so a room is never empty.

Verified with three.js `GLTFLoader.parse` on the exported files:

```
katil_queen      meshes=12 1.68x1.08x2.05 minY=0.000  parts=[leg_1, leg_2, leg_3]
almari_baju      meshes= 8 1.26x2.07x0.65 minY=0.000  parts=[carcass, door_left, door_right]
kipas_berdiri    meshes= 9 0.68x1.36x0.43 minY=0.000  parts=[base, pole, motor]
```
