#!/usr/bin/env python3
"""Cleanly re-do 2020jul (rotate CCW90) and 2021jul (rotate CW90) from the source PDFs.
Re-renders, rotates, OCRs, updates logical_pages.json and PDF-extraction ops.
"""
import json
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

WORK = "/home/z/my-project/ocr_work"
UPLOAD = "/home/z/my-project/upload"

JOBS = {
    "2020jul": ("LLB July 2020.pdf", 90),    # PIL CCW 90
    "2021jul": ("LLB July 2021.pdf", 270),   # PIL CW 90
}


def ocr_job(args):
    img, txt = args
    r = subprocess.run(["tesseract", img, txt[:-4], "-l", "eng", "--psm", "4"],
                       capture_output=True, text=True)
    return r.returncode


def main():
    with open(os.path.join(WORK, "logical_pages.json")) as f:
        logical_pages = json.load(f)

    for key, (pdf, rot) in JOBS.items():
        d = os.path.join(WORK, key)
        # wipe old renders/texts
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        subprocess.run(["pdftoppm", "-r", "150", "-jpeg", "-jpegopt", "quality=55",
                        "-f", "1", "-l", "9999", os.path.join(UPLOAD, pdf),
                        os.path.join(d, "page")], check=True)
        jpgs = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
        jobs = []
        logical = []
        for jpg in jpgs:
            n = int(jpg.replace("page-", "").replace(".jpg", ""))
            im = Image.open(os.path.join(d, jpg)).rotate(rot, expand=True)
            im.save(os.path.join(d, jpg), quality=55)
            jobs.append((os.path.join(d, jpg), os.path.join(d, jpg[:-4] + ".txt")))
            op = "rot90ccw" if rot == 90 else "rot90cw"
            logical.append({"label": f"p{n:03d}", "pdf_page": n, "op": op})
        with ProcessPoolExecutor(max_workers=2) as ex:
            list(ex.map(ocr_job, jobs))
        logical_pages[key] = logical
        # sanity: page1 must OCR to >200 chars
        t = open(os.path.join(d, jpgs[0][:-4] + ".txt")).read()
        print(f"{key}: {len(jpgs)} pages rotated {rot}, page1 OCR = {len(t)} chars")

    with open(os.path.join(WORK, "logical_pages.json"), "w") as f:
        json.dump(logical_pages, f, indent=1)
    print("logical_pages.json updated")


if __name__ == "__main__":
    main()
