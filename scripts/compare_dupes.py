#!/usr/bin/env python3
"""Compare suspect duplicate pages via average-hash similarity on 150dpi renders."""
from PIL import Image

def ahash(path, size=32):
    im = Image.open(path).convert("L").resize((size, size), Image.LANCZOS)
    px = list(im.getdata())
    avg = sum(px) / len(px)
    return [1 if p > avg else 0 for p in px]

def ham(a, b):
    return sum(x != y for x, y in zip(a, b))

MAY = "/tmp/ocr_work/may/page-%02d.jpg"

pairs = [
    ("may 66 vs 67", 66, 67),
    ("may 38 vs 87", 38, 87),
    ("may 39 vs 88", 39, 88),
    ("may 40 vs 89", 40, 89),
    ("may 45 vs 47", 45, 47),
    ("may 46 vs 48", 46, 48),
]

for label, a, b in pairs:
    ha, hb = ahash(MAY % a), ahash(MAY % b)
    d = ham(ha, hb)
    print(f"{label}: hamming distance {d}/1024  ({'SAME page' if d < 60 else 'DIFFERENT' if d > 120 else 'similar but not identical'})")
