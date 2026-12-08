# Adding the large files to this repository

The PDF/xlsx/docx deliverables (~330 MB, 44 files) and the twelve JSON data files (up to 1.3 MB each) are added by the repository owner — they cannot be pushed through the API connection that writes the text files, and the JSONs are too large for it. Everything here is well inside GitHub's limits:

- largest single file: **16.4 MB** (web upload limit: 25 MB per file — no problem),
- files still to add: the `LLB 3-Year Question Bank` folder, the two session PDFs, and the `data/` folder — 58 files in one drag (web upload limit: 100 files per drag),
- no file approaches the 100 MB git limit, so **Git LFS is not needed**.

## Option A — browser upload (no tools needed)

1. Open this repository on github.com.
2. Click **Add file → Upload files** (or just drag files onto the repository's file list).
3. Drag the `LLB 3-Year Question Bank` folder, the two session PDFs (`LLB 3 Year May 2025.pdf` and `LLB 3 Year Nov 2025.pdf`), and the `data/` folder into the upload area — dragging a folder preserves its structure. The small text files (README, `.gitignore`, `docs/`, `scripts/`, `data/README.md`, `data/papers-index.csv`) are already in the repository; re-uploading identical files is harmless (identical content produces no change).
4. Write a short commit message (e.g. "Add question bank 2015-2025") and click **Commit changes**.

## Option B — git command line

```bash
git clone https://github.com/SumitRedhu/llb-3-year-question-bank.git
cd llb-3-year-question-bank
# copy everything from the unzipped bundle into this folder, then:
git add -A
git commit -m "Add question bank 2015-2025"
git push
```

## Keeping the repo healthy afterwards

- Add each new exam session as **one commit** ("Add May 2026 session") — the history then doubles as a log of the bank's growth.
- Never rename or hand-edit the generated subject PDFs; regenerate them (see `how-to-update.md`).
- Keep the repository **private** (university exam papers) and share access via Settings → Collaborators rather than making it public.
