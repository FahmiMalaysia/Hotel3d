import { chromium } from 'playwright';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const DIST_DIR = path.resolve('dist');
const OUT_DIR = path.resolve('visual-qa');
const SHOT_DIR = path.join(OUT_DIR, 'screenshots');
fs.mkdirSync(SHOT_DIR, { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.glb': 'model/gltf-binary',
};

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || '/').split('?')[0];
      const filePath = path.join(DIST_DIR, urlPath === '/' ? 'index.html' : urlPath);
      if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
        const ext = path.extname(filePath).toLowerCase();
        res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
        fs.createReadStream(filePath).pipe(res);
      } else {
        res.writeHead(404);
        res.end('Not found');
      }
    });
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolve({ server, port: addr.port });
    });
  });
}

const rawTargets = process.env.QA_TARGETS || 'guest_npc';
const targets = rawTargets.split(',').map((s) => s.trim()).filter(Boolean);
const rawViews = process.env.QA_VIEWS || 'wide,medium,close';
const views = rawViews.split(',').map((s) => s.trim()).filter(Boolean);
const READY_TIMEOUT_MS = Number(process.env.QA_TIMEOUT_MS || 45000);
// Optional: force one animation clip for every shot (?npcClip=walk|idle)
const forcedClip = (process.env.QA_NPC_CLIP || '').trim();
const npcMode = (process.env.QA_NPC_MODE || '').trim();
const npcWarp = (process.env.QA_NPC_WARP || '').trim();
const MIN_PNG_BYTES = 5000;

const { server, port } = await startServer();
const baseUrl = `http://127.0.0.1:${port}`;
const browser = await chromium.launch({
  headless: true,
  args: [
    '--use-gl=angle',
    '--use-angle=swiftshader',
    '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist',
    '--no-sandbox',
  ],
});

/** Read the live Myth NPC animation telemetry published by the engine. */
const sampleNpc = (page) => page.evaluate(() => window.__HOTEL3D_QA__?.npc ?? null);

/**
 * Wait until the engine has rendered a few more simulation frames and only
 * then sample. The first QA snapshot can be published from the GLB load
 * callback (before any simulated frame), which would make an animation check
 * compare against an untouched mixer.
 */
async function settledNpc(page, extraFrames = 3) {
  for (let i = 0; i < 2; i += 1) {
    const current = await sampleNpc(page);
    await page
      .waitForFunction(
        ([startFrame]) => {
          const q = window.__HOTEL3D_QA__;
          return Boolean(q && q.npc && q.npc.debug && q.npc.debug.simFrames >= startFrame + 3);
        },
        [current?.debug?.simFrames ?? 0],
        { timeout: 25000 }
      )
      .catch(() => {});
  }
  return sampleNpc(page);
}

/**
 * Proves the NPC is really animating: the clip clock must advance, the skeleton
 * must move, and the expected clip must be the one playing.
 */
function checkNpcAnimation(before, after, expectedClip = null) {
  const fail = (reason) => ({ ok: false, reason });
  if (!before || !after) return fail('no NPC animation telemetry exposed');
  if (!before.present) return fail('NPC not instantiated in the scene');
  // The user's guest rigs ship Idle + Walk; greet/enter reuse those.
  const required = ['idle', 'walk'];
  const missing = required.filter((c) => !before.clipNames?.includes(c));
  if (missing.length) return fail(`missing animation clips: ${missing.join(',')}`);
  if (expectedClip && before.clip !== expectedClip) {
    return fail(`expected clip "${expectedClip}" but engine plays "${before.clip}"`);
  }
  const dt = after.clipTime - before.clipTime;
  const advanced = dt > 0.05 || dt < -0.05; // negative => the loop wrapped
  // compare in the NPC's local space so group movement can't fake a pass
  const b0 = before.boneLocal || before.bonePos;
  const b1 = after.boneLocal || after.bonePos;
  const travel = b0 && b1 ? Math.hypot(b1[0] - b0[0], b1[1] - b0[1], b1[2] - b0[2]) : 0;
  if (!advanced) return fail(`clip clock did not advance (${before.clipTime.toFixed(3)} -> ${after.clipTime.toFixed(3)})`);
  if (travel < 0.0008) return fail(`skeleton frozen (bone moved ${(travel * 1000).toFixed(2)} mm)`);
  return {
    ok: true,
    clip: before.clip,
    clips: before.clipNames,
    clipDelta: Number(dt.toFixed(3)),
    boneTravelMm: Number((travel * 1000).toFixed(2)),
    boneCount: before.boneCount,
    triangles: before.triangles,
    samples: [
      { t: before.clipTime, bone: before.bonePos },
      { t: after.clipTime, bone: after.bonePos },
    ],
  };
}

const report = {
  timestamp: new Date().toISOString(),
  requestedTargets: targets,
  requestedViews: views,
  status: 'passed',
  targets: {},
  errors: [],
};

try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  let currentErrors = [];

  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      const entry = { type: 'console', text: msg.text() };
      currentErrors.push(entry);
      report.errors.push(entry);
    }
  });
  page.on('pageerror', (err) => {
    const entry = { type: 'pageerror', text: String(err) };
    currentErrors.push(entry);
    report.errors.push(entry);
  });
  page.on('requestfailed', (req) => {
    const entry = { type: 'requestfailed', url: req.url(), reason: req.failure()?.errorText || 'failed' };
    currentErrors.push(entry);
    report.errors.push(entry);
  });
  page.on('response', (res) => {
    if (res.status() >= 400) {
      const entry = { type: 'http', status: res.status(), url: res.url() };
      currentErrors.push(entry);
      report.errors.push(entry);
    }
  });

  for (const target of targets) {
    report.targets[target] = { status: 'passed', views: {} };

    for (const view of views) {
      currentErrors = [];
      const filename = `${target}__${view}.png`;
      const outPath = path.join(SHOT_DIR, filename);
      const clipQuery =
        (forcedClip ? `&npcClip=${encodeURIComponent(forcedClip)}` : '') +
        (npcMode ? `&npcMode=${encodeURIComponent(npcMode)}` : '') +
        (npcWarp ? `&npcWarp=${encodeURIComponent(npcWarp)}` : '');
      const url = `${baseUrl}/?qa=1&target=${encodeURIComponent(target)}&view=${encodeURIComponent(view)}${clipQuery}`;

      let viewResult = {
        status: 'failed',
        requestedTarget: target,
        requestedView: view,
        url,
        screenshot: null,
        bytes: 0,
        qa: null,
        errors: [],
        failureReason: null,
      };

      try {
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: READY_TIMEOUT_MS });
        await page.waitForFunction(
          () => Boolean(window.__HOTEL3D_QA__ && window.__HOTEL3D_QA__.ready === true),
          { timeout: READY_TIMEOUT_MS }
        );
        // Allow one extra animation frame after ready signal before snapping
        await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));

        const qa = await page.evaluate(() => window.__HOTEL3D_QA__);
        const hasCanvas = await page.evaluate(() => Boolean(document.querySelector('canvas')));

        viewResult.qa = qa;
        viewResult.errors = [...currentErrors];

        if (!hasCanvas) {
          viewResult.failureReason = 'WebGL canvas element not found';
        } else if (!qa || qa.status !== 'passed') {
          viewResult.failureReason = qa?.error || `QA state status=${qa?.status}`;
        } else if (qa.target !== target) {
          viewResult.failureReason = `Target mismatch: expected=${target} actual=${qa.target}`;
        } else if (qa.view !== view) {
          viewResult.failureReason = `View mismatch: expected=${view} actual=${qa.view}`;
        } else if (!qa.targetFound || !qa.targetApplied) {
          viewResult.failureReason = `Target not resolved or camera not applied`;
        } else {
          if (target === 'guest_npc') {
            const before = await settledNpc(page);
            await page.waitForTimeout(400);
            const after = await settledNpc(page);
            const anim = checkNpcAnimation(before, after);
            viewResult.anim = anim;
            if (!anim.ok) viewResult.failureReason = `Animation check failed: ${anim.reason}`;
          }
          if (!viewResult.failureReason) {
            await page.screenshot({ path: outPath });
            const stats = fs.statSync(outPath);
            viewResult.screenshot = `screenshots/${filename}`;
            viewResult.bytes = stats.size;
            if (stats.size < MIN_PNG_BYTES) {
              viewResult.failureReason = `Screenshot too small (${stats.size} bytes) - likely blank`;
            } else {
              viewResult.status = 'passed';
            }
          }
        }
      } catch (err) {
        viewResult.failureReason = String(err);
        viewResult.errors = [...currentErrors];
      }

      if (viewResult.status !== 'passed') {
        report.targets[target].status = 'failed';
        report.status = 'failed';
      }
      report.targets[target].views[view] = viewResult;
      console.log(
        `[${viewResult.status.toUpperCase()}] ${target}__${view} -> ${viewResult.screenshot || viewResult.failureReason}`
      );
    }
  }

  // ---- Myth NPC clip strip: prove every animation clip plays in-engine ----
  if (targets.includes('guest_npc') && !forcedClip) {
    report.npcClips = { status: 'passed', clips: {} };
    for (const clipName of ['idle', 'walk', 'wave', 'enter']) {
      for (const view of ['medium']) {
        currentErrors = [];
        const filename = `guest_npc__clip_${clipName}__${view}.png`;
        const url = `${baseUrl}/?qa=1&target=guest_npc&view=${view}&npcClip=${clipName}`;
        const entry = { url, status: 'failed', screenshot: null, anim: null, failureReason: null };
        try {
          await page.goto(url, { waitUntil: 'domcontentloaded', timeout: READY_TIMEOUT_MS });
          await page.waitForFunction(
            () => Boolean(window.__HOTEL3D_QA__ && window.__HOTEL3D_QA__.ready === true),
            { timeout: READY_TIMEOUT_MS }
          );
          const before = await settledNpc(page);
          await page.waitForTimeout(400);
          const after = await settledNpc(page);
          entry.anim = checkNpcAnimation(before, after, clipName);
          if (entry.anim.ok) {
            await page.screenshot({ path: path.join(SHOT_DIR, filename) });
            entry.screenshot = `screenshots/${filename}`;
            entry.bytes = fs.statSync(path.join(SHOT_DIR, filename)).size;
            entry.status = 'passed';
          } else {
            entry.failureReason = entry.anim.reason;
          }
        } catch (err) {
          entry.failureReason = String(err);
        }
        if (entry.status !== 'passed') {
          report.npcClips.status = 'failed';
          report.status = 'failed';
        }
        report.npcClips.clips[`${clipName}__${view}`] = entry;
        console.log(
          `[${entry.status.toUpperCase()}] guest_npc clip ${clipName} (${view}) -> ${entry.screenshot || entry.failureReason}`
        );
      }
    }
  }
} finally {
  await browser.close();
  server.close();
}

const reportPath = path.join(OUT_DIR, 'visual-qa-report.json');
fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
console.log(`Visual QA report written to ${reportPath} (status=${report.status})`);
// This is a screenshot server: an imperfect target is data, not a job failure.
// Only a browser/launch crash should surface as an error (it throws above).

