#!/usr/bin/env python3
"""Split rotated 2-up pages (already rotated upright in place) into a/b halves,
re-OCR each half, remove the combined page txt. Files: ocr_work/rotated_2up.json."""
import json
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

WORK = "/home/z/my-project/ocr_work"


def ocr_job(args):
    img, base = args
    subprocess.run(["tesseract", img, base, "-l", "eng", "--psm", "4"],
                   capture_output=True)
    return 0


def main():
    twoup = json.load(open(os.path.join(WORK, "rotated_2up.json")))
    jobs = []
    for key, pages in twoup.items():
        d = os.path.join(WORK, key)
        for pg in pages:
            n = int(re.search(r"(\d+)", pg).group(1))
            # 2 or 3 digit naming
            for cand in (f"page-{n:03d}", f"page-{n:02d}"):
                jpg = os.path.join(d, cand + ".jpg")
                if os.path.exists(jpg):
                    break
            else:
                continue
            im = Image.open(jpg)
            w, h = im.size
            im.crop((0, 0, w // 2, h)).save(os.path.join(d, cand + "a.jpg"), quality=55)
            im.crop((w // 2, 0, w, h)).save(os.path.join(d, cand + "b.jpg"), quality=55)
            # remove combined txt so logical lists use the halves
            for cand2 in (f"page-{n:03d}", f"page-{n:02d}"):
                t = os.path.join(d, cand2 + ".txt")
                if os.path.exists(t):
                    os.remove(t)
            jobs.append((os.path.join(d, cand + "a.jpg"), os.path.join(d, cand + "a")))
            jobs.append((os.path.join(d, cand + "b.jpg"), os.path.join(d, cand + "b")))
        print(f"{key}: split {len(pages)} pages")
    with ProcessPoolExecutor(max_workers=2) as ex:
        list(ex.map(ocr_job, jobs))
    print(f"OCR of {len(jobs)} halves done")


if __name__ == "__main__":
    main()
