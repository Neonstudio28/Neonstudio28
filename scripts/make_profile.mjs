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

function hero() {
  const W = 846, H = 380;
  const bootLine = (n, s, x, y, fill = C.soft) => `<g class="boot b${n}">${mono(s, x, y, 12, fill)}</g>`;
  const star = (x, y, r, cls = '') => `<circle cx="${x}" cy="${y}" r="${r}" fill="${C.blue}" opacity=".42" class="tw ${cls}"/>`;

  const body = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Neon Studio28 profile terminal with a sideways sleeping cat">
<title>Neon Studio28 — tools, worlds, and a sideways sleeping cat</title>
<defs>
  <linearGradient id="sky" x1="0" x2="1" y1="0" y2="1">
    <stop offset="0" stop-color="#101824"/><stop offset=".58" stop-color="#0b1118"/><stop offset="1" stop-color="#080b10"/>
  </linearGradient>
  <linearGradient id="catfur" x1="0" x2="1" y1="0" y2="1">
    <stop offset="0" stop-color="#f0aa61"/><stop offset=".55" stop-color="#d88945"/><stop offset="1" stop-color="#a9572d"/>
  </linearGradient>
  <linearGradient id="accent" x1="0" x2="1">
    <stop offset="0" stop-color="${C.orange}"/><stop offset="1" stop-color="${C.blue}"/>
  </linearGradient>
  <clipPath id="term"><rect x="8" y="8" width="830" height="364" rx="18"/></clipPath>
</defs>
<style>
  .boot{opacity:0;animation:appear .5s ease-out forwards}
  .b1{animation-delay:.15s}.b2{animation-delay:.55s}.b3{animation-delay:.95s}.b4{animation-delay:1.35s}
  @keyframes appear{from{opacity:0;transform:translateY(3px)}to{opacity:1;transform:none}}
  .panelin{opacity:0;animation:panelin .7s cubic-bezier(.2,.8,.2,1) 1.2s forwards}
  @keyframes panelin{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
  .catbreathe{animation:breathe 4.8s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 82%}
  @keyframes breathe{0%,100%{transform:scale(1)}50%{transform:scale(1.012,.982) translateY(1px)}}
  .tailflick{animation:tail 6.4s ease-in-out infinite;transform-box:fill-box;transform-origin:82% 64%}
  @keyframes tail{0%,72%,100%{transform:rotate(0deg)}78%{transform:rotate(-4deg)}84%{transform:rotate(3deg)}90%{transform:rotate(0deg)}}
  .z{opacity:0;animation:zfloat 4.2s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
  .z2{animation-delay:1.35s}.z3{animation-delay:2.7s}
  @keyframes zfloat{0%{opacity:0;transform:translate(0,12px) scale(.72)}18%{opacity:.9}70%{opacity:.55}100%{opacity:0;transform:translate(18px,-28px) scale(1.16)}}
  .cursor{animation:blink 1.1s steps(1) infinite}
  @keyframes blink{0%,52%{opacity:1}53%,100%{opacity:0}}
  .tw{animation:twinkle 3.7s ease-in-out infinite}.t2{animation-delay:1.1s}.t3{animation-delay:2.2s}
  @keyframes twinkle{0%,100%{opacity:.18}50%{opacity:.72}}
  .scan{animation:scan 7s linear infinite}
  @keyframes scan{0%{transform:translateY(-35px);opacity:0}12%{opacity:.12}55%{opacity:.08}100%{transform:translateY(285px);opacity:0}}
  @media (prefers-reduced-motion:reduce){*{animation:none!important}.boot,.panelin{opacity:1}}
</style>
<rect width="${W}" height="${H}" fill="${C.bg}"/>
<g clip-path="url(#term)">
  <rect x="8" y="8" width="830" height="364" rx="18" fill="#090c10"/>
  <rect x="8" y="8" width="830" height="34" fill="#12161c"/>
  <circle cx="30" cy="25" r="5.5" fill="#ff665f"/><circle cx="49" cy="25" r="5.5" fill="#f7bd4f"/><circle cx="68" cy="25" r="5.5" fill="#43c465"/>
  ${mono('~/Neonstudio28 — nap-aware build system', W / 2, 29, 12, C.dim, { anchor: 'middle' })}

  ${bootLine(1, '$ boot neon-profile --with-cat', 30, 68, C.mint)}
  ${bootLine(2, 'loading tools, worlds and questionable sleep schedule', 30, 86)}
  ${bootLine(3, 'cat: detected · posture: sideways · status: asleep', 30, 104, C.orange)}
  <g class="boot b4">${mono('ready', 30, 122, 12, C.ink)}</g>
  <rect class="cursor" x="74" y="113" width="8" height="14" fill="${C.orange}"/>

  <g class="panelin">
    <rect x="24" y="140" width="798" height="210" rx="13" fill="url(#sky)" stroke="${C.line}"/>
    <rect x="24" y="140" width="798" height="210" rx="13" fill="none" stroke="#ffffff" opacity=".03"/>
    <rect class="scan" x="25" y="140" width="796" height="1" fill="${C.blue}" opacity=".1"/>
    <path d="M344 164V326" stroke="${C.lineSoft}" stroke-width="1.3"/>

    ${star(54, 166, 1.2)}${star(303, 158, 1.1, 't2')}${star(318, 206, .9, 't3')}${star(48, 312, 1, 't2')}${star(280, 322, .8)}
    <g opacity=".38">${mono('cat.sleep({ sideways: true })', 45, 163, 11, C.dim)}</g>

    <!-- sideways sleeping cat: curled tail left, long body middle, resting head right -->
    <g transform="translate(28 0) scale(.88 1)">
      <ellipse cx="190" cy="304" rx="122" ry="25" fill="#030507" opacity=".56"/>
      <rect x="69" y="267" width="242" height="54" rx="27" fill="#131a22" stroke="#2a3440"/>
      <path d="M83 292h214" stroke="#202a35" stroke-width="1" opacity=".8"/>

      <g class="tailflick">
        <path d="M119 261C82 253 65 224 82 199C96 178 130 181 137 205C143 225 126 241 108 233" fill="none" stroke="#a85e32" stroke-width="21" stroke-linecap="round"/>
        <path d="M119 260C91 253 78 229 91 209C102 193 124 197 127 213" fill="none" stroke="#e09551" stroke-width="9" stroke-linecap="round" opacity=".72"/>
      </g>

      <g class="catbreathe">
        <path d="M111 252C111 214 146 190 203 193C251 196 287 220 288 254C289 286 254 302 195 301C143 300 111 283 111 252Z" fill="url(#catfur)"/>
        <path d="M124 247C151 260 227 264 279 247C276 282 242 296 194 295C151 294 123 278 124 247Z" fill="#bd6e38" opacity=".28"/>
        <path d="M146 204C139 218 137 230 140 244M176 196C168 213 166 230 170 247M211 198C203 214 201 232 205 249" fill="none" stroke="#8f4d2b" stroke-width="5" stroke-linecap="round" opacity=".34"/>
        <path d="M126 276C139 285 161 290 184 291" fill="none" stroke="#f2b56f" stroke-width="4" stroke-linecap="round" opacity=".45"/>

        <path d="M250 217C252 192 273 177 298 183C322 189 335 209 331 234C327 259 305 273 279 267C257 262 247 242 250 217Z" fill="url(#catfur)"/>
        <path d="M265 190L270 162L289 184Z" fill="#d88945"/>
        <path d="M302 184L323 164L321 196Z" fill="#cf7d3e"/>
        <path d="M269 176L272 165L282 177Z" fill="#f0aa61" opacity=".7"/>
        <path d="M306 179L318 168L317 185Z" fill="#e29552" opacity=".65"/>
        <path d="M267 225C273 230 281 230 287 225M303 226C309 231 317 231 323 226" fill="none" stroke="#4c2b20" stroke-width="2.4" stroke-linecap="round"/>
        <path d="M292 238l5 4l-5 4l-5-4Z" fill="#5a2f25"/>
        <path d="M287 250C292 254 298 254 303 250" fill="none" stroke="#5a2f25" stroke-width="2" stroke-linecap="round"/>
        <path d="M252 240C237 238 225 239 214 243M253 248C239 249 228 252 218 257M326 242C339 240 350 241 360 245M325 250C338 251 348 254 357 259" fill="none" stroke="#e9b27a" stroke-width="1.5" stroke-linecap="round" opacity=".48"/>
        <rect x="254" y="267" width="36" height="15" rx="7.5" fill="#e49a56"/>
        <rect x="289" y="267" width="34" height="15" rx="7.5" fill="#d88848"/>
      </g>

      <g class="z z1">${bold('z', 293, 156, 19, C.blue)}</g>
      <g class="z z2">${bold('Z', 315, 147, 24, C.mint)}</g>
      <g class="z z3">${bold('Z', 337, 139, 29, C.orange)}</g>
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

/* ------------------------------------------------------- exact cherry scene */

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


function cherryTerminalHero() {
  const W = 900, H = 520;
  const artData = fs.readFileSync(path.join(SRC, 'cherry-garden-motion-base.webp')).toString('base64');
  const art = `data:image/webp;base64,${artData}`;
  const manifest = JSON.parse(fs.readFileSync(path.join(SRC, 'animation', 'manifest.json'), 'utf8'));
  const prompt = 'try "render a cat under cherry blossoms"';
  const cursorX = 82 + fontWidth(MONO, prompt, 13) + 10;
  const pink = '#e7a4a8';

  const sx = 470 / 1588, sy = 360 / 1216;
  const ax = (x) => 44 + x * sx;
  const ay = (y) => 80 + y * sy;
  const aw = (w) => w * sx;
  const ah = (h) => h * sy;
  const n = (v) => Number(v.toFixed(2));
  const png = (file) => `data:image/png;base64,${fs.readFileSync(path.join(SRC, 'animation', file)).toString('base64')}`;

  const lanternBox = [270, 590, 250, 200];
  const lanternAt = `x="${n(ax(lanternBox[0]))}" y="${n(ay(lanternBox[1]))}" width="${n(aw(lanternBox[2]))}" height="${n(ah(lanternBox[3]))}"`;
  const catBox = [930, 705, 70, 33];
  const catAt = `x="${n(ax(catBox[0]))}" y="${n(ay(catBox[1]))}" width="${n(aw(catBox[2]))}" height="${n(ah(catBox[3]))}"`;

  const movingPatch = (p, cfg) => {
    const x = n(ax(p.x)), y = n(ay(p.y)), w = n(aw(p.w)), h = n(ah(p.h));
    const cx = n(w * cfg.pivot[0]), cy = n(h * cfg.pivot[1]);
    const rotate = cfg.angles.map((a) => `${a} ${cx} ${cy}`).join(';');
    return `<g transform="translate(${x} ${y})"><g>
      <animateTransform attributeName="transform" type="translate" values="${cfg.translate}" keyTimes="${cfg.keyTimes}" dur="${cfg.dur}s" repeatCount="indefinite"/>
      <g>
        <animateTransform attributeName="transform" type="rotate" values="${rotate}" keyTimes="${cfg.keyTimes}" dur="${cfg.dur}s" repeatCount="indefinite"/>
        <image href="${png(p.file)}" x="0" y="0" width="${w}" height="${h}"/>
      </g>
    </g></g>`;
  };
  const windConfigs = {
    'wind-left': { translate: '0 0;1.3 .4;-.6 0;0 0', angles: [0, .8, -.35, 0], dur: 5.8, keyTimes: '0;.35;.7;1', pivot: [.35, .12] },
    'wind-right-top': { translate: '0 0;-1.5 .4;.7 0;0 0', angles: [0, -.9, .4, 0], dur: 6.4, keyTimes: '0;.38;.72;1', pivot: [.45, .08] },
    'wind-right-mid': { translate: '0 0;-1.6 .5;.7 0;0 0', angles: [0, -.8, .35, 0], dur: 5.2, keyTimes: '0;.34;.72;1', pivot: [.48, .12] },
  };
  const windLayers = manifest.wind.map((p) => movingPatch(p, windConfigs[p.className])).join('\n    ');
  const tailLayer = movingPatch(manifest.tail, { translate: '0 0;0 -.8;0 .5;0 0', angles: [0, -6, 4, 0], dur: 4.7, keyTimes: '0;.3;.64;1', pivot: [.91, .43] });

  const sr = (x, y, w, h, fill, extra = '') => `<rect x="${n(ax(x))}" y="${n(ay(y))}" width="${n(aw(w))}" height="${n(ah(h))}" fill="${fill}"${extra}/>`;
  const se = (cx, cy, rx, ry, fill, extra = '') => `<ellipse cx="${n(ax(cx))}" cy="${n(ay(cy))}" rx="${n(aw(rx))}" ry="${n(ah(ry))}" fill="${fill}"${extra}/>`;
  const spath = (points, stroke, width, extra = '') => `<path d="${points.map(([x, y], i) => `${i ? 'L' : 'M'}${n(ax(x))} ${n(ay(y))}`).join(' ')}" fill="none" stroke="${stroke}" stroke-width="${n(aw(width))}" stroke-linecap="round" stroke-linejoin="round"${extra}/>`;
  const blinkTimes = '0;.855;.86;.915;.92;1';
  const catEyes = `<g opacity="1" shape-rendering="crispEdges">
      <animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="${blinkTimes}" dur="5.8s" repeatCount="indefinite"/>
      ${se(946, 717.2, 9.5, 6.4, '#e8922f', ` stroke="#2c1a15" stroke-width="${n(aw(1.1))}"`)}
      ${se(946.2, 718.1, 7.1, 4.2, '#f0ad47', ' opacity=".72"')}
      ${sr(944.5, 712.6, 3.1, 9.2, '#080809')}
      ${sr(940.1, 713.3, 3.4, 2.8, '#fff7cf')}
      ${spath([[938, 713.2], [942, 711.4], [949, 711.5], [954, 713.6]], '#211b1b', 1.5)}
      ${se(986.4, 724.6, 11, 7.1, '#e8922f', ` stroke="#2c1a15" stroke-width="${n(aw(1.1))}"`)}
      ${se(986.7, 725.6, 8.3, 4.7, '#f0ad47', ' opacity=".72"')}
      ${sr(984.9, 719.1, 3.5, 10.7, '#080809')}
      ${sr(979.6, 719.3, 3.6, 3, '#fff7cf')}
      ${spath([[976, 719.2], [981, 716.8], [989, 717.1], [996, 719.7]], '#211b1b', 1.6)}
    </g>
    <g opacity="0" shape-rendering="crispEdges">
      <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="${blinkTimes}" dur="5.8s" repeatCount="indefinite"/>
      ${spath([[938, 717.8], [942, 719.2], [949, 719.2], [954, 717.7]], '#090707', 4.2)}
      ${spath([[941, 719.2], [940, 721.2]], '#090707', 2.4)}
      ${spath([[950, 719.1], [952, 721]], '#090707', 2.4)}
      ${spath([[976, 724.1], [981, 725.8], [989, 725.9], [996, 724]], '#090707', 4.4)}
      ${spath([[980, 725.7], [979, 727.7]], '#090707', 2.4)}
      ${spath([[991, 725.8], [993, 727.6]], '#090707', 2.4)}
    </g>`;

  const drift = [18, -15, 22, -24, 16, -20, 24, -18, 30, -26, 20, -28, 26];
  const petals = manifest.petals.map((p, i) => {
    const x = n(ax(p.x));
    const y = n(ay(p.y));
    const dx = drift[i % drift.length];
    const dy = n(Math.min(340, 360 - p.y * sy + 30 + (i % 4) * 8));
    const dur = n(8.8 + (i % 5) * .9);
    const begin = -n((i * 1.73) % 10);
    return `<g transform="translate(${x} ${y})"><g opacity="0">
      <animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.08;.86;1" dur="${dur}s" begin="${begin}s" repeatCount="indefinite"/>
      <animateTransform attributeName="transform" type="translate" values="0 0;${dx} ${dy}" keyTimes="0;1" dur="${dur}s" begin="${begin}s" repeatCount="indefinite"/>
      <image href="${png(p.file)}" x="0" y="0" width="${n(aw(p.w))}" height="${n(ah(p.h))}"/>
    </g></g>`;
  }).join('\n');
  const body = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Neonstudio28 terminal profile card with cherry garden artwork">
<title>Neonstudio28 — cherry garden terminal</title>
<defs>
  <clipPath id="outer"><rect x="8" y="8" width="884" height="504" rx="18"/></clipPath>
  <clipPath id="artclip"><rect x="44" y="80" width="470" height="360" rx="9"/></clipPath>
</defs>
<style>
  image{image-rendering:pixelated}
  .cursor{animation:blink 1.1s steps(1) infinite}
  @keyframes blink{0%,52%{opacity:1}53%,100%{opacity:0}}
  image{will-change:transform}
  @media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>
<rect width="${W}" height="${H}" fill="#05070b"/>
<g clip-path="url(#outer)">
  <rect x="8" y="8" width="884" height="504" rx="18" fill="#090c10"/>
  <rect x="8" y="8" width="884" height="38" fill="#12161c"/>
  <circle cx="31" cy="27" r="5.5" fill="#ff665f"/><circle cx="50" cy="27" r="5.5" fill="#f7bd4f"/><circle cx="69" cy="27" r="5.5" fill="#43c465"/>
  ${mono('~/Neonstudio28', W / 2, 32, 12, C.dim, { anchor: 'middle' })}

  <rect x="26" y="60" width="848" height="374" rx="12" fill="#07090c" stroke="${C.line}"/>
  <rect x="44" y="80" width="470" height="360" rx="9" fill="#000"/>
  <image href="${art}" x="44" y="80" width="470" height="360" preserveAspectRatio="xMidYMid meet" clip-path="url(#artclip)"/>
  <g clip-path="url(#artclip)">
    ${windLayers}
    ${tailLayer}
    <image href="${png('lantern-dim.png')}" ${lanternAt} opacity="0">
      <animate attributeName="opacity" values="0;.1;0;.16;0" keyTimes="0;.18;.42;.67;1" dur="3.8s" repeatCount="indefinite"/>
    </image>
    <image href="${png('lantern-bright.png')}" ${lanternAt} opacity=".12">
      <animate attributeName="opacity" values=".12;.72;.2;.92;.16;.55;.12" keyTimes="0;.16;.31;.48;.63;.82;1" dur="3.8s" repeatCount="indefinite"/>
    </image>
    ${catEyes}
    ${petals}
  </g>
  <rect x="44" y="80" width="470" height="360" rx="9" fill="none" stroke="#1d252e"/>
  <path d="M538 86V414" stroke="${C.lineSoft}" stroke-width="1.4"/>

  ${bold('Neonstudio28', 570, 105, 23, C.ink)}
  ${mono('Neon · builder of small worlds', 570, 128, 11, C.dim)}

  ${mono('About', 570, 168, 13, C.ink)}
  ${sans('Builds tools, games and pixel worlds.', 570, 191, 14, C.soft)}
  ${sans('Experiments with agents, graphics, sound.', 570, 211, 14, C.soft)}
  <path d="M570 228H850" stroke="${C.lineSoft}"/>

  ${mono('Stack', 570, 260, 13, C.ink)}
  ${mono('TypeScript · Python · Rust · WebGPU', 570, 285, 12.5, C.soft)}

  ${mono('Elsewhere', 570, 326, 13, C.ink)}
  ${mono('PalmCODE · portfolio-site', 570, 350, 12, pink)}
  ${mono('ASCII-PFP-Maker · 45openjam', 570, 372, 12, pink)}
  ${mono('github.com/Neonstudio28', 570, 394, 12, C.dim)}

  <rect x="26" y="452" width="848" height="42" rx="10" fill="#0a0d11" stroke="${C.line}"/>
  ${mono('>', 47, 479, 15, C.orange)}
  ${mono(prompt, 82, 479, 13, C.soft)}
  <rect class="cursor" x="${cursorX}" y="467" width="8" height="15" fill="${pink}"/>
  ${mono('ready · pixels loaded', 47, 506, 10.5, C.dim)}
</g>
</svg>`;
  write('hero-cherry-terminal.svg', body);
}

/* ---------------------------------------------------------------- run */

hero();
cherryTerminalHero();
palmTile(
  await raster('palm-cold-boot.png', 826, 224, 74),
  await raster('palm-icon.png', 180, 180, 82),
);
asciiTile(await raster('ascii-portrait.png', 826, 224, 72));
macosTile(await raster('macos26.jpg', 402, 152, 74));
portfolioTile();
skillsTile();
moreTile();
