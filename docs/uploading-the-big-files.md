# Adding the large files to this repository

The PDF/xlsx/docx deliverables (~330 MB, 46 files) are binary and are added by the repository owner — they cannot be pushed through the API connection that writes the text files (README, docs, scripts). The same applies to the 12 larger machine-readable files in `data/` (up to 1.3 MB each: catalog, master, questions, freq_clusters, hindi_answers, subpart_clusters, likely_sem1, recon_map, blank_pages, logical_pages, page_rotations, rotated_2up). Everything is well inside GitHub's limits:

- largest single file: **16.4 MB** (web upload limit: 25 MB per file — no problem),
- total files in the repo: **~100** (web upload limit: 100 files per drag — if a single drag complains, upload the folders one at a time),
- no file approaches the 100 MB git limit, so **Git LFS is not needed**.

## Option A — browser upload (no tools needed)

1. Open this repository on github.com.
2. Click **Add file → Upload files** (or just drag files onto the repository's file list).
3. Drag the `LLB 3-Year Question Bank` folder (the 00–06 files plus the six `Year X - Semester Y` folders with the 37 subject PDFs) and the two session PDFs (`LLB 3 Year May 2025.pdf`, `LLB 3 Year Nov 2025.pdf`). Dragging a folder preserves its structure.
4. Navigate into the `data/` folder on github.com and drag the 12 larger JSON files into it (a web upload lands in the folder you are currently viewing).
5. Write a short commit message (e.g. "Add question bank deliverables") and click **Commit changes**.

## Option B — git command line (recommended: one push fixes everything)

Use the complete bundle delivered in chat (`llb-3-year-question-bank-complete.zip`, ~330 MB) — it contains the full repository content at root level, byte-exact:

```bash
git clone https://github.com/SumitRedhu/llb-3-year-question-bank.git
cd llb-3-year-question-bank
unzip -o ~/Downloads/llb-3-year-question-bank-complete.zip -d .
git add -A
git commit -m "Add question bank deliverables and full data"
git push
```

This single push adds the deliverables, adds the 12 larger data files, and re-syncs any text file whose pushed copy drifted slightly during the API upload.

## Keeping the repo healthy afterwards

- Add each new exam session as **one commit** ("Add May 2026 session") — the history then doubles as a log of the bank's growth.
- Never rename or hand-edit the generated subject PDFs; regenerate them (see `how-to-update.md`).
- Visibility — decided: the repository stays **public**; anyone with the link can read the papers, and the owner has accepted that trade-off so batchmates need no collaborator access.
