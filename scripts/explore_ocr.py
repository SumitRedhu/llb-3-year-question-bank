#!/usr/bin/env python3
"""Explore OCR text: for each page show condensed header-ish lines to find paper starts."""
import os
import re
import sys

WORK = "/tmp/ocr_work"
KEYS = {"may": "page-%02d.txt", "nov": "page-%03d.txt"}


def condensed(text: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return " | ".join(lines)[:400]


def main():
    key = sys.argv[1] if len(sys.argv) > 1 else "may"
    npages = 95 if key == "may" else 130
    for i in range(1, npages + 1):
        path = os.path.join(WORK, key, KEYS[key] % i)
        with open(path, encoding="utf-8", errors="replace") as f:
            t = f.read()
        c = condensed(t)
        # mark pages that look like paper start pages
        marks = []
        if re.search(r"Roll\s*No", t, re.I):
            marks.append("ROLLNO")
        m = re.search(r"(?:LL\.?\s?B|B\.?A)[^\n]{0,60}?(\d)\s*[- ]?\s*V?ear|(\d)\s*\+?\s*V?ear\s*Course", t, re.I)
        if m:
            marks.append(f"YR:{m.group(1) or m.group(2)}")
        if re.search(r"Semester|Somerton|Semostor|Semsstor", t, re.I):
            marks.append("SEM")
        print(f"[{i:3d}] {'+'.join(marks) if marks else '    '} :: {c[:280]}")


if __name__ == "__main__":
    main()
