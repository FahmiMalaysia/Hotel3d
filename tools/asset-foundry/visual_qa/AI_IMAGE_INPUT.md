# Current AI Agent Native Image Input Mechanism

## Summary
This coding agent **already has native multimodal vision input** via its built-in `read_file` tool. No second AI model, no external vision API, no OCR, and no paid service is required.

## Exact Native Capability
- **Tool**: `read_file`
- **Supported image formats**: `jpg`, `png`, `webp`, `gif`
- **Behavior**: Passing a workspace path to a PNG/JPEG/WebP/GIF file returns the **actual image pixels directly as visible content** inside the current model's multimodal conversation context.

## How Downloaded Hotel3D Screenshots Reach the Model
1. **External Browser Execution (GitHub Actions)**
   - Workflow: `.github/workflows/hotel3d-visual-qa.yml`
   - Runner: `ubuntu-latest` with Node/Bun, Playwright, and Chromium (SwiftShader WebGL).
   - Captures real production WebGL renders using `?qa=1&target=<id>&view=<view>` and `window.__HOTEL3D_QA__`.
   - Uploads `visual-qa/screenshots/*.png` and `visual-qa/visual-qa-report.json` as artifact `hotel3d-visual-qa`.
2. **Artifact Retrieval**
   - Helper: `./tools/asset-foundry/fetch_visual_qa.sh <run_id>` (or `tools/asset-foundry/visual_qa/bridge.py`).
   - Downloads the exact artifact into `tools/asset-foundry/out/visual_qa/`.
3. **Integrity Validation**
   - `bridge.py` confirms each PNG exists, is non-empty, is readable as a valid PNG, records exact dimensions, and ties it to `run_id`, `commit_sha`, `target`, and `view`.
   - **Important distinction**: Integrity checks do **not** count as visual inspection.
4. **Native Visual Delivery to Current Model**
   - The agent explicitly calls `read_file(path="tools/asset-foundry/out/visual_qa/screenshots/<target>__<view>.png")`.
   - The host delivers the actual rendered PNG directly into the current model's vision input.
5. **Genuine Visual Inspection**
   - The agent inspects the visible pixels (silhouette, proportions, face details, hands, grounding, clipping, lighting, materials) and records observations, defects, and required corrections.

## Limitations
- The sandbox itself **cannot** run Chromium or open Vercel URLs directly; browser capture must run on GitHub Actions.
- GitHub Actions `workflow_dispatch` requires the workflow YAML to exist on the repository's default branch (`main`) before manual dispatch via `gh workflow run` works. Until `arena/6f9c3a7e-hotel3d` is merged to `main`, `gh workflow run` returns HTTP 404.
- Calling `read_file` on a PNG is mandatory for `image_delivery_status: "delivered_to_current_model"`. Merely printing a filename or metadata never counts as visual inspection.
