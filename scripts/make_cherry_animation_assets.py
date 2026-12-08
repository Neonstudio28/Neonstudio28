#!/usr/bin/env python3
"""Extract small exact-artwork animation patches used by the terminal hero."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'assets' / 'profile-src' / 'cherry-garden-exact.webp'
OUT = ROOT / 'assets' / 'profile-src' / 'animation'


def write_rgba(path, rgb, alpha):
    Image.fromarray(np.dstack([rgb, alpha.astype(np.uint8)])).save(path)


def extract_petals(im):
    coords = [(790, 243), (1086, 413), (1212, 344), (1148, 329), (568, 141), (718, 188)]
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
        ys, xs = np.nonzero(alpha)
        if len(xs):
            xa, xb = max(0, xs.min() - 1), min(crop.shape[1], xs.max() + 2)
            ya, yb = max(0, ys.min() - 1), min(crop.shape[0], ys.max() + 2)
            crop, alpha = crop[ya:yb, xa:xb], alpha[ya:yb, xa:xb]
        write_rgba(OUT / f'petal-{idx}.png', crop, alpha)


def dilate3(mask):
    padded = np.pad(mask.astype(bool), 1)
    out = np.zeros_like(mask, dtype=bool)
    for dy in range(3):
        for dx in range(3):
            out |= padded[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
    return out.astype(np.uint8)


def extract_lantern(im):
    # Warm lit pixels around the stone lantern, expanded one pixel into the
    # adjacent lantern stones. The transparent black in inspection views is alpha.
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
    # A tiny exact-copy face patch with only the amber iris pixels replaced by
    # adjacent dark fur tones. It is shown for a few frames during each blink.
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
    """Fill only the exterior black void with a darkened extension of the scene.

    The foreground artwork is not cropped or moved. A crop of the existing
    garden is scaled behind those transparent exterior areas so the rectangular
    terminal window does not show large black holes.
    """
    h, w = im.shape[:2]
    pil = Image.fromarray(im)
    backdrop = pil.crop((500, 130, 1450, 950)).resize((w, h), Image.Resampling.BILINEAR)
    fill = np.array(backdrop).astype(np.float32)
    fill = (fill - 18) * .78 + 12
    fill = np.clip(np.round(fill / 5) * 5, 0, 255).astype(np.uint8)
    # The source crop itself contains a few pure-black void pixels. Lift those
    # to deep forest tones so the rectangular window has no black holes.
    fill = np.maximum(fill, np.array([7, 11, 10], dtype=np.uint8))

    mask = exterior_black_mask(im) > 0
    filled = im.copy()
    filled[mask] = fill[mask]
    Image.fromarray(filled).save(
        ROOT / 'assets' / 'profile-src' / 'cherry-garden-filled.webp',
        lossless=True,
        quality=100,
        method=6,
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    im = np.array(Image.open(SRC).convert('RGB'))
    write_filled_artwork(im)
    extract_petals(im)
    extract_lantern(im)
    extract_cat_blink(im)


if __name__ == '__main__':
    main()
