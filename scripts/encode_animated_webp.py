#!/usr/bin/env python3
"""Encode captured RGBA PNG frames as a looping animated WebP."""

import sys
from pathlib import Path
from PIL import Image

if len(sys.argv) != 5:
    raise SystemExit('usage: encode_animated_webp.py FRAMES_DIR OUT_WEBP FRAME_COUNT DURATION_MS')

frames_dir = Path(sys.argv[1])
out_path = Path(sys.argv[2])
frame_count = int(sys.argv[3])
duration = int(sys.argv[4])

frames = []
for index in range(frame_count):
    path = frames_dir / f'frame-{index:03d}.png'
    frames.append(Image.open(path).convert('RGBA'))

if len({im.size for im in frames}) != 1:
    raise SystemExit('frame sizes do not match')

frames[0].save(
    out_path,
    save_all=True,
    append_images=frames[1:],
    duration=[duration] * frame_count,
    loop=0,
    quality=80,
    method=6,
)
print(f'{out_path.name} {out_path.stat().st_size / 1024:.1f}kb {frame_count} frames')
