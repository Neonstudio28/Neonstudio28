#!/usr/bin/env python3
"""Combine the transparent terminal frames into a small blinking APNG."""
import sys
from PIL import Image

if len(sys.argv) != 4:
    raise SystemExit('usage: make_apng.py OPEN_PNG CLOSED_PNG OUT_PNG')

open_path, closed_path, out_path = sys.argv[1:]
open_frame = Image.open(open_path).convert('RGBA')
closed_frame = Image.open(closed_path).convert('RGBA')
if open_frame.size != closed_frame.size:
    raise SystemExit('frame sizes do not match')

open_frame.save(
    out_path,
    save_all=True,
    append_images=[closed_frame],
    duration=[5200, 180],
    loop=0,
    disposal=[0, 0],
    blend=[0, 0],
    optimize=True,
)
