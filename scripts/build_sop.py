#!/usr/bin/env python3
"""Generate '02 How to Update.pdf' - the maintenance guide for the question bank."""
import hashlib
import os
import sys

PDF_SKILL_DIR = "/home/z/my-project/skills/pdf"
sys.path.insert(0, os.path.join(PDF_SKILL_DIR, "scripts"))

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle)

PAGE_BG = colors.HexColor('#f5f5f4')
SECTION_BG = colors.HexColor('#ebeae9')
TABLE_STRIPE = colors.HexColor('#f2f2f1')
HEADER_FILL = colors.HexColor('#675e41')
BORDER = colors.HexColor('#d8d3c4')
ACCENT = colors.HexColor('#87702b')
TEXT_PRIMARY = colors.HexColor('#171615')
TEXT_MUTED = colors.HexColor('#8e8c85')

FONT_DIR = '/usr/share/fonts'
pdfmetrics.registerFont(TTFont('FreeSerif', f'{FONT_DIR}/truetype/freefont/FreeSerif.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-Bold', f'{FONT_DIR}/truetype/freefont/FreeSerifBold.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-Italic', f'{FONT_DIR}/truetype/freefont/FreeSerifItalic.ttf'))
pdfmetrics.registerFont(TTFont('FreeSerif-BoldItalic', f'{FONT_DIR}/truetype/freefont/FreeSerifBoldItalic.ttf'))
registerFontFamily('FreeSerif', normal='FreeSerif', bold='FreeSerif-Bold',
                   italic='FreeSerif-Italic', boldItalic='FreeSerif-BoldItalic')

OUT = "/home/z/my-project/download/LLB 3-Year Question Bank/02 How to Update.pdf"

S = {
    'h1': ParagraphStyle('H1', fontName='FreeSerif-Bold', fontSize=15, leading=20,
                         textColor=HEADER_FILL, spaceBefore=14, spaceAfter=6),
    'body': ParagraphStyle('Body', fontName='FreeSerif', fontSize=10.5, leading=16,
                           textColor=TEXT_PRIMARY, alignment=TA_LEFT, spaceAfter=8),
    'bullet': ParagraphStyle('Bullet', parent=None, fontName='FreeSerif', fontSize=10.5,
                             leading=15, textColor=TEXT_PRIMARY, leftIndent=16,
                             bulletIndent=4, spaceAfter=4),
    'cell': ParagraphStyle('Cell', fontName='FreeSerif', fontSize=9.5, leading=13,
                           textColor=TEXT_PRIMARY),
    'cellm': ParagraphStyle('CellM', fontName='FreeSerif', fontSize=8.8, leading=12.5,
                            textColor=TEXT_PRIMARY),
    'code': ParagraphStyle('Code', fontName='FreeSerif', fontSize=9.5, leading=14,
                           textColor=TEXT_PRIMARY, backColor=SECTION_BG,
                           borderPadding=6, leftIndent=8, spaceAfter=8),
}


def P(t, s='body'):
    return Paragraph(t, S[s])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('FreeSerif-Italic', 8)
    canvas.setFillColor(TEXT_MUTED)
    canvas.drawString(inch, 0.55 * inch, "LL.B. 3-Year Question Bank - How to Update")
    canvas.drawRightString(A4[0] - inch, 0.55 * inch, f"Page {doc.page}")
    canvas.restoreState()


def main():
    W = A4[0] - 2 * inch
    story = []

    story.append(P("<b>How to Update the LL.B. 3-Year Question Bank</b>", 'h1'))
    story.append(P(
        "This guide is for whoever maintains the bank when a new exam session's papers arrive "
        "(for example \"LLB 3 Year May 2026.pdf\"). The whole pipeline is scripted; nothing is "
        "ever edited inside the PDFs. The catalogue files under <i>ocr_work/</i> "
        "(catalog.json, master.json) are the single source of truth, and all deliverables are "
        "regenerated from them.", 'body'))
    story.append(Spacer(1, 4))

    story.append(P("1. The Four-Step Update", 'h1'))
    steps = [
        ["1. Register the scan",
         "Copy the new PDF into upload/, then add one line to the FILES dictionary at the top of "
         "scripts/parse_headers.py:  \"2026may\": \"LLB 3 Year May 2026.pdf\". The key can be "
         "anything unique; the value must match the file name exactly."],
        ["2. OCR the file",
         "Add the same key to FILES in scripts/ocr_all_files.py and run:  "
         "python3 scripts/ocr_all_files.py 2026may.  This renders every page at 150 dpi and "
         "OCR-scans it (roughly one minute per 100 pages). Re-running is safe - finished pages "
         "are cached."],
        ["3. Re-run the catalogue chain",
         "In order:  python3 scripts/parse_headers.py  (detects every paper header);  "
         "python3 scripts/postprocess.py  (re-applies the standing fixes: paper numbers "
         "recovered from footers, known patches, duplicate-scan drops);  "
         "python3 scripts/build_master.py  (writes master.json and prints a coverage matrix - "
         "check that the new session's row looks sane)."],
        ["4. Rebuild the deliverables",
         "python3 scripts/build_bank.py  regenerates all 37 subject PDFs with the new session "
         "inserted chronologically;  python3 scripts/build_index.py  refreshes the Master "
         "Index workbook;  python3 scripts/match_questions.py  then rebuilds the frequency "
         "analysis data and  python3 scripts/build_freq_xlsx.py  regenerates "
         "03 Repeated Questions - Frequency Analysis.xlsx (see section 5). File names update "
         "their year range automatically (e.g. ... - 2015-2026.pdf)."],
    ]
    data = [[P(f'<b>{a}</b>', 'cell'), P(b, 'cell')] for a, b in steps]
    t = Table([[P('<b>Step</b>', 'cell'), P('<b>What to do</b>', 'cell')]] + data,
              colWidths=[0.22 * W, 0.78 * W], repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_FILL),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, TABLE_STRIPE]),
        ('GRID', (0, 0), (-1, -1), 0.4, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 6))

    story.append(P("2. Quality Check Before Trusting the Run", 'h1'))
    story.append(P(
        "The coverage matrix printed by build_master.py is the acceptance test. For the new "
        "session, verify that:", 'body'))
    for b in [
        "every paper has a number (96xx), a session, a subject and a semester - no blanks in "
        "the row;",
        "the paper count matches the physical scan (about 20-30 papers for a full session);",
        "the subjects listed match the semester (odd semesters in Nov/Dec, even in May);",
        "no paper appears twice (the chain drops known duplicates; a new duplicate shows up as "
        "an inflated count and needs one line in the DROPS table of postprocess.py).",
    ]:
        story.append(Paragraph(b, S['bullet']))
    story.append(P(
        "If a paper's fields are blank, its header OCR failed. Open the page image "
        "(ocr_work/&lt;key&gt;/page-NN.jpg), read the header by eye, and add the values to the "
        "PATCHES table in scripts/postprocess.py - one entry, keyed by (file key, page number). "
        "This is exactly how the seven hard-to-read headers in the 2019-2023 scans were fixed.",
        'body'))

    story.append(P("3. Handling Difficult Scans", 'h1'))
    story.append(P(
        "The library's scans arrive in four flavours; all have automated handlers, listed here "
        "with the symptom that tells you which one you have:", 'body'))
    rows = [
        ["Sideways pages (2022-2024 files)",
         "OCR text comes out empty or reversed", "scripts/fix_page_rotations.py - tests each "
         "page both ways and rotates; then re-run the catalogue chain."],
        ["Two pages on one sheet, upright (Nov 2019)",
         "Two footers/page numbers per page", "handled automatically by the parser "
         "(page-NNa / page-NNb halves)"],
        ["Two pages per sheet AND rotated (Jul 2020/2021)",
         "Whole file OCRs to nothing; pages look landscape after rotation",
         "scripts/reconstruct_july.py - rebuilds true page order from footer codes like "
         "\"9622_3150 (2)\"; needs a per-file ROT entry"],
        ["Duplicate scans", "Same paper number twice in one session",
         "image-hash compare, then one line in the DROPS table of postprocess.py"],
    ]
    data = [[P(f'<b>{a}</b>', 'cellm'), P(b, 'cellm'), P(c, 'cellm')] for a, b, c in rows]
    t = Table([[P('<b>Symptom</b>', 'cell'), P('<b>How it shows</b>', 'cell'),
                P('<b>Fix</b>', 'cell')]] + data,
              colWidths=[0.30 * W, 0.28 * W, 0.42 * W], repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_FILL),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, TABLE_STRIPE]),
        ('GRID', (0, 0), (-1, -1), 0.4, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 6))

    story.append(P("5. Refreshing the Frequency Analysis and Hindi Answers", 'h1'))
    story.append(P(
        "Two more deliverables are rebuilt from the same catalogue after every update:", 'body'))
    steps2 = [
        ["Question extraction",
         "python3 scripts/extract_questions.py  parses every paper's OCR text into individual "
         "questions (footer noise, instructions and Gurmukhi boilerplate removed; two parsing "
         "tiers cover both clean scans and old column-layout scans). Output: "
         "ocr_work/questions.json - currently 3,184 questions from 431 papers."],
        ["Frequency analysis",
         "python3 scripts/match_questions.py  clusters the questions per subject with fuzzy "
         "text matching (leader clustering, no transitive merging; a question counts once per "
         "session even across old/new syllabus variants) and writes ocr_work/freq_clusters.json "
         "and subpart_clusters.json. Then  python3 scripts/build_freq_xlsx.py  regenerates "
         "03 Repeated Questions - Frequency Analysis.xlsx (per-semester sheets, hot topics, "
         "review checks)."],
        ["Hindi model answers",
         "Optional: node scripts/gen_hindi_answers.js  generates Hindi model answers for the "
         "most-repeated questions (selection saved in scripts/answer_selection.json; re-run the "
         "selection step in that script's companion if the top questions change), then "
         "node scripts/build_hindi_docx.js  rebuilds 04 Most Repeated Questions - Hindi "
         "Answers.docx. Both are resume-safe and can be interrupted."],
    ]
    data = [[P(f'<b>{a}</b>', 'cell'), P(b, 'cell')] for a, b in steps2]
    t = Table([[P('<b>Step</b>', 'cell'), P('<b>What to do</b>', 'cell')]] + data,
              colWidths=[0.22 * W, 0.78 * W], repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_FILL),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, TABLE_STRIPE]),
        ('GRID', (0, 0), (-1, -1), 0.4, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 6))
    story.append(P(
        "A quick acceptance check for the analysis: extract_questions.py should report roughly "
        "7-8 questions per paper (zero-question papers indicate a layout the parser does not "
        "know), and match_questions.py should print a sensible cluster count with the top "
        "clusters being genuinely repeated questions. The xlsx Review sheet cross-checks all "
        "row counts automatically.", 'body'))

    story.append(P("6. Naming and Registry Rules", 'h1'))
    for b in [
        "<b>Source scans:</b> name by session - \"LLB 3 Year &lt;Month Year&gt;.pdf\". The "
        "printed session date on each paper always wins over the file name (the 2022 file "
        "actually contained three sessions; each paper was filed under its own printed date).",
        "<b>Output files:</b> never rename subject PDFs by hand. The 01/02/... numbering "
        "follows the course paper-code order and is regenerated on every build.",
        "<b>New paper numbers:</b> the college introduced 9696/9697 in December 2024. When a "
        "new number appears, add one line to REGISTRY in scripts/build_master.py mapping it to "
        "(subject, semester, course code). Unknown numbers fall back to the OCR'd header text "
        "and are easy to spot in the coverage matrix.",
        "<b>New subjects or semesters:</b> add the subject to SUBJ_ORDER in "
        "scripts/build_bank.py so it gets a numbered file in the right semester folder.",
    ]:
        story.append(Paragraph(b, S['bullet']))

    story.append(P("7. Script Reference", 'h1'))
    rows = [
        ["ocr_all_files.py", "renders pages at 150 dpi and OCR-scans them (cached, re-runnable)"],
        ["ocr_2025.py", "same OCR step for the combined 5-Year/3-Year 2025 files (May/Nov keys)"],
        ["fix_page_rotations.py", "detects and fixes sideways pages; records them in "
                                  "page_rotations.json"],
        ["split_rotated_2up.py", "splits rotated two-up sheets into left/right halves"],
        ["reconstruct_july.py", "rebuilds page order for rotated 2-up booklets (footer-based)"],
        ["parse_headers.py", "detects paper headers and extracts metadata -> catalog.json"],
        ["postprocess.py", "applies standing fixes: footer numbers, patches, duplicate drops, "
                           "manual records"],
        ["build_master.py", "merges everything into master.json + prints the coverage matrix"],
        ["build_bank.py", "generates the 37 subject PDFs with covers and bookmarks"],
        ["build_index.py", "generates 00 Master Index.xlsx"],
        ["extract_questions.py", "parses OCR text of every paper into individual questions "
                                  "-> ocr_work/questions.json"],
        ["match_questions.py", "clusters repeated questions + hot topics across sessions "
                                "-> freq_clusters.json, subpart_clusters.json"],
        ["build_freq_xlsx.py", "generates 03 Repeated Questions - Frequency Analysis.xlsx"],
        ["gen_hindi_answers.js", "generates Hindi model answers for the top repeated questions "
                                  "(resume-safe; needs the z-ai SDK)"],
        ["build_hindi_docx.js", "generates 04 Most Repeated Questions - Hindi Answers.docx"],
        ["build_report.py", "regenerates this analysis report if the numbers change"],
    ]
    data = [[P(f'<b>{a}</b>', 'cellm'), P(b, 'cellm')] for a, b in rows]
    t = Table([[P('<b>Script</b>', 'cell'), P('<b>Purpose</b>', 'cell')]] + data,
              colWidths=[0.32 * W, 0.68 * W], repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_FILL),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, TABLE_STRIPE]),
        ('GRID', (0, 0), (-1, -1), 0.4, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))
    story.append(P(
        "Total time for a routine update: about ten minutes, most of it OCR. The bank is "
        "regenerated, never edited - which is what keeps 37 files, 431 papers and the index "
        "consistent with each other after every session.", 'body'))

    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=inch, rightMargin=inch,
                            topMargin=0.9 * inch, bottomMargin=0.85 * inch,
                            title="LL.B. 3-Year Question Bank - How to Update",
                            author="Z.ai")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print("written:", OUT)


if __name__ == "__main__":
    main()
