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
