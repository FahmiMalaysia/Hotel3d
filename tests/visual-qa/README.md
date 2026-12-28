# Hotel3D Browser-Based Visual QA

Deterministic, target-specific real WebGL screenshot capture running in GitHub Actions + Playwright Chromium.

## Architecture

1. **Centralized Target Registry (`src/game/qaTargets.ts`)**
   - Defines `human_character`, `sofa`, `counter_pc`, `shower`, and `aircond`.
   - Camera offsets are computed relative to the actual runtime `THREE.Object3D` world position inside `HotelEngine`.
   - Supported views: `wide`, `medium`, `close`, `gameplay`.

2. **Explicit Readiness API (`window.__HOTEL3D_QA__`)**
   - Exposed by `src/game/HotelEngine.ts` when `?qa=1&target=<id>&view=<view>` is active.
   - Tracks `glbTotal`, `glbLoaded`, `glbFailed`, `targetFound`, `targetApplied`, `firstFrameRendered`, `cameraPos`, `cameraLookAt`, `targetWorldPos`, `renderInfo`, and `status` (`loading` | `passed` | `failed`).

3. **Playwright Capture (`tests/visual-qa/capture.mjs`)**
   - Waits for `window.__HOTEL3D_QA__.ready === true` (no fixed sleep fallback).
   - Verifies requested vs. actual target and view, WebGL canvas presence, non-empty PNG size, console errors, page errors, failed network requests, and HTTP >= 400 responses.
   - Outputs `visual-qa/screenshots/<target>__<view>.png` and `visual-qa/visual-qa-report.json`.

4. **Retrieval Helper (`tools/asset-foundry/fetch_visual_qa.sh`)**
   - Downloads the `hotel3d-visual-qa` artifact from the latest workflow run into `tools/asset-foundry/out/visual_qa/`.

## Usage

```bash
# Run workflow for a single target first
gh workflow run hotel3d-visual-qa.yml --ref arena/6f9c3a7e-hotel3d -f targets=human_character

# Download artifacts
./tools/asset-foundry/fetch_visual_qa.sh
```
