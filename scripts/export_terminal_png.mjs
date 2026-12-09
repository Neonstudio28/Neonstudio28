import fs from 'fs';
import path from 'path';
import sharp from 'sharp';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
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

const rendered = await sharp(Buffer.from(svg)).png().toBuffer();
await sharp(rendered)
  .extract({ left: 8, top: 8, width: 884, height: 504 })
  .png({ compressionLevel: 9 })
  .toFile(outPath);

console.log(path.relative(ROOT, outPath), `${(fs.statSync(outPath).size / 1024).toFixed(1)}kb`);
