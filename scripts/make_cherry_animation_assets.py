#!/usr/bin/env python3
"""Build exact-artwork animation layers used by the terminal hero."""
from pathlib import Path
import json

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'assets' / 'profile-src' / 'cherry-garden-exact.webp'
OUT = ROOT / 'assets' / 'profile-src' / 'animation'


def write_rgba(path, rgb, alpha):
    Image.fromarray(np.dstack([rgb, alpha.astype(np.uint8)])).save(path)


def write_webp(path, rgb):
    Image.fromarray(rgb).save(path, lossless=True, quality=100, method=6)


def inpaint(rgb, mask, radius=3):
    return cv2.inpaint(rgb.astype(np.uint8), mask.astype(np.uint8), radius, cv2.INPAINT_TELEA)


def trim_alpha(crop, alpha, pad=1):
    ys, xs = np.nonzero(alpha)
    if not len(xs):
        return crop, alpha, 0, 0
    xa, xb = max(0, xs.min() - pad), min(crop.shape[1], xs.max() + pad + 1)
    ya, yb = max(0, ys.min() - pad), min(crop.shape[0], ys.max() + pad + 1)
    return crop[ya:yb, xa:xb], alpha[ya:yb, xa:xb], xa, ya


def extract_petals(im):
    # Blossom positions inside the cherry canopy. Each extracted sprite is also
    # inpainted out of the base artwork, so the falling blossom visibly detaches
    # from the tree instead of merely floating above a static copy.
    coords = [
        (790, 243), (1086, 413), (1212, 344), (1148, 329), (568, 141), (718, 188),
        (560, 140), (820, 155), (880, 260), (1120, 330), (1180, 420), (450, 400), (350, 430),
    ]
    base = im.copy()
    fullmask = np.zeros(im.shape[:2], np.uint8)
    meta = []
    for idx, (cx, cy) in enumerate(coords):
        radius = 11
        x0, y0 = max(0, cx - radius), max(0, cy - radius)
        x1, y1 = min(im.shape[1], cx + radius + 1), min(im.shape[0], cy + radius + 1)
        crop = im[y0:y1, x0:x1].copy()
        r, g, b = crop[..., 0].astype(int), crop[..., 1].astype(int), crop[..., 2].astype(int)
        alpha = np.where((r > 135) & (r > g + 10) & (g > b + 1) & (b > 65), 255, 0).astype(np.uint8)
        yy, xx = np.mgrid[0:crop.shape[0], 0:crop.shape[1]]
        dist = ((xx - crop.shape[1] / 2) / (crop.shape[1] / 2)) ** 2 + ((yy - crop.shape[0] / 2) / (crop.shape[0] / 2)) ** 2
        alpha = (alpha * (dist < 1.15)).astype(np.uint8)
        fullmask[y0:y1, x0:x1] = np.maximum(fullmask[y0:y1, x0:x1], alpha)

        sprite, sprite_alpha, xa, ya = trim_alpha(crop, alpha)
        if not sprite_alpha.size:
            continue
        file = f'petal-{idx}.png'
        write_rgba(OUT / file, sprite, sprite_alpha)
        meta.append({
            'file': file,
            'x': x0 + xa,
            'y': y0 + ya,
            'w': sprite.shape[1],
            'h': sprite.shape[0],
        })

    mask = cv2.dilate(fullmask, np.ones((3, 3), np.uint8), iterations=1)
    return inpaint(base, mask, 2), meta


def extract_wind(im):
    # Bright foliage/bamboo pixels are lifted out of the painting and inpainted
    # in the base. The SVG then rotates/translates these exact pixels, producing
    # wind motion without a second static copy underneath.
    zones = [
        ('wind-left', (0, 0, 340, 380)),
        ('wind-right-top', (1180, 0, 1588, 330)),
        ('wind-right-mid', (1180, 330, 1588, 760)),
    ]
    base = im.copy()
    fullmask = np.zeros(im.shape[:2], np.uint8)
    meta = []
    for name, (x0, y0, x1, y1) in zones:
        crop = im[y0:y1, x0:x1].copy()
        hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
        h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
        alpha = ((h >= 18) & (h <= 55) & (s > 75) & (v > 90)).astype(np.uint8) * 255

        # Keep leaf masses, but suppress long vertical bamboo-trunk fragments.
        # Moving those rigidly reads as duplicated foreground instead of wind.
        grouped = cv2.dilate((alpha > 0).astype(np.uint8), np.ones((5, 5), np.uint8), iterations=1)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(grouped, 8)
        for label in range(1, count):
            cw, ch = stats[label, cv2.CC_STAT_WIDTH], stats[label, cv2.CC_STAT_HEIGHT]
            if ch > 70 and cw < 42:
                alpha[(labels == label) & (alpha > 0)] = 0

        # Drop isolated noise while preserving thin leaf shapes.
        count, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 0).astype(np.uint8), 8)
        keep = np.zeros_like(alpha)
        for label in range(1, count):
            if stats[label, cv2.CC_STAT_AREA] >= 3:
                keep[labels == label] = 255
        alpha = keep

        fullmask[y0:y1, x0:x1] = np.maximum(fullmask[y0:y1, x0:x1], alpha)
        sprite, sprite_alpha, xa, ya = trim_alpha(crop, alpha)
        file = f'{name}.png'
        write_rgba(OUT / file, sprite, sprite_alpha)
        meta.append({
            'file': file,
            'x': x0 + xa,
            'y': y0 + ya,
            'w': sprite.shape[1],
            'h': sprite.shape[0],
            'className': name,
        })

    mask = cv2.dilate(fullmask, np.ones((3, 3), np.uint8), iterations=1)
    return inpaint(base, mask, 4), meta


def erase_cat_eyes(im):
    # Remove the painted eyes before vector-native eyes are layered in the SVG.
    # Inpainting the small patches lets the closed frame read as fur instead of
    # a rectangular sticker over the cat's face.
    mask = np.zeros(im.shape[:2], np.uint8)
    cv2.ellipse(mask, (946, 717), (12, 9), 0, 0, 360, 255, -1)
    cv2.ellipse(mask, (986, 725), (14, 10), 0, 0, 360, 255, -1)
    mask = cv2.dilate(mask, np.ones((2, 2), np.uint8), iterations=1)
    return inpaint(im, mask, 3)


def extract_cat_tail(im):
    # The tail tip is a curved cuff of exact cat pixels. It is cut out, the grass
    # underneath is inpainted, and the SVG rotates the extracted cuff subtly.
    x0, y0, x1, y1 = 862, 812, 918, 874
    crop = im[y0:y1, x0:x1].copy()
    outer = np.array([(7, 20), (20, 8), (42, 3), (55, 12), (54, 45), (38, 57), (15, 52), (3, 38)], np.int32)
    inner = np.array([(27, 28), (45, 25), (49, 40), (31, 45)], np.int32)
    alpha = np.zeros(crop.shape[:2], np.uint8)
    cv2.fillPoly(alpha, [outer], 255)
    cv2.fillPoly(alpha, [inner], 0)
    write_rgba(OUT / 'cat-tail-tip.png', crop, alpha)

    mask = np.zeros(im.shape[:2], np.uint8)
    mask[y0:y1, x0:x1] = alpha
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
    base = inpaint(im, mask, 3)
    return base, {'file': 'cat-tail-tip.png', 'x': x0, 'y': y0, 'w': crop.shape[1], 'h': crop.shape[0]}


def dilate3(mask):
    padded = np.pad(mask.astype(bool), 1)
    out = np.zeros_like(mask, dtype=bool)
    for dy in range(3):
        for dx in range(3):
            out |= padded[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
    return out.astype(np.uint8)


def extract_lantern(im):
    x0, y0, x1, y1 = 270, 590, 520, 790
    crop = im[y0:y1, x0:x1].copy()
    h, w = crop.shape[:2]
    r, g, b = crop[..., 0].astype(int), crop[..., 1].astype(int), crop[..., 2].astype(int)
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = 395 - x0, 690 - y0
    warm = ((r > 135) & (r > g * 1.04) & (g > b * 1.08)).astype(np.uint8)
    core = (((xx - cx) / 78) ** 2 + ((yy - cy) / 64) ** 2 < 1).astype(np.uint8)
    warm = warm & core
    dil = dilate3(warm)
    noise = ((xx * 37 + yy * 17) % 23) / 22
    mask = ((warm == 1) | ((dil == 1) & (noise > .45))).astype(np.uint8) * 255

    bright = np.clip(crop.astype(np.int16) + np.array([36, 20, 5]), 0, 255).astype(np.uint8)
    dim = np.clip(crop.astype(np.float32) * np.array([.72, .78, .9]), 0, 255).astype(np.uint8)
    write_rgba(OUT / 'lantern-bright.png', bright, mask)
    write_rgba(OUT / 'lantern-dim.png', dim, mask)


def extract_cat_blink(im):
    x0, y0, x1, y1 = 930, 705, 1000, 738
    crop = im[y0:y1, x0:x1].copy()
    closed = crop.copy()
    for xa, ya, xb, yb, fur in [(8, 9, 21, 17, [44, 35, 33]), (43, 15, 55, 25, [51, 42, 39])]:
        sub = closed[ya:yb + 1, xa:xb + 1]
        r, g, b = sub[..., 0].astype(int), sub[..., 1].astype(int), sub[..., 2].astype(int)
        mask = (r > 118) & (r - b > 45) & (r - g > 18)
        sub[mask] = fur
    alpha = np.full(closed.shape[:2], 255, dtype=np.uint8)
    write_rgba(OUT / 'cat-eyes-closed.png', closed, alpha)


def exterior_black_mask(im):
    black = (im.max(axis=2) < 18).astype(np.uint8)
    _, labels, _, _ = cv2.connectedComponentsWithStats(black, 8)
    mask = np.zeros_like(black)
    border_labels = set(np.unique(np.r_[labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]]))
    for label in border_labels:
        if label:
            mask[labels == label] = 255
    return cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)


def write_filled_artwork(im):
    h, w = im.shape[:2]
    pil = Image.fromarray(im)
    backdrop = pil.crop((500, 130, 1450, 950)).resize((w, h), Image.Resampling.BILINEAR)
    # The void fill must read as distant forest atmosphere, not as a repeated
    # copy of foreground leaves. Heavy blur keeps the window filled without a
    # visible overlap/duplicate-object artifact around the island edges.
    backdrop = backdrop.filter(ImageFilter.GaussianBlur(18))
    backdrop = backdrop.resize((w // 8, h // 8), Image.Resampling.BILINEAR).resize((w, h), Image.Resampling.NEAREST)
    fill = np.array(backdrop).astype(np.float32)
    fill = (fill - 14) * .58 + 8
    fill = np.clip(np.round(fill / 7) * 7, 0, 255).astype(np.uint8)
    fill = np.maximum(fill, np.array([6, 10, 9], dtype=np.uint8))

    mask = exterior_black_mask(im) > 0
    filled = im.copy()
    filled[mask] = fill[mask]
    write_webp(ROOT / 'assets' / 'profile-src' / 'cherry-garden-filled.webp', filled)
    return filled


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    im = np.array(Image.open(SRC).convert('RGB'))
    filled = write_filled_artwork(im)

    base, petals = extract_petals(filled)
    base, wind = extract_wind(base)
    base, tail = extract_cat_tail(base)
    base = erase_cat_eyes(base)
    write_webp(ROOT / 'assets' / 'profile-src' / 'cherry-garden-motion-base.webp', base)

    extract_lantern(filled)
    extract_cat_blink(filled)
    manifest = {'petals': petals, 'wind': wind, 'tail': tail}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2, default=int))


if __name__ == '__main__':
    main()
