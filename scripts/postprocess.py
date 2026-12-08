#!/usr/bin/env python3
"""All catalog post-processing in one idempotent script (run after parse_headers.py):
  1. footer-based paper_no recovery + session fallback + sem inference (fix_catalog)
  2. manual header patches (verified by eye/VLM)
  3. duplicate-scan drops (verified by image hash / VLM)
  4. manual records for papers whose header page is missing from the scan
  5. annual-scheme (special chance) exclusions
"""
import json
import os
import re

WORK = "/home/z/my-project/ocr_work"
P = os.path.join(WORK, "catalog.json")

FILE_SESSION = {
    "2014may": "May 2014", "2015dec": "Dec 2015", "2016may": "May 2016",
    "2016nov": "Nov 2016", "2017may": "May 2017", "2017nov": "Nov 2017",
    "2018may": "May 2018", "2018nov": "Nov 2018", "2019nov": "Nov 2019",
    "2022": None, "2023": None, "2024may": "May 2024", "2024dec": "Dec 2024",
}

RE_FOOT = re.compile(r"(9[4-9]\d{2})\s*[-_ ]{0,3}([A-Z])?")


def page_txt(key, page):
    d = os.path.join(WORK, key)
    for pat in (f"page-{page:03d}.txt", f"page-{page:02d}.txt"):
        p = os.path.join(d, pat)
        if os.path.exists(p):
            return open(p, encoding="utf-8", errors="ignore").read()
    return ""


def sem_from_no(pno):
    m = re.match(r"(96\d\d)", pno or "")
    if not m:
        return None
    n = int(m.group(1))
    for lo, hi, sem in ((9621, 9627, "1st"), (9628, 9633, "2nd"), (9634, 9640, "3rd"),
                        (9641, 9646, "4th"), (9647, 9653, "5th"), (9654, 9658, "6th")):
        if lo <= n <= hi:
            return sem
    return None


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
    ("2018may", 11): {"session": "May 2018"},   # 'May 2017' was the w.e.f. date
}

DROPS = [
    ("2016may", 1, "duplicate scan of page 2 header; kept p2-5"),
    ("2017nov", 121, "duplicate scan of page 122 header; kept p122-124"),
    ("2019nov", 28, "second full scan of 9631; kept p26-27"),
    ("2019nov", 35, "second full scan of 9635-A; kept p33-34"),
    ("2021jul_rec", 88, "duplicate header page of 9641; kept p84-87"),
    ("2022", 65, "duplicate scan of 9635 Law of Crimes-II Old; kept p63-64"),
]

# papers whose header page is missing from the scan (content pages present)
MANUAL_RECORDS = [
    dict(key="2019nov", page=32, label="p032a", op="left", paper_no="9634",
         session="Nov 2019", subject="JURISPRUDENCE", sem3="3rd", is3=True,
         note="first page (header) missing in source scan; pages 2-3 present",
         manual=True),
]

FOOTER_PNO_FIX = {"9635P": "9635", "9640P": "9640", "9622P": "9622",
                  "9626P": "9626", "9623P": "9623", "9524": "9624"}


def main():
    c = json.load(open(P))
    # remove previous manual records (idempotency)
    c["papers"] = [r for r in c["papers"] if not r.get("manual")]
    log = []

    for r in c["papers"]:
        # 0. drop flags (re-applied every run)
        for key, pg, reason in DROPS:
            if r["key"] == key and r["page"] == pg and not r.get("drop"):
                r["drop"] = True
                r["drop_reason"] = reason
                log.append(f"drop {key} p{pg}")
        # 5. annual-scheme exclusions
        if r["key"] == "2017nov" and r.get("session") == "Oct 2017" and not r.get("drop"):
            r["drop"] = True
            r["drop_reason"] = "annual scheme (special chance) paper - not the semester course"
            log.append(f"drop annual {r['key']} p{r['page']}")
        # 2. patches
        k = (r["key"], r["page"])
        if k in PATCHES and not r.get("patched"):
            r.update(PATCHES[k])
            r["patched"] = True
            log.append(f"patch {k}")
        # footer paper-number junk fixes
        if r.get("paper_no") in FOOTER_PNO_FIX:
            r["paper_no"] = FOOTER_PNO_FIX[r["paper_no"]]
        # 1. footer paper_no / session fallback / sem inference
        if r.get("is3") and not r.get("drop"):
            if not r["paper_no"]:
                tail = page_txt(r["key"], r["page"])[-350:]
                m = RE_FOOT.findall(tail)
                if m:
                    pno = m[-1][0] + (m[-1][1] or "")
                    r["paper_no"] = FOOTER_PNO_FIX.get(pno, pno)
                    r["paper_no_src"] = "footer"
                    log.append(f"footer-no {r['key']} p{r['page']}={r['paper_no']}")
            if not r["session"] and FILE_SESSION.get(r["key"]):
                r["session"] = FILE_SESSION[r["key"]]
                r["session_src"] = "file"
                log.append(f"session {r['key']} p{r['page']}")
            if not r["sem3"] and r["paper_no"]:
                s = sem_from_no(r["paper_no"])
                if s:
                    r["sem3"] = s
                    r["sem3_src"] = "inferred"
                    log.append(f"sem {r['key']} p{r['page']}={s}")

    c["papers"].extend(MANUAL_RECORDS)
    json.dump(c, open(P, "w"), indent=1, ensure_ascii=False)
    print(f"postprocess: {len(log)} actions")
    for l in log[:30]:
        print("  ", l)

    bad = [r for r in c["papers"]
           if r.get("is3") and not r.get("drop")
           and not (r.get("paper_no") and r.get("session") and r.get("subject") and r.get("sem3"))]
    print(f"3Y papers with missing fields: {len(bad)}")


if __name__ == "__main__":
    main()
