# Adding the large files to this repository

The PDF/xlsx/docx deliverables (~330 MB, 44 files) are binary and are added by the repository owner — they cannot be pushed through the API connection that writes the text files (README, docs, scripts, data). Everything here is well inside GitHub's limits:

- largest single file: **16.4 MB** (web upload limit: 25 MB per file — no problem),
- total files in the repo: **96** (web upload limit: 100 files per drag — if a single drag complains, upload the folders one at a time),
- no file approaches the 100 MB git limit, so **Git LFS is not needed**.

## Option A — browser upload (no tools needed)

1. Open this repository on github.com.
2. Click **Add file → Upload files** (or just drag files onto the repository's file list).
3. Drag the contents of the repo bundle (the `LLB 3-Year Question Bank` folder, the two session PDFs, `scripts/`, `data/`, `docs/`, `README.md`, `.gitignore`) into the upload area. Dragging a folder preserves its structure. If you already have the `LLB 3-Year Question Bank` folder from the original delivery, you only need to add that plus the two session PDFs — the text parts are small and can also be pushed by the assistant.
4. Write a short commit message (e.g. "Add question bank 2015-2025") and click **Commit changes**.

## Option B — git command line

```bash
git clone https://github.com/<your-user>/llb-3-year-question-bank.git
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
