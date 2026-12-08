#!/usr/bin/env python3
"""Build the master catalog of ALL 3-Year LLB papers (2015-2025).

Canonical subject / semester / course-paper-code come primarily from the stable
question-paper-number registry (9621-9658 unchanged across years at this
college); the OCR'd header text is only a fallback. Also merges the previously
processed May/Nov 2025 sessions.

Output: ocr_work/master.json
"""
import csv
import json
import os
import re
from collections import defaultdict

WORK = "/home/z/my-project/ocr_work"
DL = "/home/z/my-project/download"

UPLOAD_FILES = {
    "2014may": "LLB May 2014.pdf",
    "2015dec": "LLB Dec 2015.pdf",
    "2016may": "LLB May 2016.pdf",
    "2016nov": "LLB Nov 2016.pdf",
    "2017may": "LLB May 2017.pdf",
    "2017nov": "LLB Nov 2017.pdf",
    "2018may": "LLB May 2018-compressed.pdf",
    "2018nov": "LLB Nov 2018-compressed.pdf",
    "2019nov": "LLB Nov. 2019.pdf",
    "2020jul_rec": "LLB July 2020.pdf",
    "2021jul_rec": "LLB July 2021.pdf",
    "2022": "LLB 3 year 2022.pdf",
    "2023": "LLB 3 Year 2023.pdf",
    "2024may": "LLB 3 Year May 2024.pdf",
    "2024dec": "LL.B 3 year December 2024.pdf",
    "May 2025": "LLB 5 Year _ 3 Year May 2025.pdf",
    "Nov 2025": "LLB 5 Year _ 3 Year Nov 2025.pdf",
}

# paper number -> (canonical subject, 3Y sem, course paper code)
REGISTRY = {
    "9621": ("Law of Contract", "1st", "501"),
    "9622": ("Family Law-I", "1st", "502"),
    "9623": ("Law of Crimes-I", "1st", "503"),
    "9624": ("Constitutional Law-I", "1st", "504"),
    "9625": ("Law of Torts", "1st", "505"),
    "9626": ("Professional Ethics and Professional Accounting System", "1st", "506"),
    "9627": ("Company Law", "1st", "507"),
    "9628": ("Special Contract", "2nd", "601"),
    "9629": ("Family Law-II", "2nd", "602"),
    "9630": ("Constitutional Law-II", "2nd", "603"),
    "9631": ("Public International Law", "2nd", "604"),
    "9632": ("Right to Information Law", "2nd", "605"),
    "9633": ("Information Technology (Cyber Law)", "2nd", "606"),
    "9634": ("Jurisprudence", "3rd", "701"),
    "9635": ("Law of Crimes-II", "3rd", "702"),
    "9636": ("Administrative Law", "3rd", "703"),
    "9637": ("Competition Law", "3rd", "704"),
    "9638": ("Principles of Taxation Law", "3rd", "705"),
    "9639": ("Labour and Industrial Law-I", "3rd", "706"),
    "9640": ("Banking Law including Negotiable Instruments Act", "3rd", "707"),
    "9641": ("Law of Evidence", "4th", "801"),
    "9642": ("Environmental Law", "4th", "802"),
    "9643": ("Labour and Industrial Law-II", "4th", "803"),
    "9644": ("Property Law", "4th", "804"),
    "9645": ("Equity and Trust", "4th", "805"),
    "9646": ("Penology and Victimology", "4th", "806"),
    "9647": ("Civil Procedure Code and Limitation", "5th", "901"),
    "9648": ("Drafting, Pleading and Conveyancing", "5th", "902"),
    "9649": ("Alternate Dispute Resolution Systems (ADR)", "5th", "903"),
    "9650": ("Law of Corporate Finance", "5th", "904"),
    "9651": ("Private International Law", "5th", "905"),
    "9652": ("Foreign Trade Law", "5th", "906"),
    "9653": ("Insurance Law", "5th", "907"),
    "9654": ("Land Law, Tenancy and Panchayat Laws", "6th", "1001"),
    "9655": ("Intellectual Property Law", "6th", "1002"),
    "9656": ("Interpretation of Statutes and Principles of Legislation", "6th", "1003"),
    "9658": ("Financial Market Regulations", "6th", "1005"),
    "9652A": ("Foreign Trade Law", "5th", "906-A"),
    "9657": ("Foreign Trade Law", "5th", "906"),
    # new-scheme numbering introduced Dec 2024
    "9696": ("Law of Crimes-I", "1st", "503-A"),
    "9697": ("Law of Crimes-II", "3rd", "701-A"),
}
# new-scheme variants (suffix -A on the same number)
for base, (subj, sem, code) in list(REGISTRY.items()):
    if len(base) == 4:
        REGISTRY[base + "A"] = (subj, sem, code + " (new)")

SESSION_ORDER = {}
for i, (s, k) in enumerate([
        ("May 2014", 201405), ("Dec 2015", 201512), ("May 2016", 201605),
        ("Nov 2016", 201611), ("May 2017", 201705), ("Nov 2017", 201711),
        ("May 2018", 201805), ("Nov 2018", 201811), ("Nov 2019", 201911),
        ("Dec 2019", 201912), ("Jul 2020", 202007), ("Jul 2021", 202107),
        ("Feb 2022", 202202), ("Jul 2022", 202207), ("Dec 2022", 202212),
        ("May 2023", 202305), ("Nov 2023", 202311), ("May 2024", 202405),
        ("Dec 2024", 202412), ("May 2025", 202505), ("Nov 2025", 202511)]):
    SESSION_ORDER[s] = k


def clean_paper_no(pno):
    if not pno:
        return None
    p = pno.upper().strip()
    p = re.sub(r"(?<=\d)P$", "", p)          # trailing OCR junk 'P'
    if p == "9524":
        p = "9624"                            # OCR misread of 9624 (Dec 2015)
    p = p.replace(" ", "").replace("-", "").replace("_", "")
    m = re.match(r"(96\d\d)([A-Z]?)", p)
    if m:
        return m.group(1) + m.group(2)
    return p


def canon_variant(r, registry_entry):
    subj = (r.get("subject") or "")
    v = []
    if re.search(r"\(\s*old\s*\)|\bold\b", subj, re.I) or r.get("variant") == "Old":
        v.append("Old syllabus")
    w = r.get("weff") or ""
    m = re.search(r"(dec|may|jul|jun)[a-z]*\.?\s*[-–—]?\s*(\d{2,4})", w + " " + subj, re.I)
    if m:
        yr = m.group(2)
        yr = ("20" + yr[-2:]) if len(yr) <= 2 else yr
        v.append(f"New (w.e.f. {m.group(1).title()} {yr})")
    elif re.search(r"\bnew\b", subj, re.I) and "Old" not in v:
        v.append("New syllabus")
    pno = r.get("paper_no") or ""
    if pno.endswith("A") and not v:
        v.append("New syllabus")
    if pno == "9697":
        v = ["New (w.e.f. Dec 2024, Paper 701-A)"]
    if pno == "9652A":
        v = ["International Trade Law (renamed, w.e.f. Dec 2022)"]
    # dedupe
    out = []
    for x in v:
        if x not in out:
            out.append(x)
    return " / ".join(out)


def label_key(label):
    m = re.match(r"p(\d+)([ab]?)", label or "")
    if not m:
        return (9999, 0)
    half = {"": 0, "a": 1, "b": 2}[m.group(2)]
    return (int(m.group(1)), half)


def all_logical(key):
    d = os.path.join(WORK, key)
    out = []
    for f in os.listdir(d):
        m = re.match(r"page-(\d+)([ab])\.txt$", f)
        if m:
            out.append((int(m.group(1)), m.group(2)))
        else:
            m = re.match(r"page-(\d+)\.txt$", f)
            if m and not os.path.exists(
                    os.path.join(d, f"page-{m.group(1)}a.txt")):
                out.append((int(m.group(1)), ""))
    return sorted(out, key=lambda x: (x[0], {"": 0, "a": 1, "b": 2}[x[1]]))


def logical_slice(all_pages, start_label, next_label):
    sk = label_key(start_label)
    nk = label_key(next_label) if next_label else (9999, 9)
    return [pg for pg in all_pages
            if sk <= (pg[0], {"": 0, "a": 1, "b": 2}[pg[1]]) < nk]


def expand_csv_pages(s):
    pages = []
    for part in s.split(","):
        part = part.strip()
        m = re.match(r"(\d+)\s*[-–]\s*(\d+)$", part)
        if m:
            pages += list(range(int(m.group(1)), int(m.group(2)) + 1))
        elif part.isdigit():
            pages.append(int(part))
    return pages


def main():
    cat = json.load(open(os.path.join(WORK, "catalog.json")))
    recs = [r for r in cat["papers"] if r.get("is3") and not r.get("drop")]

    master = []
    for key in UPLOAD_FILES:
        if key in ("May 2025", "Nov 2025"):
            continue
        # ALL records (3Y + 5Y + annual + dropped) act as span boundaries;
        # only non-dropped 3Y records become master papers
        boundaries = sorted([r for r in cat["papers"] if r["key"] == key
                             and r.get("label")],
                            key=lambda r: label_key(r["label"]))
        papers = [r for r in boundaries if r.get("is3") and not r.get("drop")]
        pages_all = all_logical(key)
        blabels = [r["label"] for r in boundaries]
        for r in papers:
            bi = blabels.index(r["label"])
            nxt = blabels[bi + 1] if bi + 1 < len(blabels) else None
            span = logical_slice(pages_all, r["label"], nxt)
            if not span:
                span = [(r["page"], "")]
            pno = clean_paper_no(r["paper_no"])
            reg = REGISTRY.get(pno)
            subject = reg[0] if reg else re.sub(r"\s+", " ", r["subject"] or "").strip()
            sem = reg[1] if reg else r["sem3"]
            code = reg[2] if reg else (r.get("code") or "")
            master.append({
                "session": r["session"], "sem": sem, "paper_no": pno,
                "subject": subject, "code": code,
                "variant": canon_variant(r, reg),
                "src_file": UPLOAD_FILES[key], "key": key,
                "pages": [list(p) for p in span],
                "notes": r.get("note", ""),
            })

    with open(os.path.join(DL, "LLB 3 Year Papers Index.csv"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            sess = row["Session"]
            pno = clean_paper_no(row["Question Paper No."].strip())
            reg = REGISTRY.get(pno)
            subj_raw = row["Subject"].strip()
            subject = reg[0] if reg else subj_raw
            master.append({
                "session": sess, "sem": reg[1] if reg else row["3-Year Semester"],
                "paper_no": pno, "subject": subject,
                "code": reg[2] if reg else row["Paper Code"],
                "variant": canon_variant(
                    {"subject": subj_raw, "variant": "", "weff": "", "paper_no": pno}, reg),
                "src_file": UPLOAD_FILES[sess], "key": sess,
                "pages": [[p, ""] for p in expand_csv_pages(row["Source pages (original file)"])],
                "notes": row.get("Remarks", ""),
            })

    for m in master:
        m["session_sort"] = SESSION_ORDER.get(m["session"], 999999)
        if m["session"] == "Nov 2015":
            m["session"], m["session_sort"] = "Dec 2015", SESSION_ORDER["Dec 2015"]
        if m["session"] == "Dec 2019":
            m["session_sort"] = SESSION_ORDER["Nov 2019"] + 1  # stray reprint, keep after Nov 2019

    unknown = {m["session"] for m in master if m["session_sort"] == 999999}
    if unknown:
        print("UNKNOWN SESSIONS:", unknown)

    master.sort(key=lambda m: (m["session_sort"], m["sem"] or "9th", m["paper_no"] or ""))
    json.dump(master, open(os.path.join(WORK, "master.json"), "w"), indent=1, ensure_ascii=False)
    print(f"master.json: {len(master)} papers across {len({m['session'] for m in master})} sessions")

    # coverage matrix
    sess_list = sorted({m["session"] for m in master}, key=lambda s: SESSION_ORDER.get(s, 999999))
    print(f"\n{'Session':10s}  1st  2nd  3rd  4th  5th  6th  total")
    for s in sess_list:
        cnt = defaultdict(int)
        for m in master:
            if m["session"] == s:
                cnt[m["sem"]] += 1
        print(f"{s:10s} {cnt['1st']:4d} {cnt['2nd']:4d} {cnt['3rd']:4d} {cnt['4th']:4d} "
              f"{cnt['5th']:4d} {cnt['6th']:4d} {sum(cnt.values()):5d}")

    # subject list per semester
    print("\nSubjects per semester:")
    bysem = defaultdict(set)
    for m in master:
        bysem[m["sem"]].add(m["subject"])
    for sem in ("1st", "2nd", "3rd", "4th", "5th", "6th"):
        print(f"  sem {sem}: {len(bysem[sem])} subjects: {sorted(bysem[sem])}")


if __name__ == "__main__":
    main()
