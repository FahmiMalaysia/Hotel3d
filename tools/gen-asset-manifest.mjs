#!/usr/bin/env node
/**
 * Regenerates `public/assets/manifest.json` from what is actually on disk.
 *
 * The runtime binary cache (src/game/assetCache.ts) trusts a blob only when its
 * SHA-256 matches this manifest. A stale manifest therefore keeps serving the
 * previous build's models — the reason a rebuilt chair or bed could still appear
 * old. `npm run build` now regenerates it first (`prebuild`), so it can never lag
 * behind the assets again.
 *
 * Usage: node tools/gen-asset-manifest.mjs [--check]
 */

import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { join, relative, sep } from 'node:path';

const ROOT = new URL('..', import.meta.url).pathname;
const ASSET_ROOT = join(ROOT, 'public', 'assets');
const MANIFEST = join(ASSET_ROOT, 'manifest.json');
const INCLUDE_DIRS = ['models', 'os-icons'];
const MIME_OVERRIDES = { '.glb': 'model/gltf-binary' };
const MIME_BY_EXT = {
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.json': 'application/json',
};

function walk(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    const st = statSync(full);
    if (st.isDirectory()) out.push(...walk(full));
    else if (st.isFile()) out.push(full);
  }
  return out;
}

function sha256(file) {
  return createHash('sha256').update(readFileSync(file)).digest('hex');
}

const assets = {};
let totalBytes = 0;
for (const sub of INCLUDE_DIRS) {
  let dir;
  try {
    dir = statSync(join(ASSET_ROOT, sub)) && join(ASSET_ROOT, sub);
  } catch {
    continue;
  }
  for (const file of walk(dir).sort()) {
    const rel = relative(ASSET_ROOT, file).split(sep).join('/');
    const ext = file.slice(file.lastIndexOf('.')).toLowerCase();
    const sizeBytes = statSync(file).size;
    totalBytes += sizeBytes;
    assets[rel] = {
      path: rel,
      url: `/assets/${rel}`,
      sizeBytes,
      sha256: sha256(file),
      mimeType: MIME_OVERRIDES[ext] ?? MIME_BY_EXT[ext] ?? 'application/octet-stream',
    };
  }
}

const manifest = {
  schemaVersion: 1,
  hashAlgorithm: 'sha256',
  assetCount: Object.keys(assets).length,
  totalBytes,
  assets,
};

const next = `${JSON.stringify(manifest, null, 2)}\n`;
const check = process.argv.includes('--check');

if (check) {
  const current = readFileSync(MANIFEST, 'utf8');
  if (current !== next) {
    console.error('public/assets/manifest.json is stale — run: npm run manifest');
    process.exit(1);
  }
  console.log(`asset manifest up to date (${manifest.assetCount} assets)`);
} else {
  writeFileSync(MANIFEST, next);
  console.log(`asset manifest written: ${manifest.assetCount} assets, ${(totalBytes / 1048576).toFixed(1)} MB`);
}
