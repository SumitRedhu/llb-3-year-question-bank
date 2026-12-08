#!/usr/bin/env python3
"""Build the student-facing Question Bank:

  download/LLB 3-Year Question Bank/
    Year 1 - Semester 1/<NN> <Subject> (Code) - All Papers.pdf
    ...
    Year 3 - Semester 6/...

Each subject PDF = cover page + every session's paper (2015-2025) in
chronological order, with a bookmark per session. Old/New syllabus variants
are kept as separate papers and noted in bookmarks.

Page extraction:
  - normal pages: pypdf copy
  - pages fixed for rotation: pypdf copy + /Rotate
  - 2-up halves (2019nov a/b): pypdf copy + mediabox crop
  - July 2020/2021 (rotated 2-up): 300-dpi render + PIL transform + img2pdf
"""
import io
import json
import os
import re
import shutil
import subprocess
import tempfile

import img2pdf
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

WORK = "/home/z/my-project/ocr_work"
UPLOAD = "/home/z/my-project/upload"
BANK = "/home/z/my-project/download/LLB 3-Year Question Bank"

YEAR_OF_SEM = {"1st": ("Year 1", "Semester 1"), "2nd": ("Year 1", "Semester 2"),
               "3rd": ("Year 2", "Semester 3"), "4th": ("Year 2", "Semester 4"),
               "5th": ("Year 3", "Semester 5"), "6th": ("Year 3", "Semester 6")}

# subject display order per semester = course paper-code order
SUBJ_ORDER = {
    "1st": ["Law of Contract", "Family Law-I", "Law of Crimes-I", "Constitutional Law-I",
            "Law of Torts", "Professional Ethics and Professional Accounting System",
            "Company Law"],
    "2nd": ["Special Contract", "Family Law-II", "Constitutional Law-II",
            "Public International Law", "Right to Information Law",
            "Information Technology (Cyber Law)"],
    "3rd": ["Jurisprudence", "Law of Crimes-II", "Administrative Law", "Competition Law",
            "Principles of Taxation Law", "Labour and Industrial Law-I",
            "Banking Law including Negotiable Instruments Act"],
    "4th": ["Law of Evidence", "Environmental Law", "Labour and Industrial Law-II",
            "Property Law", "Equity and Trust", "Penology and Victimology"],
    "5th": ["Civil Procedure Code and Limitation", "Drafting, Pleading and Conveyancing",
            "Alternate Dispute Resolution Systems (ADR)", "Law of Corporate Finance",
            "Private International Law", "Foreign Trade Law", "Insurance Law"],
    "6th": ["Land Law, Tenancy and Panchayat Laws", "Intellectual Property Law",
            "Interpretation of Statutes and Principles of Legislation",
            "Financial Market Regulations"],
}


def cover_page(subject, sem, papers):
    """Simple A4 cover listing sessions included."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4
    year, semname = YEAR_OF_SEM[sem]
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(W / 2, H - 90, subject)
    c.setFont("Helvetica", 15)
    c.drawCentredString(W / 2, H - 120, f"LL.B. (Hons.) 3-Year Course - {year} / {semname}")
    c.setFont("Helvetica", 12)
    c.drawCentredString(W / 2, H - 145, "Question Papers Archive - Chhotu Ram Law College, Rohtak")
    y = H - 200
    c.setFont("Helvetica-Bold", 13)
    c.drawString(70, y, "Papers included in this file (oldest to newest):")
    y -= 22
    c.setFont("Helvetica", 11)
    for p in papers:
        line = f"{p['session']:<10s}  Paper No. {p['paper_no']}"
        if p.get("variant"):
            line += f"   [{p['variant']}]"
        c.drawString(80, y, line)
        y -= 16
        if y < 60:
            break
    y -= 14
    c.setFont("Helvetica-Oblique", 10)
    c.drawString(70, y, "Scanned question papers as supplied by the college library; "
                        "papers marked Old/New follow different syllabus schemes.")
    c.showPage()
    c.save()
    buf.seek(0)
    return PdfReader(buf).pages[0]


class PageSource:
    """Extracts a single page (with transforms) from a source PDF as a pypdf page."""

    def __init__(self):
        self.readers = {}
        self.rotations = json.load(open(os.path.join(WORK, "page_rotations.json")))
        self.recon = json.load(open(os.path.join(WORK, "recon_map.json")))
        self.rotated_2up = json.load(open(os.path.join(WORK, "rotated_2up.json")))

    def reader(self, src):
        if src not in self.readers:
            self.readers[src] = PdfReader(os.path.join(UPLOAD, src))
        return self.readers[src]

    def render_300(self, src, page_no):
        """Render a source PDF page at 300 dpi; disk-cached. Returns a PIL image."""
        cache_dir = os.path.join(WORK, "render300")
        os.makedirs(cache_dir, exist_ok=True)
        cache = os.path.join(cache_dir, f"{re.sub(r'[^A-Za-z0-9]', '_', src)}-{page_no:04d}.jpg")
        if not os.path.exists(cache):
            with tempfile.TemporaryDirectory() as td:
                subprocess.run(
                    ["pdftoppm", "-r", "300", "-jpeg", "-jpegopt", "quality=80",
                     "-f", str(page_no), "-l", str(page_no),
                     os.path.join(UPLOAD, src), os.path.join(td, "p")],
                    check=True, capture_output=True)
                jpgs = [f for f in os.listdir(td) if f.endswith(".jpg")]
                shutil.copy(os.path.join(td, jpgs[0]), cache)
        return Image.open(cache)

    def _im_page(self, im):
        """Single PIL image -> pypdf page at true 300 dpi size."""
        pdf_bytes = img2pdf.convert(
            [_im_to_jpg_bytes(im)],
            layout_fun=img2pdf.get_fixed_dpi_layout_fun((300, 300)))
        return PdfReader(io.BytesIO(pdf_bytes)).pages[0]

    def get_page(self, rec):
        """rec: master record; returns list of pypdf PageObjects."""
        key = rec["key"]
        src = rec["src_file"]
        r = self.reader(src)
        rot2up = self.rotated_2up.get(key, set())
        out = []
        for pg, suf in rec["pages"]:
            base = f"page-{pg:02d}" if pg < 100 else f"page-{pg:03d}"
            rot = self.rotations.get(key, {}).get(base)
            if key in ("2020jul_rec", "2021jul_rec"):
                ent = self.recon[key.replace("_rec", "")][pg - 1]
                im = self.render_300(src, ent["pdf_page"])
                if ent.get("rotate") == "ccw90":
                    im = im.rotate(90, expand=True)
                elif ent.get("rotate") == "cw90":
                    im = im.rotate(270, expand=True)
                crop = ent.get("crop")
                if crop:
                    w, h = im.size
                    im = im.crop((int(crop[0] * w), int(crop[1] * h),
                                  int(crop[2] * w), int(crop[3] * h)))
                out.append(self._im_page(im))
                continue
            if suf in ("a", "b") and (base in rot2up or f"page-{pg:03d}" in rot2up
                                      or f"page-{pg:02d}" in rot2up):
                # half of a rotated 2-up page: image-based render+rotate+crop
                im = self.render_300(src, pg)
                if rot == "ccw90":
                    im = im.rotate(90, expand=True)
                elif rot == "cw90":
                    im = im.rotate(270, expand=True)
                w, h = im.size
                im = im.crop((0, 0, w // 2, h)) if suf == "a" else im.crop((w // 2, 0, w, h))
                out.append(self._im_page(im))
                continue
            # pypdf-based
            page = r.pages[pg - 1]
            if rot == "ccw90":
                page.rotate(270)
            elif rot == "cw90":
                page.rotate(90)
            if suf in ("a", "b"):
                # 2-up half of an unrotated landscape page: mediabox crop
                w = float(page.mediabox.width)
                if suf == "a":
                    page.mediabox.upper_right = (w / 2, float(page.mediabox.height))
                else:
                    page.mediabox.lower_left = (w / 2, 0)
            out.append(page)
        return out


def _im_to_jpg_bytes(im):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=80)
    return buf.getvalue()


def main():
    master = json.load(open(os.path.join(WORK, "master.json")))
    if os.path.isdir(BANK):
        shutil.rmtree(BANK)
    os.makedirs(BANK)
    ps = PageSource()

    for sem, subjects in SUBJ_ORDER.items():
        year, semname = YEAR_OF_SEM[sem]
        d = os.path.join(BANK, f"{year} - {semname}")
        os.makedirs(d, exist_ok=True)
        # include any subject not in the canonical order (safety)
        extra = [s for s in {p["subject"] for p in master if p["sem"] == sem}
                 if s not in subjects and s]
        for idx, subj in enumerate(subjects + sorted(extra), 1):
            papers = [p for p in master if p["sem"] == sem and p["subject"] == subj]
            if not papers:
                continue
            papers.sort(key=lambda p: p["session_sort"])
            w = PdfWriter()
            w.add_page(cover_page(subj, sem, papers))
            for p in papers:
                first = len(w.pages)
                for pg in ps.get_page(p):
                    w.add_page(pg)
                bm = f"{p['session']} - {subj} (Paper {p['paper_no']}"
                if p.get("variant"):
                    bm += f", {p['variant']}"
                bm += ")"
                w.add_outline_item(bm, first)
            code = (papers[0].get("code") or "").split(" ")[0].replace("/", "-")
            name = f"{idx:02d} {subj}"
            if code:
                name += f" (Paper {code})"
            yrs = f"{papers[0]['session'].split()[-1]}-{papers[-1]['session'].split()[-1]}"
            safe = re.sub(r"[^\w\s,()&-]", "", name).strip()
            out = os.path.join(d, f"{safe} - {yrs}.pdf")
            with open(out, "wb") as f:
                w.write(f)
            print(f"{sem} {subj[:40]:42s} {len(papers):2d} papers, {len(w.pages):3d} pages -> {os.path.basename(out)}")

    print("done")


if __name__ == "__main__":
    main()
