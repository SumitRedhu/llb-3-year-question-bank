# data/ — machine-readable catalogue and analysis data

Single source of truth for everything in the question bank. The build scripts
regenerate all PDFs/xlsx from these files; nothing is ever edited inside the
deliverables.

| File | What it is |
|---|---|
| `papers-index.csv` | Index of the two 2025 sessions (session, semester, paper no., subject, code, source pages) — the original delivery CSV, kept for reference |
| `master.json` | **The master catalogue**: all 431 papers with session, semester, subject, paper number, variant, source file and pages |
| `catalog.json` | Raw parsed headers (output of `parse_headers.py` before post-processing) |
| `questions.json` | Every individual question extracted from all 431 papers (3,184 questions) |
| `freq_clusters.json` | Clusters of questions repeated across sessions (output of `match_questions.py`) |
| `subpart_clusters.json` | Clusters of repeated short-note sub-parts ("hot topics") |
| `hindi_answers.json` | Generated Hindi model answers for the most-repeated questions |
| `answer_selection.json` | Which questions were selected for the Hindi answers document |
| `blank_pages.json` | Pages detected as blank (scan repair record) |
| `logical_pages.json` | Mapping of physical scan pages to logical paper pages (2-up halves etc.) |
| `page_rotations.json` | Per-page rotation fixes applied to sideways scans |
| `recon_map.json` | Reconstructed page order for the rotated 2-up COVID booklets |
| `rotated_2up.json` | Pages that were rotated and split into a/b halves |

## Original workspace layout

The scripts were written for the build workspace and read/write these files at
absolute paths. When re-running the pipeline, recreate that layout (or adjust the
paths at the top of each script):

| Build workspace | This repo |
|---|---|
| `upload/` (source scans, ~1 GB) | not stored in the repo |
| `ocr_work/*.json` | `data/` |
| `ocr_work/<session>/page-*.txt, page-*.jpg` (OCR cache, ~300 MB) | not stored in the repo (regenerable) |
| `scripts/*.json` (hindi_answers, answer_selection) | `data/` |
| `download/LLB 3-Year Question Bank/` | `LLB 3-Year Question Bank/` |
