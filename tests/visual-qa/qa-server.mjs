/**
 * Hotel3D Visual QA **server**.
 *
 * The old flow re-ran the whole workflow (checkout + install + playwright
 * download + build) for every single screenshot. This script turns the job into
 * a long-lived server instead:
 *
 *   1. the workflow installs dependencies + Playwright ONCE,
 *   2. this loop polls the branch for `tests/visual-qa/request.json`,
 *   3. when the request `id` changes it pulls that commit, rebuilds only if
 *      source/assets actually changed, renders the requested screenshots with
 *      the already-running browser, and force-pushes them to
 *      `visual-qa-results` together with `status.json`,
 *   4. it keeps running until the request says `{"action": "stop"}` or the
 *      runner's time limit is reached.
 *
 * Nothing in here decides pass/fail for the product: it captures evidence.
 */

import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const WORKSPACE = process.cwd();
const REQUEST_PATH = 'tests/visual-qa/request.json';
const RESULTS_BRANCH = 'visual-qa-results';
const POLL_MS = Number(process.env.QA_POLL_MS || 6000);
const MAX_RUNTIME_MS = Number(process.env.QA_MAX_RUNTIME_MS || 5.2 * 60 * 60 * 1000);
const TOKEN = process.env.GH_TOKEN || process.env.GITHUB_TOKEN || '';
const REPO = process.env.GITHUB_REPOSITORY || '';
const BRANCH = process.env.QA_REF || process.env.GITHUB_REF_NAME || '';

const START = Date.now();
let lastRequestId = '';
let lastBuiltCommit = '';

const log = (...parts) => console.log(`[qa-server ${new Date().toISOString().slice(11, 19)}]`, ...parts);

function sh(cmd, opts = {}) {
  const out = execSync(cmd, { cwd: WORKSPACE, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], ...opts });
  // stdio:'inherit' returns null - never call .trim() on that
  return (out ?? '').toString().trim();
}

function shSafe(cmd) {
  try {
    return sh(cmd);
  } catch (err) {
    return '';
  }
}

const remoteUrl = () => `https://x-access-token:${TOKEN}@github.com/${REPO}.git`;

function fetchBranch() {
  shSafe(`git fetch --depth 1 origin +refs/heads/${BRANCH}:refs/remotes/origin/${BRANCH}`);
  return shSafe('git rev-parse FETCH_HEAD');
}

function readRequest(commit) {
  if (!commit) return null;
  const raw = shSafe(`git show ${commit}:${REQUEST_PATH}`);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function sourceChanged(fromCommit, toCommit) {
  if (!fromCommit) return true;
  const changed = shSafe(
    `git diff --name-only ${fromCommit} ${toCommit} -- src public package.json bun.lockb bun.lock index.html vite.config.ts vite.config.js tsconfig.json`
  );
  return changed.length > 0;
}

function publishResults(request, status, extra = {}) {
  const stage = '/tmp/qa-results';
  fs.rmSync(stage, { recursive: true, force: true });
  fs.mkdirSync(stage, { recursive: true });

  const srcDir = path.join(WORKSPACE, 'visual-qa');
  if (fs.existsSync(srcDir)) {
    fs.cpSync(srcDir, stage, { recursive: true });
  }
  const payload = {
    requestId: request?.id ?? null,
    action: request?.action ?? 'capture',
    status,
    branch: BRANCH,
    commit: shSafe('git rev-parse HEAD'),
    finishedAt: new Date().toISOString(),
    screenshotCount: fs.existsSync(path.join(stage, 'screenshots'))
      ? fs.readdirSync(path.join(stage, 'screenshots')).length
      : 0,
    ...extra,
  };
  fs.writeFileSync(path.join(stage, 'status.json'), JSON.stringify(payload, null, 2));

  const run = (cmd) => sh(cmd, { cwd: stage });
  run('git init -q');
  run('git config user.name "hotel3d-qa-server"');
  run('git config user.email "qa-server@users.noreply.github.com"');
  run(`git checkout -q -b ${RESULTS_BRANCH}`);
  run('git add -A');
  run(`git commit -q -m "QA results for request ${request?.id ?? 'n/a'} (${status})"`);
  run(`git push -f -q ${remoteUrl()} ${RESULTS_BRANCH}`);
  log(`published results for request ${request?.id} -> ${RESULTS_BRANCH} (status=${status})`);
}

function capture(request) {
  const env = {
    ...process.env,
    QA_TARGETS: (request.targets || ['guest_npc']).join(','),
    QA_VIEWS: (request.views || ['medium', 'close']).join(','),
    QA_NPC_CLIP: request.npcClip || '',
    QA_NPC_MODE: request.npcMode || '',
    QA_NPC_WARP: request.npcWarp === undefined || request.npcWarp === null ? '' : String(request.npcWarp),
    QA_TIMEOUT_MS: String(request.timeoutMs || 45000),
  };
  fs.rmSync(path.join(WORKSPACE, 'visual-qa'), { recursive: true, force: true });
  sh('node tests/visual-qa/capture.mjs', { env, stdio: 'inherit' });
}

log(`server starting | repo=${REPO} branch=${BRANCH} poll=${POLL_MS}ms`);
log(`bash: watch ${RESULTS_BRANCH}:status.json for {requestId, status}`);

while (Date.now() - START < MAX_RUNTIME_MS) {
  const commit = fetchBranch();
  const request = readRequest(commit);

  if (!request) {
    log(`no ${REQUEST_PATH} on ${BRANCH} yet, waiting...`);
    await new Promise((r) => setTimeout(r, POLL_MS));
    continue;
  }

  if (request.id === lastRequestId) {
    await new Promise((r) => setTimeout(r, POLL_MS));
    continue;
  }

  if (request.action === 'stop') {
    log(`stop requested by ${request.id} - shutting the server down`);
    publishResults(request, 'stopped');
    process.exit(0);
  }

  log(`request ${request.id}: targets=${request.targets} views=${request.views} clip=${request.npcClip ?? '-'}`);
  try {
    if (commit && commit !== shSafe('git rev-parse HEAD')) {
      shSafe('git reset --hard FETCH_HEAD');
      log(`checked out ${commit.slice(0, 7)}`);
    }
    if (sourceChanged(lastBuiltCommit, commit)) {
      log('source/assets changed -> installing + building');
      sh('npm install --legacy-peer-deps --no-audit --no-fund --silent');
      sh('npm run build', { stdio: 'inherit' });
      lastBuiltCommit = commit;
    } else {
      log('no source change -> reusing the previous build');
    }
    capture(request);
    publishResults(request, 'captured');
  } catch (err) {
    log('capture failed:', String(err).slice(0, 400));
    publishResults(request, 'error', { error: String(err).slice(0, 800) });
  }
  lastRequestId = request.id;
}

log('runtime budget reached - exiting so the scheduled run can take over');
process.exit(0);

// qa-server restart tick 20261229T015107Z
// retry tick 015948
