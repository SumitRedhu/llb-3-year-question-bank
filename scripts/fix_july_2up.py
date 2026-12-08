#!/usr/bin/env python3
"""Handle the two July COVID-era files (2020jul, 2021jul):
- currently rotated so that most text is upright, but pages are landscape 2-up
  (two question-paper pages side by side)
- some sheets are additionally flipped 180
- split every sheet into left/right halves, OCR each half, build logical page list

Output: halves saved as page-NNa.jpg / page-NNb.jpg, logical_pages.json updated
(with op 'left'/'right' + extra key 'flip180' when the sheet was flipped).
"""
import json
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor
from glob import glob

from PIL import Image

WORK = "/home/z/my-project/ocr_work"
FILES = ["2020jul", "2021jul"]

GOOD_WORDS = re.compile(
    r"\b(roll|examination|semester|section|unit|explain|discuss|law|marks|paper)\b", re.I)


def ocr_txt(img, base):
    subprocess.run(["tesseract", img, base, "-l", "eng", "--psm", "4"],
                   capture_output=True)
    try:
        return open(base + ".txt", encoding="utf-8", errors="ignore").read()
    except FileNotFoundError:
        return ""


def ocr_job(args):
    img, txt = args
    subprocess.run(["tesseract", img, txt[:-4], "-l", "eng", "--psm", "4"],
                   capture_output=True)
    return 0


def score(txt):
    return len(GOOD_WORDS.findall(txt))


def main():
    with open(os.path.join(WORK, "logical_pages.json")) as f:
        logical_pages = json.load(f)

    for key in FILES:
        d = os.path.join(WORK, key)
        # remove old page txts and a/b files
        for f in os.listdir(d):
            if re.match(r"page-.*\.txt$", f) or re.match(r"page-\d+[ab]\.jpg$", f):
                os.remove(os.path.join(d, f))
        sheets = sorted(glob(os.path.join(d, "page-*.jpg")),
                        key=lambda p: int(re.search(r"page-(\d+)", p).group(1)))
        logical = []
        jobs = []
        for sheet in sheets:
            n = int(re.search(r"page-(\d+)", sheet).group(1))
            im = Image.open(sheet)
            w, h = im.size
            # detect 180 flip: OCR top-half of current vs flipped, pick better score
            crop_cur = im.crop((0, 0, w, h // 3))
            crop_flip = im.rotate(180).crop((0, 0, w, h // 3))
            t_cur = "/tmp/_c"; t_flip = "/tmp/_f"
            crop_cur.save("/tmp/_c.jpg", quality=70)
            crop_flip.save("/tmp/_f.jpg", quality=70)
            s_cur = score(ocr_txt("/tmp/_c.jpg", t_cur))
            s_flip = score(ocr_txt("/tmp/_f.jpg", t_flip))
            flipped = s_flip > s_cur
            if flipped:
                im = im.rotate(180)
                im.save(sheet, quality=55)
            # split into halves
            left = im.crop((0, 0, w // 2, h))
            right = im.crop((w // 2, 0, w, h))
            lf = os.path.join(d, f"page-{n:02d}a.jpg")
            rf = os.path.join(d, f"page-{n:02d}b.jpg")
            left.save(lf, quality=55)
            right.save(rf, quality=55)
            for hf, op in ((lf, "left"), (rf, "right")):
                logical.append({"label": f"p{n:03d}{'a' if op=='left' else 'b'}",
                                "pdf_page": n, "op": op,
                                "flip180": bool(flipped)})
                jobs.append((hf, hf[:-4] + ".txt"))
        with ProcessPoolExecutor(max_workers=2) as ex:
            list(ex.map(ocr_job, jobs))
        logical_pages[key] = logical
        print(f"{key}: {len(sheets)} sheets -> {len(logical)} halves "
              f"({sum(1 for x in logical if x['flip180'])} flipped sheets)")

    with open(os.path.join(WORK, "logical_pages.json"), "w") as f:
        json.dump(logical_pages, f, indent=1)


if __name__ == "__main__":
    main()
