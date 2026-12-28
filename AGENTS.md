# Hotel3D — AI Agent Instructions

## MANDATORY 3D MODELING RULE

**BEFORE creating, modifying, or replacing ANY 3D model in this repository, you MUST read:**

1. `tools/asset-foundry/MODELING_STANDARD.md`
2. `tools/asset-foundry/TECHNIQUES.md`
3. `tools/asset-foundry/MODEL_QUALITY_CHECKLIST.md`

Also inspect the existing Asset Foundry code under `tools/asset-foundry/foundry/` and reuse the existing Python modeling, material, inspection, manifest validation, and rendering utilities.

Do **NOT** copy different versions of these rules into multiple files — `tools/asset-foundry/MODELING_STANDARD.md` is the single source of truth.

Every 3D model must follow the mandatory pipeline:

`REFERENCE IMAGE -> SIX-VIEW SHEET -> COMPLETE VISUAL ANALYSIS -> COMPONENT CHECKLIST -> MATERIAL ANALYSIS -> PYTHON MODELING -> TEXTURING -> COMPONENT VALIDATION -> 3D INSPECTION -> HOTEL3D INTEGRATION`

Key non-negotiable constraints:
- Never globally set `DoubleSide` to hide inverted faces. Fix triangle winding & normals directly in geometry.
- Never omit small visible components (Level B/C details) simply because they are small.
- Keep combined unique texture payload `<= 600 KB` per asset.
- Always run `tools/asset-foundry/tests/test_foundry.py` and `manifest_validator.py` before marking any model complete.
