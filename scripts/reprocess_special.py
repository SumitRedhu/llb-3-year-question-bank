#!/usr/bin/env python3
"""Reprocess special-case scans:
  - 2020jul, 2021jul: pages rotated 90deg -> rotate back (CCW 90) and re-OCR
  - 2014may, 2019nov: 2-up landscape pages (two paper pages side-by-side) ->
        split into left/right halves, re-OCR each half as a logical page

Writes /home/z/my-project/ocr_work/logical_pages.json:
  {key: [ {label, pdf_page, op}, ... ]}   op in id | rot90ccw | left | right
Also writes blank-page detection results into blank_pages.json.
"""
import json
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor
from glob import glob

from PIL import Image, ImageStat

WORK = "/home/z/my-project/ocr_work"

ROTATED_FILES = ["2020jul", "2021jul"]        # whole file rotated
TWoup_FILES = ["2014may", "2019nov"]          # some/all landscape 2-up pages
CHECK_BLANK = ["2014may", "2017may", "2018nov", "2019nov", "2020jul", "2021jul", "2022"]


def ocr(img, txt):
    if os.path.exists(txt) and os.path.getsize(txt) > 0:
        return "cached"
    r = subprocess.run(["tesseract", img, txt[:-4], "-l", "eng", "--psm", "4"],
                       capture_output=True, text=True)
    return r.returncode


def _ocr_job(args):
    return ocr(*args)


def reprocess_rotated(key):
    d = os.path.join(WORK, key)
    logical = []
    for jpg in sorted(glob(os.path.join(d, "page-*.jpg"))):
        n = int(re.search(r"page-(\d+)", jpg).group(1))
        im = Image.open(jpg)
        im = im.rotate(90, expand=True)  # CCW 90
        im.save(jpg, quality=55)
        logical.append({"label": f"p{n:03d}", "pdf_page": n, "op": "rot90ccw"})
    # OCR all pages
    with ProcessPoolExecutor(max_workers=2) as ex:
        jobs = [(os.path.join(d, f"page-{n:02d}.jpg"), os.path.join(d, f"page-{n:02d}.txt"))
                for n in range(1, len(logical) + 1)]
        list(ex.map(_ocr_job, jobs))
    return logical


def reprocess_2up(key):
    d = os.path.join(WORK, key)
    logical = []
    jobs = []
    for jpg in sorted(glob(os.path.join(d, "page-*.jpg"))):
        n = int(re.search(r"page-(\d+)", jpg).group(1))
        im = Image.open(jpg)
        w, h = im.size
        if w > h * 1.05:  # landscape 2-up
            # keep original aside
            full = jpg.replace("page-", "full-")
            if not os.path.exists(full):
                os.rename(jpg, full)
            left = Image.open(full).crop((0, 0, w // 2, h))
            right = Image.open(full).crop((w // 2, 0, w, h))
            lf = os.path.join(d, f"page-{n:02d}a.jpg")
            rf = os.path.join(d, f"page-{n:02d}b.jpg")
            left.save(lf, quality=55)
            right.save(rf, quality=55)
            logical.append({"label": f"p{n:03d}a", "pdf_page": n, "op": "left"})
            logical.append({"label": f"p{n:03d}b", "pdf_page": n, "op": "right"})
            jobs.append((lf, lf[:-4] + ".txt"))
            jobs.append((rf, rf[:-4] + ".txt"))
        else:
            logical.append({"label": f"p{n:03d}", "pdf_page": n, "op": "id"})
            jobs.append((jpg, jpg[:-4] + ".txt"))
    with ProcessPoolExecutor(max_workers=2) as ex:
        list(ex.map(_ocr_job, jobs))
    return logical


def detect_blank(key):
    d = os.path.join(WORK, key)
    blanks = {}
    for jpg in sorted(glob(os.path.join(d, "page-*.jpg"))):
        im = Image.open(jpg).convert("L")
        stat = ImageStat.Stat(im)
        # fraction of near-white pixels
        hist = im.histogram()
        white = sum(hist[245:]) / sum(hist)
        blanks[os.path.basename(jpg)] = {"mean": round(stat.mean[0], 1), "white_frac": round(white, 3)}
    return blanks


def main():
    logical_pages = {}
    for key in ROTATED_FILES:
        d = os.path.join(WORK, key)
        # remove old txt so OCR re-runs
        for t in glob(os.path.join(d, "*.txt")):
            os.remove(t)
        logical_pages[key] = reprocess_rotated(key)
        print(f"{key}: rotated+OCR done, {len(logical_pages[key])} pages")

    for key in TWoup_FILES:
        d = os.path.join(WORK, key)
        logical_pages[key] = reprocess_2up(key)
        print(f"{key}: 2-up split done, {len(logical_pages[key])} logical pages")

    with open(os.path.join(WORK, "logical_pages.json"), "w") as f:
        json.dump(logical_pages, f, indent=1)

    blank = {k: detect_blank(k) for k in CHECK_BLANK}
    with open(os.path.join(WORK, "blank_pages.json"), "w") as f:
        json.dump(blank, f, indent=1)
    for k, pages in blank.items():
        suspicious = {p: v for p, v in pages.items()
                      if v["white_frac"] > 0.985 and v["mean"] > 250}
        print(f"{k}: {len(suspicious)} blank pages")


if __name__ == "__main__":
    main()
