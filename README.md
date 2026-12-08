# LL.B. 3-Year Question Bank (2015–2025)

Every question paper actually sat by 3-Year LL.B. (Hons.) students — **431 papers from 20 exam sessions (December 2015 – November 2025)**, OCR-verified, repaired, and arranged **semester by semester, subject by subject**, for exam preparation.

Built automatically from 17 library scans (1,900+ pages OCR-verified) by the scripted pipeline in `scripts/`. The catalogue (`data/master.json`) is the single source of truth: every PDF is regenerated from it, never edited by hand.

## The numbers

| | |
|---|---|
| Question papers | 431 |
| Exam sessions | 20 (Dec 2015 – Nov 2025) |
| Subject files / semester slots | 37 across 6 semesters |
| Scanned pages filed | ~1,250 |
| Questions parsed for frequency analysis | 3,184 |
| Questions repeated in 2+ sessions | 403 (169 in 3+, 80 in 4+, 40 in 5+) |
| Recurring short-note topics (3+ sessions) | 297 |
| Hindi model answers | 86 most-repeated questions, all semesters |

## Repository layout

```
├── LLB 3-Year Question Bank/          # main deliverable (42 files)
│   ├── 00 Master Index.xlsx           # catalogue of all 431 papers + coverage matrix + gaps sheet
│   ├── 01 Analysis Report.pdf         # full analysis & categorisation report
│   ├── 02 How to Update.pdf           # maintenance SOP (markdown version: docs/how-to-update.md)
│   ├── 03 Repeated Questions - Frequency Analysis.xlsx
│   ├── 04 Most Repeated Questions - Hindi Answers.docx
│   ├── Year 1 - Semester 1/           # 7 subject PDFs (papers 501-507)
│   ├── Year 1 - Semester 2/           # 6 subject PDFs (601-606)
│   ├── Year 2 - Semester 3/           # 7 subject PDFs (701-707)
│   ├── Year 2 - Semester 4/           # 6 subject PDFs (801-806)
│   ├── Year 3 - Semester 5/           # 7 subject PDFs (901-907)
│   └── Year 3 - Semester 6/           # 4 subject PDFs (1001-1005)
├── LLB 3 Year May 2025.pdf            # session-wise view (kept as an alternative)
├── LLB 3 Year Nov 2025.pdf
├── data/                              # machine-readable catalogue & analysis data (JSON + CSV)
├── docs/                              # markdown guides (how to update, analysis summary, uploading)
└── scripts/                           # the OCR → catalogue → build pipeline (Python + Node)
```

## How to use it for exam preparation

1. **Find your subject** — open `LLB 3-Year Question Bank/Year X - Semester Y/` and the subject PDF. Every exam session of that subject is inside, oldest to newest, each on its own bookmark (Old/New syllabus variants labelled).
2. **Pattern first** — the papers follow a fixed shape: 5–6 long questions, one per syllabus unit, plus a compulsory short-note question. That shape has not changed since 2015. Read the newest three papers first.
3. **Repeated topics are the biggest asset** — open `03 Repeated Questions - Frequency Analysis.xlsx`: per-semester sheets of every question asked in 2+ sessions, sorted by how often it was asked, with the exact session list and last-asked session. A topic asked in four of ten sessions should be expected again.
4. **Hindi model answers** — `04 Most Repeated Questions - Hindi Answers.docx` covers the 86 most-repeated questions with संक्षिप्त उत्तर / मुख्य विवेचन / निष्कर्ष sections.
5. **Check the syllabus variant before practising** — bookmarks mark Old / New (w.e.f.) versions; practise the version your batch follows, using the other only for extra questions on unchanged topics.
6. **Plan with the index, not the folders** — `00 Master Index.xlsx` has a subject × session grid showing how many sittings exist per subject and where papers are missing.

> The Hindi model answers are **AI-generated study aids** citing standard acts and cases. Cross-check them against your prescribed textbooks and class notes before relying on them.

## Coverage at a glance

| Semester | 1 | 2 | 3 | 4 | 5 | 6 | Total |
|---|---|---|---|---|---|---|---|
| Papers | 72 | 54 | 71 | 46 | 112 | 76 | 431 |

Odd semesters are examined Nov/Dec, even semesters Apr–May; Semesters 5–6 appear in both. The session-by-session matrix and every known gap: `docs/analysis-summary.md` and the Master Index workbook.

## Maintaining the bank

Adding a new session (e.g. "LLB 3 Year May 2026.pdf") is a **four-command job** — see [`docs/how-to-update.md`](docs/how-to-update.md). The whole update takes about ten minutes, most of it OCR.

## Notes

- A paper is included only if its printed header says "Common with LL.B. (Hons.) 3 Year Course" or is headed directly for the 3-Year course; 5-Year-only papers were dropped.
- Scan defects (rotated pages, two-up COVID booklets, duplicate scans, mixed sessions) were detected and fixed automatically — see `docs/analysis-summary.md`.
- The ~1 GB of source scans and the OCR page cache are deliberately **not** stored in this repo; everything can be regenerated from the catalogue and sources.
- These papers belong to the university: keep this repository **private** and share it only within your own batch (Settings → Collaborators).
