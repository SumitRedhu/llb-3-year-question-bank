# Adding the large files to this repository

The PDF/xlsx/docx deliverables (~330 MB, 46 files) are binary and are added by the repository owner — they cannot be pushed through the API connection that writes the text files (README, docs, scripts). The JSON files in `data/` are text but some are large (up to 1.3 MB); if a push through the assistant connection fails on size, they belong to this owner-upload step too. Everything is well inside GitHub's limits:

- largest single file: **16.4 MB** (web upload limit: 25 MB per file — no problem),
- total files in the repo: **~100** (web upload limit: 100 files per drag — if a single drag complains, upload the folders one at a time),
- no file approaches the 100 MB git limit, so **Git LFS is not needed**.

## Option A — browser upload (no tools needed)

1. Open this repository on github.com.
2. Click **Add file → Upload files** (or just drag files onto the repository's file list).
3. Drag what is still missing: the `LLB 3-Year Question Bank` folder (00-06 files plus the six `Year X - Semester Y` folders with the 37 subject PDFs), the two session PDFs (`LLB 3 Year May 2025.pdf`, `LLB 3 Year Nov 2025.pdf`), and — if the assistant push could not take them — the larger `data/*.json` files. Dragging a folder preserves its structure.
4. Write a short commit message (e.g. "Add question bank deliverables") and click **Commit changes**.

## Option B — git command line

```bash
git clone https://github.com/SumitRedhu/llb-3-year-question-bank.git
cd llb-3-year-question-bank
# copy everything from the unzipped bundle into this folder, then:
git add -A
git commit -m "Add question bank deliverables"
git push
```

## Keeping the repo healthy afterwards

- Add each new exam session as **one commit** ("Add May 2026 session") — the history then doubles as a log of the bank's growth.
- Never rename or hand-edit the generated subject PDFs; regenerate them (see `how-to-update.md`).
- Decide on visibility deliberately: these are university exam papers, so the safe default is **private** with access shared via Settings → Collaborators; a public repo is fine only if you accept that anyone can read the papers.
