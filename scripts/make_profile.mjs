// Generates the profile README artwork as self-contained animated SVGs.
// GitHub cannot run README JavaScript, so motion is declarative CSS inside
// SVG files loaded through <img>. Display type is converted to vector paths
// with opentype.js, making the result independent of viewer-installed fonts.
//
//   cd scripts && npm install && npm run build

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import opentype from 'opentype.js';
import sharp from 'sharp';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(HERE, '..');
const OUT = path.join(ROOT, 'assets', 'profile');
const SRC = path.join(ROOT, 'assets', 'profile-src');
fs.mkdirSync(OUT, { recursive: true });

const loadFont = (pkg, file) => {
  const buf = fs.readFileSync(path.join(HERE, 'node_modules', '@fontsource', pkg, 'files', file));
  return opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
};
const SANS = loadFont('geist-sans', 'geist-sans-latin-500-normal.woff');
const BOLD = loadFont('geist-sans', 'geist-sans-latin-700-normal.woff');
const MONO = loadFont('geist-mono', 'geist-mono-latin-500-normal.woff');

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fontWidth = (font, s, size) => font.getAdvanceWidth(s, size);
function txt(font, s, x, y, size, fill, opts = {}) {
  const w = fontWidth(font, s, size);
  const xx = opts.anchor === 'end' ? x - w : opts.anchor === 'middle' ? x - w / 2 : x;
  const d = font.getPath(s, xx, y, size).toPathData(size > 24 ? 1 : 2);
  return `<path fill="${fill}" d="${d}"${opts.opacity ? ` opacity="${opts.opacity}"` : ''}/>`;
}
const sans = (s, x, y, size, fill, o) => txt(SANS, s, x, y, size, fill, o);
const bold = (s, x, y, size, fill, o) => txt(BOLD, s, x, y, size, fill, o);
const mono = (s, x, y, size, fill, o) => txt(MONO, s, x, y, size, fill, o);

async function raster(file, w, h, quality = 72) {
  const input = path.join(SRC, file);
  const data = await sharp(input)
    .resize(w, h, { fit: 'cover', position: 'center' })
    .webp({ quality, effort: 5 })
    .toBuffer();
  return `data:image/webp;base64,${data.toString('base64')}`;
}

async function rasterCat(file, w, h) {
  const input = path.join(SRC, file);
  const data = await sharp(input)
    .resize(w, h, { fit: 'fill', kernel: 'nearest' })
    .webp({ lossless: true, effort: 6 })
    .toBuffer();
  return `data:image/webp;base64,${data.toString('base64')}`;
}

function write(name, body) {
  fs.writeFileSync(path.join(OUT, name), body);
  console.log(`${name} ${(body.length / 1024).toFixed(1)}kb`);
}

const C = {
  bg: '#07090c',
  panel: '#0d1117',
  panel2: '#10161d',
  line: '#26313c',
  lineSoft: '#1b242e',
  ink: '#f2f0e9',
  soft: '#aab4bf',
  dim: '#66727f',
  orange: '#f29a52',
  orangeDeep: '#b86431',
  blue: '#82c7ff',
  mint: '#84e0bd',
  violet: '#aa8cff',
};

/* ---------------------------------------------------------------- hero */

function hero(catImg) {
  const W = 846, H = 380;
  const bootLine = (n, s, x, y, fill = C.soft) => `<g class="boot b${n}">${mono(s, x, y, 12, fill)}</g>`;
  const star = (x, y, r, cls = '') => `<circle cx="${x}" cy="${y}" r="${r}" fill="${C.blue}" opacity=".42" class="tw ${cls}"/>`;
  const flower = (x, y, scale = 1, rot = 0) => `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${scale})" shape-rendering="crispEdges">
    <rect x="-1" y="-6" width="2" height="4" fill="#f7aebf"/>
    <rect x="3" y="-3" width="4" height="2" fill="#ef8faa"/>
    <rect x="-7" y="-3" width="4" height="2" fill="#f4a0b6"/>
    <rect x="2" y="2" width="3" height="3" fill="#e982a1"/>
    <rect x="-5" y="2" width="3" height="3" fill="#f0a0b2"/>
    <rect x="-1" y="-1" width="2" height="2" fill="#ffe0e7"/>
  </g>`;
  const blossomSpots = [
    [92, 178, 1.2, -8], [108, 174, .9, 12], [126, 181, 1.1, 4], [151, 177, 1.25, -10],
    [171, 171, .95, 8], [195, 174, 1.15, -4], [221, 169, 1, 12], [251, 169, 1.2, -8],
    [281, 172, .95, 5], [309, 170, 1.1, -12], [333, 174, .9, 9],
    [103, 213, 1.05, 5], [132, 216, .9, -11], [164, 213, 1.2, 6], [196, 216, .95, -6],
    [225, 210, 1.15, 8], [255, 214, .9, -5], [286, 211, 1.05, 12],
  ];
  const blossoms = blossomSpots.map(([x, y, sc, rot]) => flower(x, y, sc, rot)).join('');
  const petalShape = (i) => {
    const fill = i % 4 === 0 ? '#ffd2dc' : i % 4 === 1 ? '#f5a3b8' : i % 4 === 2 ? '#ee8fac' : '#f8bfd0';
    return `<path d="M0-3C3-2 4 1 1 4C-2 3-3 0 0-3Z" fill="${fill}"/>`;
  };
  const petal = (i, front = false) => {
    const x = 72 + ((i * 43 + (front ? 19 : 0)) % 264);
    const y = 154 + ((i * 29) % 86);
    const dur = (7.2 + (i % 6) * 1.15).toFixed(2);
    const delay = (-((i * 1.37) % 8)).toFixed(2);
    const sway = ((i % 2 ? 18 : -16) + (i % 5) * 4).toFixed(0);
    return `<g transform="translate(${x} ${y})"><g class="petal" style="--dur:${dur}s;--delay:${delay}s;--sway:${sway}px">${petalShape(i)}</g></g>`;
  };
  const petalsBack = Array.from({ length: 18 }, (_, i) => petal(i)).join('');
  const petalsFront = Array.from({ length: 12 }, (_, i) => petal(i + 18, true)).join('');
  const groundPetals = [[112, 326, -20], [143, 335, 16], [190, 327, 42], [229, 337, -35], [306, 331, 24], [326, 341, -12]]
    .map(([x, y, r], i) => `<g transform="translate(${x} ${y}) rotate(${r}) scale(.82)">${petalShape(i + 9)}</g>`).join('');

  const body = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Neon Studio28 profile terminal with a small animated pixel cat beneath a huge cherry tree">
<title>Neon Studio28 — tools, worlds, and a cherry-tree cat</title>
<defs>
  <linearGradient id="sky" x1="0" x2="1" y1="0" y2="1">
    <stop offset="0" stop-color="#111a27"/><stop offset=".58" stop-color="#0b1118"/><stop offset="1" stop-color="#080b10"/>
  </linearGradient>
  <linearGradient id="trunk" x1="0" x2="1">
    <stop offset="0" stop-color="#160e0c"/><stop offset=".42" stop-color="#3a2119"/><stop offset=".74" stop-color="#5a3425"/><stop offset="1" stop-color="#241511"/>
  </linearGradient>
  <linearGradient id="accent" x1="0" x2="1">
    <stop offset="0" stop-color="${C.orange}"/><stop offset="1" stop-color="${C.blue}"/>
  </linearGradient>
  <clipPath id="term"><rect x="8" y="8" width="830" height="364" rx="18"/></clipPath>
  <clipPath id="scene"><rect x="25" y="141" width="318" height="208" rx="12"/></clipPath>
</defs>
<style>
  .boot{opacity:0;animation:appear .5s ease-out forwards}
  .b1{animation-delay:.15s}.b2{animation-delay:.55s}.b3{animation-delay:.95s}.b4{animation-delay:1.35s}
  @keyframes appear{from{opacity:0;transform:translateY(3px)}to{opacity:1;transform:none}}
  .panelin{opacity:0;animation:panelin .7s cubic-bezier(.2,.8,.2,1) 1.2s forwards}
  @keyframes panelin{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
  .catlive{animation:catbob 4.8s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 96%}
  @keyframes catbob{0%,100%{transform:scale(1) translateY(0)}50%{transform:scale(1.012,.99) translateY(.7px)}}
  .catblink{opacity:0;animation:eyeblink 5.8s infinite}
  @keyframes eyeblink{0%,88%,100%{opacity:0}90%,93%{opacity:1}}
  .petal{opacity:0;animation:fall var(--dur) linear var(--delay) infinite;transform-box:fill-box;transform-origin:center}
  @keyframes fall{0%{opacity:0;transform:translate(0,-48px) rotate(0deg)}9%{opacity:.92}78%{opacity:.82}100%{opacity:0;transform:translate(var(--sway),246px) rotate(342deg)}}
  .branchsway{animation:branchsway 7.5s ease-in-out infinite;transform-box:fill-box;transform-origin:7% 38%}
  @keyframes branchsway{0%,100%{transform:rotate(0deg)}50%{transform:rotate(.45deg) translateY(.6px)}}
  .cursor{animation:blink 1.1s steps(1) infinite}
  @keyframes blink{0%,52%{opacity:1}53%,100%{opacity:0}}
  .tw{animation:twinkle 3.7s ease-in-out infinite}.t2{animation-delay:1.1s}.t3{animation-delay:2.2s}
  @keyframes twinkle{0%,100%{opacity:.18}50%{opacity:.72}}
  .scan{animation:scan 7s linear infinite}
  @keyframes scan{0%{transform:translateY(-35px);opacity:0}12%{opacity:.12}55%{opacity:.08}100%{transform:translateY(285px);opacity:0}}
  .mist{animation:mist 9s ease-in-out infinite}
  @keyframes mist{0%,100%{transform:translateX(-8px);opacity:.18}50%{transform:translateX(10px);opacity:.31}}
  image{image-rendering:pixelated}
  @media (prefers-reduced-motion:reduce){*{animation:none!important}.boot,.panelin{opacity:1}.petal{opacity:.65}}
</style>
<rect width="${W}" height="${H}" fill="${C.bg}"/>
<g clip-path="url(#term)">
  <rect x="8" y="8" width="830" height="364" rx="18" fill="#090c10"/>
  <rect x="8" y="8" width="830" height="34" fill="#12161c"/>
  <circle cx="30" cy="25" r="5.5" fill="#ff665f"/><circle cx="49" cy="25" r="5.5" fill="#f7bd4f"/><circle cx="68" cy="25" r="5.5" fill="#43c465"/>
  ${mono('~/Neonstudio28 — blossom-aware build system', W / 2, 29, 12, C.dim, { anchor: 'middle' })}

  ${bootLine(1, '$ boot neon-profile --with-cherry-cat', 30, 68, C.mint)}
  ${bootLine(2, 'loading tools, worlds and a much smaller cat', 30, 86)}
  ${bootLine(3, 'tree: huge · trunk: visible · blossomfall: continuous', 30, 104, C.orange)}
  <g class="boot b4">${mono('ready', 30, 122, 12, C.ink)}</g>
  <rect class="cursor" x="74" y="113" width="8" height="14" fill="${C.orange}"/>

  <g class="panelin">
    <rect x="24" y="140" width="798" height="210" rx="13" fill="url(#sky)" stroke="${C.line}"/>
    <rect x="24" y="140" width="798" height="210" rx="13" fill="none" stroke="#ffffff" opacity=".03"/>
    <rect class="scan" x="25" y="140" width="796" height="1" fill="${C.blue}" opacity=".1"/>
    <path d="M344 164V326" stroke="${C.lineSoft}" stroke-width="1.3"/>

    <g clip-path="url(#scene)">
      <rect x="24" y="140" width="320" height="210" fill="url(#sky)"/>
      ${star(54, 166, 1.2)}${star(303, 158, 1.1, 't2')}${star(318, 206, .9, 't3')}${star(48, 312, 1, 't2')}${star(280, 322, .8)}
      <path class="mist" d="M28 278C78 269 127 279 176 272C232 264 284 273 344 265V291C282 298 231 288 178 296C123 304 75 292 28 300Z" fill="#8cc8ff" opacity=".16"/>
      <path d="M24 315C76 307 118 314 169 309C228 303 286 309 344 302V350H24Z" fill="#07100d"/>
      <path d="M24 321C78 316 126 321 176 316C237 310 289 316 344 309" fill="none" stroke="#18261d" stroke-width="3" opacity=".8"/>

      <!-- realistic-scale cherry tree: only the massive trunk crop and a few blossom-bearing branches enter the frame -->
      <path d="M24 140H99C88 169 91 207 82 245C73 283 79 319 61 350H24Z" fill="url(#trunk)"/>
      <path d="M24 313C47 309 65 319 91 350H24Z" fill="#1a100d" opacity=".92"/>
      <path d="M58 143C52 190 57 235 48 282C45 306 45 329 36 349M78 143C69 178 76 216 66 251C59 278 65 313 52 347" fill="none" stroke="#0d0807" stroke-width="4" stroke-linecap="round" opacity=".62"/>
      <path d="M88 148C80 181 84 215 75 247M43 159C49 199 41 242 45 286" fill="none" stroke="#7a4933" stroke-width="2" stroke-linecap="round" opacity=".52"/>
      <path d="M61 238C70 232 78 235 80 244C73 250 65 249 61 238Z" fill="#120a08" opacity=".7"/>
      <path d="M64 240C69 237 74 238 76 243" fill="none" stroke="#70422f" stroke-width="1.3" opacity=".7"/>

      <g class="branchsway">
        <path d="M57 184C96 176 132 187 176 177C224 166 273 163 344 171" fill="none" stroke="#2a1813" stroke-width="18" stroke-linecap="round"/>
        <path d="M58 183C98 177 133 185 176 176C224 167 273 164 344 171" fill="none" stroke="#5a3425" stroke-width="8" stroke-linecap="round" opacity=".72"/>
        <path d="M70 213C116 207 154 221 204 212C247 204 292 207 344 199" fill="none" stroke="#2a1813" stroke-width="13" stroke-linecap="round"/>
        <path d="M72 212C117 208 154 219 204 211C247 205 292 207 344 199" fill="none" stroke="#593323" stroke-width="5" stroke-linecap="round" opacity=".7"/>
        <path d="M143 181C151 169 160 162 176 157M236 168C244 158 255 153 269 151M186 213C196 203 207 198 222 195" fill="none" stroke="#321c15" stroke-width="6" stroke-linecap="round"/>
        <g opacity=".97">${blossoms}</g>
      </g>

      ${petalsBack}
      ${groundPetals}
      <ellipse cx="281" cy="324" rx="39" ry="7" fill="#020504" opacity=".62"/>
      <g transform="translate(246 232)">
        <g class="catlive">
          <image href="${catImg}" x="0" y="0" width="70" height="90"/>
          <g class="catblink" shape-rendering="crispEdges">
            <rect x="275" y="255" width="9" height="6" fill="#17191d" transform="translate(-246 -232)"/>
            <rect x="292" y="255" width="9" height="6" fill="#17191d" transform="translate(-246 -232)"/>
          </g>
        </g>
      </g>
      ${petalsFront}
      <g opacity=".38">${mono('cat.sit({ under: "cherry-tree" })', 45, 163, 11, C.dim)}</g>
    </g>

    <g transform="translate(376 0)">
      ${mono('PROFILE.md', 0, 166, 11, C.dim)}
      ${bold('NEON', 0, 203, 35, C.ink)}
      ${bold('STUDIO28', 0, 235, 31, C.orange)}
      ${sans('AI tools, game worlds and browser-native art.', 0, 265, 15, C.soft)}
      ${sans('Built with Rust, TypeScript, WebGPU, Python and cats.', 0, 287, 13, C.dim)}
      <rect x="0" y="306" width="410" height="1" fill="${C.lineSoft}"/>
      ${mono('rust', 0, 329, 11, C.mint)}
      ${mono('typescript', 48, 329, 11, C.blue)}
      ${mono('webgpu', 137, 329, 11, C.violet)}
      ${mono('blender', 205, 329, 11, C.orange)}
      ${mono('python', 275, 329, 11, C.mint)}
      ${mono('ascii', 337, 329, 11, C.ink)}
    </g>
  </g>
</g>
</svg>`;
  write('hero.svg', body);
}

/* ---------------------------------------------------------------- cards */

function frameOpen(w, h, label) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}">
<title>${esc(label)}</title>
<defs><clipPath id="c"><rect x="5" y="0" width="${w - 10}" height="${h - 4}" rx="14"/></clipPath></defs>
<style>@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>
<g clip-path="url(#c)"><rect x="5" y="0" width="${w - 10}" height="${h - 4}" fill="#0b0e12"/>`;
}
const frameClose = '</g></svg>';

function bottomInfo({ w, h, previewH, title, desc, meta, accent }) {
  const large = w > 300;
  const titleSize = large ? 23 : 16.5;
  const descSize = large ? 12.5 : 10.5;
  const yTitle = previewH + (large ? 33 : 29);
  const yDesc = previewH + (large ? 55 : 49);
  return `<rect x="5" y="${previewH}" width="${w - 10}" height="${h - previewH - 4}" fill="#0b0e12"/>
<rect x="5" y="${previewH}" width="${w - 10}" height="1" fill="${accent}" opacity=".55"/>
${bold(title, 18, yTitle, titleSize, C.ink)}
${mono(meta, w - 18, yTitle, large ? 10.5 : 9, accent, { anchor: 'end' })}
${sans(desc, 18, yDesc, descSize, C.soft)}`;
}

function palmTile(img, icon) {
  const w = 423, h = 192, p = 112;
  const s = `${frameOpen(w, h, 'Palm, a native macOS AI software studio')}
<image href="${img}" x="5" y="0" width="413" height="${p}" preserveAspectRatio="xMidYMid slice"/>
<rect x="5" y="0" width="413" height="${p}" fill="#000" opacity=".08"/>
<image href="${icon}" x="318" y="11" width="90" height="90" opacity=".96"/>
${bottomInfo({ w, h, previewH: p, title: 'Palm', desc: 'Native macOS AI software studio', meta: 'rust · macOS', accent: C.orange })}
${frameClose}`;
  write('tile-palm.svg', s);
}

function asciiTile(img) {
  const w = 423, h = 192, p = 112;
  const s = `${frameOpen(w, h, 'ASCII PFP Maker, photos converted into dense ASCII portraits')}
<rect x="5" y="0" width="413" height="${p}" fill="#050505"/>
<image href="${img}" x="5" y="0" width="413" height="${p}" preserveAspectRatio="xMidYMid slice"/>
<rect x="5" y="0" width="413" height="${p}" fill="#000" opacity=".08"/>
${bottomInfo({ w, h, previewH: p, title: 'ASCII PFP Maker', desc: 'Photos become dense terminal portraits', meta: 'python · PIL', accent: C.mint })}
${frameClose}`;
  write('tile-ascii.svg', s);
}

function macosTile(img) {
  const w = 211, h = 140, p = 76;
  const s = `${frameOpen(w, h, 'macOS 26 Tahoe Web OS, a browser based liquid glass desktop')}
<image href="${img}" x="5" y="0" width="201" height="${p}" preserveAspectRatio="xMidYMid slice"/>
${bottomInfo({ w, h, previewH: p, title: 'macOS 26 web', desc: 'Liquid glass in a browser', meta: 'js', accent: C.violet })}
${frameClose}`;
  write('tile-macos.svg', s);
}

function portfolioTile() {
  const w = 211, h = 140, p = 76;
  let lights = '';
  for (let i = 0; i < 26; i++) {
    const x = 14 + (i * 37) % 181;
    const y = 12 + (i * 19) % 34;
    const col = i % 5 === 0 ? C.orange : i % 3 === 0 ? C.blue : '#f7d58a';
    lights += `<rect x="${x}" y="${y}" width="2" height="2" fill="${col}" opacity="${0.3 + (i % 4) * 0.12}"/>`;
  }
  const s = `${frameOpen(w, h, 'Tokyo balcony portfolio, an interactive nighttime portfolio scene')}
<rect x="5" y="0" width="201" height="${p}" fill="#07111e"/>
${lights}
<path d="M5 51H206M5 62H206" stroke="#44566d" stroke-width="2"/>
<path d="M23 42V76M62 42V76M101 42V76M140 42V76M179 42V76" stroke="#2b3848" stroke-width="2"/>
<path d="M132 55C132 45 141 38 153 40C164 42 171 50 170 60C169 70 158 75 146 72C137 70 132 64 132 55Z" fill="#15100e"/>
<circle cx="163" cy="43" r="10" fill="#17110e"/>
<path d="M157 36l3-9l7 8m4 1l8-6l-1 11" stroke="#17110e" stroke-width="4" stroke-linejoin="round"/>
<path d="M132 61C119 59 112 51 116 43" fill="none" stroke="#17110e" stroke-width="6" stroke-linecap="round"/>
${bottomInfo({ w, h, previewH: p, title: 'Tokyo balcony', desc: 'Interactive portfolio scene', meta: 'webgl', accent: C.blue })}
${frameClose}`;
  write('tile-portfolio.svg', s);
}

function skillsTile() {
  const w = 211, h = 140, p = 76;
  const names = ['godot', 'unity', 'unreal', 'three.js'];
  const cards = names.map((n, i) => {
    const x = 18 + (i % 2) * 90, y = 13 + Math.floor(i / 2) * 27;
    return `<rect x="${x}" y="${y}" width="80" height="20" rx="5" fill="#121a23" stroke="#293647"/>
${mono(n, x + 8, y + 14, 8.6, i === 0 ? C.mint : i === 1 ? C.blue : i === 2 ? C.violet : C.orange)}`;
  }).join('');
  const s = `${frameOpen(w, h, 'Awesome gamedev agent skills, portable game development skills for coding agents')}
<rect x="5" y="0" width="201" height="${p}" fill="#081018"/>
<path d="M5 67C52 42 99 68 143 43C169 29 187 35 206 24V76H5Z" fill="#0c1b29"/>
${cards}
${bottomInfo({ w, h, previewH: p, title: 'agent skills', desc: '74 game-dev skills for agents', meta: 'oss', accent: C.mint })}
${frameClose}`;
  write('tile-agent-skills.svg', s);
}

function moreTile() {
  const w = 211, h = 140, p = 76;
  const s = `${frameOpen(w, h, 'More experiments on the Neonstudio28 repositories tab')}
<rect x="5" y="0" width="201" height="${p}" fill="#090d12"/>
<path d="M28 25h60M28 39h112M28 53h86" stroke="#29343f" stroke-width="5" stroke-linecap="round"/>
<path d="M151 20l24 24l-24 24" fill="none" stroke="${C.orange}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="34" cy="22" r="3" fill="${C.mint}"/><circle cx="34" cy="50" r="3" fill="${C.blue}"/>
${bottomInfo({ w, h, previewH: p, title: 'experiments', desc: 'Tools, scenes and prototypes', meta: 'github', accent: C.orange })}
${frameClose}`;
  write('tile-more.svg', s);
}

/* ---------------------------------------------------------------- run */

hero(await rasterCat('cherry-cat.png', 70, 90));
palmTile(
  await raster('palm-cold-boot.png', 826, 224, 74),
  await raster('palm-icon.png', 180, 180, 82),
);
asciiTile(await raster('ascii-portrait.png', 826, 224, 72));
macosTile(await raster('macos26.jpg', 402, 152, 74));
portfolioTile();
skillsTile();
moreTile();
