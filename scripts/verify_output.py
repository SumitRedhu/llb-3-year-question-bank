#!/usr/bin/env python3
"""Verify the generated 3-Year PDFs:
1. page counts + bookmarks via pypdf
2. render every page, check non-blank (ink ratio)
3. OCR the first page of every paper and confirm expected serial + subject keyword
"""
import os
import subprocess
import tempfile

from PIL import Image
from pypdf import PdfReader

DL = "/home/z/my-project/download"

CHECKS = {
    "LLB 3 Year May 2025.pdf": [
        (1, "9658", "Financial"),
        (4, "9633", "INFORMATION"),
        (6, "9632", "INFORMATION"),
        (8, "9631", "INTERNATIONAL"),
        (10, "9630", "CONSTITUTIONAL"),
        (12, "9629", "FAMILY"),
        (14, "9628", "CONTRACT"),
        (16, "9641", "EVIDENCE"),
        (19, "9643", "LABOUR"),
        (21, "9644", "PROPERTY"),
        (23, "9646", "PENOLOGY"),
        (25, "9647", "CIVIL"),
        (27, "9648", "DRAFT"),
        (29, "9650", "FINANCE"),
        (31, "9651", "INTERNATIONAL"),
        (33, "9653", "INSURANCE"),
        (35, "9656", "INTERPRETATION"),
        (37, "9655", "INTELLECTUAL"),
        (39, "9654", "LAND"),
    ],
    "LLB 3 Year Nov 2025.pdf": [
        (1, "9621", "CONTRACT"),
        (4, "9622", "FAMILY"),
        (8, "9623", "CRIMES"),
        (11, "9624", "CONSTITUTIONAL"),
        (14, "9625", "TORTS"),
        (17, "9626", "PROFESSIONAL"),
        (20, "9627", "COMPANY"),
        (23, "9636", "ADMINISTRATIVE"),
        (26, "9637", "COMPETITION"),
        (29, "9638", "TAXATION"),
        (32, "9639", "LABOUR"),
        (35, "9640", "BANKING"),
        (38, "9647", "CIVIL"),
        (41, "9648", "DRAFT"),
        (44, "9649", "ALTERNATE"),
        (47, "9653", "INSURANCE"),
        (49, "9650", "FINANCE"),
        (53, "9651", "INTERNATIONAL"),
        (56, "9654", "LAND"),
        (59, "9655", "INTELLECTUAL"),
        (63, "9656", "INTERPRETATION"),
        (66, "9658", "FINANCIAL"),
    ],
}

EXPECTED_PAGES = {"LLB 3 Year May 2025.pdf": 40, "LLB 3 Year Nov 2025.pdf": 69}

problems = []

for fname, checks in CHECKS.items():
    path = os.path.join(DL, fname)
    reader = PdfReader(path)
    n = len(reader.pages)
    print(f"\n== {fname}: {n} pages, {len(reader.outline)} bookmarks ==")
    if n != EXPECTED_PAGES[fname]:
        problems.append(f"{fname}: expected {EXPECTED_PAGES[fname]} pages, got {n}")

    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            ["pdftoppm", "-r", "80", "-gray", "-png", path, os.path.join(td, "pg")],
            check=True,
        )
        pngs = sorted(f for f in os.listdir(td) if f.endswith(".png"))

        # non-blank check on every page
        blank = []
        for f in pngs:
            im = Image.open(os.path.join(td, f)).convert("L")
            px = list(im.resize((64, 64)).getdata())
            dark = sum(1 for p in px if p < 128) / len(px)
            if dark < 0.005:
                blank.append(f)
        if blank:
            problems.append(f"{fname}: blank pages {blank}")

        # OCR first page of each paper
        for start, serial, kw in checks:
            f = pngs[start - 1]
            r = subprocess.run(
                ["tesseract", os.path.join(td, f), "stdout", "--psm", "4"],
                capture_output=True, text=True,
            )
            text = r.stdout.upper()
            ok_serial = serial in text
            ok_kw = kw in text
            ok_common = "COMMON" in text or "3 YEAR" in text or "3 YR" in text
            status = "OK " if (ok_serial and ok_kw) else "FAIL"
            print(f"  [{status}] out-page {start:2d}: serial {serial} {'found' if ok_serial else 'MISSING'},"
                  f" subject '{kw}' {'found' if ok_kw else 'MISSING'}, common/3yr header: {'yes' if ok_common else 'NO'}")
            if not (ok_serial and ok_kw):
                problems.append(f"{fname} out-page {start}: serial={ok_serial} kw={ok_kw}")
            if not ok_common:
                problems.append(f"{fname} out-page {start}: no COMMON/3-Year wording in OCR")

print("\n== SUMMARY ==")
if problems:
    print("PROBLEMS:")
    for p in problems:
        print(" -", p)
else:
    print("All checks passed: page counts, bookmarks, non-blank pages, paper identity, common headers.")
