#!/usr/bin/env python3
"""Build the Master Index workbook (xlsx) for the LLB 3-Year Question Bank.

Sheets:
  1. All Papers       - one row per paper (session, semester, subject, codes,
                        variant, source file & pages, notes)
  2. Coverage Matrix  - sessions x semesters paper counts
  3. Subject x Session- which subject's paper exists per session
  4. Gaps & Notes     - missing subjects per session + scan-quality notes
"""
import json
import os
import re
import sys
from collections import defaultdict

XLSX_SKILL_DIR = "/home/z/my-project/skills/xlsx"
for sub in [XLSX_SKILL_DIR, os.path.join(XLSX_SKILL_DIR, "templates")]:
    if sub not in sys.path:
        sys.path.insert(0, sub)
from base import *  # noqa: design tokens + helpers
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

WORK = "/home/z/my-project/ocr_work"
OUT = "/home/z/my-project/download/LLB 3-Year Question Bank/00 Master Index.xlsx"

SEM_FULL = {"1st": ("Year 1 - Semester 1", 1), "2nd": ("Year 1 - Semester 2", 2),
            "3rd": ("Year 2 - Semester 3", 3), "4th": ("Year 2 - Semester 4", 4),
            "5th": ("Year 3 - Semester 5", 5), "6th": ("Year 3 - Semester 6", 6)}

EXPECTED = {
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


def src_pages_str(rec):
    parts = []
    for pg, suf in rec["pages"]:
        parts.append(str(pg) + (suf if suf else ""))
    # compact ranges
    out, start, prev = [], None, None
    for p in rec["pages"]:
        n = p[0]
        if start is None:
            start = prev = p
            continue
        if p == [prev[0] + 1, ""] and prev[1] == "":
            prev = p
        else:
            out.append(_fmt(start, prev))
            start = prev = p
    if start:
        out.append(_fmt(start, prev))
    return ", ".join(out)


def _fmt(a, b):
    if a == b:
        return str(a[0])
    if a[0] == b[0]:
        return f"{a[0]}{a[1]}+{b[0]}{b[1]}"
    return f"{a[0]}{a[1]}-{b[0]}{b[1]}"


def main():
    master = json.load(open(os.path.join(WORK, "master.json")))
    sessions = sorted({m["session"] for m in master}, key=lambda s: min(
        x["session_sort"] for x in master if x["session"] == s))

    wb = Workbook()

    # ---------- Sheet 1: All Papers ----------
    ws = wb.active
    ws.title = "All Papers"
    headers = ["#", "Session", "Year", "Semester", "Folder", "Subject", "Paper No.",
               "Course Paper Code", "Syllabus Variant", "Source File", "Source Pages",
               "Pages", "Notes"]
    last_col = len(headers) + 1
    setup_sheet(ws, title="LL.B. (Hons.) 3-Year Course - Master Index of Question Papers "
                          "(Dec 2015 - Nov 2025)", last_col=last_col)
    for ci, h in enumerate(headers, start=2):
        ws.cell(row=4, column=ci, value=h)
    style_header_row(ws, row_num=4, col_start=2, col_end=last_col)

    master_sorted = sorted(master, key=lambda m: (m["session_sort"], m["sem"] or "9",
                                                   m["subject"]))
    r = 5
    for i, m in enumerate(master_sorted, 1):
        yr = m["session"].split()[-1]
        sem_no = SEM_FULL.get(m["sem"], (m["sem"], 0))[1]
        folder = SEM_FULL.get(m["sem"], ("?", 0))[0]
        row = [i, m["session"], yr, sem_no, folder, m["subject"], m["paper_no"],
               m.get("code", ""), m.get("variant", ""), m["src_file"],
               src_pages_str(m), len(m["pages"]), m.get("notes", "")]
        for ci, v in enumerate(row, start=2):
            ws.cell(row=r, column=ci, value=v)
        style_data_row(ws, row_num=r, col_start=2, col_end=last_col, row_index=i - 1)
        r += 1
    ws.freeze_panes = "C5"
    auto_fit_columns(ws, min_width=8, max_width=42, header_row=4, data_start_row=5)
    ws.auto_filter.ref = f"B4:{get_column_letter(last_col)}{r - 1}"

    # ---------- Sheet 2: Coverage Matrix ----------
    ws2 = wb.create_sheet("Coverage Matrix")
    sems = ["1st", "2nd", "3rd", "4th", "5th", "6th"]
    headers2 = ["Session"] + [f"Sem {s}" for s in sems] + ["Total"]
    setup_sheet(ws2, title="Papers per Session per Semester", last_col=len(headers2) + 1)
    for ci, h in enumerate(headers2, start=2):
        ws2.cell(row=4, column=ci, value=h)
    style_header_row(ws2, row_num=4, col_start=2, col_end=len(headers2) + 1)
    cnt = defaultdict(lambda: defaultdict(int))
    for m in master:
        cnt[m["session"]][m["sem"]] += 1
    r = 5
    for i, s in enumerate(sessions):
        row = [s] + [cnt[s][sem] for sem in sems] + [sum(cnt[s].values())]
        for ci, v in enumerate(row, start=2):
            ws2.cell(row=r, column=ci, value=v)
        style_data_row(ws2, row_num=r, col_start=2, col_end=len(headers2) + 1,
                       row_index=i)
        r += 1
    tot_row = ["Total"] + [sum(cnt[s][sem] for s in sessions) for sem in sems] + [
        len(master)]
    for ci, v in enumerate(tot_row, start=2):
        ws2.cell(row=r, column=ci, value=v)
    style_total_row(ws2, row_num=r, col_start=2, col_end=len(headers2) + 1)
    auto_fit_columns(ws2, min_width=8, max_width=16, header_row=4, data_start_row=5)

    # ---------- Sheet 3: Subject x Session ----------
    ws3 = wb.create_sheet("Subject x Session")
    all_subjects = []
    for sem in sems:
        all_subjects += EXPECTED[sem]
    headers3 = ["Semester", "Subject"] + sessions
    setup_sheet(ws3, title="Availability by Subject and Session (P = paper present)",
                last_col=len(headers3) + 1)
    for ci, h in enumerate(headers3, start=2):
        ws3.cell(row=4, column=ci, value=h)
    style_header_row(ws3, row_num=4, col_start=2, col_end=len(headers3) + 1)
    have = defaultdict(set)
    for m in master:
        have[m["subject"]].add(m["session"])
    r = 5
    i = 0
    for sem in sems:
        for subj in EXPECTED[sem]:
            row = [SEM_FULL[sem][0], subj] + [
                "P" if s in have[subj] else "" for s in sessions]
            for ci, v in enumerate(row, start=2):
                ws3.cell(row=r, column=ci, value=v)
            style_data_row(ws3, row_num=r, col_start=2, col_end=len(headers3) + 1,
                           row_index=i)
            r += 1
            i += 1
    ws3.freeze_panes = "D5"
    auto_fit_columns(ws3, min_width=6, max_width=40, header_row=4, data_start_row=5)

    # ---------- Sheet 4: Gaps & Notes ----------
    ws4 = wb.create_sheet("Gaps & Notes")
    headers4 = ["Session", "Semester", "Missing Subjects", "Note"]
    setup_sheet(ws4, title="Coverage Gaps and Scan-Quality Notes", last_col=len(headers4) + 1)
    for ci, h in enumerate(headers4, start=2):
        ws4.cell(row=4, column=ci, value=h)
    style_header_row(ws4, row_num=4, col_start=2, col_end=len(headers4) + 1)
    r = 5
    i = 0
    for s in sessions:
        got = {m["subject"] for m in master if m["session"] == s}
        sems_present = {m["sem"] for m in master if m["session"] == s}
        for sem in sems_present:
            missing = [x for x in EXPECTED[sem] if x not in got]
            if missing:
                row = [s, SEM_FULL[sem][0], ", ".join(missing), "not in source scan"]
                for ci, v in enumerate(row, start=2):
                    ws4.cell(row=r, column=ci, value=v)
                style_data_row(ws4, row_num=r, col_start=2, col_end=len(headers4) + 1,
                               row_index=i)
                r += 1
                i += 1
    fixed_notes = [
        ("Nov 2019", "Jurisprudence (9634) and Law of Crimes-II Old (9635): "
                     "first page (header) missing in the source scan; "
                     "remaining pages included."),
        ("Nov 2019", "9631 Public International Law and 9635-A Law of Crimes-II "
                     "were scanned twice; the duplicate copy was removed."),
        ("2017 file", "Pages 158-226 contain LL.B. Annual Scheme (Special Chance, "
                      "Oct 2017) papers - a different, discontinued course; "
                      "excluded from this semester bank."),
        ("May 2016", "9628 Special Contract: duplicate scan of the header page removed."),
        ("Nov 2017", "9649 ADR: duplicate scan of the header page removed."),
        ("Dec 2022", "9635 Law of Crimes-II (Old): duplicate scan removed."),
        ("Jul 2021", "9641 Law of Evidence: duplicate header page removed."),
        ("2022 file", "The 'LLB 3 year 2022.pdf' scan bundles three sessions "
                      "(Feb 2022, Jul 2022, Dec 2022) plus one stray Dec 2019 "
                      "reprint of 9631; each was catalogued under its printed date."),
        ("Dec 2024", "New-scheme paper numbers 9696/9697 introduced (Papers 503-A "
                     "and 701-A) alongside the old 96xx series."),
        ("All files", "Many sheets in the 2022-2024 scans were rotated or scanned "
                      "two-pages-per-sheet; all were auto-corrected and split."),
    ]
    for sess, note in fixed_notes:
        row = [sess, "-", "", note]
        for ci, v in enumerate(row, start=2):
            ws4.cell(row=r, column=ci, value=v)
        style_data_row(ws4, row_num=r, col_start=2, col_end=len(headers4) + 1,
                       row_index=i)
        r += 1
        i += 1
    auto_fit_columns(ws4, min_width=10, max_width=60, header_row=4, data_start_row=5)

    wb.properties.creator = "Z.ai"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print("saved:", OUT, f"({len(master_sorted)} papers)")


if __name__ == "__main__":
    main()
