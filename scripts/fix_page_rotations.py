#!/usr/bin/env python3
"""Detect and record per-page rotation for all files.

For each page whose OCR word-score is low, test PIL rotate 90 (CCW) and 270 (CW),
pick the orientation with the best English word score, and store the op in
ocr_work/page_rotations.json: {key: {"<page>": "ccw90"|"cw90"}}.
Re-OCR the fixed pages so the parser sees them upright.
"""
import json
import os
import re
import subprocess
from glob import glob

from PIL import Image

WORK = "/home/z/my-project/ocr_work"
EXCLUDE = {"2020jul", "2021jul"}  # raw dirs of reconstructed files

COMMON = re.compile(
    r"\b(the|and|law|of|following|explain|discuss|section|unit|marks|paper|"
    r"examination|question|answer|before|which|state|write|under|with|from|"
    r"any|are|that|this|been|its|for|not|may|shall|such|act|court|right|india|"
    r"hindu|muslim|contract|criminal|civil|evidence|property|family|semester|"
    r"course|year|roll|time|hours|maximum|attempt|questions|each|part|short|"
    r"notes|define|describe|various|provisions|case|help|decided|cases)\b", re.I)


def word_score(txt):
    return len(COMMON.findall(txt))


def ocr(img, base, psm="4"):
    subprocess.run(["tesseract", img, base, "-l", "eng", "--psm", psm],
                   capture_output=True)
    try:
        return open(base + ".txt", encoding="utf-8", errors="ignore").read()
    except FileNotFoundError:
        return ""


def main():
    rotations = {}
    for key in sorted(os.listdir(WORK)):
        d = os.path.join(WORK, key)
        if not os.path.isdir(d) or key in EXCLUDE:
            continue
        # skip dirs already handled (reconstructed + split halves derived from fixed sheets)
        if key.endswith("_rec"):
            continue
        fixed = {}
        for txt in sorted(glob(os.path.join(d, "page-*.txt"))):
            jpg = txt[:-4] + ".jpg"
            if not os.path.exists(jpg):
                continue
            t = open(txt, encoding="utf-8", errors="ignore").read()
            if len(t.strip()) >= 40 and word_score(t) >= 3:
                continue  # already fine
            # test rotations (use a downscaled copy for speed)
            base = os.path.basename(txt)[:-4]
            im = Image.open(jpg)
            im.thumbnail((1200, 1200))
            best, best_rot = word_score(t), None
            for name, rot in (("ccw90", 90), ("cw90", 270)):
                tmp = f"/tmp/_rot_{name}.jpg"
                im.rotate(rot, expand=True).save(tmp, quality=60)
                sc = word_score(ocr(tmp, f"/tmp/_rot_{name}"))
                if sc > best:
                    best, best_rot = sc, name
            if best_rot:
                fixed[base] = best_rot
                # rotate the full-res jpg in place and re-OCR
                full = Image.open(jpg).rotate(90 if best_rot == "ccw90" else 270,
                                              expand=True)
                full.save(jpg, quality=55)
                subprocess.run(["tesseract", jpg, txt[:-4], "-l", "eng", "--psm", "4"],
                               capture_output=True)
        if fixed:
            rotations[key] = fixed
            print(f"{key}: {len(fixed)} pages rotated -> {list(fixed.items())[:8]}")
    with open(os.path.join(WORK, "page_rotations.json"), "w") as f:
        json.dump(rotations, f, indent=1)
    print("page_rotations.json written")


if __name__ == "__main__":
    main()
