#!/usr/bin/env python3
"""Rebuilds the supplied cherry-garden artwork as pure animated SVG geometry.

The high-resolution reference is sampled back to its logical pixel grid and every
run of pixels becomes vector path data. Moving foliage is split into small,
independently animated element clusters; no raster image is embedded in the output.
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'assets' / 'profile-src' / 'exact-cherry'
REFERENCE = ROOT / 'assets' / 'profile-src' / 'cherry-bamboo-cat.webp'
OUT = ROOT / 'assets' / 'profile' / 'cherry-bamboo-cat-animated.svg'
SCALE = 4
COLOR_STEP = 8
LOW_W = 358
LOW_H = 274


def hexcolor(rgb):
    return '#%02x%02x%02x' % rgb


def quantize_channel(value):
    return min(255, round(value / COLOR_STEP) * COLOR_STEP)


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
            color = tuple(quantize_channel(c) for c in (r, g, b))
            x0 = x
            x += 1
            while x < w:
                nr, ng, nb, na = px[x, y]
                if na < 128:
                    break
                if tuple(quantize_channel(c) for c in (nr, ng, nb)) != color:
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


def rgb_to_hsv(arr):
    rgb = arr[:, :, :3].astype(np.float32) / 255.0
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    mx = np.max(rgb, axis=2)
    mn = np.min(rgb, axis=2)
    diff = mx - mn
    hue = np.zeros_like(mx)
    nonzero = diff > 1e-6
    idx = nonzero & (mx == r)
    hue[idx] = (60 * ((g[idx] - b[idx]) / diff[idx]) + 360) % 360
    idx = nonzero & (mx == g)
    hue[idx] = 60 * ((b[idx] - r[idx]) / diff[idx]) + 120
    idx = nonzero & (mx == b)
    hue[idx] = 60 * ((r[idx] - g[idx]) / diff[idx]) + 240
    saturation = np.where(mx > 0, diff / np.maximum(mx, 1e-6), 0)
    return hue, saturation, mx


def component_labels(alpha):
    h, w = alpha.shape
    labels = np.full((h, w), -1, dtype=np.int32)
    component = 0
    for y in range(h):
        for x in range(w):
            if not alpha[y, x] or labels[y, x] >= 0:
                continue
            queue = [(y, x)]
            labels[y, x] = component
            for cy, cx in queue:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy + dy, cx + dx
                        if (
                            0 <= ny < h
                            and 0 <= nx < w
                            and alpha[ny, nx]
                            and labels[ny, nx] < 0
                        ):
                            labels[ny, nx] = component
                            queue.append((ny, nx))
            component += 1
    return labels


def prepare_layer(layer):
    sprite, ox, oy = resized_sprite(SRC / layer['file'], layer['x'], layer['y'], layer['w'], layer['h'])
    arr = np.array(sprite).copy()
    alpha = arr[:, :, 3] > 128
    hue, saturation, value = rgb_to_hsv(arr)

    if layer['name'] == 'cherry-canopy':
        # Remove green/cyan bamboo pixels caught by the original color extraction.
        alpha &= ~((hue >= 45) & (hue <= 140) & (saturation > .12))
        cell_w, cell_h = 5, 5
    else:
        # Keep olive/yellow bamboo while dropping the blue-green forest backdrop.
        alpha &= (hue >= 50) & (hue <= 124) & (saturation > .2) & (value > .12)
        cell_w, cell_h = 3, 6

    labels = component_labels(alpha)
    h, w = alpha.shape
    stats = {}
    for y in range(h):
        for x in range(w):
            if not alpha[y, x]:
                continue
            key = (int(labels[y, x]), x // cell_w, y // cell_h)
            item = stats.setdefault(key, [0, 0, 0])
            item[0] += 1
            item[1] += x
            item[2] += y

    eligible = {key: index for index, (key, item) in enumerate(stats.items()) if item[0] >= 4}
    element_at = np.full((h, w), -1, dtype=np.int32)
    elements = []
    for key, index in eligible.items():
        count, sum_x, sum_y = stats[key]
        elements.append({
            'index': index,
            'count': count,
            'cx': sum_x / count,
            'cy': sum_y / count,
        })

    for y in range(h):
        for x in range(w):
            if not alpha[y, x]:
                arr[y, x, 3] = 0
                continue
            key = (int(labels[y, x]), x // cell_w, y // cell_h)
            index = eligible.get(key, -1)
            element_at[y, x] = index
            if index < 0:
                arr[y, x, 3] = 0

    # Hundreds of tiny connected clusters are visually useful but expensive for
    # GitHub/browser SVG compositing. Keep the granular look by assigning
    # scattered clusters to a small number of deterministic motion cohorts.
    cohort_target = 48 if layer['name'] == 'cherry-canopy' else 12
    cohort_count = min(cohort_target, len(elements))

    def scatter_score(element):
        return (
            math.sin(element['cx'] * 12.9898 + element['cy'] * 78.233 + element['index'] * 4.123)
            * 43758.5453
        ) % 1

    ranked = sorted(elements, key=scatter_score)
    cohort_of = {}
    representatives = {}
    for rank, element in enumerate(ranked):
        cohort = rank % cohort_count
        cohort_of[element['index']] = cohort
        representatives.setdefault(cohort, element)

    for y in range(h):
        for x in range(w):
            index = element_at[y, x]
            element_at[y, x] = cohort_of.get(index, -1) if index >= 0 else -1

    elements = [
        {
            'index': cohort,
            'count': sum(item['count'] for item in elements if cohort_of[item['index']] == cohort),
            'cx': representatives[cohort]['cx'],
            'cy': representatives[cohort]['cy'],
        }
        for cohort in range(cohort_count)
    ]

    return {
        'name': layer['name'],
        'image': Image.fromarray(arr),
        'ox': ox,
        'oy': oy,
        'element_at': element_at,
        'elements': elements,
    }


def extract_tail(arr):
    source = arr.copy()
    polygon = [
        (190, 181), (192, 178), (198, 174), (209, 174), (218, 177),
        (217, 181), (213, 185), (203, 187), (194, 186), (189, 183),
    ]
    mask_image = Image.new('L', (arr.shape[1], arr.shape[0]), 0)
    ImageDraw.Draw(mask_image).polygon(polygon, fill=255)
    inside = np.array(mask_image) > 0
    hue, saturation, value = rgb_to_hsv(arr)
    yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]]
    tail = (
        inside
        & (xx < 213)
        & ~((hue >= 45) & (hue <= 145) & (saturation > .12))
        & ~((hue > 280) & (saturation > .15))
        & ~((xx < 195) & (yy >= 179))
    )

    ys, xs = np.where(tail)
    x0, x1 = xs.min(), xs.max() + 1
    y0, y1 = ys.min(), ys.max() + 1
    sprite = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.uint8)
    sprite[tail[y0:y1, x0:x1]] = arr[y0:y1, x0:x1][tail[y0:y1, x0:x1]]

    filled = arr.copy()
    for y, x in zip(ys, xs):
        filled[y, x] = source[max(0, y - 8), x]
    return filled, Image.fromarray(sprite), (x0, y0)


def repair_cat_face(arr):
    repaired = arr.copy()
    source = arr.copy()
    for ex, ey in [(211, 152), (218, 153)]:
        for y in range(ey - 1, ey + 5):
            for x in range(ex - 1, ex + 5):
                repaired[y, x] = source[y - 5, x]
        lash_y = ey + 2
        for x in range(ex, ex + 4):
            repaired[lash_y, x, :3] = (28, 24, 22)
        repaired[lash_y + 1, ex, :3] = (32, 27, 24)
        repaired[lash_y + 1, ex + 3, :3] = (32, 27, 24)
    return repaired


def composite_static_base(prepared):
    original = Image.open(REFERENCE).convert('RGBA').resize((LOW_W, LOW_H), Image.Resampling.NEAREST)
    clean = Image.open(SRC / 'base-clean.webp').convert('RGBA').resize((LOW_W, LOW_H), Image.Resampling.NEAREST)
    hybrid = np.array(original).copy()
    clean_arr = np.array(clean)
    moving_mask = np.zeros((LOW_H, LOW_W), dtype=bool)

    for layer in prepared:
        arr = np.array(layer['image'])
        alpha = arr[:, :, 3] > 128
        h, w = alpha.shape
        x0, y0 = layer['ox'], layer['oy']
        x1, y1 = min(LOW_W, x0 + w), min(LOW_H, y0 + h)
        if x1 <= x0 or y1 <= y0:
            continue
        moving_mask[y0:y1, x0:x1] |= alpha[:y1 - y0, :x1 - x0]

    hybrid[moving_mask] = clean_arr[moving_mask]
    hybrid, tail_sprite, tail_offset = extract_tail(hybrid)
    hybrid = repair_cat_face(hybrid)
    return Image.fromarray(hybrid), (tail_sprite, tail_offset)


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


def motion_style(name, index, gx, gy):
    wave = math.sin(gx * .117 + gy * .073 + index * .619)
    wave2 = math.sin(gx * .041 - gy * .091 + index * .277)
    if name == 'cherry-canopy':
        trunk_x, trunk_y = 100, 112
        distance = min(1.0, math.hypot(gx - trunk_x, gy - trunk_y) / 150)
        amp = .35 + distance * 1.1 + wave2 * .12
        dur = 6.4 + (wave + 1) * 1.2
    else:
        top_factor = max(0.0, 1.0 - gy / 170)
        amp = .45 + top_factor * .75 + (wave2 + 1) * .18
        dur = 5.0 + (wave + 1) * 1.15
    amp = max(.25, min(1.65, amp))
    ax = amp * (.75 + (wave + 1) * .18)
    ay = (wave2 * .32 - .08) * amp
    delay = -((index * 1.73 + gx * .031 + gy * .047) % dur)
    return (
        f'--ax:{ax:.2f}px;--ay:{ay:.2f}px;'
        f'--bx:{-ax * .92:.2f}px;--by:{-ay * .72:.2f}px;'
        f'--dur:{dur:.2f}s;--delay:{delay:.2f}s'
    )


def cat_eye_geometry():
    iris = []
    pupils = []
    glints = []
    for ex, ey in [(211, 152), (218, 153)]:
        iris.extend([
            (ex + 1, ey), (ex + 2, ey),
            (ex, ey + 1), (ex + 1, ey + 1), (ex + 2, ey + 1), (ex + 3, ey + 1),
            (ex, ey + 2), (ex + 1, ey + 2), (ex + 2, ey + 2), (ex + 3, ey + 2),
            (ex + 1, ey + 3), (ex + 2, ey + 3),
        ])
        pupils.extend((ex + 2, ey + step) for step in (1, 2, 3))
        glints.append((ex + 1, ey + 1))

    def path_for(cells):
        return ''.join(f'M{x} {y}h1v1h-1z' for x, y in cells)

    return (
        f'<g class="catEyesOpen">'
        f'<path fill="#cd701d" d="{path_for(iris)}"/>'
        f'<path fill="#0d0a08" d="{path_for(pupils)}"/>'
        f'<path fill="#ffce5b" d="{path_for(glints)}"/>'
        f'</g>'
    )


def main():
    meta = json.loads((SRC / 'layers.json').read_text())
    ordered = sorted(meta['layers'], key=lambda l: l['name'] == 'cherry-canopy')
    prepared = [prepare_layer(layer) for layer in ordered]

    base, (tail_sprite, tail_offset) = composite_static_base(prepared)
    static_paths = render_paths(vectorize(base), 'all')
    core_dim_image, cast_dim_image = lantern_brightness_images(base)
    cast_dim_paths = render_paths(vectorize(cast_dim_image), 'all')
    core_dim_paths = render_paths(vectorize(core_dim_image), 'all')

    moving = []
    for layer in prepared:
        element_at = layer['element_at']
        layers = vectorize(
            layer['image'],
            layer['ox'],
            layer['oy'],
            classifier=lambda x, y, at=element_at: int(at[y, x]),
        )
        for element in layer['elements']:
            index = element['index']
            paths = render_paths(layers, index)
            if not paths:
                continue
            gx = layer['ox'] + element['cx']
            gy = layer['oy'] + element['cy']
            style = motion_style(layer['name'], index, gx, gy)
            moving.append(f'<g class="element" style="{style}">{paths}</g>')

    tail_ox, tail_oy = tail_offset
    tail_layers = vectorize(
        tail_sprite,
        tail_ox,
        tail_oy,
        classifier=lambda x, y, ox=tail_ox: 0 if ox + x < 199 else (1 if ox + x < 207 else 2),
    )
    tail_styles = [
        '--liftA:-.9px;--liftB:-2.1px;--liftC:-1.2px;--delay:-.22s',
        '--liftA:-.6px;--liftB:-1.35px;--liftC:-.8px;--delay:-.1s',
        '--liftA:-.3px;--liftB:-.7px;--liftC:-.45px;--delay:0s',
    ]
    tail_parts = []
    for band in (2, 1, 0):
        paths = render_paths(tail_layers, band)
        if paths:
            tail_parts.append(f'<g class="tailSegment" style="{tail_styles[band]}">{paths}</g>')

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
  .element{{animation:elementSway var(--dur) ease-in-out var(--delay) infinite}}
  @keyframes elementSway{{0%,100%{{transform:translate(0,0)}}31%{{transform:translate(var(--ax),var(--ay))}}68%{{transform:translate(var(--bx),var(--by))}}}}
  .falling{{opacity:0;animation:fall var(--dur) linear var(--delay) infinite;transform-box:fill-box;transform-origin:center}}
  @keyframes fall{{0%{{opacity:0;transform:translate(0,0)}}6%{{opacity:.95}}74%{{opacity:.88}}100%{{opacity:0;transform:translate(var(--sway),212px)}}}}
  .tailSegment{{animation:tailLift 4.8s ease-in-out infinite;animation-delay:var(--delay)}}
  @keyframes tailLift{{0%,100%{{transform:translate(0,0)}}22%{{transform:translate(.15px,var(--liftA))}}48%{{transform:translate(.55px,var(--liftB))}}74%{{transform:translate(.2px,var(--liftC))}}}}
  .catEyesOpen{{animation:catBlink 6.8s ease-in-out infinite}}
  @keyframes catBlink{{0%,85%,93%,100%{{opacity:1}}88%,90.5%{{opacity:0}}}}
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
{chr(10).join(tail_parts)}
{cat_eye_geometry()}
{chr(10).join(falling)}
</svg>'''
    OUT.write_text(svg)
    print(f'{OUT.relative_to(ROOT)} {OUT.stat().st_size / 1024:.1f}kb, {len(moving)} independent elements')


if __name__ == '__main__':
    main()
