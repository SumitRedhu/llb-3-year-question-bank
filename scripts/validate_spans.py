#!/usr/bin/env python3
"""Validation pass:
1. Consecutive-page duplicate check across both PDFs (catch unnoticed double-scans).
2. For each planned 3-Year paper span, check continuation pages mention the paper serial.
"""
import os
import re
from PIL import Image

WORK = "/tmp/ocr_work"
FMT = {"may": "page-%02d.jpg", "nov": "page-%03d.jpg"}
TFMT = {"may": "page-%02d.txt", "nov": "page-%03d.txt"}
NPAGES = {"may": 95, "nov": 130}


def ahash(path, size=32):
    im = Image.open(path).convert("L").resize((size, size), Image.LANCZOS)
    px = list(im.getdata())
    avg = sum(px) / len(px)
    return [1 if p > avg else 0 for p in px]


def ham(a, b):
    return sum(x != y for x, y in zip(a, b))


# --- 1. consecutive duplicate scan
print("== consecutive duplicate check ==")
for key, n in NPAGES.items():
    prev = None
    for i in range(1, n + 1):
        p = os.path.join(WORK, key, FMT[key] % i)
        h = ahash(p)
        if prev is not None:
            d = ham(prev[1], h)
            if d < 45:
                print(f"  {key}: page {prev[0]} and {i} look like the SAME scan (d={d})")
        prev = (i, h)
print("  done")

# --- 2. span validation for included papers
MAY_PAPERS = [
    (38, 40, "9658"), (51, 52, "9633"), (53, 54, "9632"), (55, 56, "9631"),
    (57, 58, "9630"), (59, 60, "9629"), (61, 62, "9628"), (63, 65, "9641"),
    (69, 70, "9644"), (71, 72, "9646"), (77, 78, "9647"), (79, 80, "9648"),
    (81, 82, "9650"), (83, 84, "9651"), (85, 86, "9653"), (90, 91, "9656"),
    (92, 93, "9655"), (94, 95, "9654"),
]
NOV_PAPERS = [
    (50, 52, "9621"), (53, 56, "9622"), (57, 59, "9623"), (60, 62, "9624"),
    (63, 65, "9625"), (66, 68, "9626"), (69, 71, "9627"), (78, 80, "9636"),
    (81, 83, "9637"), (84, 86, "9638"), (87, 89, "9639"), (90, 92, "9640"),
    (99, 101, "9647"), (102, 104, "9648"), (105, 107, "9649"), (108, 109, "9653"),
    (110, 113, "9650"), (114, 116, "9651"), (117, 119, "9654"), (120, 123, "9655"),
    (124, 126, "9656"), (127, 130, "9658"),
]

print("== span validation (continuation pages must mention paper serial) ==")
for key, papers in (("may", MAY_PAPERS), ("nov", NOV_PAPERS)):
    for start, end, code in papers:
        missing = []
        for i in range(start, end + 1):
            t = open(os.path.join(WORK, key, TFMT[key] % i), encoding="utf-8", errors="replace").read()
            # allow OCR noise: match 3 of 4 digits loosely is risky; use exact + fuzzy variants
            if not re.search(code, t) and not re.search(code.replace("0", "[Oo]"), t):
                missing.append(i)
        flag = f"  WARNING pages without serial: {missing}" if missing else ""
        print(f"  {key} {code}: pages {start}-{end} ({end-start+1} pg){flag}")
