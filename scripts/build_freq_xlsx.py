#!/usr/bin/env python3
"""Build '03 Repeated Questions - Frequency Analysis.xlsx' for the LL.B. bank.

Sheets: Summary (KPIs + top-15 + chart), Semester 1..6 (repeated questions,
freq>=2), Hot Topics (short-note topics freq>=3), Review (live cross-checks).
Design: xlsx skill design system (templates/base.py), professional palette.
"""
import json
import math
import os
import sys

XLSX_SKILL_DIR = "/home/z/my-project/skills/xlsx"
for sub in [XLSX_SKILL_DIR, os.path.join(XLSX_SKILL_DIR, "templates")]:
    if sub not in sys.path:
        sys.path.insert(0, sub)

import base  # noqa: E402
from base import (  # noqa: E402
    setup_sheet, style_header_row, style_data_row, style_total_row,
    font_title, font_header, font_subheader, font_body, font_caption,
    align_header, align_number, align_text,
)
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font  # noqa: E402
from openpyxl.formatting.rule import DataBarRule  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

# English workbook -> Latin serif per design.md font chains
base.FONT_NAME = base.FONT_LATIN          # "Times New Roman"
base.HEADER_BOLD = True

WORK = "/home/z/my-project/ocr_work"
OUT = "/home/z/my-project/download/LLB 3-Year Question Bank/03 Repeated Questions - Frequency Analysis.xlsx"

clusters = json.load(open(f"{WORK}/freq_clusters.json"))
subparts = json.load(open(f"{WORK}/subpart_clusters.json"))
master = json.load(open(f"{WORK}/master.json"))

N_PAPERS = len(master)
N_SESSIONS = len({p["session"] for p in master})
N_DISTINCT = len(clusters)
N2 = sum(1 for c in clusters if c["freq"] >= 2)
N3 = sum(1 for c in clusters if c["freq"] >= 3)
N4 = sum(1 for c in clusters if c["freq"] >= 4)
N5 = sum(1 for c in clusters if c["freq"] >= 5)
NSUB = sum(1 for c in subparts if c["freq"] >= 3)

SESS_RANGE = "Dec 2015 - Nov 2025"


def safe(v):
    if isinstance(v, str):
        v = v.replace("\x00", "").strip()
        if v.startswith("="):
            v = "'" + v
        if len(v) > 800:
            v = v[:797] + "..."
    return v


def wrap_height(texts_widths, base_h=22, per_line=15, pad=8):
    lines = 1
    for t, w in texts_widths:
        if t is None:
            continue
        t = str(t)
        est = max(1, math.ceil(len(t) / max(8, w - 2)))
        lines = max(lines, est)
    return max(base_h, lines * per_line + pad)


def data_bar(ws, col_letter, r1, r2):
    ws.conditional_formatting.add(
        f"{col_letter}{r1}:{col_letter}{r2}",
        DataBarRule(start_type="num", start_value=0, end_type="max",
                    color=base.PRIMARY, showValue=True))


wb = Workbook()

# ============================================================ Summary
ws = wb.active
ws.title = "Summary"
setup_sheet(ws, title="LL.B. 3-Year - Repeated Questions & Frequency Analysis", last_col=7)
ws["B3"] = (f"{N_PAPERS} question papers | {N_SESSIONS} exam sessions | {SESS_RANGE} | "
            "every semester of the 3-year course")
ws["B3"].font = font_caption()
ws.merge_cells(start_row=3, start_column=2, end_row=3, end_column=7)

stats = [
    ("Question papers analysed", N_PAPERS),
    ("Exam sessions covered", N_SESSIONS),
    ("Distinct questions identified (after clustering)", N_DISTINCT),
    ("Questions repeated in 2+ sessions", N2),
    ("Questions repeated in 3+ sessions", N3),
    ("Questions repeated in 4+ sessions", N4),
    ("Questions repeated in 5+ sessions", N5),
    ("Short-note topics repeated in 3+ sessions", NSUB),
]
ws["B5"] = "Key numbers"
ws["B5"].font = font_subheader()
r = 6
for label, val in stats:
    ws.cell(row=r, column=2, value=label).font = font_body()
    c = ws.cell(row=r, column=3, value=val)
    c.font = font_body()
    c.alignment = align_number()
    c.number_format = base.FORMATS["integer"]
    for col in range(2, 4):
        ws.cell(row=r, column=col).fill = base.fill_data_row(r)
    r += 1

# top 15 table
r += 1
ws.cell(row=r, column=2, value="Most repeated questions overall (Top 15)").font = font_subheader()
r += 1
top_hdr_row = r
headers = ["#", "Semester", "Subject", "Question", "Times Asked"]
for i, h in enumerate(headers, start=2):
    ws.cell(row=r, column=i, value=h)
style_header_row(ws, r, 2, 6)
r += 1
top15 = sorted([c for c in clusters], key=lambda c: -c["freq"])[:15]
for i, c in enumerate(top15):
    row = [i + 1, f"Semester {c['sem']}", c["subject"], safe(c["text"]), c["freq"]]
    for j, v in enumerate(row, start=2):
        cell = ws.cell(row=r, column=j, value=v)
        cell.font = font_body()
        cell.fill = base.fill_data_row(i)
    ws.cell(row=r, column=2).alignment = align_number()
    ws.cell(row=r, column=6).alignment = align_number()
    ws.cell(row=r, column=5).alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    ws.cell(row=r, column=4).alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    ws.row_dimensions[r].height = wrap_height([(c["text"], 60)])
    r += 1
data_bar(ws, "F", top_hdr_row + 1, r - 1)

# chart data + chart
r += 1
ws.cell(row=r, column=2, value="Repeated questions by semester (asked in 2+ sessions)").font = font_subheader()
r += 1
chart_hdr = r
ws.cell(row=r, column=2, value="Semester")
ws.cell(row=r, column=3, value="Repeated questions")
style_header_row(ws, r, 2, 3)
r += 1
per_sem = []
for s in range(1, 7):
    n = sum(1 for c in clusters if c["freq"] >= 2 and c["sem"] == s)
    per_sem.append(n)
    ws.cell(row=r, column=2, value=f"Sem {s}").font = font_body()
    c = ws.cell(row=r, column=3, value=n)
    c.font = font_body()
    c.alignment = align_number()
    for col in (2, 3):
        ws.cell(row=r, column=col).fill = base.fill_data_row(s)
    r += 1

from openpyxl.chart import Reference  # noqa: E402
chart = base.create_bar_chart(width=16, height=9)
data_ref = Reference(ws, min_col=3, min_row=chart_hdr, max_row=chart_hdr + 6)
cats_ref = Reference(ws, min_col=2, min_row=chart_hdr + 1, max_row=chart_hdr + 6)
chart.add_data(data_ref, titles_from_data=True)
chart.set_categories(cats_ref)
base.setup_chart_titles(chart, title="Repeated questions by semester",
                        y_title="Questions", x_title="Semester")
base.apply_chart_colors(chart)
chart.legend = None
ws.add_chart(chart, f"E{chart_hdr}")

# notes
r = chart_hdr + 18
notes = [
    "How to use: open the sheet for your semester (Semester 1-6). Questions asked in 2+ sessions are listed",
    "most-repeated first, with the exact exam sessions and the last session in which each appeared. Study the",
    "top rows first - they carry the highest probability of appearing again. Use alongside the subject PDFs",
    "('Year N - Semester M' folders) and 00 Master Index.xlsx. Hindi model answers for the top repeated",
    "questions are in '04 Most Repeated Questions - Hindi Answers.docx'.",
    "",
    "Method: all 431 papers were OCR-scanned; 3,184 questions were parsed and grouped per subject, then",
    "matched across sessions with fuzzy text matching (a question counts once per session even if it appeared",
    "in both old- and new-syllabus variants of that session).",
    "",
    "Note: question wording comes from OCR of scanned papers - minor text noise is possible. Frequencies are",
    "computed from the papers present in this collection; sessions missing from the collection are not counted.",
]
ws.cell(row=r, column=2, value="Notes").font = font_subheader()
r += 1
for n in notes:
    cell = ws.cell(row=r, column=2, value=n)
    cell.font = font_caption()
    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=False)
    r += 1

for col, w in {"B": 38, "C": 16, "D": 26, "E": 62, "F": 14, "G": 12}.items():
    ws.column_dimensions[col].width = w
ws.sheet_view.showGridLines = False

# ============================================================ Semester sheets
sem_counts = {}
for s in range(1, 7):
    ws = wb.create_sheet(f"Semester {s}")
    setup_sheet(ws, title=f"Semester {s} - Repeated Questions (asked in 2+ sessions)", last_col=7)
    ws["B3"] = f"{SESS_RANGE} | sorted by how often each question was asked"
    ws["B3"].font = font_caption()
    headers = ["#", "Subject", "Question", "Times Asked", "Sessions", "Last Asked"]
    for i, h in enumerate(headers, start=2):
        ws.cell(row=4, column=i, value=h)
    style_header_row(ws, 4, 2, 7)
    rows = [c for c in clusters if c["freq"] >= 2 and c["sem"] == s]
    rows.sort(key=lambda c: (-c["freq"], c["subject"]))
    sem_counts[s] = len(rows)
    r = 5
    for i, c in enumerate(rows):
        sess_list = ", ".join(c["sessions"])
        last = c["sessions"][-1]
        vals = [i + 1, c["subject"], safe(c["text"]), c["freq"], safe(sess_list), last]
        for j, v in enumerate(vals, start=2):
            cell = ws.cell(row=r, column=j, value=v)
            cell.font = font_body()
            cell.fill = base.fill_data_row(i)
        ws.cell(row=r, column=2).alignment = align_number()
        ws.cell(row=r, column=5).alignment = align_number()
        for col in (3, 4, 6):
            ws.cell(row=r, column=col).alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        ws.cell(row=r, column=7).alignment = Alignment(horizontal="center", vertical="top")
        ws.row_dimensions[r].height = wrap_height([(c["text"], 70), (sess_list, 48)])
        r += 1
    data_bar(ws, "E", 5, r - 1)
    total_row = r
    ws.cell(row=total_row, column=2, value="Total")
    ws.cell(row=total_row, column=3, value=f"=COUNTA(C5:C{r-1}) & \" repeated questions\"")
    style_total_row(ws, total_row, 2, 7)
    for col, w in {"B": 6, "C": 26, "D": 70, "E": 12, "F": 48, "G": 12}.items():
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "D5"
    ws.sheet_view.showGridLines = False

# ============================================================ Hot Topics
ws = wb.create_sheet("Hot Topics")
setup_sheet(ws, title="Hot Short-Note Topics (asked in 3+ sessions)", last_col=7)
ws["B3"] = ("Topics from 'write short notes' questions that recur across sessions - "
            "high-yield revision list")
ws["B3"].font = font_caption()
headers = ["#", "Semester", "Subject", "Topic", "Times Asked", "Sessions"]
for i, h in enumerate(headers, start=2):
    ws.cell(row=4, column=i, value=h)
style_header_row(ws, 4, 2, 7)
r = 5
for i, c in enumerate(subparts):
    if c["freq"] < 3:
        continue
    sess_list = ", ".join(c["sessions"])
    vals = [i + 1, f"Semester {c['sem']}", c["subject"], safe(c["topic"]), c["freq"], safe(sess_list)]
    for j, v in enumerate(vals, start=2):
        cell = ws.cell(row=r, column=j, value=v)
        cell.font = font_body()
        cell.fill = base.fill_data_row(i)
    ws.cell(row=r, column=2).alignment = align_number()
    ws.cell(row=r, column=6).alignment = align_number()
    for col in (3, 4, 5, 7):
        ws.cell(row=r, column=col).alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    ws.row_dimensions[r].height = wrap_height([(c["topic"], 40), (sess_list, 40)])
    r += 1
data_bar(ws, "F", 5, r - 1)
ws.cell(row=r, column=2, value="Total")
ws.cell(row=r, column=3, value=f"=COUNTA(C5:C{r-1}) & \" hot topics\"")
style_total_row(ws, r, 2, 7)
for col, w in {"B": 6, "C": 12, "D": 30, "E": 40, "F": 12, "G": 40}.items():
    ws.column_dimensions[col].width = w
ws.freeze_panes = "D5"
ws.sheet_view.showGridLines = False

# ============================================================ Review
ws = wb.create_sheet("Review")
ws.sheet_properties.tabColor = "FFC000"
setup_sheet(ws, title="Review - cross-checks", last_col=5)
headers = ["Check", "Expected", "Actual", "Status"]
for i, h in enumerate(headers, start=2):
    ws.cell(row=4, column=i, value=h)
style_header_row(ws, 4, 2, 5)
r = 5
checks = []
for s in range(1, 7):
    checks.append((f"Semester {s} repeated questions", sem_counts[s],
                   f"=COUNTA('Semester {s}'!$D$5:$D$500)"))
checks.append(("Hot topics (3+ sessions)", NSUB, f"=COUNTA('Hot Topics'!$E$5:$E$1000)"))
checks.append(("All semesters combined", N2, "=SUM(D5:D10)"))
for i, (label, exp, act) in enumerate(checks):
    ws.cell(row=r, column=2, value=label)
    ws.cell(row=r, column=3, value=exp)
    ws.cell(row=r, column=4, value=act)
    ws.cell(row=r, column=5, value=f'=IF(C{r}=D{r},"PASS","FAIL")')
    for j in range(2, 6):
        cell = ws.cell(row=r, column=j)
        cell.font = font_body()
        cell.fill = base.fill_data_row(i)
    ws.cell(row=r, column=3).alignment = align_number()
    ws.cell(row=r, column=4).alignment = align_number()
    r += 1
for col, w in {"B": 34, "C": 12, "D": 12, "E": 10}.items():
    ws.column_dimensions[col].width = w
ws.sheet_view.showGridLines = False

wb.properties.creator = "Z.ai"
wb.save(OUT)
print("saved:", OUT)
print("per-semester repeated counts:", sem_counts, "total", N2)
