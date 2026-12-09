import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import url from 'node:url';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const svgPath = path.join(ROOT, 'assets', 'profile', 'hero-cherry-terminal.svg');
const outPath = path.join(ROOT, 'assets', 'profile', 'hero-cherry-terminal-window.webp');
const LOOP_SECONDS = 12;
const FPS = 6;
const FRAME_COUNT = LOOP_SECONDS * FPS;
const FRAME_MS = Math.round(1000 / FPS);
const PORT = 9333;

const chromePath = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function waitForDevtools() {
  for (let i = 0; i < 80; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${PORT}/json/version`);
      if (res.ok) return;
    } catch {}
    await wait(100);
  }
  throw new Error('Chrome DevTools endpoint did not start');
}

async function newTarget(targetUrl) {
  const endpoint = `http://127.0.0.1:${PORT}/json/new?${targetUrl}`;
  try {
    const res = await fetch(endpoint, { method: 'PUT' });
    if (res.ok) return res.json();
  } catch {}
  const res = await fetch(endpoint);
  if (!res.ok) throw new Error(`Could not create Chrome target: ${res.status}`);
  return res.json();
}

function connect(wsUrl) {
  const ws = new WebSocket(wsUrl);
  let nextId = 0;
  const pending = new Map();
  ws.addEventListener('message', (event) => {
    const message = JSON.parse(event.data);
    if (!message.id || !pending.has(message.id)) return;
    const { resolve, reject } = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) reject(new Error(message.error.message));
    else resolve(message.result);
  });
  return new Promise((resolve, reject) => {
    ws.addEventListener('open', () => {
      resolve({
        send(method, params = {}) {
          const id = ++nextId;
          ws.send(JSON.stringify({ id, method, params }));
          return new Promise((res, rej) => pending.set(id, { resolve: res, reject: rej }));
        },
        close() { ws.close(); },
      });
    }, { once: true });
    ws.addEventListener('error', reject, { once: true });
  });
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'hero-webp-'));
const framesDir = path.join(tmp, 'frames');
fs.mkdirSync(framesDir);
const chromeProfile = path.join(tmp, 'chrome-profile');
let chrome;

try {
  let svg = fs.readFileSync(svgPath, 'utf8');
  svg = svg.replace('<rect width="900" height="520" fill="#05070b"/>', '');
  const transparentSvg = path.join(tmp, 'hero-transparent.svg');
  fs.writeFileSync(transparentSvg, svg);

  chrome = spawn(chromePath, [
    '--headless',
    '--disable-gpu',
    `--remote-debugging-port=${PORT}`,
    '--remote-allow-origins=*',
    `--user-data-dir=${chromeProfile}`,
    'about:blank',
  ], { stdio: 'ignore' });

  await waitForDevtools();
  const target = await newTarget(url.pathToFileURL(transparentSvg).href);
  const cdp = await connect(target.webSocketDebuggerUrl);

  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 900, height: 520, deviceScaleFactor: 1, mobile: false });
  await cdp.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  await wait(500);

  for (let frame = 0; frame < FRAME_COUNT; frame++) {
    const time = (frame * LOOP_SECONDS) / FRAME_COUNT;
    await cdp.send('Runtime.evaluate', {
      expression: `(async () => {
        const svg = document.querySelector('svg');
        svg.pauseAnimations();
        svg.setCurrentTime(${time});
        await new Promise((resolve) => requestAnimationFrame(() => resolve()));
        return svg.getCurrentTime();
      })()`,
      awaitPromise: true,
      returnByValue: true,
    });
    const shot = await cdp.send('Page.captureScreenshot', {
      format: 'png',
      fromSurface: true,
      clip: { x: 8, y: 8, width: 884, height: 504, scale: 1 },
    });
    fs.writeFileSync(path.join(framesDir, `frame-${String(frame).padStart(3, '0')}.png`), Buffer.from(shot.data, 'base64'));
    if ((frame + 1) % 12 === 0) console.log(`captured ${frame + 1}/${FRAME_COUNT}`);
  }
  cdp.close();
} finally {
  if (chrome) chrome.kill('SIGTERM');
}

const result = spawnSync('python3', [
  path.join(HERE, 'encode_animated_webp.py'),
  framesDir,
  outPath,
  String(FRAME_COUNT),
  String(FRAME_MS),
], { stdio: 'inherit' });
if (result.status !== 0) process.exit(result.status ?? 1);

fs.rmSync(tmp, { recursive: true, force: true });
