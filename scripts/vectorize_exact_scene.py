#!/usr/bin/env python3
"""Rebuilds the supplied cherry-garden artwork as pure animated SVG geometry.

The high-resolution reference is sampled back to its logical pixel grid and every
run of pixels becomes vector path data. No raster image is embedded in the output.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'assets' / 'profile-src' / 'exact-cherry'
OUT = ROOT / 'assets' / 'profile' / 'cherry-bamboo-cat-animated.svg'
SCALE = 4
COLOR_STEP = 4
LOW_W = 358
LOW_H = 274


def hexcolor(rgb):
    return '#%02x%02x%02x' % rgb


def vectorize(im, ox=0, oy=0, classifier=None):
    im = im.convert('RGBA')
    px = im.load()
    w, h = im.size
    layers = {}
    for y in range(h):
        x = 0
        while x < w:
            r, g, b, a = px[x, y]
            if a < 128:
                x += 1
                continue
            layer = classifier(x, y) if classifier else 'all'
            color = tuple(min(255, round(c / COLOR_STEP) * COLOR_STEP) for c in (r, g, b))
            x0 = x
            x += 1
            while x < w:
                nr, ng, nb, na = px[x, y]
                if na < 128 or tuple(min(255, round(c / COLOR_STEP) * COLOR_STEP) for c in (nr, ng, nb)) != color:
                    break
                if classifier and classifier(x, y) != layer:
                    break
                x += 1
            run = x - x0
            cmd = f'M{ox + x0} {oy + y}h{run}v1h-{run}z'
            layers.setdefault(layer, {}).setdefault(color, []).append(cmd)
    return layers


def render_paths(layers, layer):
    colors = layers.get(layer, {})
    out = []
    for color, commands in sorted(colors.items()):
        out.append(f'<path fill="{hexcolor(color)}" d="{"".join(commands)}"/>')
    return '\n'.join(out)


def resized_sprite(path, x, y, w, h):
    sw = max(1, round(w / SCALE))
    sh = max(1, round(h / SCALE))
    im = Image.open(path).convert('RGBA').resize((sw, sh), Image.Resampling.NEAREST)
    return im, round(x / SCALE), round(y / SCALE)


def lantern_brightness_images(base):
    arr = np.array(base.convert('RGBA')).astype(np.float32)
    h, w = arr.shape[:2]
    core = np.zeros_like(arr)
    cast = np.zeros_like(arr)
    cx, cy = 389 / SCALE, 601 / SCALE
    for y in range(h):
        for x in range(w):
            dx = x + 0.5 - cx
            dy = y + 0.5 - cy
            core_radius = (dx / (76 / SCALE)) ** 2 + (dy / (62 / SCALE)) ** 2
            cast_radius = (dx / (164 / SCALE)) ** 2 + (dy / (132 / SCALE)) ** 2
            if core_radius <= 1:
                factor = .45 + .55 * (core_radius ** .65)
                core[y, x, :3] = arr[y, x, :3] * factor
                core[y, x, 3] = 255
            elif cast_radius <= 1:
                factor = .72 + .28 * (cast_radius ** .55)
                cast[y, x, :3] = arr[y, x, :3] * factor
                cast[y, x, 3] = 255
    return (
        Image.fromarray(np.clip(core, 0, 255).astype(np.uint8)),
        Image.fromarray(np.clip(cast, 0, 255).astype(np.uint8)),
    )


def main():
    meta = json.loads((SRC / 'layers.json').read_text())
    base = Image.open(SRC / 'base-clean.webp').convert('RGBA').resize((LOW_W, LOW_H), Image.Resampling.NEAREST)
    static_paths = render_paths(vectorize(base), 'all')
    core_dim_image, cast_dim_image = lantern_brightness_images(base)
    cast_dim_paths = render_paths(vectorize(cast_dim_image), 'all')
    core_dim_paths = render_paths(vectorize(core_dim_image), 'all')

    layer_class = {
        'cherry-canopy': 'canopyMove',
        'bamboo-left': 'bambooA',
        'bamboo-top': 'bambooB',
        'bamboo-right-top': 'bambooC',
        'bamboo-right-mid': 'bambooA',
        'bamboo-center': 'bambooB',
        'bamboo-left-mid': 'bambooC',
    }
    moving = []
    ordered = sorted(meta['layers'], key=lambda l: l['name'] == 'cherry-canopy')
    for layer in ordered:
        sprite, ox, oy = resized_sprite(SRC / layer['file'], layer['x'], layer['y'], layer['w'], layer['h'])
        paths = render_paths(vectorize(sprite, ox, oy), 'all')
        moving.append(f'<g class="{layer_class.get(layer["name"], "bambooA")}">{paths}</g>')

    blossom_defs = []
    for i, blossom in enumerate(meta['blossoms']):
        sprite, _, _ = resized_sprite(SRC / blossom['file'], 0, 0, blossom['w'], blossom['h'])
        paths = render_paths(vectorize(sprite), 'all')
        if not paths:
            sprite = Image.open(SRC / blossom['file']).convert('RGBA').resize((1, 1), Image.Resampling.NEAREST)
            paths = render_paths(vectorize(sprite), 'all')
        blossom_defs.append(f'<g id="fallingBlossom{i}">{paths}</g>')

    falling = []
    count = 36
    for i in range(count):
        b = meta['blossoms'][i % len(meta['blossoms'])]
        use_source = i < len(meta['blossoms'])
        sx = b['source'][0] / SCALE if use_source else (180 + ((i * 167) % 990)) / SCALE
        sy = b['source'][1] / SCALE if use_source else (55 + ((i * 83) % 335)) / SCALE
        dur = 8.5 + (i % 7) * 1.15
        delay = -((i * 2.19) % 14)
        sway = (1 if i % 2 else -1) * (11 + (i % 5) * 4)
        falling.append(
            f'<g transform="translate({sx:.2f} {sy:.2f})"><g class="falling" '
            f'style="--dur:{dur:.2f}s;--delay:{delay:.2f}s;--sway:{sway}px">'
            f'<use href="#fallingBlossom{i % len(meta["blossoms"])}"/></g></g>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1435" height="1096" viewBox="0 0 {LOW_W} {LOW_H}" preserveAspectRatio="none" role="img" aria-label="Animated vector pixel-art cherry tree and cat in a bamboo garden">
<title>Cat beneath a cherry tree in a bamboo garden</title>
<defs>
{chr(10).join(blossom_defs)}
</defs>
<style>
  path{{shape-rendering:crispEdges}}
  .canopyMove{{animation:canopySway 7.4s ease-in-out infinite}}
  @keyframes canopySway{{0%,100%{{transform:translate(0,0)}}25%{{transform:translate(2px,-.5px)}}50%{{transform:translate(0,0)}}75%{{transform:translate(-2px,.5px)}}}}
  .bambooA{{animation:bambooA 5.9s ease-in-out infinite}}
  .bambooB{{animation:bambooB 6.7s ease-in-out infinite}}
  .bambooC{{animation:bambooC 7.9s ease-in-out infinite}}
  @keyframes bambooA{{0%,100%{{transform:translate(0,0)}}27%{{transform:translate(1px,-.5px)}}58%{{transform:translate(.25px,.25px)}}79%{{transform:translate(-1px,0)}}}}
  @keyframes bambooB{{0%,100%{{transform:translate(0,0)}}24%{{transform:translate(-1.5px,.5px)}}55%{{transform:translate(-.25px,-.25px)}}81%{{transform:translate(1px,0)}}}}
  @keyframes bambooC{{0%,100%{{transform:translate(0,0)}}22%{{transform:translate(1px,.5px)}}51%{{transform:translate(2px,-.5px)}}76%{{transform:translate(-1px,.5px)}}}}
  .falling{{opacity:0;animation:fall var(--dur) linear var(--delay) infinite;transform-box:fill-box;transform-origin:center}}
  @keyframes fall{{0%{{opacity:0;transform:translate(0,0)}}6%{{opacity:.95}}74%{{opacity:.88}}100%{{opacity:0;transform:translate(var(--sway),212px)}}}}
  .lanternCastDim{{opacity:0;animation:castFlicker 3.8s ease-in-out infinite}}
  .lanternCoreDim{{opacity:0;animation:coreFlicker 3.8s ease-in-out infinite}}
  @keyframes castFlicker{{0%,100%{{opacity:.34}}11%{{opacity:0}}19%{{opacity:.22}}37%{{opacity:.02}}46%{{opacity:.18}}63%{{opacity:.06}}74%{{opacity:.86}}86%{{opacity:0}}}}
  @keyframes coreFlicker{{0%,100%{{opacity:.42}}11%{{opacity:0}}19%{{opacity:.28}}37%{{opacity:.03}}46%{{opacity:.22}}63%{{opacity:.08}}74%{{opacity:1}}86%{{opacity:0}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.falling{{opacity:.35}}}}
</style>
<g class="staticScene">{static_paths}</g>
<g class="lanternCastDim">{cast_dim_paths}</g>
<g class="lanternCoreDim">{core_dim_paths}</g>
{chr(10).join(moving)}
{chr(10).join(falling)}
</svg>'''
    OUT.write_text(svg)
    print(f'{OUT.relative_to(ROOT)} {OUT.stat().st_size / 1024:.1f}kb')


if __name__ == '__main__':
    main()
