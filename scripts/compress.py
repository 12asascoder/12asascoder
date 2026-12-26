#!/usr/bin/env python3
"""Turns preview GIFs into animated WebP, several times smaller.  Needs Pillow.
Run after adding a GIF: python3 scripts/compress.py assets/projects/name.gif"""
import sys
from pathlib import Path
from PIL import Image

for path in map(Path, sys.argv[1:]):
    gif, frames, times = Image.open(path), [], []
    for i in range(gif.n_frames):
        gif.seek(i)
        frames.append(gif.convert("RGB"))
        times.append(gif.info.get("duration", 100))
    out = path.with_suffix(".webp")
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=times, loop=0, quality=60, method=6)
    print(f"{path.name}: {path.stat().st_size // 1024} KB -> {out.stat().st_size // 1024} KB")
