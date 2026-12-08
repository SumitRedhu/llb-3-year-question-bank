#!/usr/bin/env python3
"""Parse OCR text of every page, detect question-paper header pages, extract metadata.

Handles all observed header formats of Chhotu Ram Law College scans 2014-2024:
  - '5 Year Course 5th Semester / LL.B (Honours) 3 Year Course Ist Semester'
  - '5th Sem. 5 Year Course/LL.B. (Hons.) Ist Sem. 3 Year Course'
  - '5 Year Course 9th Semester Common with LL.B (Hons.) 3 Yrs 1st Semester'
  - 'LL.B. (Hons.) 3 Year Course 2nd Semester'  (direct 3-Year)
Semester tokens may be roman (Ist, IInd) or arabic (1st, 10th), possibly garbled.
Sessions read from 'Examination - Month Year' lines (w.e.f./scheme dates excluded).
Uses logical page maps for 2-up / rotated files when available.
Output: /home/z/my-project/ocr_work/catalog.json
"""
import glob
import json
import os
import re

WORK = "/home/z/my-project/ocr_work"

FILES = {
    "2014may":  "LLB May 2014.pdf",
    "2015dec":  "LLB Dec 2015.pdf",
    "2016may":  "LLB May 2016.pdf",
    "2016nov":  "LLB Nov 2016.pdf",
    "2017may":  "LLB May 2017.pdf",
    "2017nov":  "LLB Nov 2017.pdf",
    "2018may":  "LLB May 2018-compressed.pdf",
    "2018nov":  "LLB Nov 2018-compressed.pdf",
    "2019nov":  "LLB Nov. 2019.pdf",
    "2020jul_rec": "LLB July 2020.pdf",
    "2021jul_rec": "LLB July 2021.pdf",
    "2022":     "LLB 3 year 2022.pdf",
    "2023":     "LLB 3 Year 2023.pdf",
    "2024may":  "LLB 3 Year May 2024.pdf",
    "2024dec":  "LL.B 3 year December 2024.pdf",
}

MONTHS = {"jan": "Jan", "feb": "Feb", "mar": "Mar", "apr": "Apr", "may": "May",
          "jun": "Jun", "jul": "Jul", "aug": "Aug", "sep": "Sep", "oct": "Oct",
          "nov": "Nov", "dec": "Dec"}
MONTH_STEMS = tuple(MONTHS.keys())

RE_ROLL = re.compile(r"(roll\s*no|roii\s*no|roil\s*no|roli\s*no|roll\s*n0|sow\s*no|roil\s*rio|rou\s*no|ro[uo]\s*no)", re.I)
RE_BEFORE = re.compile(r"before\s+ans?w[ce]?[r1l]?[a1]?n[gq]?", re.I)
RE_SEMESTER = re.compile(r"se[mrn]e\s*ste[rn]|semester|se[mrn]\s*\.|se[me]e?ster", re.I)
RE_MAXMARKS = re.compile(r"(max|rna[xk]|rnax|maxi[nm]u[nm])[a-z]{0,4}\s*[:\s]*\s*([mn][a@][r1][k1]s?|[rn][a@][r1]ks?)", re.I)
RE_TIME_HOURS = re.compile(r"time\s*(allowed|allotted)?\s*[:\-]?\s*(three|3)\s*hou[rn]s", re.I)
RE_PAPER_NO = re.compile(
    r"^(\d\s+)?[^0-9]{0,3}[:;.\-—+~]*\s*(9[4-9]\d{2})\s*[-—\s]*\s*(-?[A-Z])?\s*(\(\s*(?:old|new)\s*\))?\s*$")
RE_MONTH_YEAR = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|noveaber|novenber|novernber|"
    r"novewber|noveber|novetber|decewber|oecember|decmber|decem)[a-z]{0,6}\s*[,.\-—:]*\s*(19|20)(\d{2})", re.I)
RE_CODE = re.compile(r"(?:code|paper)\s*[:\-—.]*\s*([A-Z]?\d{2,4}(?:[/-]\d{2,4})*(?:-?[A-Z])?)", re.I)
RE_YEAR3 = re.compile(r"3(?:st|nd|rd|th)?\s*[- )\]}.:,;'\"]?\s*(?:years?|yrs?)\b", re.I)
RE_YEAR5 = re.compile(r"(?:5|8)(?:st|nd|rd|th)?\s*[- )\]}.:,;'\"]?\s*(?:years?|yrs?)\b", re.I)
RE_SEM_TOK = re.compile(
    r"\b(IX|IV|VIII|VII|VI|V|III|II|I|X|10|11|9|8|7|6|5|4|3|2|1)\s*"
    r"(?:st|nd|rd|th|[a-z»°?]{0,2})?\s*"
    r"(?:se[mrn]e\s*ste[rn]|semester|se[mrn]e?\s*ste|se[mrn]e?\s*st[e3][rn]|se[mrn]\b)",
    re.I)
RE_OLD = re.compile(r"\(\s*old\s*\)|\bold\b", re.I)
RE_NEW_SCHEME = re.compile(r"new\s*scheme", re.I)

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7,
         "VIII": 8, "IX": 9, "X": 10}


def norm_lines(txt):
    lines = []
    for raw in txt.splitlines():
        s = raw.strip()
        s = re.sub(r"[~_\-—·•|]{3,}", " ", s)
        s = s.strip(" .:;|~—")
        if s:
            lines.append(s)
    return lines


def sem_to_ord(tok):
    t = tok.upper().strip()
    if t.isdigit():
        n = int(t)
    else:
        n = ROMAN.get(t)
        if n is None:
            return None
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def fix_month_spacing(line):
    def _j(m):
        w = (m.group(1) + m.group(2)).lower()
        return m.group(1) + m.group(2) if w[:3] in MONTH_STEMS else m.group(0)
    return re.sub(r"\b([A-Za-z])\s+([a-z]{1,10})\b", _j, line)


def month_year_in_line(line):
    line = fix_month_spacing(line)
    for m in RE_MONTH_YEAR.finditer(line):
        pre = line[max(0, m.start() - 16):m.start()].lower()
        if re.search(r"(w\.?\s*e\.?\s*f|scheme|code)\s*[\),\.]?\s*$", pre):
            continue
        mon = MONTHS.get(m.group(1).lower(), m.group(1)[:3].title())
        return mon, f"20{m.group(3)}" if m.group(2) == "20" else f"19{m.group(3)}"
    return None


def header_score(txt, lines):
    sc, hits = 0, {}
    if RE_ROLL.search(txt):
        sc += 2; hits["roll"] = True
    if RE_BEFORE.search(txt):
        sc += 2; hits["before"] = True
    if any(month_year_in_line(ln) for ln in lines[:22]):
        sc += 3; hits["session"] = True
    if RE_SEMESTER.search(txt):
        sc += 2; hits["sem"] = True
    if RE_MAXMARKS.search(txt):
        sc += 2; hits["marks"] = True
    if RE_TIME_HOURS.search(txt):
        sc += 1; hits["time"] = True
    if "common" in txt.lower():
        sc += 1
    for ln in lines[:8]:
        if RE_PAPER_NO.match(ln):
            sc += 3; hits["paperno"] = True
            break
    return sc, hits


def extract_paper_no(lines):
    for ln in lines[:10]:
        m = RE_PAPER_NO.match(ln)
        if m:
            return m.group(2) + (m.group(3) or ""), True
    return None, False


def extract_session(lines):
    for ln in lines[:22]:
        my = month_year_in_line(ln)
        if my:
            return f"{my[0]} {my[1]}"
    return None


def find_sems(flat):
    mentions = [(m.start(), m.end(), 3) for m in RE_YEAR3.finditer(flat)]
    mentions += [(m.start(), m.end(), 5) for m in RE_YEAR5.finditer(flat)]
    mentions.sort()
    if not mentions:
        return None, None
    toks = [(t.start(), t.end(), t.group(1)) for t in RE_SEM_TOK.finditer(flat)]
    if not toks:
        return None, None
    best = {3: None, 5: None}
    for ts, te, tok in toks:
        def dist(mn):
            ms, me, _ = mn
            if te <= ms:
                return ms - te
            if ts >= me:
                return ts - me
            return 0
        owner = min(mentions, key=dist)
        d, y = dist(owner), owner[2]
        if best[y] is None or d < best[y][0]:
            best[y] = (d, tok)
    sem3 = sem_to_ord(best[3][1]) if best[3] else None
    sem5 = sem_to_ord(best[5][1]) if best[5] else None
    return sem3, sem5


def clean_subject(subj):
    if not subj:
        return subj
    s = subj
    s = re.split(r"\s+(?:Time\s*[_:]?\s*:|Time\s*:|Max\.?|Before\s+answering|Note\s*:)\b", s)[0]
    s = re.sub(r"[\(\[]\s*(?:code|p\.?\s*code|paper)\s*[:\-—.]?\s*[A-Z0-9/\-]+\s*[\)\]]", " ", s, flags=re.I)
    s = re.sub(r"\b(?:code|p\.?\s*code)\s*[:\-—.]*\s*[A-Z]?\d{2,4}(?:[/-]\d{2,4})*\b", " ", s, flags=re.I)
    s = re.sub(r"\bPaper\s*[:\-]?\s*P?[.\-]?\s*[IVX0-9]{1,3}\b", " ", s, flags=re.I)
    s = re.sub(r"[\s,;:\-]+(?:PAPER|P\.|PAPER\s*CODE)\s*$", "", s, flags=re.I)
    s = re.sub(r"^[Ee]xa[\w\s,\-—:]{0,40}?(19|20)\d{2}\s*[,\-—]?\s*", "", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ,.-")
    return s


def extract_subject(lines):
    start = None
    for i, ln in enumerate(lines):
        if month_year_in_line(ln):
            start = i + 1
            break
    if start is None:
        return None
    subj_lines = []
    for ln in lines[start:start + 7]:
        if re.match(r"^time\b", ln, re.I) or RE_MAXMARKS.search(ln) or \
           RE_BEFORE.search(ln) or re.match(r"^note\b", ln, re.I):
            break
        if re.match(r"^\(?\s*(new|old)\s+(scheme|w\.?e\.?f)", ln, re.I):
            continue
        if re.match(r"^(exa[mrn]i|exars?i|exain|exam)[a-z]{0,12}\b", ln, re.I):
            continue
        if re.match(r"^paper\s*:", ln, re.I):
            continue
        subj_lines.append(ln)
    return clean_subject(" ".join(subj_lines))


def load_logical(key):
    d = os.path.join(WORK, key)
    lp = os.path.join(WORK, "logical_pages.json")
    if os.path.exists(lp):
        with open(lp) as f:
            m = json.load(f)
        if key in m and m[key]:
            return m[key]
    out = []
    for pt in sorted(glob.glob(os.path.join(d, "page-*.txt"))):
        m2 = re.match(r"page-(\d+)([ab]?)\.txt$", os.path.basename(pt))
        if not m2:
            continue
        out.append({"label": f"p{int(m2.group(1)):03d}{m2.group(2)}",
                    "pdf_page": int(m2.group(1)), "op": "id"})
    return out


def page_txt_file(key, ent):
    d = os.path.join(WORK, key)
    n = ent["pdf_page"]
    suf = ent["label"][4:] if ent["label"][4:].endswith(("a", "b")) else ""
    for pat in (f"page-{n:03d}{suf}.txt", f"page-{n:02d}{suf}.txt"):
        if os.path.exists(os.path.join(d, pat)):
            return os.path.join(d, pat)
    return None


def parse_file(key):
    d = os.path.join(WORK, key)
    logical = load_logical(key)
    recs = []
    page_flags = []
    for ent in logical:
        pt = page_txt_file(key, ent)
        if not pt:
            continue
        n = ent["pdf_page"]
        with open(pt, encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        lines = norm_lines(txt)
        sc, hits = header_score(txt, lines)
        is_header = sc >= 6 and (hits.get("session") or hits.get("sem"))
        page_flags.append({"page": n, "score": sc, "header": is_header,
                           "hits": sorted(hits.keys())})
        if not is_header:
            continue
        block_lines = lines[:18]
        flat = " ".join(block_lines)
        pno, pno_strong = extract_paper_no(lines)
        sess = extract_session(lines)
        subj = extract_subject(lines)
        cm = RE_CODE.search(flat)
        code = cm.group(1).upper() if cm else None
        has3 = bool(RE_YEAR3.search(flat))
        has5 = bool(RE_YEAR5.search(flat))
        sem3, sem5 = find_sems(flat)
        common3 = bool(re.search(r"common\s+with", flat, re.I)) and has3
        w = re.search(r"\(?w\.?\s*e\.?\s*f\.?\s*[^)\n]{0,28}\)?", flat, re.I)
        weff = w.group(0).strip() if w else None
        variant = None
        if RE_OLD.search(flat):
            variant = "Old"
        elif RE_NEW_SCHEME.search(flat):
            variant = "New Scheme"
        elif weff:
            variant = "w.e.f."
        recs.append({
            "key": key, "page": n, "label": ent["label"], "op": ent["op"],
            "paper_no": pno, "pno_strong": pno_strong,
            "session": sess, "subject": subj, "code": code,
            "sem3": sem3, "sem5": sem5, "common3": common3, "has3": has3,
            "has5": has5, "is3": has3, "weff": weff, "variant": variant,
            "score": sc,
        })
    return recs, page_flags


def main():
    catalog = {"papers": [], "page_flags": {}, "files": FILES}
    for k in FILES:
        recs, flags = parse_file(k)
        labels = [r["label"] for r in recs]
        for i, r in enumerate(recs):
            r["span_end_label"] = labels[i + 1] if i + 1 < len(recs) else None
            r["span_end_page"] = recs[i + 1]["page"] if i + 1 < len(recs) else None
        catalog["papers"].extend(recs)
        catalog["page_flags"][k] = flags
        print(f"{k}: {len(recs)} header pages, {sum(1 for r in recs if r['is3'])} look 3-Year")
    with open(os.path.join(WORK, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=1, ensure_ascii=False)
    print("catalog written:", len(catalog["papers"]), "papers")


if __name__ == "__main__":
    main()
