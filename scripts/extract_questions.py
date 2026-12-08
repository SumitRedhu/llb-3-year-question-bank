#!/usr/bin/env python3
"""Extract individual questions from every 3-Year LL.B. paper in master.json.

Input : /home/z/my-project/ocr_work/master.json  + ocr_work/<key>/page-NNN[a|b].txt
Output: /home/z/my-project/ocr_work/questions.json

Two parsing tiers, best result wins per paper:
  A) state machine that tracks the printed question numbers (clean scans)
  B) block parser: text blocks separated by SECTION/UNIT headers, standalone
     'OR' lines and numbered lines (old scans where numbers form a left column)

Common cleanup: footer printer codes, 'Turn Over'/'P.T.O.', garbled
Gurmukhi/Devanagari lines, instruction boilerplate before the first header.
"""
import json
import os
import re
import sys

WORK = "/home/z/my-project/ocr_work"

RE_FOOTER = re.compile(r"^\d{4}\s*[-–]\s*\d{3,4}\s*[-–]\s*\(\s*P\s*-?\s*\d+\s*\)")
RE_FOOTER2 = re.compile(r"^\d{4}\s*[-–][A-Z]?\s*[-–]\s*\d{3,4}\s*[-–]")
RE_QSTART = re.compile(r"^Q\s*\.?\s*-?\s*(\d{1,2})[\.\):]?\s*(.*)$")
RE_NSTART = re.compile(r"^(\d{1,2})[\.\):,]\s*(.*)$")
RE_BARE = re.compile(r"^(\d{1,2})[\.\):,]?\s*$")
ROMAN = r"(?:[ivxl]{1,5}|[a-h])"
RE_SUB = re.compile(r"^\((" + ROMAN + r")\)\s*(.*)$", re.I)
RE_UNIT = re.compile(
    r"^(UNIT|SECTION|PART)\s*[-–—:.\s|]*([IVXLC0-9A-D]{1,5})\s*[.:]?\s*$", re.I)
RE_UNIT2 = re.compile(
    r"^(UNIT|SECTION|PART)\s*[-–—:.\s|]*([IVXLC0-9A-D|;,\.\s]{1,8})\s*[.:]?\s*$", re.I)
RE_OR = re.compile(r"^O\s*R[\.\-——:]*$")

NOISE_PREFIX = ("turn over", "p.t.o", "contd", "roll no", "ro1l", "rollno")


def nonascii_ratio(s: str) -> float:
    if not s:
        return 0.0
    return sum(1 for c in s if ord(c) > 127) / len(s)


def clean_lines(txt: str):
    out = []
    for raw in txt.splitlines():
        line = raw.strip()
        if not line:
            out.append("")
            continue
        if RE_FOOTER.match(line) or RE_FOOTER2.match(line):
            continue
        low = line.lower()
        if any(low.startswith(w) for w in NOISE_PREFIX):
            continue
        if "turn over" in low or low.replace(" ", "") == "p.t.o.":
            continue
        if nonascii_ratio(line) > 0.25:
            continue
        # stray page numbers '( 2 )' / '(i'
        if re.match(r"^\(\s*[ivx0-9]{1,3}\s*\)?\.?$", low):
            continue
        out.append(line)
    return out


def page_txt_file(key, ent):
    d = os.path.join(WORK, key)
    n, suf = ent
    for pat in (f"page-{n:03d}{suf}.txt", f"page-{n:02d}{suf}.txt"):
        p = os.path.join(d, pat)
        if os.path.exists(p):
            return p
    return None


def paper_lines(rec):
    lines = []
    missing = []
    for ent in rec["pages"]:
        f = page_txt_file(rec["key"], ent)
        if not f:
            missing.append(ent)
            continue
        with open(f, encoding="utf-8", errors="replace") as fh:
            lines.extend(clean_lines(fh.read()))
        lines.append("")
    return lines, missing


def is_unit(line):
    return bool(RE_UNIT.match(line) or RE_UNIT2.match(line))


def is_or(line):
    return bool(RE_OR.match(line.strip()))


# ---------------------------------------------------------------- tier A
def parse_tier_a(lines):
    questions = []
    cur = None
    expect = 1
    pending_or = False

    def close():
        nonlocal cur
        if cur and len(cur["text"].strip()) >= 12:
            cur["text"] = re.sub(r"\s+", " ", cur["text"]).strip()
            questions.append(cur)
        cur = None

    for line in lines:
        if not line:
            continue
        if is_unit(line):
            close()
            continue
        if is_or(line):
            pending_or = True
            if cur is not None:
                cur["alt"] = True
            continue
        m = RE_QSTART.match(line)
        if not m:
            m = RE_NSTART.match(line)
        if m:
            n = int(m.group(1))
            rest = m.group(2).strip().lstrip("-\u2013\u2014 ")
            has_text = rest and re.search(r"[A-Za-z]", rest)
            if n in (expect, expect + 1):
                close()
                cur = {"qno": n, "text": rest if has_text else "", "alt": pending_or}
                expect = n + 1
                pending_or = False
                if has_text:
                    continue
                # bare number: fall through so following lines append to cur
                continue
        mb = RE_BARE.match(line)
        if mb:
            n = int(mb.group(1))
            if n in (expect, expect + 1):
                close()
                cur = {"qno": n, "text": "", "alt": pending_or}
                expect = n + 1
                pending_or = False
                continue
        ms = RE_SUB.match(line)
        if ms and cur is not None:
            cur["text"] += " (" + ms.group(1) + ") " + ms.group(2)
            continue
        if cur is not None:
            if pending_or:
                cur["text"] += " OR " + line
                pending_or = False
            else:
                cur["text"] += " " + line
    close()
    return questions


# ---------------------------------------------------------------- tier B
def parse_tier_b(lines):
    # start after the first unit/section/part header if it occurs early enough
    start = None
    for i, line in enumerate(lines):
        if is_unit(line):
            start = i + 1
            break
    if start is None:
        for i, line in enumerate(lines):
            if line.lower().startswith("note"):
                start = i + 2
                break
    if start is None:
        start = min(12, max(0, len(lines) - 1))

    blocks = []
    cur = []

    def flush():
        if cur:
            text = re.sub(r"\s+", " ", " ".join(cur)).strip()
            if len(text) >= 25:
                blocks.append(text)
            cur.clear()

    for line in lines[start:]:
        if not line:
            continue
        if is_unit(line):
            flush()
            continue
        if is_or(line):
            flush()
            continue
        if RE_QSTART.match(line) or RE_NSTART.match(line) or RE_BARE.match(line):
            flush()
            continue
        cur.append(line)
    flush()
    return [{"qno": i + 1, "text": t, "alt": False} for i, t in enumerate(blocks)]


def parse_paper(rec):
    lines, missing = paper_lines(rec)
    if missing and len(missing) == len(rec["pages"]):
        return [], "no-ocr"
    qa = parse_tier_a(lines)
    qb = parse_tier_b(lines)
    # prefer tier A when it found a healthy number of questions
    if len(qa) >= max(4, len(qb)):
        return qa, "A"
    if len(qb) > len(qa):
        return qb, "B"
    return qa, "A"


def main():
    master = json.load(open(os.path.join(WORK, "master.json")))
    out = []
    miss = []
    noocr = []
    tiers = {"A": 0, "B": 0}
    for rec in master:
        qs, tier = parse_paper(rec)
        if tier in tiers:
            tiers[tier] += 1
        if not qs:
            miss.append((rec["session"], rec["paper_no"], rec["subject"]))
        if tier == "no-ocr":
            noocr.append((rec["session"], rec["paper_no"]))
        for q in qs:
            out.append({
                "session": rec["session"],
                "session_sort": rec["session_sort"],
                "sem": rec["sem"],
                "subject": rec["subject"],
                "code": rec["code"],
                "paper_no": rec["paper_no"],
                "variant": rec.get("variant", ""),
                "qno": q["qno"],
                "text": q["text"],
                "alt": q["alt"],
                "tier": tier,
            })
    with open(os.path.join(WORK, "questions.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"papers: {len(master)}  parsed questions: {len(out)}  tiers: {tiers}")
    print(f"papers with zero questions: {len(miss)}")
    for x in miss[:25]:
        print("  MISS:", x)
    print(f"papers with no OCR text at all: {len(noocr)} -> {noocr[:10]}")


if __name__ == "__main__":
    main()
