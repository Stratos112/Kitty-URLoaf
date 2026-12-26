#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PANTS = ROOT / "assets" / "pants"
OUT = PANTS / "manifest.json"

m = {}
for d in sorted([PANTS, *[p for p in PANTS.rglob("*") if p.is_dir()]]):
    fs = sorted(f.relative_to(PANTS).as_posix() for f in d.iterdir() if f.suffix == ".png")
    if fs:
        m[d.relative_to(PANTS).as_posix() or "."] = fs
OUT.write_text(json.dumps(m, indent=1))
print(f"{sum(map(len, m.values()))} frames in {len(m)} folders -> {OUT.relative_to(ROOT)}")
