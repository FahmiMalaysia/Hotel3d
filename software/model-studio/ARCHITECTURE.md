# Hotel3D Model Studio — Architecture

## 1. Chosen Rendering Engine
- **Three.js** (WebGL2) with `OrbitControls`, `TransformControls`, `GLTFExporter`, and `GLTFLoader`.
- On-demand / smooth capped rendering loop inside `src/viewport/StudioViewport.tsx`.
- Supports solid, wireframe, grid, axes, and PBR material preview out of the box.

## 2. Modeling Geometry Architecture
- Each scene object is represented as a typed `StudioObject` record in `src/scene/types.ts` with a **stable ID**, name, type (`box`, `plane`, `sphere`, `cylinder`, `cone`, `torus`, `curve`), transform (`position`, `rotation`, `scale`), primitive parameters, PBR material properties, visibility, lock state, and optional `scriptOwner` tag.
- Procedural Three.js geometry builders generate and update `THREE.BufferGeometry` in real time whenever parameters or modifiers change.

## 3. Scene Data Architecture
- Single immutable state snapshot (`StudioSceneState`) managed by React + reducer in `src/scene/store.ts`:
  - `objects`: ordered array of `StudioObject`
  - `selectedId`: active object ID
  - `mode`: `'object' | 'edit' | 'curve'`
  - `shading`: `'solid' | 'wireframe' | 'rendered'`
  - `scripts`: virtual multi-file Python project map (`Record<string, string>`)

## 4. Undo/Redo Architecture
- Explicit `past` / `present` / `future` snapshot stack in `src/history/history.ts`.
- Supports `Ctrl+Z`, `Ctrl+Shift+Z`, and `Ctrl+Y`.
- Object creation, deletion, transform commits, material edits, curve edits, and script transactions each push one atomic undoable snapshot.

## 5. Python Execution Architecture
- Multi-file script workspace (`scripts/main.py`, `scripts/body.py`, `scripts/details.py`).
- Stable-ID synchronization (`object_id`) so rerunning a script updates existing objects in place without duplication.
- Transactional execution: records pre-run snapshot and rolls back on error so a syntax/runtime error never destroys the valid scene.

## 6. File & Project Storage
- Full JSON project export/import (`project.json` + scene + scripts).
- IndexedDB-friendly architecture for local autosave without `localStorage` binary limits.

## 7. GLB Import/Export
- Native browser-side `GLTFExporter` exports the selected object or entire scene directly as `.glb` preserving geometry, normals, UVs, PBR materials, and object names.
- Compatible with `public/assets/models/*.glb` in Hotel3D.

## 8. Relationship with Asset Foundry
- Complements `tools/asset-foundry/`.
- Workflow: `Model Studio -> Export GLB -> Asset Foundry QA -> Hotel3D Integration`.

## 9. Vercel Deployment Architecture
- Stored inside the existing monorepo at `software/model-studio/`.
- Deployed as a **separate Vercel project** (`hotel3d-model-studio`) with Root Directory = `software/model-studio`.
- Does **not** modify or replace the main `hotel3d` Vercel game deployment.
