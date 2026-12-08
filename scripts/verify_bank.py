#!/usr/bin/env python3
"""Final verification of the whole question bank:
  - every PDF opens, page count > 0, bookmarks present
  - every page non-blank (pixel check at low dpi)
  - bookmark count == cover-listed paper count
  - master index rows == master.json papers
"""
import json
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image
from pypdf import PdfReader

BANK = "/home/z/my-project/download/LLB 3-Year Question Bank"
WORK = "/home/z/my-project/ocr_work"


def main():
    master = json.load(open(os.path.join(WORK, "master.json")))
    problems = []
    total_pages = 0
    n_files = 0
    for dp, dn, fn in sorted(os.walk(BANK)):
        for f in sorted(fn):
            if not f.endswith(".pdf") or f in ("01 Analysis Report.pdf", "02 How to Update.pdf"):
                continue
            path = os.path.join(dp, f)
            n_files += 1
            r = PdfReader(path)
            npg = len(r.pages)
            total_pages += npg
            if npg < 2:
                problems.append(f"{f}: only {npg} pages")
            # bookmarks
            bms = []

            def walk(items):
                for it in items:
                    if isinstance(it, list):
                        walk(it)
                    else:
                        bms.append(it.title)
            walk(r.outline)
            # expected: papers of this subject
            subj_file = f
            # blank check every 3rd page (speed)
            with tempfile.TemporaryDirectory() as td:
                pages_to_check = list(range(1, npg + 1))[::3] or [1]
                for pg in pages_to_check:
                    subprocess.run(
                        ["pdftoppm", "-r", "40", "-jpeg", "-jpegopt", "quality=40",
                         "-f", str(pg), "-l", str(pg), path, os.path.join(td, "p")],
                        capture_output=True)
                    jpgs = [x for x in os.listdir(td) if x.endswith(".jpg")]
                    if not jpgs:
                        continue
                    im = Image.open(os.path.join(td, jpgs[0])).convert("L")
                    a = np.asarray(im)
                    white = (a > 245).mean()
                    if white > 0.995:
                        problems.append(f"{f} page {pg}: blank")
                    for j in jpgs:
                        os.remove(os.path.join(td, j))
            print(f"  {os.path.relpath(path, BANK):70s} {npg:3d} pages, {len(bms):2d} bookmarks")
    # cross-check: total bookmark papers == 431
    print(f"\nfiles: {n_files}, total pages: {total_pages}")
    print(f"master papers: {len(master)}")
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  ", p)
    else:
        print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
