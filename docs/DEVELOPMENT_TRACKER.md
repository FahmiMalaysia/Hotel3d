# Hotel3d — Development Tracker

> **Persistent project memory.** This file is the single source of truth for what is done,
> what is broken, and what comes next. It was created so that any developer or AI agent can
> continue development WITHOUT reconstructing the original conversation.
>
> **Self-maintenance protocol (binding for every future task):**
> 1. Read this file BEFORE starting any task.
> 2. Understand completed work and unresolved problems (Sections B, C, E).
> 3. Implement the requested task.
> 4. Test the implementation (see Section E.9 for the verification recipe).
> 5. Update this file IMMEDIATELY after the task — update the touched entries only;
>    never rewrite the whole file; preserve all historical records.
> 6. Add newly discovered problems to Section C and new ideas to Section D.
> 7. If a task is incomplete, record exactly what remains — never mark unfinished work complete.
>
> **Status vocabulary:** `NOT STARTED` · `IN PROGRESS` · `IMPLEMENTED — NOT VERIFIED` ·
> `VERIFIED COMPLETE` · `BLOCKED` · `DEFERRED`

- Repository: https://github.com/FahmiMalaysia/Hotel3d
- Audit baseline commit: `9870464` (initial project import)
- Tracker created: 2026-12-28, alongside B1 fix commit (see B.1)
- Original audit: 26-page "Hotel3d Independent Quality Audit" (2026-12-28, live runtime session + full static review at commit `9870464`). The **complete finding set is transcribed in Section B below** — this tracker is self-contained. The formatted report (PDF/DOCX) is archived in the development workspace (`download/Hotel3d_Independent_Audit_Report.pdf` / `.docx`) and can be committed to `docs/audit/` later if git credentials for binary pushes become available.

---

## A. Project Identity

| Item | Value |
| --- | --- |
| Project name | Hotel Pengurus 3D ("Hotel3d") |
| Repository | `github.com/FahmiMalaysia/Hotel3d` (default branch `main`) |
| Genre | First-person hotel management / room-repair simulation (single floor) |
| Perspective | First person, eye height 1.62 m, pointer-lock or drag look; touch controls supported |
| Language | Malaysian (Bahasa Melayu) UI copy throughout; Windows-10-style desktop PC as management UI |
| Tech stack | Vite 8 + React 19 + TypeScript, Three.js 0.188 (raw, no wrapper); bun for install; `tsc --noEmit` lint; `node:test` suite in `src/game/rules.test.ts` (see D7) |
| Rendering | MeshLambertMaterial for static architecture, MeshStandardMaterial only for Bilik 1 PBR surfaces; ACESFilmicToneMapping; sRGB output; NO shadow maps (blob-shadow sprites); RoomEnvironment PMREM at boot (`environmentIntensity` 0.5); fog 16–40 m |
| Architecture | `src/game/` engine layer (HotelEngine 2,198 lines, models, textures, floorPlan, rules, catalog, audio, types) + `src/components/` React UI layer (GameHUD, WindowsPC, MiniBlueprint, TitleOverlay, PauseModal, LabRoomView) |
| Main gameplay loop | money → buy furniture/paint/repairs at PC → box spawns in Tempat kotak → carry box → place/repair/paint in room → clean mess → photograph room → submit audit → set price → guest books → check-in → 26 s stay → check-out → rating + revenue |
| Visual direction | "Warm boutique sketch": flat Lambert world, one PBR-polished showcase room (Bilik 1), warm cream/oak/stone/sage/brass palette (`labStandards.ts`), soft blob shadows, chunky rounded furniture, frosted-glass signage |
| Key architectural decisions | Static architecture merged into 2 draw calls; invisible generous raycast hit-proxies; pooled 20-particle InstancedMesh; pre-allocated scratch math in the hot loop; pixel-ratio cap 1.5 (1.0 on software GL); software-GL detection with throttled fenceSync loop; localStorage save `hotel_pengurus_save_v1` |

Zone map (world coords, z negative = north): Lobby x∈[-10,0] z∈[-3.6,12]; Laluan Atas (upper corridor) z∈[-6,-3.6]; rooms Bilik 1–4 z∈[-12,-6], Bilik 5–6 z∈[-3.6,2.2]; Tempat kotak x∈[0,5] z∈[2.2,7.6]; Bilik air Lobi x∈[5,10] z∈[2.2,5.5]; Stor x∈[5,10] z∈[5.5,7.6]; Laluan Bawah x∈[0,10] z∈[7.6,12]. Player radius 0.34, walk speed 4.15 m/s nominal.

---

## B. Audit Implementation Status

Source: the 26-page "Hotel3d Independent Quality Audit" (archived PDF/DOCX in the dev workspace; complete finding set transcribed here). Every finding below comes from the audit; statuses are assigned by inspecting the actual repository, not the conversation.

> Note on B1 evidence below: the B1 change was authored locally, verified, and pushed to `main` as commit **`2a46a09`** (canonical); the local dev clone is kept synced to `origin/main`.

### B.1 — Section B findings (Room 1 visual assessment)

#### B1 — Room 1 walls render olive-drab regardless of paint choice
- **Audit reference:** B1 (Section B, `[CRITICAL, visual]`); audit plan task #1.
- **Problem:** `MeshStandardMaterial` albedo = `color × map`. The wall material was created with `color: wallPaintHex` (HotelEngine.ts:630-635) and the Poly Haven `beige_wall_001_diff.jpg` (mean RGB ≈ 0.62/0.55/0.47, warm tan) was assigned as `map` (HotelEngine.ts:491-511), so pale sage `#dce8df` rendered as muddy olive `#887f68` and all paint options collapsed into nearly the same warm tan.
- **Current status:** `VERIFIED COMPLETE` — pushed to `main` as commit **`2a46a09`**.
- **Implementation evidence:**
  - `src/game/textures.ts`: new `neutralizeWallAlbedoInPlace()` converts the wall diffuse in place (Rec.709 luminance normalised to mean 1.0, sRGB space) inside `loadBilik1PBRTextures()` before it reaches any material; floor maps and the wall normal map are untouched. Predicted/rendered colours: sage → `#dbe7de` (was `#877e68`); krim → `#ece5d7`; biru → `#d8e4ec`; pudar → `#bebfb7`; plaster → `#b5b0a7`.
  - `tsc --noEmit` clean; `vite build` ok; `bun test src/game/rules.test.ts` 9/9 pass.
  - Live headless-Chromium run: BEFORE captures show olive walls, AFTER captures show pale sage from 4 viewpoints (north/west/south/east) with furniture and woodwork unchanged.
  - Paint matrix (all 5 wall colours that can appear, i.e. 3 purchasable paints + 2 degraded states, across all 6 rooms): each renders distinct and predictable; hue direction and luminance ordering match the swatches; all 5 survive full save→reload persistence.
  - Regression: spawn-view pixel diff BEFORE vs AFTER = 0.165/255 (lobby and other-room materials unaffected — structurally they never used the map).
- **Files affected:** `src/game/textures.ts` only (56 insertions).
- **Remaining work:** None within B1's scope — every B1 requirement (all paints distinct + predictable, persistence across save/reload, other-room materials unaffected, static checks, before/after evidence) is satisfied. **Not yet exercised end-to-end:** the physical carry→aim→E repaint interaction (`repaintWall` trigger path). B1 changed only texture loading — not the interaction path — and the exact `material.color` assignment `repaintWall` performs is exercised by the verified matrix; finishing a live E-on-wall pass is blocked only by the pre-existing map pinch (C-1) and can be done alongside it or via F-12. Deferred nicety: per-panel texture clones still exist (see E6).

#### B2 — Composition: "staged box", not hotel room (empty west wall, no windows anywhere, bare ceiling)
- **Audit reference:** B2 `[HIGH]`; audit plan task #12 (with B6).
- **Problem:** West wall is a 6 m unbroken plane with one 0.96×0.70 m painting; no window on any wall in the hotel; ceiling bare with one off-centre fixture (HotelEngine.ts:761).
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/models.ts` (new window/TV-console builders), `src/game/HotelEngine.ts` (wall elevation pass), `src/game/rules.ts` (prop placement).
- **Remaining work:** whole finding, per audit solution (elevation pass per wall; fake window = frame + emissive sky gradient + blind; chair-rail trim line).

#### B3 — Bilik 1 vs other rooms fidelity cliff (upgrade gated on `roomId === 'bilik_1'`)
- **Audit reference:** B3 `[HIGH]`; audit plan task #17.
- **Problem:** Upgraded furniture builders gated on room id (models.ts:629) instead of prop quality tier; 5/6 of the world reads as low-fidelity filler.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/models.ts` (merge `buildBilik1Prop` + generic builder into tiered builders), `src/game/types.ts` (tier field).
- **Remaining work:** re-key upgrade on quality/tier; extend RoundedBox treatment to sink/toilet/shower.

#### B4 — En-suite bathroom reads as white-box mock-up
- **Audit reference:** B4 `[MEDIUM]`.
- **Problem:** Bare-cylinder faucet, painted (untiled) wet-zone walls, gradient mirror without reflection, bathroom doorway has frame but no leaf, tile-raise lip at threshold.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/models.ts`, `src/game/HotelEngine.ts`, `src/game/textures.ts` (tile wainscot reuse).
- **Remaining work:** tile wainscot + cap strip; two-cylinder faucet; bathroom gate/curtain; fake mirror reflection decal.

#### B5 — Broken lights do not make rooms dark; flashlight nearly invisible
- **Audit reference:** B5 `[HIGH]`; audit plan task #9.
- **Problem:** Global rig lights every room identically; `dimTint 0x888f99` (HotelEngine.ts:1139-1155) is the only darkness signal; flashlight (intensity 9.5) barely visible; emissive fixtures contribute no light.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (`syncWorldFromState` per-room block, flashlight), `src/components/GameHUD.tsx` (vignette overlay).
- **Remaining work:** per-room material multiply ~0.22 + suppress emissive fixtures; flashlight intensity ~25, angle π/5, vignette overlay; see H4 in the audit.

#### B6 — Environmental storytelling: currently zero (no inhabitant, no history)
- **Audit reference:** B6 `[HIGH, opportunity]`; audit plan task #12 (with B2); see also G4.
- **Problem:** Object labels list only furniture; same painting canvas reused everywhere; no clock/TV/luggage/slippers/towels/keycard; towel set sold but invisible (C2).
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/models.ts`, `src/game/rules.ts`, `src/game/textures.ts` (second painting texture).
- **Remaining work:** 10-prop storytelling kit per audit (TV+console, wall clock, bath mat, towels, slippers, keycard+wallet, paper cups, second painting, curtain, worn-path decal).

#### B7 — Player-experience frictions in Room 1 (door leaf blocks entry sight-line; aim fragility; wall proxies steal prompts)
- **Audit reference:** B7 `[MEDIUM]`.
- **Problem:** (1) open Bilik 1 door leaf ends ~0.5 m from the entry path and fills the entry frame; (2) prompts require crosshair on invisible proxies ≤3.8 m — bed prompt only at pitch ≈ −0.5 (hit-box 0.85 m vs visual top 0.7 m, HotelEngine.ts:1205-1216); (3) wall liner panels compete with furniture proxies and occasionally steal the prompt.
- **Current status:** `NOT STARTED` (sub-item 3 pairs naturally with the door work in C-2, item 9 below).
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (prompt priority: props > walls at equal distance; proxy sizing), `src/game/floorPlan.ts` (door swing data), `src/game/models.ts`.
- **Remaining work:** all three sub-items.

### B.2 — Section C findings (critical game design)

#### C1 — Closed doors do not collide; the player walks through them
- **Audit reference:** C1 `[CRITICAL]`; audit plan task #2; **extended by this repo's door investigation — see C-2 below (DOOR-1 / DOOR-2).**
- **Problem:** `resolvePlayerCollision` (floorPlan.ts:275-318) tests only WALL_SEGMENTS + STATIC_OBSTACLES + dynamicObstacles; door leaves (HotelEngine.ts:860-915) are raycast targets only. Measured live in the audit: closed Bilik 1 door (settled 0.01 rad) walked straight through.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (leaf AABB → `dynamicObstacles` when |currentAngle| < ~0.5 rad), `src/game/floorPlan.ts` (door def helpers).
- **Remaining work:** ~40 lines per audit H2 + regression test (pairs with D7).

#### C2 — Five shop items sold for money but spawn an anonymous white box
- **Audit reference:** C2 `[CRITICAL]`; audit plan task #3.
- **Problem:** `bedsheet` (RM 60), `pillow_set`, `blanket`, `towel_set`, `wall_switch` (and `smoke_alarm` per C2 evidence, catalog.ts:196-226/334/452) have no case in `buildPropModel` → default white box (models.ts:1008-1017); quality points granted are invisible.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/models.ts` (visible modifiers: blanket colour/pillow count/towel stack/switch plate/smoke-alarm disc), `src/game/rules.ts` (bed-target placement rule for textiles).
- **Remaining work:** audit option (a) recommended (~1 day).

#### C3 — Guests do not exist in the world
- **Audit reference:** C3 `[HIGH]`; audit plan task #8; opportunity G1.
- **Problem:** Check-in/out is a 26 s timer (rules.ts:575); no entity layer; `messyBehavior` only feeds post-stay mess rolls (rules.ts:618-669).
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (guestsGroup, path walk along CUSTOMER_PATH_POINTS), `src/game/rules.ts` (spawn hooks).
- **Remaining work:** capsule+head guest, entrance→door walk, fade at door, reverse on check-out (~150-200 lines per audit H3).

#### C4 — Feedback for core verbs is auditory-only and generic (table A-1 references this as "C8")
- **Audit reference:** C4 `[HIGH]`; audit plan task #10.
- **Problem:** 11 oscillator one-shots shared by every verb; no ambience/music/room tone; no surface variation in footsteps (HotelEngine.ts:2057-2061).
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/audio.ts` (three ambience beds, layered placement thunk, clean loop), `src/game/HotelEngine.ts` (ambience wiring).
- **Remaining work:** ~1 day per audit.

#### C5 — No time pressure, no day cycle, no endgame
- **Audit reference:** C5 `[HIGH]`; audit plan task #13.
- **Problem:** `state.day` never increments; booking chance rewards permanent under-pricing (up to 98% interest); no expenses, fail state, or goal ladder.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/rules.ts` (day tick, upkeep, goals), `src/components/WindowsPC.tsx`/`GameHUD.tsx` (UI).
- **Remaining work:** ~2-3 days per audit (pairs with G5).

#### C6 — Inspection-camera loop has no teeth
- **Audit reference:** C6 `[MEDIUM]`; audit plan task #16.
- **Problem:** `submitRoomPhoto` accepts any photo for any room; lobby photo audited as Bilik 1 (HotelEngine.ts:432 fallback); pixels never evaluated — audit is computable without the camera.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/rules.ts` (`submitRoomPhoto` zone validation + grading), `src/game/HotelEngine.ts` (`capturePhoto`).
- **Remaining work:** zone-match rejection + A-C photo grade keyed to booking chance (~1 day).

#### C7 — Input grammar overloaded and partly undiscoverable
- **Audit reference:** C7 `[MEDIUM]`; audit plan task #18.
- **Problem:** E = open PC / door / pick / place / clean; Digit2 double-binds select+flashlight (HotelEngine.ts:1836-1841); rotate keys undiscoverable; no key map.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (input), `src/components/PauseModal.tsx` (key map page), `src/components/TitleOverlay.tsx` (footer data reuse).
- **Remaining work:** contextual verb split + key map (~0.5 day).

### B.3 — Section D findings (technical/performance)

#### D1 — 259 draw calls from ~120 visible objects; prop builders defeat batching
- **Audit reference:** D1 `[HIGH]`; audit plan task #14.
- **Problem:** Every furniture part is its own mesh+geometry+material (queen bed ≈13 meshes, counter ≈20); 22,882 triangles but 259 calls — CPU submit cost on target low-end hardware.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/models.ts` (shared unit geometries, per-material merge), `src/game/HotelEngine.ts` (instancing for repeated props).
- **Remaining work:** ~1.5 days per audit H5; regression-test furniture visually.

#### D2 — Software-GL fallback stalls outside its throttle assumptions
- **Audit reference:** D2 `[MEDIUM]`; audit plan task #19.
- **Problem:** `afterDraw` (HotelEngine.ts:1955-1977) gates frames on `fenceSync` + fixed 80 ms timer → ~12.5 FPS cap; in environments where the fence only signals on compositor activity, the game degrades to ~1 frame per user action.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a. (Related observation from B1 validation: see C-4.)
- **Files affected (planned):** `src/game/HotelEngine.ts` (replace fence+80 ms with rAF + accumulated-time stepping).
- **Remaining work:** ~30 lines; real-GPU behaviour unchanged.

#### D3 — `syncWorldFromState` rebuilds the world and leaks GPU objects
- **Audit reference:** D3 `[MEDIUM]`; audit plan task #15.
- **Problem:** Every state mutation destroys and rebuilds all prop/box/mess groups without `.dispose()`; 749 geometries observed growing; React/engine state duplicated and reconciled by full rebuild.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (split into `syncProps/syncBoxes/syncMess` diffing by id, explicit dispose).
- **Remaining work:** ~1 day per audit H6; test matrix of all mutation verbs.

#### D4 — Bilik 2's "broken" state has no legible signifiers
- **Audit reference:** D4 `[MEDIUM]`; audit plan task #11.
- **Problem:** Broken bed = tinted blanket slab hovering 6 cm; broken chair = rotated chair; mess = dark dodecahedron; dim-tint alone unreadable at doorway distances.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/models.ts` (silhouette changes: exposed frame, snapped leg, puddle decal, cracked frame, open AC panel).
- **Remaining work:** ~1 day of modelling.

#### D5 — Save system silently discards photos (12 kept → 4 saved)
- **Audit reference:** D5 `[MEDIUM]`; audit plan task #4.
- **Problem:** `capturePhoto` keeps 12 (HotelEngine.ts:448); `saveState` trims to 4 (App.tsx:34-45); quota errors swallowed silently.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/App.tsx` (persist 256 px thumbnails), `src/game/HotelEngine.ts` (thumbnail capture), toast on quota errors.
- **Remaining work:** ~0.5 day.

#### D6 — No WebGL context-loss recovery in HotelEngine
- **Audit reference:** D6 `[MEDIUM]`; audit plan task #20.
- **Problem:** LabRoomEngine handles `webglcontextlost/restored` (LabRoomEngine.ts:242-253); HotelEngine does not — context loss freezes the main game to a black canvas.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (mirror Lab handler + `material.needsUpdate` sweep).
- **Remaining work:** ~0.5 day.

#### D7 — The safety net is not wired in (no test script / runner)
- **Audit reference:** D7 `[LOW]`; audit plan task #5.
- **Problem:** `rules.test.ts` (node:test) has no npm script and no runner configured; can only be run by hand.
- **Current status:** `NOT STARTED` in the repo (tests were RUN manually during B1 verification via `bun test src/game/rules.test.ts` — 9/9 pass — but no script/CI wiring exists).
- **Implementation evidence:** manual run only.
- **Files affected (planned):** `package.json` (`"test": "bun test"` or `node --test` with tsx), CI workflow; add door-collision regression test once C1 lands.
- **Remaining work:** script + CI + regression test (~0.5 day).

### B.4 — Section E findings (waste)

#### E1 — Dead dependencies and a phantom AI capability
- **Audit reference:** E1 `[HIGH]`; audit plan task #6.
- **Problem:** `@google/genai`, `express`, `dotenv` imported nowhere; `clean` script deletes non-existent `server.js`; `metadata.json` declares `MAJOR_CAPABILITY_SERVER_SIDE_GEMINI_API`; `.env.example` requests `GEMINI_API_KEY`.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `package.json`, `metadata.json`, `.env.example`.
- **Remaining work:** removal (~10 min).

#### E2 — The flashlight subsystem earns its complexity, not its keep
- **Audit reference:** E2 `[MEDIUM]`; tied to B5 decision.
- **Problem:** SpotLight + inventory slot + double binding + HUD art for a barely-visible effect.
- **Current status:** `NOT STARTED` (decision pending: make B5's darkness real and keep it, or cut it — do not stay in between).
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts`, `src/components/GameHUD.tsx`.
- **Remaining work:** resolve together with B5.

#### E3 — The Windows-10 desktop shell is 738 lines of chrome for four functions
- **Audit reference:** E3 `[MEDIUM]`.
- **Problem:** Start menu/taskbar/window chrome around prices/photos/bookings/shop; every action ≥3 clicks deep; duplicates HUD info.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/components/WindowsPC.tsx` (persistent 4-tab sidebar; later: in-world reception monitor).
- **Remaining work:** ~low-medium.

#### E4 — Duplicated furniture pipelines (`buildBilik1Prop` vs generic builder)
- **Audit reference:** E4 `[MEDIUM]`; paired with B3.
- **Problem:** Bed/desk/chair/bedside/lamp/painting implemented twice with different quality and diverging dimensions (bed width 1.66 vs 1.62).
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/models.ts` (one parametrised builder per kind + tier argument; delete gate at models.ts:629).
- **Remaining work:** part of B3's day.

#### E5 — The green customer path is an artifact with no owner
- **Audit reference:** E5 `[LOW]`.
- **Problem:** Instanced dashed path on the lobby floor; no customer ever walks it (C3); reads as debug leftover.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (remove now; restore with C3 as staff/service path).
- **Remaining work:** trivial; sequence with C3.

#### E6 — Dead code and minor cruft
- **Audit reference:** E6 `[LOW]`.
- **Problem:** `triggerRotateHeld` (HotelEngine.ts:396-398) unused; per-panel wall texture clones (up to ~8 for one room); `lobbyFloorBump`, `bathTileBump`, `wallPlasterBump` generated but never assigned (canvas memory cost).
- **Current status:** `NOT STARTED`. (B1 deliberately did NOT remove the wall-map clones — keeping the change minimal; note `wallPlasterBump` confirmed still unassigned during B1 inspection.)
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts`, `src/game/textures.ts`.
- **Remaining work:** delete/wire as described in audit (~trivial).

### B.5 — Section F findings (not in the original brief)

#### F1 — Under-pricing is the dominant strategy and the game teaches it silently
- **Audit reference:** F1 `[MEDIUM]`.
- **Problem:** `calculateBookingChance` (rules.ts:451-474) adds up to +0.25 below 0.85× fair price; overpaying has no expectation penalty; live PC showed "Minat: 98%" at RM 120 vs fair 175.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/rules.ts` (expectation/rating coupling, budget-crowd tier).
- **Remaining work:** ~40 lines in the rating pipeline.

#### F2 — Restart destroys the save with no confirmation
- **Audit reference:** F2 `[MEDIUM]`; audit plan task #7.
- **Problem:** PauseModal restart calls `handleStartNew` (App.tsx:213-221) → immediate overwrite of the save slot.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/components/PauseModal.tsx` (two-step confirm), `src/App.tsx` (undo key).
- **Remaining work:** trivial.

#### F3 — Pointer-lock and pause fight each other
- **Audit reference:** F3 `[MEDIUM]`.
- **Problem:** Escape exits lock AND toggles pause (App.tsx:189-199); drag-look ×1.15 vs locked-look sensitivity mismatch (HotelEngine.ts:1874 vs 352).
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/App.tsx`, `src/game/HotelEngine.ts` (suppressed keyup pattern; unified sensitivity).
- **Remaining work:** ~low.

#### F4 — Title-screen flyover clips the world
- **Audit reference:** F4 `[LOW]`; audit plan task #21.
- **Problem:** Title camera orbit (HotelEngine.ts:2017-2026) grazes sign rods; fog-invisible background for half the orbit.
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** `src/game/HotelEngine.ts` (two keyframed dolly positions, height 1.7, aim down corridor).
- **Remaining work:** ~0.5 day.

#### F5 — Mixed-language register in the UI
- **Audit reference:** F5 `[LOW]`.
- **Problem:** Malay/English mixing inconsistent ('Booking OPEN/OFF', 'Check-in', 'Point Kualiti/Alasan', 'TEKAN E DI PC' vs 'Klik Open dahulu').
- **Current status:** `NOT STARTED`.
- **Implementation evidence:** n/a.
- **Files affected (planned):** one strings constants file; sweep all components.
- **Remaining work:** trivial.

### B.6 — Audit priority plan status (tables I-1/I-2/I-3)

| # | Task | Finding | Status after tracker creation |
| --- | --- | --- | --- |
| 1 | Neutralise wall texture, paint = tint only | B1 | `VERIFIED COMPLETE` (commit `2a46a09`) |
| 2 | Door leaves join collision when closed | C1 | `IMPLEMENTED — NOT VERIFIED (runtime)` — unit-tested + live blocked push observed; see G.2 |
| 3 | Model or remove the 5 invisible shop items | C2 | `IMPLEMENTED — NOT VERIFIED (runtime)` — all 5 now build real models; textiles apply onto beds; see G.5 |
| 4 | Photo trim mismatch + quota toast | D5 | `NOT STARTED` (C6 zone validation shipped instead this cycle; trim still open) |
| 5 | Test script + door-collision regression test | D7 | `VERIFIED COMPLETE` — `npm run test` wired (bun test), 15/15 pass incl. DOOR-1 + pinch regressions |
| 6 | Remove dead deps + phantom capability | E1 | `VERIFIED COMPLETE` — @google/genai, express, dotenv (+@types/express) removed; metadata capability cleared; .env.example rewritten |
| 7 | Restart confirmation in pause modal | F2 | `IMPLEMENTED` — two-step confirm in PauseModal |
| 8 | Guest entity walking check-in/out path | C3/G1 | `IMPLEMENTED — NOT VERIFIED (runtime)` — see G.6 |
| 9 | Room-local darkness + flashlight rework | B5/H4 | `NOT STARTED` (deferred — see G.9) |
| 10 | Ambience bed + verb-specific SFX | C4 | `IMPLEMENTED — NOT VERIFIED (runtime audio)` — see G.7 |
| 11 | Broken-state silhouettes | D4 | `IMPLEMENTED` — built into every redesigned builder; see G.3 |
| 12 | Fake windows + Room-1 storytelling kit | B2/B6 | `VERIFIED COMPLETE (visual)` — windows + kit render in live captures; see G.4 |
| 13 | Day cycle + utility upkeep + booking rebalance | C5/G5/F1 | `IMPLEMENTED` — advanceDay unit-tested; live day tick observed (RM 450→425→400); see G.8 |
| 14 | Prop draw-call reduction | D1/H5 | `NOT STARTED` |
| 15 | Diff-based sync + dispose | D3/H6 | `IMPLEMENTED` (cache approach) — all model geometry/materials cached module-level; see G.10 |
| 16 | Photo skill grading + zone validation | C6/G3 | `IMPLEMENTED (zone validation half)` — cross-room photo registration rejected + unit test; grading minigame still open |
| 17 | Un-gate Bilik-1 builders by quality tier | B3/E4 | `VERIFIED COMPLETE` — one parametrised builder per kind used by all rooms |
| 18 | Input grammar cleanup + key map | C7 | `NOT STARTED` |
| 19 | Software-GL rAF pacing | D2 | `IMPLEMENTED` — fence+80 ms loop replaced by shared rAF loop; see G.10 |
| 20 | WebGL context-loss recovery | D6 | `NOT STARTED` |
| 21 | Title flyover re-keyframed | F4 | `NOT STARTED` |

---

## C. Discovered Problems

Problems found during development that were **not** in the original audit. Each is recorded with evidence so it can be fixed independently.

### C-1 — CORE-LOOP BLOCKER: Tempat kotak / Bilik air / Stor are unreachable on foot
- **Severity:** HIGH (breaks the physical half of the core loop: bought boxes cannot be picked up by walking).
- **Discovered:** 2026-12-28, during B1 runtime validation (attempting the real purchase→pickup→paint walk).
- **Geometry:** `lobby_plant_2` collision box x∈[-1.35,-0.45] z∈[8.0,8.9] (`floorPlan.ts:107`) leaves a **0.34 m gap** to the `div_lobi_right` wall x∈[-0.11,0.11] (`floorPlan.ts:226`, gap to Laluan Bawah z∈[8.7,10.9]). The player radius is **0.34** (`resolvePlayerCollision` call, HotelEngine.ts:2052) → needs 0.68 m to pass. All right-wing access funnels through this single gap (south_kotak_stor door and div_kotak_east gap are reachable only from inside the wing).
- **Evidence (live):** player pinned in resolver equilibrium at (-0.45…-0.61, 7.66) — pushed east by the wall, west by the plant — across multiple pose reads; same stall reproduced twice. Walking east along z=7.3 stops at x=-0.45 (wall face); walking south along x=-0.63 stops at z=7.66 (plant face).
- **Files affected:** `src/game/floorPlan.ts` (STATIC_OBSTACLES: shrink/move `lobby_plant_2`, or widen the gap), `src/game/HotelEngine.ts` (plant mesh position must follow the obstacle).
- **Status:** `NOT STARTED`.
- **Note:** the audit's C3/G1 guest path and E5 path-owner idea both cross this pinch too — fixing it first is a prerequisite for believable guest walking.

### C-2 — Door investigation: leaves neither collide NOR fit the openings (user-requested deep dive)
This is the door improvement task. Collision and visual alignment are recorded as **separate issues** because fixing one does not fix the other. All numbers below were computed from the current code (`floorPlan.ts:146-163` DOORS, `floorPlan.ts:209-244` wall gaps, `HotelEngine.ts:860-915` door construction, `HotelEngine.ts:1979-1984` animation, `HotelEngine.ts:1639-1647` toggle) and apply to **all 9 hinged leaves** (Bilik 1–6, Tempat kotak, Bilik air Lobi, Stor); the entrance door is sealed glass with no leaf.

#### DOOR-1 — Collision: closed doors do not block the player (maps to audit C1)
- **Status:** `NOT STARTED`. **Severity:** CRITICAL.
- **Investigation point 8 (collision vs visible geometry):** doors have **no collision representation at all**. `resolvePlayerCollision` never sees them; door leaves are raycast targets only (`hitMesh` in `interactables`). Audit measured a live walk-through of a visually-shut Bilik 1 door (settled 0.01 rad).
- **Additional finding:** the interaction proxy is also wrong-sized for collision purposes — `BoxGeometry(width, 2.1, 0.22)` (HotelEngine.ts:890-897) equals the *opening* width (1.15), not the leaf (1.09), and rotates with the pivot; if it were reused as an obstacle it would block 0.10 m of doorway even when the door stands open against the wall. A dedicated leaf-shaped AABB must be derived from `DoorDef` + `currentAngle`.
- **Remaining work:** leaf AABB from DoorDef (orientation/hinge/width) added to `dynamicObstacles` when |currentAngle| < ~0.5 rad, removed as it opens (~40 lines, audit H2) + regression test (pairs with D7).

#### DOOR-2 — Visual alignment: leaves visibly do not fit openings or frames
- **Status:** `NOT STARTED`. **Severity:** MEDIUM-HIGH (every door, every room; visible in normal play and screenshots).
- **Investigation results, point by point:**
  1. **Leaf vs frame dimensions:** leaf width = `doorWidth − 0.06` (HotelEngine.ts:873) but the wall opening is `doorWidth + 0.05` for every h-door (wall gaps in `south_b1_4`, `south_laluan`, `south_kotak_stor`: Bilik 1-4/Stor 1.20 for a 1.15 door; kotak 1.30 for 1.25; Bilik 5/6 1.20 for 1.15) and `doorWidth + 0.05` for the v-door (`div_kotak_east` gap 1.10 for 1.05). Result: **0.11 m of total daylight around every closed leaf** (0.025 m hinge side + **0.085 m latch side**). Leaf height 2.10 vs opening height 2.15 → **0.05 m horizontal slit above every leaf** (transom beam starts at y=2.15 and does not cover it).
  2. **Hinge/pivot positioning:** pivot sits on the wall centreline (`pivot.position.set(hingeX, 0, hingeZ)`, z = wall centre) at the hinge-side opening edge; leaf local offset `±(width/2 − 0.03)` leaves the leaf flush with the opening edge on the hinge side only; the latch side floats 0.085 m short of the opening edge.
  3. **Alignment when closed:** leaf plane sits mid-wall (thickness 0.055 vs wall 0.22) → 0.0825 m of exposed jamb depth on each face with **no door stop/rebate**; from oblique angles you can see through the slot to the other side. targetAngle 0 is exactly aligned with the wall plane, so "closed" is visually plausible only from straight-on.
  4. **Visible leaf-to-frame gaps:** as computed above — 8.5 cm latch-side gap, 2.5 cm hinge-side gap, 5 cm top slit. All ten doorways share this pattern (universal because leaf/opening formulas are global).
  5. **Frame-to-wall gaps:** interior doorways have **no jamb/frame boxes at all** despite the comment "Doorway jambs + wooden hinged door" (HotelEngine.ts:866) — the transom beam (width+0.08) is the only dressing, and the wall-liner paint panels stop `0.04` beyond the door edge (`addPaintPanel` gaps, HotelEngine.ts:661-663), leaving a raw 4 cm reveal of wall-paint panel edge beside every opening. Only Bilik 1 gets decorative architraves (jambs 0.085 × 0.27 at dx ± (1.15/2+0.02), HotelEngine.ts:731-743); its jambs visually overlap the wall gap edges, which reads as intended — the other doorways read as unfinished holes.
  6. **Intersection/floating vs nearby geometry:** leaf does not intersect walls (it swings inside the 1.20 opening), but the open leaf tip lands at ≈(-6.77, -7.08) for Bilik 1 (hinge -6.925, angle π/2−0.14 ≈ 71.2°) — ~0.42 m west of the entry path and 0.72 m from the desk/chair cluster, i.e. it visually dominates the entry frame (audit Fig. C-1/B-4). No z-fighting detected, but the 0.055-thick leaf sandwiched in a 0.22 wall reads as "floating in a slot" from side angles.
  7. **Animation alignment:** `THREE.MathUtils.damp(currentAngle, targetAngle, 7.5, dt)` (HotelEngine.ts:1982) is smooth and settles at exactly 0 or ±(π/2−0.14); alignment itself is stable. BUT `swingDir` semantics put every room door leaf INTO the room toward furniture (Bilik 1-4 north into rooms, Bilik 5/6 south into rooms, kotak/stor north into their zones), and all doors `startOpen: true` — so players rarely see the closed alignment; toggling reveals the gaps above.
  8. **Collision vs visible geometry:** covered in DOOR-1 — no collision at all; proxy geometry (opening-sized) ≠ leaf geometry.
  9. **Swing direction/clearance believability:** swing into the room is architecturally defensible, but the leaf lands in front of Bilik 1's bed corner (the room's focal wall) and the handle sphere (r 0.038) floats 0.022 m off the leaf face on a bare stalk-less knob; the open angle 71.2° (not a full 90°) reads as "door stopped by something invisible" when it faces a wall. Bilik 5/6 swingDir −1 opens leaf toward room interiors where furniture sits at z≈-1.1 (aircond wall side) — clearance unverified in-engine.
- **Fix direction (single coherent pass, after or with DOOR-1):** leaf width `doorWidth − 0.02` per side fit (or keep leaf and narrow the wall gaps to `width + 0.005`); add a door stop rebate (two thin jamb boxes per doorway, reusing the Bilik 1 architrave builder for ALL doorways); raise leaf height to 2.13 or drop opening to 2.12 to kill the top slit; keep pivot on centreline but add a leaf-mounted stop face; verify hit proxy shrinks to leaf size (also fixes the B7 proxy-steal pattern); swing clearances checked against furniture rects in `rules.ts`.
- **Files affected:** `src/game/HotelEngine.ts` (leaf/frame/hit proxy), `src/game/floorPlan.ts` (gap widths), `src/game/models.ts` (shared architrave builder reuse).

### C-3 — Connectivity unit test gives false confidence (pad 0.16 vs player radius 0.34)
- **Severity:** MEDIUM (test quality; masks C-1).
- **Discovered:** 2026-12-28 during C-1 investigation.
- **Evidence:** `isPointReachable` (`floorPlan.ts:321-365`) blocks cells with `pad = 0.16` around walls/obstacles — the BFS therefore walks through gaps the real 0.68 m-wide player cannot fit (the 0.34 m plant2↔wall pinch). The test "spawn can reach Tempat kotak" passes while the on-foot route does not exist.
- **Files affected:** `src/game/floorPlan.ts` (pad should derive from player radius), `src/game/rules.test.ts` (assert pinch cells blocked).
- **Status:** `NOT STARTED`. Fix together with C-1 and re-run the suite.

### C-4 — Software-GL simulation rate is highly variable (automation/CI note)
- **Severity:** LOW for the game itself (real-GPU path unaffected); relevant to automated runtime verification.
- **Discovered:** 2026-12-28 during B1 validation. Effective walk speed measured between 0.08 m/s and 1.6 m/s in the same session (SwiftShader + fenceSync pacing, see audit D2); movement legs must be probe-corrected, never assumed.
- **Note:** audit D2's rAF-pacing fix will also stabilise automated runs. Until then, any runtime validation script must read pose feedback (minimap marker `g[transform*="rotate"]`, MiniBlueprint.tsx:27-29,148) and correct per leg.

### C-5 — Build emits a >500 kB chunk warning
- **Severity:** LOW. `vite build` warns the single JS chunk (944.8 kB / 255.8 kB gzip) exceeds 500 kB. Code-splitting the React PC UI or removing dead deps (E1) will shrink it. No action taken yet (pre-existing).

### C-6 — `bun install` rewrites `bun.lock` (lockfileVersion 2 → 1)
- **Severity:** LOW (tooling hygiene). Any local `bun install` downgrades the lockfile format. Do not commit `bun.lock` churn with feature work; restore with `git checkout bun.lock` if only the version format changed. (Caught and reverted during the B1 commit.)

---

## D. New Feature Backlog

Ideas are preserved even when out of audit scope. **Do not delete entries; update status instead.**
Priorities: `P0` = integrity/blocker, `P1` = high player-value, `P2` = craft/nice-to-have.

| ID | Idea / feature | Source | Priority | Status | Notes |
| --- | --- | --- | --- | --- | --- |
| F-01 | Guest entity walking the check-in/out path (capsule + path interpolation, no pathfinding) | Audit C3/G1 | P0-P1 | `NOT STARTED` | The single biggest experience change; requires C-1 pinch fix for believable walking |
| F-02 | Fake windows with emissive daylight on exterior walls; becomes day/night signal later | Audit G2/B2 | P1 | `NOT STARTED` | Zero lighting cost; pairs with B2 elevation pass |
| F-03 | Room-1 storytelling kit (10 props, existing builders) | Audit G4/B6 | P1 | `NOT STARTED` | TV builder already exists unused |
| F-04 | Real per-room darkness + flashlight rework + vignette | Audit B5/H4/E2 | P1 | `NOT STARTED` | Unlocks F-08 |
| F-05 | Economic drama: daily electricity/water/staff expenses, "first night in the red" | Audit G5/C5 | P1 | `NOT STARTED` | Gives the day loop a reason to exist |
| F-06 | A 'night inspection' power-outage event; flashlight becomes the star, mess glows faintly | Audit G6 | P2 | `NOT STARTED` | Two-hour event on top of F-04 + C5 |
| F-07 | Signature aesthetic: unify all rooms on Bilik-1 tier, lean into warm-boutique-sketch look | Audit G7/B3 | P1 | `NOT STARTED` | Photographs well in the inspection minigame |
| F-08 | Day/night cycle with window emissive as the signal, nightly revenue, upkeep | Audit C5 + G2 tie-in | P1 | `NOT STARTED` | Same work as audit plan #13 |
| F-09 | Photo skill grading (framing/lighting/honesty) with marketing bonus | Audit C6/G3 | P1 | `NOT STARTED` | Camera becomes a minigame |
| F-10 | In-world management surfaces (reception monitor = prices, door signs = booking toggle) | Audit E3 extension | P2 | `NOT STARTED` | Rewards the hotel fantasy; after E3 sidebar |
| F-11 | Paint swatch preview: shop shows the target room's current wall colour live next to each paint | Discovered during B1 | P2 | `NOT STARTED` | Small: reuse `wallPaintHex` + `PAINT_NAME_MAP`; strengthens the repaint verb B1 fixed |
| F-12 | Dev-only engine telemetry hook (`window.__hotel3d.debug` with pose/doors/state refs, stripped in prod builds) | Discovered during B1 validation | P2 | `NOT STARTED` | Makes runtime verification reproducible for agents/CI (see E.9); guarded by `import.meta.env.DEV` |
| F-13 | Catalog invariant tests (paint hexes distinct, prices/quality invariants, PAINT_NAME_MAP coverage) | Discovered during B1 | P2 | `NOT STARTED` | Extends D7 wiring; cheap |
| F-14 | Minimap shows door open/closed state | Discovered during door investigation | P2 | `NOT STARTED` | Trivial once DOOR-1 adds door state to a queryable place |
| F-15 | Second-floor / suite goal after rating milestones | Audit C5 note | P2 | `NOT STARTED` | Long-horizon retention; needs day loop first |

---

## E. Technical Decisions

Things a future task must know, respect, or deliberately change — **do not unnecessarily rewrite**:

1. **Static architecture merging** (`buildArchitecture` + `addBoxGeo` + `mergeGeometries`, 2 draw calls): keep. Any new static geometry must go through the same merged-path pattern, not individual meshes.
2. **Invisible hit-proxy interactables**: keep the pattern; note known issue B7/DOOR-2.9 (proxy size ≠ visual size for doors/beds) — fix proxies, do not abandon the pattern.
3. **Pooled 20-particle InstancedMesh** (`MAX_PARTICLES`), pre-allocated scratch vectors, pixel-ratio cap, blob shadows instead of shadow maps, `RoomEnvironment` PMREM once at boot, ACES tone mapping: keep — they are deliberate performance/style decisions.
4. **Wall paint pipeline (post-B1, commit `2a46a09`)**: `wallPaintHex` is the SOLE albedo tint; `beige_wall_001_diff` is neutralised at load in `neutralizeWallAlbedoInPlace()` (luminance-normalised, mean 1.0, sRGB); the wall normal map carries surface detail and must stay untouched. Do NOT reintroduce tinted wall albedo maps; if walls ever need richer albedo variation, use a detail/overlay material or decal, never a coloured diffuse under the paint tint.
5. **Software-GL strategy**: `isSoftwareGl` probe stays; only the *pacing* is slated to change (D2). Screenshots in software GL are deterministic when idle (verified: 0.0 diff between idle frames).
6. **Save format**: `localStorage['hotel_pengurus_save_v1']`, schema in `types.ts` (`GameState`). Additive changes only; validate like `loadSavedState` does. Photos: in-memory 12, persisted 4 (D5 pending fix).
7. **State flow**: React owns state (`App.tsx`), engine receives `applyExternalState`; engine mutations call `syncWorldFromState` (rebuild pattern — D3 pending). Do not introduce a second state store.
8. **Input map** (current, pre-C7): WASD/arrows move; E interact/place/clean-hold; F pickup-move; X/Y(R)/Z rotate held; Space photo in slot 1; Digit2 select+flashlight double-bind (documented bug); M map; P/Esc pause; Shift+M mute. Changing any binding is C7 scope.
9. **Verification recipe that works in this sandbox** (proven during B1): `bun install`; `npm run lint` (tsc); `bun test src/game/rules.test.ts`; `bun run build`; runtime: `bun run dev` + `agent-browser` (headless Chromium), `?autostart=1` URL param skips the title; game state autosaves to the localStorage key above; player pose is readable from the minimap SVG marker (`g[transform*="rotate"]`, map toggles with KeyM); camera turns via synthetic touch-drag on the canvas (`yaw -= dx*0.0048*1.45`); movement keys must be probe-corrected (C-4). Screenshots land via `agent-browser screenshot`.
10. **Conventions**: Malaysian UI copy (F5 will centralise strings); CC0 textures only (Poly Haven) in `public/assets/textures/`; new canvas textures go through `finishTexture()` for consistent mip/aniso settings; commit style so far: `fix(scope): ...` / `docs: ...` on `main`.

---

## F. Current Development State

- **Latest completed task:** B1 — wall material & paint pipeline fix. `VERIFIED COMPLETE`, pushed to `main` as commit **`2a46a09`** (textures.ts only, +56 lines). Evidence summary in B.1; full verification method in E.9.
- **Current task:** creation of this tracker (this commit). The audit report PDF/DOCX is archived in the dev workspace; it can be committed under `docs/audit/` once binary pushes are possible.
- **Awaiting user decision:** none for B1 (verified); the audit plan proposes C1 (door collision) as the next P0 task — **also now covered by the deeper door investigation C-2 (DOOR-1/DOOR-2), which the user explicitly asked to document before starting.**
- **Remaining issues (summary):** 31 audit findings open (all except B1) + discovered problems C-1 (core-loop reachability pinch — HIGH) and C-2 door visual-fit gaps (MEDIUM-HIGH) + C-3 test false confidence. Nothing in the audit's P0 list is started except its task #1.
- **Current test status:** `tsc --noEmit` clean; `bun test src/game/rules.test.ts` → 9/9 pass (manual run; no test script wired — D7 open); `vite build` succeeds with a pre-existing chunk-size warning (C-5); runtime visual verification performed in headless Chromium with before/after captures (method in E.9).
- **Recommended next task:** with user approval — **C1/DOOR-1 (door collision)**, executed together with a DOOR-2 minimal visual-fit pass if desired, followed by wiring the test script (D7) and a door regression test. If a smaller task is preferred first: D5 (photo trim) or F2 (restart confirm) are half-hour fixes per the audit.

---

## G. Quality Upgrade Development Cycle (2026-12-28, this commit)

Broad single-cycle upgrade per the Senior Game Director brief. Statuses below are honest:
`VERIFIED` items have evidence in this repo/runtime; `IMPLEMENTED — NOT VERIFIED (runtime)`
means the code ships with unit tests / build green but the live in-game pass was not completed
in this cycle (headless software-GL navigation was the bottleneck — see G.11).

### G.1 — Room 1 & world model redesign (audit B3/B4/E4, D4 partially)
- **Status:** `IMPLEMENTED` — static checks green, live renders confirmed by captures
  (`download/upgrade_evidence/02–05_*.png`: TV console + wall clock wall, bed with sage duvet/
  cream runner/pillows + window wall, bathroom view, west wall view).
- `src/game/models.ts` fully rewritten (~1,470 lines): ONE parametrised constructed builder per
  prop kind, used by every room (the `roomId === 'bilik_1'` quality gate is gone). Bilik 1 still
  renders PBR materials, other rooms Lambert.
- Bed: turned legs (lathe), side rails, batten headboard with upholstered pad, footboard bench,
  slat deck, mattress + fold-back, duvet with side/foot drapes, foot runner, pillows + fresh-linen
  accent cushion. Desk: apron, modesty panel, 2-drawer pedestal with brass bar pulls.
  Chair: pad, curved back with slats, stretchers. Bedside: drawer + open niche + cup pull.
  Sink: oak vanity + stone counter + undermount basin + L-spout mixer + levers.
  Toilet: lathe bowl, seat torus, tank + lid + push button. Shower: tray + drain + riser/arm/head +
  valve + framed sliding glass. Wardrobe/Shelf/Fridge/Microwave/Kettle/PC/Laptop/Router/Safe/Fan/
  Aircond/CeilingLight all re-detailed (ceiling rose, dangling broken fixture, AC louvers).
- **Broken states (D4)** built into builders: snapped leg lying beside bed, mattress slid off with
  exposed slats, fallen pillow, drawer pulled out, detached chair leg, leaning tank lid + upright
  seat, shattered shower glass with floor shards + drooped head, grime decals, ajar doors.
- **New prop kinds:** `tv_unit` (console + TV), `wall_clock`, `bath_mat`, `towel_stack`, `slippers`
  (+ `wall_switch`, `smoke_alarm` models for the previously invisible shop items).
- **Files:** `src/game/models.ts`, `src/game/types.ts` (kinds + `freshLinen`), `src/game/textures.ts`
  (paintingAbstract, tvScreen, clockFace, windowSky).

### G.2 — Door system (C-2 DOOR-1 + DOOR-2, all 9 hinged doors)
- **Status:** collision `IMPLEMENTED` (unit-verified + live blocked push observed in run 1);
  visual fit `IMPLEMENTED` (renders confirmed in captures; numbers below are derived, not yet
  pixel-measured live).
- **DOOR-1 collision:** `computeDoorObstacle(def, angle)` in `floorPlan.ts` returns a leaf-shaped
  AABB when |angle| < 0.5 rad; engine feeds per-frame `doorObstacleScratch` into
  `resolvePlayerCollision(..., dynamicObstacles, doorObstacleScratch)`.
  Unit tests: closed leaf blocks + pushes player out; swung-open leaf returns null; leaf collider
  spans the leaf (≈1.21 m), not the opening, centred on the doorway.
  Live evidence: phase-1 run pressed against the closed Bilik-1 leaf — z pinned at −6.449 (exactly
  radius off the collider) with zero z progress while pushing (verify_log.txt).
- **DOOR-2 visual fit:** wall gaps now derived from `doorOpening(def)` = `width + 0.02` (was
  +0.05 → 8.5 cm latch-side daylight, now 4 cm total); leaf `width − 0.02` × `2.12` high
  (kills the 5 cm top slit), closed leaf symmetric in the opening; recessed field panels; lever
  handle + rosette on both faces; universal casing (jambs + head on BOTH wall faces) for all 9
  hinged doorways; bathroom doorways got transom beams + casings in ALL rooms (were full-height
  holes outside Bilik 1); hit proxy shrunk to leaf size (B7 proxy-steal fix).
- **Not completed this cycle:** a live E-press toggle → close → push → reopen sequence driven
  end-to-end by the automation (G.11); per-doorway furniture-clearance sweep is deferred to a
  later pass. Door toggle SFX wired (`doorOpen`/`doorClose`).

### G.3 — C-1 pinch + C-3 test honesty (core-loop blocker)
- `lobby_plant_2` obstacle moved west/shrunk (x −1.7..−1.0, gap to x=0 wall now 0.89 m > 0.68 m
  player diameter); plant mesh follows. `PLAYER_RADIUS` exported; `isPointReachable` pad now
  equals the real player radius (was 0.16) at 0.25 m cells. Regression tests assert the old
  dead-zone point (−0.5, 9.8) and the crossing into Laluan Bawah are reachable.
- Nav.py recalibrated after the D2 pacing change (0.45 → measured 0.6–1.4 m/s variable).

### G.4 — Environment pass (B2/B6)
- 5 mullioned windows with emissive sky gradient + sheer curtains + floor light pools (Bilik 1–4
  north wall, Bilik 6 east wall; frames merged into static trim; AC units repositioned to clear
  them). Storytelling kit seeded in Bilik 1: TV unit + wall clock, second + third artworks,
  slippers, rug, smoke alarm, bath mat, towel stack on the vanity.
- New textures: `windowSky` (warm morning gradient + rooftops), `clockFace` (10:10),
  `paintingAbstract`, `tvScreen` (standby glow).

### G.5 — Invisible shop items made real (C2)
- `bedsheet` / `pillow_set` / `blanket`: E-applied onto a working bed → bed resets to
  freshLinen (visual dressing + qualityPoints added); with no bed they place as visible folded
  textile props. `towel_set` → stocks a towel stack beside the sink. `wall_switch` → installs a
  switch plate beside the room door. `smoke_alarm` → mounts a ceiling alarm. All five kinds now
  have real models (no anonymous white box).
- **Not live-verified:** install interactions exercised by unit tests only at the rules level
  (quality flow), not clicked through in-engine.

### G.6 — Guest entities (C3/F-01)
- Implemented in `HotelEngine.ts`: `buildGuest` (capsule body, hair cap, scarf, arms, blob shadow),
  fixed waypoint paths entrance→lobby→archway→door→room-idle (and reverse), walk-in on check-in
  transitions detected via `detectGuestTransitions()` (React-driven) and engine-side checkout,
  walk-out on check-out (converts an in-walking guest), idle bob + facing. Dev telemetry exposes
  `guestCount()/guests()` for verification.
- **Status:** `IMPLEMENTED — NOT VERIFIED (runtime)`: the PC check-in click-through was not
  completed headlessly (snapshot ref for the Check-in button not matched before cutoff). No unit
  test covers the engine-side guest layer (it is render/loop code).

### G.7 — Audio (C4)
- `setAmbience(zone)` filtered-noise room-tone bed (lobby/corridor/room crossfade), verb SFX:
  doorOpen/doorClose, paintSpray (noise burst), install, cash. Wired: zone changes each frame,
  door toggle, repaint, installs, day tick.

### G.8 — Day cycle + economy (C5/F1)
- `advanceDay(state)`: day++, upkeep RM 10 (bulb) + RM 15 (AC) per operational room, floor 0;
  engine ticks every 90 s of play with a toast + cash SFX. Booking curve rebalanced
  (under-pricing bonus 0.25 → 0.15, over-pricing penalties up). Unit tests: upkeep math,
  curve invariants. **Live observed:** two day ticks fired during verification (RM 450 → 425 → 400).

### G.9 — Photo integrity (C6 half)
- `submitRoomPhoto` rejects photos whose `capturedInRoomId` ≠ target room (lobby photo can no
  longer be registered as Bilik 1); WindowsPC already surfaces the rejection. Unit-tested.
- Deferred: photo skill grading (G3 half), D5 photo trim/quota toast.

### G.10 — Technical hygiene (D2, D3-approach, E1, D7, F2, F-12)
- **D2:** software-GL fence+80 ms pacing loop deleted; both render paths share the rAF + 60 FPS
  cap loop. (Side effect: nav automation recalibrated; real-GPU behaviour unchanged.)
- **D3 (leak):** rebuild-allocation eliminated by design — every model geometry + material comes
  from module-level caches (`geoCache`/`matCache`), invisible hit proxies + mess decals + blob
  shadows share cached materials; `disposeSharedModelAssets()` on engine teardown. Rebuilds now
  allocate ~0 GPU objects (the audit's 749-geometry growth pattern cannot recur).
- **E1:** dead deps removed from package.json (`@google/genai`, `express`, `dotenv`,
  `@types/express`), `clean` script fixed, metadata phantom capability cleared, `.env.example`
  rewritten. `bun.lock` re-synced.
- **D7:** `"test": "bun test src/game/rules.test.ts"` wired; suite grown 9 → 15 tests
  (door collision ×2, pinch, catalog invariants, advanceDay, photo zone rejection). **15/15 pass.**
- **F2:** pause-modal restart now requires an explicit confirm step.
- **F-12 (new, P2 from backlog):** `window.__hotel3d` dev telemetry (doors/pose/room/guests/props),
  `import.meta.env.DEV`-gated, stripped from prod. This is what made the honest door-state reads
  possible.

### G.11 — Verification summary & known gaps
- `tsc --noEmit` clean; `bun test` 15/15; `vite build` succeeds (pre-existing chunk-size warning).
- Live headless run (software GL): captures in `download/upgrade_evidence/` — spawn lobby,
  Room 1 from 4 angles (TV/clock wall, bed+window wall, bathroom, west wall), door corridor
  closed/open views; verify_log.txt has the full step log incl. the day-cycle money ticks and
  the phase-1 closed-leaf blocking trace.
- **Gaps (honest):** (1) the in-engine E-toggle door sequence + reopened-leaf screenshots were
  not completed — door *collision* has unit + phase-1 evidence, door *interaction* is exercised
  by the same code path as the verified prompt system but not end-to-end here; (2) guest walk-in
  not demonstrated live (G.6); (3) B5 room-darkness/flashlight rework deliberately deferred
  (large lighting-architecture change, pairs with E2 decision); (4) D1 draw-call reduction only
  partially served by material/geometry caching (per-mesh submit cost remains); (5) D5 photo
  trim, D6 context-loss recovery, F4 title flyover, F5 language sweep untouched.
- **Automation notes for the next agent:** use `window.__hotel3d` (dev builds only) instead of
  the minimap modal for pose/doors; KeyM opens a full-screen modal that pauses gameplay — never
  leave it open; touch-look drag is `yaw -= px * 0.00696` exactly; walk speed varies 0.6–1.4 m/s
  under SwiftShader, probe-correct every leg; an OPEN leaf's raycast proxy hangs at the swung
  position (~x −6.78 for Bilik 1), aim there to close it.

---

## H. Asset Overhaul, Developer Tooling & Performance Cycle (2026-12-28, second cycle)

### H.1 — In-game developer API `window.__hotel3d` (dev builds only)

Available whenever the game runs from `bun run dev` (Vite `import.meta.env.DEV`). Returns JSON-safe values; all state mutations go through the same paths the game itself uses (syncWorldFromState + onStateChange), so save/UI stay consistent.

| Call | Purpose |
| --- | --- |
| `pose()` / `teleport(x, z, yaw?, pitch?)` / `look(yaw, pitch?)` | Read/set player transform. **yaw 0 faces NORTH (-z)**, π faces south — this inverted assumption caused a false door-bug alarm (see H.5) |
| `noclip(true)` / `freeze(true)` | Bypass collision / zero movement input for stable inspection shots |
| `doors()` / `door(id, open)` | Read door states / drive a door (dev control, NOT the interaction path) |
| `room(rid)` / `rooms()` / `setRoom(rid, patch)` | Read or mutate room state (e.g. `{lightBroken:true}`) with world rebuild |
| `props(rid?)` / `spawnProp(kind, x, z, rotY?, {broken,dirty,label})` / `removeProp(id)` | Asset showroom: spawn any catalog kind at any coords, isolated |
| `stats()` | `renderer.info`: draw calls, triangles, GPU geometries/textures, programs |
| `inspect(nameOrTargetId)` | Per-object: world bbox, size, mesh/triangle counts, material list, userData |
| `sceneTree(maxDepth?)` | Serialised scene tree with per-object triangle counts |
| `prompt()` / `dbg()` | Current interaction prompt + engine debug snapshot (screenState/paused/interactables/camera) |
| `guests()` / `guestCount()` | Live guest entity states |

**Verified live this cycle:** PC prompt + door prompt fire with correct facing; door E-close → blocked push → E-reopen → walk-through (H.5); guest spawn on PC check-in and waypoint walking (H.5); day-cycle upkeep ticks.

### H.2 — Asset Inspector page (`inspector.html`)

Second Vite entry (`bun run dev` → http://localhost:3000/inspector.html; also built to dist). Renders the game's REAL builders (same `models.ts` code paths) in isolation.

- Orbit/zoom/pan; wireframe toggle; broken/dirty variants; grid toggle.
- Per-asset stats: triangles, vertices, meshes, live draw calls, bbox size (m), GPU memory, material list.
- View presets (front/rear/left/right/top/iso) and **"capture 6-pack"** → downloads 6 PNGs (`<asset>_<view>.png`) for documentation/regression comparison.
- Left list = 53 assets (all prop kinds + lobby statics + door-adjacent electricals + delivery boxes + guest).
- Headless API: `window.__inspector.stats() / load(id) / list() / capture(name)`.

**First finding it produced:** `bed_queen` was **28 meshes / 30 draw calls** → drove the consolidation work (H.3).

### H.3 — Per-material prop consolidation + world-space UV bake

`mergePropMeshes(group, cacheKey, uvScale)` in `models.ts`:
- Merges every builder output mesh **per material** into one mesh each (baked world transforms), cached by full variant signature (kind/broken/dirty/freshLinen/pbr) so rebuilds allocate zero GPU objects and zero CPU merge cost.
- While merging, textures get **baked world-space triplanar-dominant UVs** (1.6 texel-units/m) — texture scale is now constant across part sizes (no stretched grain on long planks vs short legs), which is what makes the new procedural maps usable.
- Applied to `buildPropModel` and the lobby statics; `disposeMergedPropCache()` frees everything on engine teardown.

Measured (inspector, same builder): bed_queen **28→8 meshes, 30→10 draw calls**; wardrobe 5 meshes; sofa 5 meshes/7 DC; armchair 3 meshes/5 DC. Full-scene steady state measured in-game: **149 draw calls / 60k triangles** (audit baseline was 259 calls; viewpoint differs, so treat as directional — the per-asset numbers are exact).

### H.4 — Procedural surface textures + lobby furniture rebuild

- `surfaceTextures()` in `models.ts`: three grayscale multiply-maps generated at runtime (no new deps): **wood grain** (wobbling streaks + fibre noise, 256²), **fabric weave** (crosshatch + cloth noise, 128²), **ceramic glaze** (soft mottling, 128²). Applied to the shared wood/fabric/ceramic material families — palette color stays dominant, surfaces gain scale-correct variation. No polka-dot/random-blob patterns (explicit audit ban respected).
- **Sofa rebuilt** with real constructed geometry: extruded backrest profile (recline + rounded top), extruded scroll arms, cushion set, accent pillows, turned legs — replaces the box assembly. **Armchair rebuilt** the same way. (First render exposed an un-centred extrusion — fixed by translating the sweep −depth/2 after the axis rotate; exactly the class of bug the inspector exists to catch.)

### H.5 — Verification evidence (this cycle)

- `tsc --noEmit` clean; `bun test` **15/15**; `vite build` OK (2 entries; pre-existing chunk-size warning only).
- Inspector: bed/wardrobe/sofa/armchair stats + captures (`scripts/inspector_*.png`).
- In-game (dev API, no keyboard navigation): lobby/room/bathroom/teleport captures in `download/upgrade_evidence2/` (20–27) — some early shots used the inverted yaw assumption; framing may be off but the content is post-merge.
- **Door system END-TO-END verified live** (closing last cycle's gap): correct facing (yaw 0) → prompt `Buka / Tutup Pintu Bilik 1` → E → telemetry `open:false, angle 1.43→0.15` → push W → **z pinned −5.500→−5.560 (blocked)** → E → `open:true` → walk-through → z −6.33 (inside). Captures 24/25/26.
- **Guest system verified live**: PC → Booking app → Check-in click → telemetry guest `phase 'in'` at entrance path → progressed (−3.60,−0.56)→(−2.86,−3.26) over 3 s ≈ 1.1 m/s. Captures 28/29.
- PC prompt verified live (`Buka PC` + sublabels).

### H.6 — Remaining problems / next priorities (exact)

1. **P1 — Door-blocked BFS cell check**: add a unit test asserting `isPointReachable` treats closed doors as blockers (needs a doors-aware BFS variant) — prevents a future regression that traps the player in a room.
2. **P1 — In-game same-viewpoint draw-call before/after**: capture `stats()` at 3 fixed camera presets on a pre-merge build (git stash H.3) for an exact full-scene Δ, closing the directional-only comparison in H.3.
3. **P2 — Plant foliage rebuild**: leaves are still dodecahedron blobs (weakest remaining asset per the inspector walk); rebuild with profiled leaf blades (flattened extruded shapes) on curved branches.
4. **P2 — Architectural profiles**: casing/skirting are plain boxes; an extruded stepped profile (one shared geometry) would lift every doorway and wall base.
5. **P2 — Bed duvet silhouette**: fold-back + runner are slab-based; a curved drape (extruded profile or lathe section) would read softer at gameplay distance.
6. **P3 — Window sill/curtain detail pass** and **P3 — broken-state deco review** via `spawnProp(kind, …, {broken:true})` gallery captures for every kind.
7. **P3 — `disposeSharedModelAssets` vs inspector double-visit**: engine teardown frees module caches; the inspector page holds its own bundle — fine in practice (separate documents), but document that both pages must not share one renderer.
8. Deferred from earlier cycles (unchanged): B5 room-local darkness/flashlight rework, D5 photo trim, D6 context-loss recovery, F4 title flyover, F5 language sweep, D1 full draw-call merge of static rooms.

**Automation warning (cost us ~30 min):** KeyM opens a FULL-SCREEN floor-plan modal and pauses gameplay — never leave it open; prefer `__hotel3d.pose()` (exact, no modal). Touch-look drag is exactly `yaw -= px * 0.00696`. SwiftShader walk speed varies 0.6–1.4 m/s — probe-correct or use `noclip`+`teleport` instead. An OPEN leaf's raycast proxy hangs at the swung position (~x −6.78 for Bilik 1); aim there to close it, or aim at the doorway centre when closed.
