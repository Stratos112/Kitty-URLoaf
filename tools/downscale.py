#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PANTS = ROOT / "assets" / "pants"
SRC, DST = 3250, 650

n = s = 0
for p in PANTS.rglob("*.png"):
    with Image.open(p) as im:
        if im.size != (SRC, SRC):
            s += 1
            continue
        out = im.convert("RGBA").resize((DST, DST), Image.LANCZOS)
    out.save(p, optimize=True)
    n += 1
print(f"downscaled {n}, skipped {s}")
