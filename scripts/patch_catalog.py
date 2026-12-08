#!/usr/bin/env python3
"""Direct manual patches for records whose headers were verified by eye/VLM,
plus paper_no inference from canonical subject mapping."""
import json

P = "/home/z/my-project/ocr_work/catalog.json"
c = json.load(open(P))

# (key, page) -> dict of field overrides
PATCHES = {
    ("2019nov", 33): {"session": "Nov 2019", "subject": "LAW OF CRIMES-II (w.e.f. Dec-2018)",
                      "sem3": "3rd", "paper_no": "9635-A"},
    ("2019nov", 51): {"session": "Nov 2019",
                      "subject": "PROFESSIONAL ETHICS & PROFESSIONAL ACCOUNTING SYSTEM",
                      "sem3": "1st", "paper_no": "9626"},
    ("2019nov", 75): {"session": "Nov 2019",
                      "subject": "FINANCIAL MARKET REGULATIONS (w.e.f. Dec-13)",
                      "sem3": "6th", "paper_no": "9658-A"},
    ("2022", 3): {"session": "Dec 2022", "subject": "INTELLECTUAL PROPERTY LAW",
                  "sem3": "6th", "paper_no": "9655"},
    ("2022", 5): {"session": "Dec 2022", "subject": "INTERPRETATION OF STATUTES",
                  "sem3": "6th", "paper_no": "9656"},
    ("2022", 31): {"session": "Dec 2022", "subject": "PRIVATE INTERNATIONAL LAW",
                   "sem3": "5th", "paper_no": "9651"},
    ("2023", 1): {"session": "Nov 2023",
                  "subject": "LAND LAWS, TENANCY & PANCHAYAT (w.e.f. May-19)",
                  "sem3": "6th", "paper_no": "9654-A"},
}

# canonical subject -> paper number (stable across sessions at this college)
SUBJ_TO_NO = [
    (r"professional ethic", "9626"),
    (r"law of torts", "9625"),
    (r"administrative law", "9636"),
    (r"competition law", "9637"),
    (r"taxation", "9638"),
    (r"labour and industrial law-i\b|labour & industrial law-i\b|labour and industrtrial law", "9639"),
    (r"banking law", "9640"),
    (r"civil procedure|c\.?p\.?c", "9647"),
    (r"intellectual property", "9655"),
    (r"interpretation of statute", "9656"),
    (r"law of contract", "9621"),
    (r"company law", "9627"),
    (r"public international", "9631"),
    (r"right to information", "9632"),
    (r"family law-i\b", "9622"),
    (r"law of crimes-i\b|law of crimes -i\b|law of crimes-!\b", "9623"),
    (r"constitutional law-i\b|con\s*stitutional law-i\b", "9624"),
]

n_patch = n_infer = 0
for r in c["papers"]:
    k = (r["key"], r["page"])
    if k in PATCHES:
        r.update(PATCHES[k])
        r["patched"] = True
        n_patch += 1
    if r.get("is3") and not r["paper_no"] and r.get("subject"):
        for pat, no in SUBJ_TO_NO:
            import re
            if re.search(pat, r["subject"], re.I):
                r["paper_no"] = no
                r["paper_no_src"] = "subject-inferred"
                n_infer += 1
                break

json.dump(c, open(P, "w"), indent=1, ensure_ascii=False)
print(f"patched {n_patch}, inferred {n_infer}")

bad = [r for r in c["papers"] if r["is3"] and not (r["paper_no"] and r["session"] and r["subject"] and r["sem3"])]
print(f"still ambiguous: {len(bad)}")
for r in bad:
    print(f"  {r['key']:12s} p{r['page']:<4d} | {r['paper_no'] or '?':6s} | {r['session'] or '?':9s} | {r['sem3']} | {(r['subject'] or '')[:40]}")
