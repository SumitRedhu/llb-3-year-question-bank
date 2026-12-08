# scripts/ — the build pipeline

The complete pipeline that turned 17 library scans (~1,900 pages) into the
question bank, the frequency analysis and the Hindi model answers. Python 3
(pypdf, reportlab, openpyxl) + tesseract/poppler for OCR; Node (z-ai SDK) only
for the Hindi-answer generation.

All scripts were written for the original build workspace and use absolute
paths rooted at `/home/z/my-project/`. To re-run them, recreate that layout
(`upload/` with the source scans, `ocr_work/` for the OCR cache — copy the
`data/*.json` files back to `ocr_work/` first — and an output folder), or
adjust the paths at the top of each script. See `data/README.md` for the
folder mapping and `docs/how-to-update.md` for the run order.

## Run order (per update)

```
ocr_all_files.py          # 1. render + OCR new scans (cached)
fix_page_rotations.py     # 2. repair sideways / 2-up pages (as needed)
parse_headers.py          # 3. detect paper headers -> catalog.json
postprocess.py            # 4. apply standing fixes (footer numbers, patches, drops)
build_master.py           # 5. master.json + coverage matrix (the acceptance test)
build_bank.py             # 6. regenerate the 37 subject PDFs
build_index.py            # 7. regenerate 00 Master Index.xlsx
extract_questions.py      # 8. questions.json (3,184 questions)
match_questions.py        # 9. repeated-question clusters + hot topics
build_freq_xlsx.py        # 10. 03 Repeated Questions - Frequency Analysis.xlsx
gen_hindi_answers.js      # 11. optional: Hindi model answers (resume-safe)
build_hindi_docx.js       # 12. 04 Most Repeated Questions - Hindi Answers.docx
likely_questions.py       # 13. Semester 1 most-likely ranking -> data/likely_sem1.json
build_sem1_focus.js       # 14. 05 Semester 1 - Exam Focus Pack.docx
gen_sem1_answers.js       # 15. optional: 40 more Hindi answers for Semester 1 (resume-safe)
build_sem1_hindi_docx.js  # 16. 06 Semester 1 - Hindi Answers.docx
```

## Inventory

| Script | Purpose |
|---|---|
| `ocr_all_files.py` | renders pages of the historical PDFs at 150 dpi and OCR-scans them (cached, re-runnable) |
| `ocr_2025.py` | OCR step for the combined 5-Year/3-Year 2025 files (May/Nov keys) |
| `ocr_all_pages.py` | the original OCR pass for the two 2025 files (legacy) |
| `ocr_headers.py` | re-OCR of the header region (top ~30%) of each paper's first page at 300 dpi |
| `fix_page_rotations.py` | detects and records per-page rotation for all files |
| `split_rotated_2up.py` | splits rotated two-up pages into a/b halves |
| `reconstruct_july.py` | rebuilds true page order for the two July 2-up files |
| `fix_rotated.py` | re-does the July 2020/2021 rotations from the source PDFs |
| `fix_july_2up.py` | handles the two July COVID-era files |
| `reprocess_special.py` | reprocesses special-case scans |
| `fix_catalog.py` | second-pass fixes on the parsed catalog |
| `patch_catalog.py` | manual patches for records whose headers were verified by eye |
| `compare_dupes.py` | compares suspect duplicate pages via average-hash similarity |
| `explore_ocr.py` | exploration helper: condensed header-ish lines per page |
| `parse_headers.py` | parses OCR text, detects paper headers, extracts metadata → catalog.json |
| `postprocess.py` | all catalogue post-processing in one idempotent script |
| `build_master.py` | builds the master catalogue of all 3-Year papers (2015–2025) |
| `build_bank.py` | builds the student-facing Question Bank (37 subject PDFs) |
| `build_index.py` | builds `00 Master Index.xlsx` |
| `build_report.py` | generates `01 Analysis Report.pdf` |
| `build_sop.py` | generates `02 How to Update.pdf` |
| `build_freq_xlsx.py` | builds `03 Repeated Questions - Frequency Analysis.xlsx` |
| `extract_questions.py` | extracts individual questions from every paper → questions.json |
| `match_questions.py` | clusters repeated questions across sessions, per (semester, subject-code) |
| `gen_hindi_answers.js` | generates Hindi model answers for the top repeated questions (resume-safe; z-ai SDK) |
| `build_hindi_docx.js` | builds `04 Most Repeated Questions - Hindi Answers.docx` |
| `likely_questions.py` | ranks Semester 1 repeated questions by frequency + recency into most-likely lists (`data/likely_sem1.json`) |
| `build_sem1_focus.js` | builds `05 Semester 1 - Exam Focus Pack.docx` (most repeated + most likely + hot topics per subject) |
| `gen_sem1_answers.js` | generates the 40 additional Semester 1 Hindi answers, ids 87-126 (resume-safe; z-ai SDK) |
| `build_sem1_hindi_docx.js` | builds `06 Semester 1 - Hindi Answers.docx` (all 57 repeated questions, ranks marked) |
| `patch_docx_footers.py` | post-processes the Hindi docx for WPS compatibility |
| `fix_toc_dup.py` | removes a duplicated TOC entry in the Hindi docx |
| `split_3year.py` | the original 2025-only splitter (session PDFs + CSV index) |
| `validate_spans.py` | validation pass on paper page spans |
| `verify_bank.py` | final verification of the whole question bank |
| `verify_output.py` | verifies the generated 3-Year session PDFs |

The two JSON files that used to live here (`hindi_answers.json`,
`answer_selection.json`) are stored in `data/`.
