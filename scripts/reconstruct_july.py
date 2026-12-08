#!/usr/bin/env python3
"""Reconstruct true page order for the two July 2-up files.

Sheet classification via ink-profile: a clean white gutter at the centre ->
2-up (two pages side-by-side); continuous ink across the centre -> one
full-width page. Page numbers come from footer codes ('9622_3150 (2) RD-3218'),
with (20)/(19) year-parens excluded and 'P.T.O.' => page 1. Papers are ordered
by first appearance, pages by footer number; pages without a readable footer
keep their sheet position inside the same paper.

Writes ocr_work/<key>_rec/page-NN.jpg + .txt and recon_map.json for PDF extraction.
"""
import json
import os
import re
import subprocess
from glob import glob

import numpy as np
from PIL import Image

WORK = "/home/z/my-project/ocr_work"
ROT = {"2020jul": "ccw90", "2021jul": "cw90"}

RE_PAPER = re.compile(r"(9[4-9]\d{2})\s*[-_ ]{0,3}([A-Z])?")
RE_PAGENO = re.compile(r"\(\s*([0-9]{1,2})\s*\)")
RE_PTO = re.compile(r"P\.?\s*T\.?\s*O", re.I)


def read(p):
    try:
        return open(p, encoding="utf-8", errors="ignore").read()
    except FileNotFoundError:
        return ""


def footer_info(txt):
    """(paper, page, complete) from the tail of a page's OCR text."""
    tail = txt[-400:]
    pm = RE_PAPER.findall(tail)
    pto = bool(RE_PTO.search(tail))
    pg = [int(x) for x in RE_PAGENO.findall(tail) if int(x) <= 12]
    if pm and pg:
        paper = pm[-1][0] + (pm[-1][1] or "")
        return paper, pg[-1], True
    if pm and pto:
        return pm[-1][0] + (pm[-1][1] or ""), 1, True
    paper = (pm[-1][0] + (pm[-1][1] or "")) if pm else None
    return paper, None, False


def has_centre_gutter(im):
    """True if the ink profile has a deep dip at the sheet centre (2-up gutter)."""
    g = np.asarray(im.convert("L").resize((400, 560)))
    dark = (g < 160).mean(axis=0)
    k = np.ones(9) / 9
    prof = np.convolve(dark, k, mode="same")
    cmin = prof[180:220].min()
    ref = np.median(np.concatenate([prof[100:140], prof[260:300]]))
    return cmin < 0.35 * max(ref, 1e-6)


def main():
    recon = {}
    for key in ROT:
        d = os.path.join(WORK, key)
        sheets = [s for s in sorted(glob(os.path.join(d, "page-*.jpg")),
                                    key=lambda p: int(re.search(r"page-(\d+)", p).group(1)))
                  if not re.search(r"page-\d+[ab]\.jpg$", s)]
        pages = []
        for sheet in sheets:
            n = int(re.search(r"page-(\d+)", sheet).group(1))
            im = Image.open(sheet)
            w, h = im.size
            two_up = has_centre_gutter(im)
            if two_up:
                for half, x0, x1 in (("a", 0, w // 2), ("b", w // 2, w)):
                    t = read(os.path.join(d, f"page-{n:02d}{half}.txt"))
                    if len(t.strip()) < 20:
                        continue  # blank half
                    f = footer_info(t)
                    pages.append({"sheet": n, "half": half, "paper": f[0],
                                  "pageno": f[1], "foot_ok": f[2]})
            else:
                # full-width single page: OCR the whole sheet
                base = os.path.join(d, f"full-{n:02d}")
                if not os.path.exists(base + ".txt"):
                    subprocess.run(["tesseract", sheet, base, "-l", "eng", "--psm", "4"],
                                   capture_output=True)
                t = read(base + ".txt")
                f = footer_info(t)
                pages.append({"sheet": n, "half": "full", "paper": f[0],
                              "pageno": f[1], "foot_ok": f[2]})

        # fill missing paper attributions: prefer the NEXT sheet's paper
        # (odd sheets carry a paper's page 1; the following sheet has pages 2,3)
        sheet_papers = {}
        for p in pages:
            sheet_papers.setdefault(p["sheet"], set()).add(p["paper"])
        for i, p in enumerate(pages):
            if not p["paper"]:
                cand = None
                for ds in (1, -1, 2, -2):
                    cand_set = {x for x in sheet_papers.get(p["sheet"] + ds, set()) if x}
                    if len(cand_set) == 1:
                        cand = cand_set.pop()
                        break
                p["paper"] = cand
        # paper order by first appearance
        order = {}
        for p in pages:
            if p["paper"] and p["paper"] not in order:
                order[p["paper"]] = len(order)
        for p in pages:
            p["paper_seq"] = order.get(p["paper"], 999)
        # infer missing page numbers: smallest missing integer in the paper
        from collections import defaultdict
        by_paper = defaultdict(list)
        for p in pages:
            by_paper[p["paper"]].append(p)
        for paper, ps in by_paper.items():
            known = {p["pageno"] for p in ps if p["pageno"] is not None}
            n_none = sum(1 for p in ps if p["pageno"] is None)
            missing = [n for n in range(1, max(known, default=1) + n_none + 1)
                       if n not in known]
            # physical order within the paper (sheet, half)
            ps_sorted_phys = sorted(ps, key=lambda q: (q["sheet"], q["half"]))
            mi = 0
            for q in ps_sorted_phys:
                if q["pageno"] is None and mi < len(missing):
                    q["pageno"] = missing[mi]
                    mi += 1
        pages_sorted = sorted(
            pages, key=lambda p: (p["paper_seq"], p["pageno"] or 999, p["sheet"]))

        out_dir = os.path.join(WORK, key + "_rec")
        os.makedirs(out_dir, exist_ok=True)
        cmap = []
        for i, p in enumerate(pages_sorted, 1):
            sheet_img = os.path.join(d, f"page-{p['sheet']:02d}.jpg")
            im = Image.open(sheet_img)
            w, h = im.size
            if p["half"] == "full":
                crop = None
                txt_src = os.path.join(d, f"full-{p['sheet']:02d}.txt")
            elif p["half"] == "a":
                im = im.crop((0, 0, w // 2, h))
                crop = [0.0, 0.0, 0.5, 1.0]
                txt_src = os.path.join(d, f"page-{p['sheet']:02d}a.txt")
            else:
                im = im.crop((w // 2, 0, w, h))
                crop = [0.5, 0.0, 1.0, 1.0]
                txt_src = os.path.join(d, f"page-{p['sheet']:02d}b.txt")
            out_img = os.path.join(out_dir, f"page-{i:02d}.jpg")
            im.save(out_img, quality=55)
            if os.path.exists(txt_src):
                subprocess.run(["cp", txt_src, os.path.join(out_dir, f"page-{i:02d}.txt")])
            else:
                base = os.path.join(out_dir, f"page-{i:02d}")
                subprocess.run(["tesseract", out_img, base, "-l", "eng", "--psm", "4"],
                               capture_output=True)
            cmap.append({"pdf_page": p["sheet"], "rotate": ROT[key], "crop": crop,
                         "paper": p["paper"], "pageno": p["pageno"],
                         "half": p["half"]})
        recon[key] = cmap
        print(f"{key}: {len(sheets)} sheets -> {len(pages_sorted)} pages; "
              f"papers: {sorted(order, key=order.get)}")

    with open(os.path.join(WORK, "recon_map.json"), "w") as f:
        json.dump(recon, f, indent=1)
    print("recon_map.json written")


if __name__ == "__main__":
    main()
