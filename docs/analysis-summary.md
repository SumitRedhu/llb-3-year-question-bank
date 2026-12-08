# Analysis Summary

Markdown companion to `LLB 3-Year Question Bank/01 Analysis Report.pdf` (the PDF is the full report; this file gives the same facts for quick reference on GitHub).

## Source material

17 separate PDF scans from the college library, covering every exam session from December 2015 to November 2025, from small 12-page scans to a 226-page compilation. Four files (2022, 2023, May 2024, December 2024) were already 3-Year-only; the other thirteen mixed 5-Year and 3-Year papers and needed separation. Two COVID-era files (July 2020, July 2021) were scanned as rotated two-pages-per-sheet booklets requiring page-by-page reconstruction.

| Session | Papers | Semesters | Note |
|---|---|---|---|
| Dec 2015 | 29 | 1:7, 3:9, 5:8, 6:5 | first session of the semester scheme |
| May 2016 | 25 | 2:6, 4:7, 5:7, 6:5 | |
| Nov 2016 | 27 | 1:7, 3:8, 5:8, 6:4 | |
| May 2017 | 25 | 2:6, 4:7, 5:7, 6:5 | |
| Nov 2017 | 29 | 1:7, 3:9, 5:8, 6:5 | file also held 27 old Annual-Scheme papers (excluded) |
| May 2018 | 27 | 1:1, 2:6, 4:7, 5:8, 6:5 | |
| Nov 2018 | 28 | 1:7, 3:10, 5:7, 6:4 | |
| Nov 2019 | 25 | 1:6, 2:3, 3:6, 5:6, 6:4 | two papers lost their header page in the scan |
| Dec 2019 | 1 | 2:1 | stray reprint (filed under its printed date) |
| Jul 2020 | 6 | 6:6 | fully rotated 2-up scan, reconstructed |
| Jul 2021 | 22 | 1:1, 2:7, 4:4, 5:4, 6:6 | rotated 2-up booklet, reconstructed from footer codes |
| Feb 2022 | 11 | 1:6, 2:1, 3:3, 5:1 | special COVID re-exam session |
| Jul 2022 | 18 | 2:3, 4:6, 5:5, 6:4 | |
| Dec 2022 | 25 | 1:5, 2:2, 3:7, 5:6, 6:5 | the "2022" file bundles Feb + Jul + Dec 2022 |
| May 2023 | 18 | 1:2, 2:6, 4:5, 5:3, 6:2 | partial scan (~18 of ~26 papers) |
| Nov 2023 | 24 | 1:8, 3:4, 5:8, 6:4 | |
| May 2024 | 21 | 2:7, 4:6, 5:8 | many rotated 2-up pages, split and corrected |
| Dec 2024 | 29 | 1:8, 3:10, 5:7, 6:4 | new paper numbers 9696/9697 introduced |
| May 2025 | 19 | 2:6, 4:4, 5:5, 6:4 | duplicate scans removed |
| Nov 2025 | 22 | 1:7, 3:5, 5:6, 6:4 | |

## How each paper was identified

Every page was OCR-scanned and scored for header evidence: the Roll No line, a standalone four-digit paper number (9621–9658, with -A variants), the course line (5-Year / 3-Year), the semester, the "Examination – Month, Year" line, and the marks block. A page scoring above threshold starts a new paper, which runs until the next header.

The 3-Year test is deliberately conservative: a paper is included only when its header mentions the 3-Year course — "Common with LL.B. (Hons.) 3 Year Course" or a direct 3-Year heading. Papers headed only for the 5-Year course (Hindi, English, Political Science, Sociology, Economics, History, Disaster Management) were dropped.

Because the college has kept the 9621–9658 numbering block stable for a decade, the paper number alone determines the subject and semester (9621–9627 = Semester 1, 9628–9633 = Semester 2, and so on). All extracted metadata was cross-checked against this registry, which corrected every OCR misread of subject names and semester lines.

## Scan-quality problems found and fixed

Roughly one in six pages needed repair. All issues were detected automatically and are recorded in `data/`:

- **Rotated pages** — the 2022–2024 scans alternate upright and sideways pages; ~105 pages were auto-detected by OCR quality testing and rotated back (`page_rotations.json`).
- **Two-up sheets** — July 2020 and July 2021 are booklets scanned two pages per sheet, some upside-down; true page order was rebuilt from printed footer codes like "9622_3150 (2) RD-3218" (`recon_map.json`). Later files mix rotated 2-up pages; these were rotated, split into halves and re-OCR'd (`rotated_2up.json`, `logical_pages.json`).
- **Duplicate scans** — six papers were scanned twice; detected by image hashing and removed, keeping the cleaner copy.
- **Missing header pages** — in Nov 2019 the first page of Jurisprudence (9634) was never scanned; the remaining pages are included and flagged in the index.
- **Wrong-session papers** — the 2022 file bundles three sessions plus one stray Dec 2019 reprint; each paper is filed under the session printed on it, not the file name.
- **Annual-scheme papers** — pages 158–226 of the Nov 2017 file are a discontinued course's papers; excluded from the semester bank.

## The categorisation (and why)

Three levels: **Year/Semester → Subject → exam session (chronological)**. Inside every subject file, papers are ordered oldest-to-newest, each with a bookmark such as "Dec 2022 – Competition Law (Paper 9637A, New (w.e.f. Dec 2013))", plus a generated cover page listing the sessions included. Where the college ran Old and New syllabus versions of a subject in the same session, both are kept and labelled.

| Organisation | What the student does to see one subject's history | Updating |
|---|---|---|
| By session (one PDF per exam, as scanned) | Opens up to 20 separate files per subject | every new session adds a file nobody reads together |
| By calendar year | A subject's papers scatter across 2 files, semesters mixed | awkward |
| **By semester → subject → session** (used) | **Opens exactly one file — every paper for that subject, in order, with bookmarks** | **one command regenerates the file with the new session appended** |

The decisive advantage is exam preparation: law exams are prepared subject-by-subject against the last five to ten papers of that subject; the file-per-subject layout makes question style per unit, the compulsory short-note bank, and topics that repeat every second or third session visible at a glance. Session-wise or year-wise files bury exactly this signal.

## Coverage

Every subject slot has between 6 and 24 past papers; the last five sessions (2023–2025) are nearly complete. Known gaps are properties of the source scans, not the processing: February 2022 and the two July sessions are COVID-era re-exam sittings (partial by nature); the May 2023 file is a partial scan; Nov 2019 lacks a few papers and two header pages. The "Gaps & Notes" sheet of the Master Index lists every missing subject per session.

Semester totals: Sem 1 = 72, Sem 2 = 54, Sem 3 = 71, Sem 4 = 46, Sem 5 = 112, Sem 6 = 76 → **431 papers**.

## Frequency analysis

- 3,184 questions parsed from the OCR text of all 431 papers (`data/questions.json`).
- Clustered per (semester, subject) with fuzzy matching across sessions; a question counts once per session even across old/new syllabus variants.
- 403 questions asked in 2+ sessions, 169 in 3+, 80 in 4+, 40 in 5+.
- 297 short-note topics recur in 3+ sessions (the "Hot Topics" sheet).
- Presented in `03 Repeated Questions - Frequency Analysis.xlsx` (per-semester sheets, hot topics, summary with the top 15 most-repeated questions of the whole course).

## Subjects per semester

| Semester | Papers | Subjects (course paper code) |
|---|---|---|
| Y1/S1 | 72 | Law of Contract (501), Family Law-I (502), Law of Crimes-I (503), Constitutional Law-I (504), Law of Torts (505), Professional Ethics & Accounting (506), Company Law (507) |
| Y1/S2 | 54 | Special Contract (601), Family Law-II (602), Constitutional Law-II (603), Public International Law (604), Right to Information Law (605), Information Technology / Cyber Law (606) |
| Y2/S3 | 71 | Jurisprudence (701), Law of Crimes-II (702), Administrative Law (703), Competition Law (704), Principles of Taxation Law (705), Labour & Industrial Law-I (706), Banking Law incl. NI Act (707) |
| Y2/S4 | 46 | Law of Evidence (801), Environmental Law (802), Labour & Industrial Law-II (803), Property Law (804), Equity & Trust (805), Penology & Victimology (806) |
| Y3/S5 | 112 | Civil Procedure Code & Limitation (901), Drafting, Pleading & Conveyancing (902), ADR Systems (903), Law of Corporate Finance (904), Private International Law (905), Foreign / International Trade Law (906), Insurance Law (907) |
| Y3/S6 | 76 | Land Law, Tenancy & Panchayat (1001), Intellectual Property Law (1002), Interpretation of Statutes (1003), Financial Market Regulations (1005) |
