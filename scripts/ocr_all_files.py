#!/usr/bin/env python3
"""Render all pages of the 15 unprocessed PDFs to JPEG at 150 dpi, then OCR each with tesseract (eng, psm 4).

Work dir (persistent): /home/z/my-project/ocr_work/<key>/page-NNN.jpg + .txt
Re-running skips already-done pages (cached .txt).
"""
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

UPLOAD = "/home/z/my-project/upload"
WORK = "/home/z/my-project/ocr_work"

# key -> filename (15 files not yet processed)
FILES = {
    "2014may":  "LLB May 2014.pdf",
    "2015dec":  "LLB Dec 2015.pdf",
    "2016may":  "LLB May 2016.pdf",
    "2016nov":  "LLB Nov 2016.pdf",
    "2017may":  "LLB May 2017.pdf",
    "2017nov":  "LLB Nov 2017.pdf",
    "2018may":  "LLB May 2018-compressed.pdf",
    "2018nov":  "LLB Nov 2018-compressed.pdf",
    "2019nov":  "LLB Nov. 2019.pdf",
    "2020jul":  "LLB July 2020.pdf",
    "2021jul":  "LLB July 2021.pdf",
    "2022":     "LLB 3 year 2022.pdf",
    "2023":     "LLB 3 Year 2023.pdf",
    "2024may":  "LLB 3 Year May 2024.pdf",
    "2024dec":  "LL.B 3 year December 2024.pdf",
}


def render(key: str, pdf: str) -> None:
    outdir = os.path.join(WORK, key)
    os.makedirs(outdir, exist_ok=True)
    subprocess.run(
        ["pdftoppm", "-r", "150", "-jpeg", "-jpegopt", "quality=55",
         "-f", "1", "-l", "9999", os.path.join(UPLOAD, pdf), os.path.join(outdir, "page")],
        check=True,
    )
    n = len([f for f in os.listdir(outdir) if f.endswith(".jpg")])
    print(f"rendered {key}: {n} pages", flush=True)


def ocr_one(args):
    img, txt = args
    if os.path.exists(txt) and os.path.getsize(txt) > 0:
        return img, "cached"
    r = subprocess.run(
        ["tesseract", img, txt[:-4], "-l", "eng", "--psm", "4"],
        capture_output=True, text=True,
    )
    return img, r.returncode


def main():
    keys = sys.argv[1:] or list(FILES)
    for key in keys:
        d = os.path.join(WORK, key)
        if not os.path.isdir(d) or not any(f.endswith(".jpg") for f in os.listdir(d)):
            render(key, FILES[key])

    jobs = []
    for key in keys:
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
            if done % 50 == 0:
                print(f"  {done}/{len(jobs)}", flush=True)
    print("OCR complete", flush=True)


if __name__ == "__main__":
    main()
