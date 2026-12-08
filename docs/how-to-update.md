# How to Update the Question Bank

Markdown version of `LLB 3-Year Question Bank/02 How to Update.pdf`. This guide is for whoever maintains the bank when a new exam session's papers arrive (for example "LLB 3 Year May 2026.pdf"). The whole pipeline is scripted; nothing is ever edited inside the PDFs. The catalogue files in `data/` (catalog.json, master.json) are the single source of truth, and all deliverables are regenerated from them.

## 0. Workspace and dependencies

The scripts expect the original build workspace layout (see `data/README.md`): `upload/` with the source scans, `ocr_work/` for the OCR cache and catalogue, `scripts/`, and an output folder. Copy the `data/*.json` files back to `ocr_work/` before re-running, or adjust the paths at the top of each script.

Dependencies: `python3` with pypdf / reportlab / openpyxl, `tesseract-ocr` + `poppler-utils` for OCR; `node` (with the z-ai SDK) only for regenerating Hindi answers.

## 1. The four-step update

| Step | What to do |
|---|---|
| 1. Register the scan | Copy the new PDF into `upload/`, then add one line to the FILES dictionary at the top of `scripts/parse_headers.py`: `"2026may": "LLB 3 Year May 2026.pdf"`. The key can be anything unique; the value must match the file name exactly. |
| 2. OCR the file | Add the same key to FILES in `scripts/ocr_all_files.py` and run `python3 scripts/ocr_all_files.py 2026may`. Renders every page at 150 dpi and OCR-scans it (~one minute per 100 pages). Re-running is safe — finished pages are cached. |
| 3. Re-run the catalogue chain | In order: `python3 scripts/parse_headers.py` (detects every paper header) → `python3 scripts/postprocess.py` (re-applies the standing fixes: paper numbers recovered from footers, known patches, duplicate-scan drops) → `python3 scripts/build_master.py` (writes master.json and prints a coverage matrix — check that the new session's row looks sane). |
| 4. Rebuild the deliverables | `python3 scripts/build_bank.py` regenerates all 37 subject PDFs with the new session inserted chronologically; `python3 scripts/build_index.py` refreshes the Master Index workbook; `python3 scripts/match_questions.py` then rebuilds the frequency analysis data and `python3 scripts/build_freq_xlsx.py` regenerates `03 Repeated Questions - Frequency Analysis.xlsx`. File names update their year range automatically (e.g. `... - 2015-2026.pdf`). |

## 2. Quality check before trusting the run

The coverage matrix printed by `build_master.py` is the acceptance test. For the new session, verify that:

- every paper has a number (96xx), a session, a subject and a semester — no blanks in the row;
- the paper count matches the physical scan (~20–30 papers for a full session);
- the subjects listed match the semester (odd semesters in Nov/Dec, even in May);
- no paper appears twice (a new duplicate shows up as an inflated count and needs one line in the DROPS table of `postprocess.py`).

If a paper's fields are blank, its header OCR failed. Open the page image (`ocr_work/<key>/page-NN.jpg`), read the header by eye, and add the values to the PATCHES table in `scripts/postprocess.py` — one entry, keyed by (file key, page number). This is exactly how the hard-to-read headers in the 2019–2023 scans were fixed.

## 3. Handling difficult scans

The library's scans arrive in four flavours; all have automated handlers:

| Symptom | How it shows | Fix |
|---|---|---|
| Sideways pages (2022–2024 files) | OCR text comes out empty or reversed | `scripts/fix_page_rotations.py` — tests each page both ways and rotates; then re-run the catalogue chain |
| Two pages on one sheet, upright (Nov 2019) | Two footers/page numbers per page | handled automatically by the parser (page-NNa / page-NNb halves) |
| Two pages per sheet AND rotated (Jul 2020/2021) | Whole file OCRs to nothing; pages look landscape after rotation | `scripts/reconstruct_july.py` — rebuilds true page order from footer codes; needs a per-file ROT entry |
| Duplicate scans | Same paper number twice in one session | image-hash compare (`scripts/compare_dupes.py`), then one line in the DROPS table of `postprocess.py` |

## 4. Refreshing the frequency analysis and Hindi answers

- **Question extraction** — `python3 scripts/extract_questions.py` parses every paper's OCR text into individual questions (footer noise, instructions and Gurmukhi boilerplate removed; two parsing tiers cover both clean scans and old column-layout scans). Output: `questions.json` (currently 3,184 questions from 431 papers).
- **Frequency analysis** — `python3 scripts/match_questions.py` clusters the questions per subject with fuzzy text matching (leader clustering, no transitive merging; a question counts once per session even across old/new syllabus variants) and writes `freq_clusters.json` and `subpart_clusters.json`; then `python3 scripts/build_freq_xlsx.py` regenerates the xlsx (per-semester sheets, hot topics, review checks).
- **Hindi model answers** (optional) — `node scripts/gen_hindi_answers.js` generates Hindi model answers for the most-repeated questions (selection saved in `data/answer_selection.json`; re-run the selection step if the top questions change), then `node scripts/build_hindi_docx.js` rebuilds `04 Most Repeated Questions - Hindi Answers.docx`. Both are resume-safe and can be interrupted.

Acceptance checks: `extract_questions.py` should report roughly 7–8 questions per paper (zero-question papers indicate a layout the parser does not know), and `match_questions.py` should print a sensible cluster count with the top clusters being genuinely repeated questions. The xlsx Review sheet cross-checks all row counts automatically.

## 5. Naming and registry rules

- **Source scans**: name by session — "LLB 3 Year &lt;Month Year&gt;.pdf". The printed session date on each paper always wins over the file name (the 2022 file actually contained three sessions; each paper was filed under its own printed date).
- **Output files**: never rename subject PDFs by hand. The 01/02/... numbering follows the course paper-code order and is regenerated on every build.
- **New paper numbers**: the college introduced 9696/9697 in December 2024. When a new number appears, add one line to REGISTRY in `scripts/build_master.py` mapping it to (subject, semester, course code). Unknown numbers fall back to the OCR'd header text and are easy to spot in the coverage matrix.
- **New subjects or semesters**: add the subject to SUBJ_ORDER in `scripts/build_bank.py` so it gets a numbered file in the right semester folder.

## 6. Script reference

### OCR
| Script | Purpose |
|---|---|
| `ocr_all_files.py` | renders pages at 150 dpi and OCR-scans them (cached, re-runnable) |
| `ocr_2025.py` | same OCR step for the combined 5-Year/3-Year 2025 files (May/Nov keys) |
| `ocr_all_pages.py` | the original OCR pass for the two 2025 files (legacy) |
| `ocr_headers.py` | re-OCR of the header region (top ~30%) of each paper's first page at 300 dpi |

### Scan repair
| Script | Purpose |
|---|---|
| `fix_page_rotations.py` | detects and records per-page rotation for all files |
| `split_rotated_2up.py` | splits rotated two-up sheets into left/right halves |
| `reconstruct_july.py` | rebuilds page order for the rotated 2-up booklets (footer-based) |
| `fix_rotated.py` / `fix_july_2up.py` / `reprocess_special.py` / `fix_catalog.py` / `patch_catalog.py` | one-off repair passes used during the original build |
| `compare_dupes.py` | compares suspect duplicate pages via image-hash similarity |

### Catalogue and build
| Script | Purpose |
|---|---|
| `parse_headers.py` | detects paper headers and extracts metadata → catalog.json |
| `postprocess.py` | all catalogue post-processing in one idempotent script (footer numbers, patches, duplicate drops) |
| `build_master.py` | merges everything into master.json + prints the coverage matrix |
| `build_bank.py` | generates the 37 subject PDFs with covers and bookmarks |
| `build_index.py` | generates `00 Master Index.xlsx` |
| `split_3year.py` | the original 2025-only splitter (session PDFs + CSV index) |
| `validate_spans.py` | validation pass on page spans |
| `verify_bank.py` / `verify_output.py` | final verification of the whole bank / the session PDFs |
| `explore_ocr.py` | helper for eyeballing OCR text while finding paper starts |

### Analysis, answers and documents
| Script | Purpose |
|---|---|
| `extract_questions.py` | parses OCR text of every paper into individual questions → questions.json |
| `match_questions.py` | clusters repeated questions + hot topics across sessions |
| `build_freq_xlsx.py` | generates `03 Repeated Questions - Frequency Analysis.xlsx` |
| `gen_hindi_answers.js` | generates Hindi model answers for the top repeated questions (resume-safe; needs the z-ai SDK) |
| `build_hindi_docx.js` | generates `04 Most Repeated Questions - Hindi Answers.docx` |
| `patch_docx_footers.py` / `fix_toc_dup.py` | post-processing fixups for the Hindi docx |
| `build_report.py` | regenerates `01 Analysis Report.pdf` |
| `build_sop.py` | regenerates `02 How to Update.pdf` |

Total time for a routine update: about ten minutes, most of it OCR. The bank is regenerated, never edited — which is what keeps 37 files, 431 papers and the index consistent with each other after every session.
