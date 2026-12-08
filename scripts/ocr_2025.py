#!/usr/bin/env python3
"""Re-OCR the two 2025 source PDFs into the persistent work dir (May/Nov 2025 keys).

Same settings as ocr_all_files.py: 150 dpi JPEG, tesseract eng psm 4.
Output: /home/z/my-project/ocr_work/<key>/page-NN.jpg + .txt (pdftoppm padding).
Caches existing .txt files; safe to re-run.
"""
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

UPLOAD = "/home/z/my-project/upload"
WORK = "/home/z/my-project/ocr_work"

FILES = {
    "May 2025": "LLB 5 Year _ 3 Year May 2025.pdf",
    "Nov 2025": "LLB 5 Year _ 3 Year Nov 2025.pdf",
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
            if done % 25 == 0:
                print(f"  {done}/{len(jobs)}", flush=True)
    print("OCR complete", flush=True)


if __name__ == "__main__":
    main()
