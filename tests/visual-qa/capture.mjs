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

const rawTargets = process.env.QA_TARGETS || 'human_character,sofa,counter_pc,shower,aircond';
const targets = rawTargets.split(',').map((s) => s.trim()).filter(Boolean);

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

const report = { timestamp: new Date().toISOString(), targets: {}, errors: [] };

try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  page.on('console', (msg) => {
    if (msg.type() === 'error') report.errors.push({ type: 'console', text: msg.text() });
  });
  page.on('pageerror', (err) => {
    report.errors.push({ type: 'pageerror', text: String(err) });
  });

  for (const target of targets) {
    const url = `${baseUrl}/?qa=1&target=${encodeURIComponent(target)}`;
    await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
    await page.waitForTimeout(3500);
    const outPath = path.join(SHOT_DIR, `${target}.png`);
    await page.screenshot({ path: outPath });
    report.targets[target] = { screenshot: `screenshots/${target}.png`, url };
    console.log(`Captured ${target} -> ${outPath}`);
  }
} finally {
  await browser.close();
  server.close();
}

fs.writeFileSync(path.join(OUT_DIR, 'visual-qa-report.json'), JSON.stringify(report, null, 2));
console.log('Visual QA complete:', JSON.stringify(report));
