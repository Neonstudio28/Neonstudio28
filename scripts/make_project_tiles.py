#!/usr/bin/env python3
"""Render the project cards as animated WebP images.

CSS inside SVG tiles animates on desktop GitHub, but some mobile/native README
renderers freeze it. Baking the complete card into animated WebP is less elegant
than vector SVG, but it preserves the same design and animates through the
standard raster image pipeline used by those clients.
"""

from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TILES = ROOT / 'assets' / 'profile-src' / 'tiles'
GENERATED = TILES / 'generated'
PROFILE = ROOT / 'assets' / 'profile'
GENERATED.mkdir(parents=True, exist_ok=True)
PROFILE.mkdir(parents=True, exist_ok=True)

SCALE = 1
BIG_PREVIEW = (413 * SCALE, 130 * SCALE)
SMALL_PREVIEW = (201 * SCALE, 82 * SCALE)
FPS = 4

FONT_DIR = ROOT / 'scripts' / 'node_modules' / '@fontsource'
SANS_MEDIUM = FONT_DIR / 'geist-sans' / 'files' / 'geist-sans-latin-500-normal.woff'
SANS_BOLD = FONT_DIR / 'geist-sans' / 'files' / 'geist-sans-latin-700-normal.woff'
MONO_MEDIUM = FONT_DIR / 'geist-mono' / 'files' / 'geist-mono-latin-500-normal.woff'


def font(path, size):
    return ImageFont.truetype(str(path), round(size))


def cover(path, w, h, position=0.5):
    im = Image.open(path).convert('RGB')
    scale = max(w / im.width, h / im.height)
    nw, nh = round(im.width * scale), round(im.height * scale)
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x = round((nw - w) * position)
    y = round((nh - h) * position)
    return im.crop((x, y, x + w, y + h))


def save_webp(frames, durations, out, quality=76):
    frames[0].save(
        out,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        quality=quality,
        method=6,
    )
    print(f'{out.name} {out.stat().st_size / 1024:.1f}kb {len(frames)} frames')


def crossfade(files, size, out, hold_ms, transition_steps=6, step_ms=115):
    imgs = [cover(TILES / f, *size) for f in files]
    frames, durations = [], []
    for i, img in enumerate(imgs):
        nxt = imgs[(i + 1) % len(imgs)]
        frames.append(img.copy())
        durations.append(hold_ms)
        for step in range(1, transition_steps):
            alpha = step / transition_steps
            frames.append(Image.blend(img, nxt, alpha))
            durations.append(step_ms)
    save_webp(frames, durations, GENERATED / out, quality=74)


def kenburns(file, size, out, seconds=10, zoom=1.16, quality=74):
    w, h = size
    zw, zh = round(w * zoom), round(h * zoom)
    base = cover(TILES / file, zw, zh)
    count = seconds * FPS
    frames, durations = [], []
    max_x, max_y = zw - w, zh - h
    for i in range(count):
        # Cosine ease out-and-back, so the loop has no visible velocity jump.
        p = (1 - math.cos(2 * math.pi * i / count)) / 2
        x = round(max_x * p)
        y = round(max_y * (p ** 0.85))
        frames.append(base.crop((x, y, x + w, y + h)))
        durations.append(round(1000 / FPS))
    save_webp(frames, durations, GENERATED / out, quality)


def rounded_mask(w, h, radius):
    mask = Image.new('L', (w, h), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((5 * SCALE, 0, w - 5 * SCALE, h - 4 * SCALE), radius=radius, fill=255)
    return mask


def render_card(preview_name, out_name, cfg):
    preview = Image.open(GENERATED / preview_name)
    w, h, plate = cfg['w'] * SCALE, cfg['h'] * SCALE, cfg['plate'] * SCALE
    ih = h - 4 * SCALE - plate
    pad = (16 if cfg['big'] else 13) * SCALE
    y1 = ih + (25 if cfg['big'] else 22) * SCALE
    y2 = ih + (44 if cfg['big'] else 40) * SCALE
    rx = w - 5 * SCALE - pad

    name_font = font(SANS_BOLD, (21 if cfg['big'] else 16.5) * SCALE)
    desc_font = font(SANS_MEDIUM, (13.5 if cfg['big'] else 12.5) * SCALE)
    meta_font = font(MONO_MEDIUM, (10.5 if cfg['big'] else 9.5) * SCALE)
    mask = rounded_mask(w, h, 14 * SCALE)

    frames, durations = [], []
    for index in range(preview.n_frames):
        preview.seek(index)
        strip = preview.convert('RGB')
        card = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(card)
        draw.rounded_rectangle(
            (5 * SCALE, 0, w - 5 * SCALE, h - 4 * SCALE),
            radius=14 * SCALE,
            fill=(14, 14, 14, 255),
        )
        card.paste(strip, (5 * SCALE, 0))
        draw = ImageDraw.Draw(card)
        draw.text((pad, y1), cfg['name'], font=name_font, fill=(255, 255, 255), anchor='ls')
        draw.text((pad, y2), cfg['desc'], font=desc_font, fill=(163, 163, 163), anchor='ls')
        if cfg.get('right'):
            draw.text((rx, y1 - SCALE // 2), cfg['right'], font=meta_font, fill=(163, 163, 163), anchor='rs')
        if cfg.get('sub'):
            draw.text((rx, y2), cfg['sub'], font=desc_font, fill=(163, 163, 163), anchor='rs')
        card.putalpha(mask)
        frames.append(card)
        durations.append(preview.info.get('duration', 100))

    save_webp(frames, durations, PROFILE / out_name, quality=76)


# Preview strips.
crossfade(['palm-1.jpg', 'palm-2.jpg', 'palm-3.jpg'], BIG_PREVIEW, 'palm-preview.webp', 3200)
crossfade(['ascii-3.png', 'ascii-1.png', 'ascii-2.png'], BIG_PREVIEW, 'ascii-preview.webp', 2700)
crossfade(['macos-ui-crop.jpg', 'macos-1.jpg'], SMALL_PREVIEW, 'macos-preview.webp', 3100)
kenburns('tokyo-1.jpg', SMALL_PREVIEW, 'tokyo-preview.webp', seconds=11)
kenburns('agent-skills-crop.jpg', SMALL_PREVIEW, 'agent-skills-preview.webp', seconds=12)
kenburns('../cherry-garden-filled.webp', SMALL_PREVIEW, 'experiments-preview.webp', seconds=10)

# Complete animated cards.
render_card('palm-preview.webp', 'tile-palm.webp', {
    'w': 423, 'h': 192, 'plate': 58, 'big': True,
    'name': 'Palm', 'desc': 'Native macOS AI software studio',
    'right': 'rust · macos', 'sub': 'usepalm.tech',
})
render_card('ascii-preview.webp', 'tile-ascii.webp', {
    'w': 423, 'h': 192, 'plate': 58, 'big': True,
    'name': 'ASCII PFP Maker', 'desc': 'Photos become dense terminal portraits',
    'right': 'python · PIL', 'sub': 'ascii portraits',
})
render_card('macos-preview.webp', 'tile-macos.webp', {
    'w': 211, 'h': 140, 'plate': 54, 'big': False,
    'name': 'macOS 26 web', 'desc': 'Liquid glass in a browser', 'right': 'js',
})
render_card('tokyo-preview.webp', 'tile-portfolio.webp', {
    'w': 211, 'h': 140, 'plate': 54, 'big': False,
    'name': 'Tokyo balcony', 'desc': 'Interactive portfolio scene', 'right': 'webgl',
})
render_card('agent-skills-preview.webp', 'tile-agent-skills.webp', {
    'w': 211, 'h': 140, 'plate': 54, 'big': False,
    'name': 'agent skills', 'desc': '74 game-dev skills for agents', 'right': 'oss',
})
render_card('experiments-preview.webp', 'tile-more.webp', {
    'w': 211, 'h': 140, 'plate': 54, 'big': False,
    'name': 'experiments', 'desc': 'Renders, tools and prototypes', 'right': 'github',
})
