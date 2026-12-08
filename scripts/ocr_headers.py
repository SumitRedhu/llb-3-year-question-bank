#!/usr/bin/env python3
"""Re-OCR the header region (top ~30%) of each paper's first page at 300 dpi.

FIRST_PAGES were detected from the 150-dpi full-page OCR pass.
Output: /tmp/ocr_work/<key>/hdr-<page>.txt
"""
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageOps

WORK = "/tmp/ocr_work"
UPLOAD = "/home/z/my-project/upload"

PDFS = {
    "may": os.path.join(UPLOAD, "LLB 5 Year _ 3 Year May 2025.pdf"),
    "nov": os.path.join(UPLOAD, "LLB 5 Year _ 3 Year Nov 2025.pdf"),
}

FIRST_PAGES = {
    "may": [1, 3, 8, 11, 14, 16, 18, 21, 23, 27, 29, 32, 34, 36, 38, 41, 43, 45, 47, 49,
            51, 53, 55, 57, 59, 61, 63, 66, 67, 69, 71, 73, 77, 79, 81, 83, 85, 87, 90, 92, 94],
    "nov": [1, 2, 4, 8, 11, 14, 17, 20, 23, 26, 29, 31, 35, 38, 41, 44, 47, 50, 53, 57, 60,
            63, 66, 69, 72, 75, 78, 81, 84, 87, 90, 93, 96, 99, 102, 105, 108, 110, 114,
            117, 120, 124, 127],
}


def process(args):
    key, page = args
    pdf = PDFS[key]
    img_path = os.path.join(WORK, key, f"hdr-{page:03d}")
    # render only the needed page at 300 dpi
    subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-f", str(page), "-l", str(page),
                    pdf, img_path], check=True, capture_output=True)
    # find produced file
    produced = [f for f in os.listdir(os.path.dirname(img_path) or ".")
                if f.startswith(f"hdr-{page:03d}") and f.endswith(".png")]
    png = os.path.join(WORK, key, produced[0])
    im = Image.open(png)
    w, h = im.size
    # header = top 32% of page
    crop = im.crop((0, 0, w, int(h * 0.32)))
    # upscale x2 for better OCR of small print
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
    crop = ImageOps.autocontrast(crop)
    crop_path = png.replace(".png", "-crop.png")
    crop.save(crop_path)
    txt_path = os.path.join(WORK, key, f"hdr-{page:03d}.txt")
    r = subprocess.run(["tesseract", crop_path, txt_path[:-4], "-l", "eng", "--psm", "6"],
                       capture_output=True, text=True)
    for p in (png, crop_path):
        try:
            os.remove(p)
        except OSError:
            pass
    return key, page, r.returncode


def main():
    jobs = [(k, p) for k, pages in FIRST_PAGES.items() for p in pages]
    with ProcessPoolExecutor(max_workers=2) as ex:
        for key, page, rc in ex.map(process, jobs):
            if rc != 0:
                print(f"WARN {key} p{page} rc={rc}", flush=True)
    print(f"done {len(jobs)} headers")


if __name__ == "__main__":
    main()
