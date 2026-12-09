import fs from 'fs';
import os from 'os';
import path from 'path';
import sharp from 'sharp';
import { spawnSync } from 'child_process';
import { fileURLToPath } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const svgPath = path.join(ROOT, 'assets', 'profile', 'hero-cherry-terminal.svg');
const webpPath = path.join(ROOT, 'assets', 'profile-src', 'cherry-garden-motion-base.webp');
const outPath = path.join(ROOT, 'assets', 'profile', 'hero-cherry-terminal-window.png');

let svg = fs.readFileSync(svgPath, 'utf8');
const outerBackground = '<rect width="900" height="520" fill="#05070b"/>';
if (!svg.includes(outerBackground)) throw new Error('terminal outer background not found');
svg = svg.replace(outerBackground, '');

const webp = fs.readFileSync(webpPath);
const webpData = `data:image/webp;base64,${webp.toString('base64')}`;
if (!svg.includes(webpData)) throw new Error('embedded motion base not found');
const pngArt = await sharp(webp).png().toBuffer();
svg = svg.replace(webpData, `data:image/png;base64,${pngArt.toString('base64')}`);

const openGroup = '<g opacity="1" shape-rendering="crispEdges">';
const closedGroup = '<g opacity="0" shape-rendering="crispEdges">';
if (!svg.includes(openGroup) || !svg.includes(closedGroup)) throw new Error('vector cat-eye groups not found');
const sentinel = '<g opacity="__closed__" shape-rendering="crispEdges">';
const closedSvg = svg
  .replace(closedGroup, sentinel)
  .replace(openGroup, closedGroup)
  .replace(sentinel, openGroup);

async function renderWindow(source) {
  const rendered = await sharp(Buffer.from(source)).png().toBuffer();
  return sharp(rendered)
    .extract({ left: 8, top: 8, width: 884, height: 504 })
    .png({ compressionLevel: 9 })
    .toBuffer();
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'terminal-apng-'));
try {
  const openTmp = path.join(tmp, 'open.png');
  const closedTmp = path.join(tmp, 'closed.png');
  fs.writeFileSync(openTmp, await renderWindow(svg));
  fs.writeFileSync(closedTmp, await renderWindow(closedSvg));

  const result = spawnSync('python3', [path.join(HERE, 'make_apng.py'), openTmp, closedTmp, outPath], { stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`make_apng.py exited with ${result.status}`);
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log(path.relative(ROOT, outPath), `${(fs.statSync(outPath).size / 1024).toFixed(1)}kb`);
