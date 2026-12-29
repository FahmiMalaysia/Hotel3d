# Hotel3D Visual QA server

The old workflow reinstalled Node + Playwright and rebuilt the app for **every**
screenshot (~4 min per look). It now runs as a long-lived server instead.

| Step | How |
|------|-----|
| Start the server | push a change to `.github/workflows/hotel3d-visual-qa.yml` (or `qa-server.mjs` / `capture.mjs`) |
| Install | deps + Chromium are installed **once**; `~/.cache/ms-playwright` is cached across runs |
| Ask for screenshots | edit `tests/visual-qa/request.json` with a **new `id`** and push |
| Read the result | `git fetch origin visual-qa-results` → `status.json` + `screenshots/*.png` |
| Server behaviour | pulls the pushed commit, rebuilds only if `src/`, `public/` or build config changed, renders, force-pushes results to `visual-qa-results` |
| Stop it | request `{"id": "...", "action": "stop"}` |

`request.json` fields:

```jsonc
{
  "id": "req-0002",          // must change for every capture
  "action": "capture",       // or "stop"
  "targets": ["guest_npc"],   // any id from src/game/qaTargets.ts
  "views": ["wide", "medium", "close"],
  "npcClip": "",             // optional: idle | walk | wave | enter
  "timeoutMs": 45000
}
```

The server never fails the job for an imperfect screenshot — it reports
`status.json` (`captured` / `error`) and keeps serving.
