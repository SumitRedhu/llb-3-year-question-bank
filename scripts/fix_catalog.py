#!/usr/bin/env python3
"""Second-pass fixes on the parsed catalog:
1. paper_no missing -> recover from page footer codes ('9625-4500-(P-3)(Q-9)(18)')
2. session missing -> fall back to file-level session (from filename / majority)
3. sem3 missing -> infer from the stable paper-number -> semester ranges
   (9621-27:1, 9628-33:2, 9634-40:3, 9641-46:4, 9647-53:5, 9654-58:6)
Writes catalog.json back with fixes + a fix log.
"""
import json
import os
import re

WORK = "/home/z/my-project/ocr_work"

FILE_SESSION = {
    "2014may": "May 2014", "2015dec": "Dec 2015", "2016may": "May 2016",
    "2016nov": "Nov 2016", "2017may": "May 2017", "2017nov": "Nov 2017",
    "2018may": "May 2018", "2018nov": "Nov 2018", "2019nov": "Nov 2019",
    "2020jul_rec": "Jul 2020", "2021jul_rec": "Jul 2021", "2022": None,
    "2023": None, "2024may": "May 2024", "2024dec": "Dec 2024",
}

RE_FOOT = re.compile(r"(9[4-9]\d{2})\s*[-_ ]{0,3}([A-Z])?")


def page_txt(key, page):
    d = os.path.join(WORK, key)
    for pat in (f"page-{page:03d}.txt", f"page-{page:02d}.txt"):
        p = os.path.join(d, pat)
        if os.path.exists(p):
            return open(p, encoding="utf-8", errors="ignore").read()
    return ""


def main():
    cat = json.load(open(os.path.join(WORK, "catalog.json")))
    log = []
    for r in cat["papers"]:
        if not r.get("is3"):
            continue
        # 1. footer paper number
        if not r["paper_no"]:
            tail = page_txt(r["key"], r["page"])[-350:]
            m = RE_FOOT.findall(tail)
            if m:
                r["paper_no"] = m[-1][0] + (m[-1][1] or "")
                r["paper_no_src"] = "footer"
                log.append(f"{r['key']} p{r['page']}: paper_no={r['paper_no']} (footer)")
        # 2. session fallback
        if not r["session"] and FILE_SESSION.get(r["key"]):
            r["session"] = FILE_SESSION[r["key"]]
            r["session_src"] = "file"
            log.append(f"{r['key']} p{r['page']}: session={r['session']} (file-level)")
        # 3. sem3 inference from paper number
        if not r["sem3"] and r["paper_no"]:
            m = re.match(r"(96\d\d)", r["paper_no"])
            if m:
                n = int(m.group(1))
                if 9621 <= n <= 9627:
                    r["sem3"] = "1st"
                elif 9628 <= n <= 9633:
                    r["sem3"] = "2nd"
                elif 9634 <= n <= 9640:
                    r["sem3"] = "3rd"
                elif 9641 <= n <= 9646:
                    r["sem3"] = "4th"
                elif 9647 <= n <= 9653:
                    r["sem3"] = "5th"
                elif 9654 <= n <= 9658:
                    r["sem3"] = "6th"
                if r["sem3"]:
                    r["sem3_src"] = "inferred"
                    log.append(f"{r['key']} p{r['page']}: sem3={r['sem3']} (inferred from {r['paper_no']})")

    json.dump(cat, open(os.path.join(WORK, "catalog.json"), "w"), indent=1, ensure_ascii=False)
    print(f"{len(log)} fixes applied")
    for l in log:
        print(" ", l)


if __name__ == "__main__":
    main()
