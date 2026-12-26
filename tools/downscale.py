#!/usr/bin/env python3
import re
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PANTS = ROOT / "assets" / "pants"
SRC, DST = 3250, 650

FIX_S, FIX_OX, FIX_OY = 533, 76, 84


def needs_fix(p):
    r = p.relative_to(PANTS).as_posix()
    return r.startswith("Chill/Head/Eyes/") or bool(re.search(r"/(Left|Right)Ear0[1-9]\.png$", r))


n = s = 0
for p in PANTS.rglob("*.png"):
    with Image.open(p) as im:
        if im.size != (SRC, SRC):
            s += 1
            continue
        im = im.convert("RGBA")
        if needs_fix(p):
            out = Image.new("RGBA", (DST, DST))
            out.paste(im.resize((FIX_S, FIX_S), Image.LANCZOS), (FIX_OX, FIX_OY))
        else:
            out = im.resize((DST, DST), Image.LANCZOS)
    out.save(p, optimize=True)
    n += 1
print(f"downscaled {n}, skipped {s}")
