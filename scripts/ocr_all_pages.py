#!/usr/bin/env python3
"""Render all pages of both PDFs to JPEG at 150 dpi, then OCR each with tesseract (eng).

Outputs:
  /tmp/ocr_work/may/page-NNN.jpg + page-NNN.txt
  /tmp/ocr_work/nov/page-NNN.txt
"""
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor

UPLOAD = "/home/z/my-project/upload"
WORK = "/tmp/ocr_work"

FILES = {
    "may": os.path.join(UPLOAD, "LLB 5 Year _ 3 Year May 2025.pdf"),
    "nov": os.path.join(UPLOAD, "LLB 5 Year _ 3 Year Nov 2025.pdf"),
}


def render(key: str, pdf: str) -> None:
    outdir = os.path.join(WORK, key)
    os.makedirs(outdir, exist_ok=True)
    subprocess.run(
        ["pdftoppm", "-r", "150", "-jpeg", "-jpegopt", "quality=55",
         "-f", "1", "-l", "9999", pdf, os.path.join(outdir, "page")],
        check=True,
    )
    print(f"rendered {key}: {len(os.listdir(outdir))} files", flush=True)


def ocr_one(args):
    img, txt = args
    if os.path.exists(txt):
        return img, "cached"
    r = subprocess.run(
        ["tesseract", img, txt[:-4], "-l", "eng", "--psm", "4"],
        capture_output=True, text=True,
    )
    return img, r.returncode


def main():
    for key, pdf in FILES.items():
        d = os.path.join(WORK, key)
        if not os.path.isdir(d) or not os.listdir(d):
            render(key, pdf)

    jobs = []
    for key in FILES:
        d = os.path.join(WORK, key)
        for f in sorted(os.listdir(d)):
            if f.endswith(".jpg"):
                jobs.append((os.path.join(d, f), os.path.join(d, f[:-4] + ".txt")))

    print(f"OCR jobs: {len(jobs)}", flush=True)
    done = 0
    with ProcessPoolExecutor(max_workers=2) as ex:
        for img, rc in ex.map(ocr_one, jobs, chunksize=4):
            done += 1
            if rc not in (0, "cached"):
                print(f"WARN {img} rc={rc}", flush=True)
            if done % 25 == 0:
                print(f"  {done}/{len(jobs)}", flush=True)
    print("OCR complete", flush=True)


if __name__ == "__main__":
    main()
