/**
 * Build "06 Semester 1 - Hindi Answers.docx"
 * Same design as 04 (R1 cover, WM-1 Warm Teal palette).
 * Data: data/sem1_answer_map.json (57 questions) + data/hindi_answers.json + data/likely_sem1.json
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, PageNumber, NumberFormat, AlignmentType, HeadingLevel,
  WidthType, BorderStyle, ShadingType, SectionType, TableOfContents,
  TableLayoutType,
} = require("docx");

const MAP = JSON.parse(fs.readFileSync("/home/z/my-project/repo-stage/llb-3-year-question-bank/data/sem1_answer_map.json", "utf-8"));
const ANS = JSON.parse(fs.readFileSync("/home/z/my-project/repo-stage/llb-3-year-question-bank/data/hindi_answers.json", "utf-8"));
const LIKELY = JSON.parse(fs.readFileSync("/home/z/my-project/repo-stage/llb-3-year-question-bank/data/likely_sem1.json", "utf-8"));
const OUT = "/home/z/my-project/download/LLB 3-Year Question Bank/06 Semester 1 - Hindi Answers.docx";

// ---------- palette WM-1 (Warm Teal - education) ----------
const P = {
  bg: "F4F1E9", primary: "15857A", accent: "FF6A3B",
  body: "333333",
  cover: { titleColor: "15857A", subtitleColor: "606060", metaColor: "707070", footerColor: "A0A0A0" },
  surface: "F0EDE5",
};
const HINDI_FONT = "Nirmala UI";
const EN_FONT = { ascii: "Times New Roman", hAnsi: "Times New Roman" };

function safeText(v, ph) {
  if (v === undefined || v === null || String(v).trim() === "" || String(v) === "NaN") {
    return ph || "";
  }
  return String(v).trim();
}

// ---------- cover helpers (from design-system.md) ----------
const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB };

function asciiWidthFactor(text) {
  // CJK chars ~2x wider than Latin at same pt
  let cjk = 0, latin = 0;
  for (const ch of text) if (/[\u4e00-\u9fff\u0900-\u097f]/.test(ch)) cjk++; else latin++;
  return cjk + latin > 0 ? (cjk * 2 + latin) / (cjk + latin) : 2;
}

function splitTitleLines(title, charsPerLine) {
  if (title.length <= charsPerLine) return [title];
  const breakAfter = new Set([...",.;:?!", ..."-_/", " ", "\t", "\u2014", "\u2013"]);
  const lines = [];
  let remaining = title;
  while (remaining.length > charsPerLine) {
    let breakAt = -1;
    for (let i = charsPerLine; i >= Math.floor(charsPerLine * 0.6); i--) {
      if (i < remaining.length && breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
    }
    if (breakAt === -1) {
      const limit = Math.min(remaining.length, Math.ceil(charsPerLine * 1.3));
      for (let i = charsPerLine + 1; i < limit; i++) {
        if (i < remaining.length && breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
      }
    }
    if (breakAt === -1) breakAt = charsPerLine;
    lines.push(remaining.slice(0, breakAt).trim());
    remaining = remaining.slice(breakAt).trim();
  }
  if (remaining) lines.push(remaining);
  if (lines.length > 1 && lines[lines.length - 1].length <= 2) {
    const last = lines.pop();
    lines[lines.length - 1] += " " + last;
  }
  return lines;
}

function calcTitleLayout(title, maxWidthTwips, preferredPt = 40, minPt = 24) {
  const wf = asciiWidthFactor(title);
  const charWidth = (pt) => pt * 10 * wf;
  const charsPerLine = (pt) => Math.floor(maxWidthTwips / charWidth(pt));
  let titlePt = preferredPt, lines;
  while (titlePt >= minPt) {
    const cpl = charsPerLine(titlePt);
    if (cpl < 2) { titlePt -= 2; continue; }
    lines = splitTitleLines(title, cpl);
    if (lines.length <= 3) break;
    titlePt -= 2;
  }
  if (!lines || lines.length > 3) {
    lines = splitTitleLines(title, charsPerLine(minPt));
    titlePt = minPt;
  }
  return { titlePt, titleLines: lines };
}

function calcCoverSpacing(params) {
  const {
    titleLineCount = 1, titlePt = 36, hasSubtitle = false,
    hasEnglishLabel = false, metaLineCount = 0,
    fixedHeight = 800, pageHeight = 16838,
    marginTop = 0, marginBottom = 0,
  } = params;
  const SAFETY = 1200;
  const usableHeight = pageHeight - marginTop - marginBottom - SAFETY;
  const titleHeight = titleLineCount * (titlePt * 23 + 200);
  const subtitleHeight = hasSubtitle ? (12 * 23 + 600) : 0;
  const englishLabelHeight = hasEnglishLabel ? (9 * 23 + 600) : 0;
  const metaHeight = metaLineCount * (10 * 23 + 100);
  const implicitParaHeight = 3 * 300;
  const contentHeight = titleHeight + subtitleHeight + englishLabelHeight + metaHeight + fixedHeight + implicitParaHeight;
  const remainingSpace = usableHeight - contentHeight;
  const safeRemaining = Math.max(remainingSpace, 400);
  const FOOTER_MIN = 800;
  const rawTop = Math.floor(safeRemaining * 0.45);
  const rawBottom = Math.floor(safeRemaining * 0.45);
  const bottomSpacing = Math.max(rawBottom, FOOTER_MIN);
  const topSpacing = Math.max(rawTop - Math.max(0, FOOTER_MIN - rawBottom), 400);
  const midSpacing = Math.max(safeRemaining - topSpacing - bottomSpacing, 0);
  return { topSpacing, midSpacing, bottomSpacing };
}

// ---------- Recipe R1: Pure Paragraph Cover (left aligned) ----------
function buildCoverR1(config) {
  const C = config.palette;
  const padL = 1200, padR = 800;
  const availableWidth = 11906 - padL - padR - 300;
  const { titlePt, titleLines } = calcTitleLayout(config.title, availableWidth, 40, 24);
  const titleSize = titlePt * 2;
  const spacing = calcCoverSpacing({
    titleLineCount: titleLines.length, titlePt,
    hasSubtitle: !!config.subtitle, hasEnglishLabel: !!config.englishLabel,
    metaLineCount: (config.metaLines || []).length,
    fixedHeight: 400,
  });
  const accentLeft = { style: BorderStyle.SINGLE, size: 8, color: C.accent, space: 12 };
  const children = [];
  children.push(new Paragraph({ spacing: { before: spacing.topSpacing } }));
  if (config.englishLabel) {
    children.push(new Paragraph({
      indent: { left: padL, right: padR }, spacing: { after: 500 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: C.accent, space: 8 } },
      children: [new TextRun({
        text: config.englishLabel.split("").join("  "),
        size: 18, color: C.accent, font: { ascii: "Calibri", hAnsi: "Calibri" }, characterSpacing: 40,
      })],
    }));
  }
  for (let i = 0; i < titleLines.length; i++) {
    children.push(new Paragraph({
      indent: { left: padL },
      spacing: { after: i < titleLines.length - 1 ? 100 : 300, line: Math.ceil(titlePt * 23), lineRule: "atLeast" },
      children: [new TextRun({
        text: titleLines[i], size: titleSize, bold: true,
        color: C.titleColor, font: { ascii: "Arial", hAnsi: "Arial" },
      })],
    }));
  }
  if (config.subtitle) {
    children.push(new Paragraph({
      indent: { left: padL }, spacing: { after: 800 },
      children: [new TextRun({
        text: config.subtitle, size: 26, color: C.subtitleColor, font: HINDI_FONT,
      })],
    }));
  }
  for (const line of (config.metaLines || [])) {
    children.push(new Paragraph({
      indent: { left: padL + 200 }, spacing: { after: 80 },
      border: { left: accentLeft },
      children: [new TextRun({ text: line, size: 22, color: C.metaColor, font: HINDI_FONT })],
    }));
  }
  children.push(new Paragraph({ spacing: { before: spacing.bottomSpacing } }));
  children.push(new Paragraph({
    indent: { left: padL, right: padR },
    border: { top: { style: BorderStyle.SINGLE, size: 2, color: C.accent, space: 8 } },
    spacing: { before: 200 },
    children: [
      new TextRun({ text: config.footerLeft || "", size: 16, color: C.footerColor, font: { ascii: "Arial", hAnsi: "Arial" } }),
      new TextRun({ text: "                                        " }),
      new TextRun({ text: config.footerRight || "", size: 16, color: C.footerColor, font: { ascii: "Arial", hAnsi: "Arial" } }),
    ],
  }));
  return [new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED,
    borders: allNoBorders,
    rows: [new TableRow({
      height: { value: 16838, rule: "exact" },
      children: [new TableCell({
        shading: { type: ShadingType.CLEAR, fill: C.bg }, borders: noBorders,
        children,
      })],
    })],
  })];
}

// ---------- body builders ----------
function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 360, after: 160, line: 312 },
    children: [new TextRun({ text, bold: true, size: 32, color: P.primary, font: EN_FONT })],
  });
}
function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 300, after: 120, line: 312 },
    children: [new TextRun({ text, bold: true, size: 28, color: P.primary, font: EN_FONT })],
  });
}
function bodyEn(text, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 120, line: 312 },
    children: [new TextRun({ text: safeText(text), size: 24, color: P.body, font: EN_FONT, ...opts })],
  });
}
function hindiLabel(text) {
  return new Paragraph({
    spacing: { before: 160, after: 60, line: 312 },
    keepNext: true,
    children: [new TextRun({ text, bold: true, size: 24, color: P.primary, font: HINDI_FONT })],
  });
}
function hindiPara(text) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: 100, line: 312 },
    children: [new TextRun({ text: safeText(text), size: 24, color: "000000", font: HINDI_FONT })],
  });
}
function questionBlock(qNo, q) {
  const meta = `Asked in ${q.freq} exam sessions (${q.sessions.join(", ")})`;
  return [
    new Paragraph({
      keepNext: true,
      spacing: { before: 220, after: 40, line: 312 },
      shading: { type: ShadingType.CLEAR, fill: P.surface },
      border: { left: { style: BorderStyle.SINGLE, size: 12, color: P.accent, space: 8 } },
      indent: { left: 200 },
      children: [
        new TextRun({ text: `Q${qNo}. `, bold: true, size: 22, color: P.primary, font: EN_FONT }),
        new TextRun({ text: safeText(q.question), bold: true, size: 22, color: "1F2A2E", font: EN_FONT }),
      ],
    }),
    new Paragraph({
      keepNext: true,
      spacing: { after: 120, line: 280 },
      indent: { left: 200 },
      children: [new TextRun({ text: meta, italics: true, size: 18, color: "707070", font: EN_FONT })],
    }),
  ];
}
function answerBlocks(a) {
  const blocks = [];
  if (safeText(a.brief)) {
    blocks.push(hindiLabel("\u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930"));
    blocks.push(hindiPara(a.brief));
  }
  if (safeText(a.main)) {
    blocks.push(hindiLabel("\u092e\u0941\u0916\u094d\u092f \u0935\u093f\u0935\u0947\u091a\u0928"));
    for (const para of String(a.main).split("\n").map(s => s.trim()).filter(Boolean)) {
      blocks.push(hindiPara(para));
    }
  }
  if (safeText(a.conclusion)) {
    blocks.push(hindiLabel("\u0928\u093f\u0937\u094d\u0915\u0930\u094d\u0937"));
    blocks.push(hindiPara(a.conclusion));
  }
  if (blocks.length === 0 && safeText(a.raw)) {
    for (const para of String(a.raw).split("\n").map(s => s.trim()).filter(Boolean)) {
      blocks.push(hindiPara(para));
    }
  }
  return blocks;
}

function statsTable(rows) {
  const cell = (text, isHeader, w) => new TableCell({
    width: { size: w, type: WidthType.PERCENTAGE },
    margins: { top: 60, bottom: 60, left: 120, right: 120 },
    shading: isHeader ? { type: ShadingType.CLEAR, fill: P.primary } : undefined,
    children: [new Paragraph({
      spacing: { line: 312 },
      children: [new TextRun({
        text, bold: isHeader, size: 22,
        color: isHeader ? "FFFFFF" : P.body, font: EN_FONT,
      })],
    })],
  });
  return new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: {
      top: { style: BorderStyle.SINGLE, size: 2, color: P.primary },
      bottom: { style: BorderStyle.SINGLE, size: 2, color: P.primary },
      left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 1, color: "D5D0C8" },
      insideVertical: { style: BorderStyle.NONE },
    },
    rows: [
      new TableRow({
        tableHeader: true, cantSplit: true,
        children: [cell("Metric", true, 55), cell("Value", true, 45)],
      }),
      ...rows.map(r => new TableRow({
        cantSplit: true,
        children: [cell(r[0], false, 55), cell(String(r[1]), false, 45)],
      })),
    ],
  });
}


// ---------- assemble body (Semester 1) ----------
const bySubject = {};
for (const q of MAP) (bySubject[q.subject] = bySubject[q.subject] || []).push(q);
const subjects = LIKELY.subjects.filter(s => bySubject[s.subject]);

const nk = t => String(t).replace(/\*/g, "").trim();
const likelyRank = {};
for (const s of LIKELY.subjects) {
  s.most_likely.forEach((q, i) => { likelyRank[s.subject + "|" + nk(q.text)] = i + 1; });
}

function qBlock(qNo, q) {
  const rank = likelyRank[q.subject + "|" + nk(q.question)];
  const parts = [
    `Asked in ${q.freq} exam sessions (${q.sessions.join(", ")})`,
    `last asked ${q.last}`,
    `repeat tier: ${q.tier}`,
  ];
  if (rank) parts.push(`ranked #${rank} most likely for the next exam`);
  return [
    new Paragraph({
      keepNext: true,
      spacing: { before: 220, after: 40, line: 312 },
      shading: { type: ShadingType.CLEAR, fill: P.surface },
      border: { left: { style: BorderStyle.SINGLE, size: 12, color: P.accent, space: 8 } },
      indent: { left: 200 },
      children: [
        new TextRun({ text: `Q${qNo}. `, bold: true, size: 22, color: P.primary, font: EN_FONT }),
        new TextRun({ text: safeText(q.question), bold: true, size: 22, color: "1F2A2E", font: EN_FONT }),
      ],
    }),
    new Paragraph({
      keepNext: true,
      spacing: { after: 120, line: 280 },
      indent: { left: 200 },
      children: [new TextRun({ text: parts.join(" \u00b7 "), italics: true, size: 18, color: "707070", font: EN_FONT })],
    }),
  ];
}

const totalPapers = LIKELY.subjects.reduce((a, s) => a + s.papers, 0);
const sessCounts = LIKELY.subjects.map(s => s.sessions);
const answered = MAP.filter(q => ANS[String(q.answer_id)]).length;

const howToUse = [
  h1("How to Use This Guide"),
  bodyEn("This volume gives model answers in Hindi for every question of Semester 1 that has been repeated in two or more exam sessions - " + MAP.length + " questions across the " + subjects.length + " subjects, drawn from the " + totalPapers + " Semester 1 question papers of December 2015 to November 2025. It is the companion to '05 Semester 1 - Exam Focus Pack.docx': the Focus Pack ranks which questions to prepare (most likely first) and lists the recurring short-note topics, while this guide supplies the full written answers."),
  bodyEn("Each entry shows the question exactly as it appeared in the university papers, the sessions in which it was asked, when it was last asked, its repeat tier, and - where the question appears in the Focus Pack's ranked most-likely list - its rank. The answer is given in Hindi in three parts: \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930 (short answer - the 2-3 sentence summary to memorise first), \u092e\u0941\u0916\u094d\u092f \u0935\u093f\u0935\u0947\u091a\u0928 (detailed answer - provisions, principles and leading cases) and \u0928\u093f\u0937\u094d\u0915\u0930\u094d\u0937 (conclusion). Difficult legal terms are followed by their English equivalent in brackets."),
  bodyEn("A practical study plan: cover the answers with a most-likely rank first (start with rank #1 of each subject), then the remaining repeated questions, and finally test yourself against the actual papers of the last two sessions in the 'Year 1 - Semester 1' folder. The recurring short-note topics are listed in the Focus Pack; most of them are already covered inside the \u092e\u0941\u0916\u094d\u092f \u0935\u093f\u0935\u0947\u091a\u0928 of the related long answers here."),
  new Paragraph({
    keepNext: true,
    spacing: { before: 200, after: 80, line: 312 },
    children: [new TextRun({ text: "Semester 1 at a glance", bold: true, size: 24, color: P.body, font: EN_FONT })],
  }),
  statsTable([
    ["Semester 1 question papers analysed", totalPapers],
    ["Exam sittings per subject", Math.min(...sessCounts) + "-" + Math.max(...sessCounts) + " (Dec 2015 - Nov 2025)"],
    ["Questions repeated in 2+ sessions", MAP.length],
    ["Questions with Hindi model answers here", answered],
    ["Subjects covered", subjects.length],
  ]),
  bodyEn(""),
  new Paragraph({
    spacing: { before: 200, after: 60, line: 312 },
    children: [new TextRun({
      text: "\u0939\u093f\u0902\u0926\u0940 \u092e\u0947\u0902 \u0928\u094b\u091f", bold: true, size: 24, color: P.primary, font: HINDI_FONT,
    })],
  }),
  hindiPara("\u092f\u0939 \u092e\u093e\u0930\u094d\u0917\u0926\u0930\u094d\u0936\u093f\u0915\u093e \u0938\u0947\u092e\u0947\u0938\u094d\u091f\u0930 1 \u0915\u0947 " + MAP.length + " \u0938\u0930\u094d\u0935\u093e\u0927\u093f\u0915 \u0926\u094b\u0939\u0930\u093e\u090f \u0917\u090f \u092a\u094d\u0930\u0936\u094d\u0928\u094b\u0902 \u0915\u0947 \u0939\u093f\u0902\u0926\u0940 \u092e\u0949\u0921\u0932 \u0909\u0924\u094d\u0924\u0930 \u0926\u0947\u0924\u0940 \u0939\u0948\u0964 \u092a\u094d\u0930\u0924\u094d\u092f\u0947\u0915 \u0909\u0924\u094d\u0924\u0930 \u0924\u0940\u0928 \u092d\u093e\u0917\u094b\u0902 \u092e\u0947\u0902 \u0939\u0948 - \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930, \u092e\u0941\u0916\u094d\u092f \u0935\u093f\u0935\u0947\u091a\u0928 \u0914\u0930 \u0928\u093f\u0937\u094d\u0915\u0930\u094d\u0937\u0964 \u092a\u0939\u0932\u0947 \u0938\u092c\u0938\u0947 \u092c\u0921\u093c\u0947 \u0935\u093e\u0932\u0947 \u092a\u094d\u0930\u0936\u094d\u0928\u094b\u0902 (\u0920\u0940\u0915 \u0938\u0947 \u092c\u0921\u093c\u0947 \u0926\u094b\u0939\u0930\u093e\u090f \u0917\u090f) \u0915\u0947 \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930 \u092f\u093e\u0926 \u0915\u0930\u0947\u0902, \u092b\u093f\u0930 \u0935\u093f\u0938\u094d\u0924\u093e\u0930 \u0909\u0924\u094d\u0924\u0930 \u092a\u0922\u093c\u0947\u0902 \u0914\u0930 \u0930\u091a\u0928\u093e \u0930\u0942\u092a \u0938\u0947 \u0932\u093f\u0916\u0928\u0947 \u0915\u093e \u0905\u092d\u094d\u092f\u093e\u0938 \u0915\u0930\u0947\u0902\u0964"),
  hindiPara("\u0915\u0943\u092a\u092f\u093e \u0927\u094d\u092f\u093e\u0928 \u0926\u0947\u0902: \u092f\u0947 \u0909\u0924\u094d\u0924\u0930 \u090f\u0915 \u092d\u093e\u0937\u093e-\u092e\u0949\u0921\u0932 (AI) \u0926\u094d\u0935\u093e\u0930\u093e \u092c\u0928\u093e\u090f \u0917\u090f \u0938\u0902\u0926\u0930\u094d\u092d \u0909\u0924\u094d\u0924\u0930 \u0939\u0948\u0902\u0964 \u092a\u0930\u0940\u0915\u094d\u0937\u093e \u092e\u0947\u0902 \u0932\u093f\u0916\u0928\u0947 \u0938\u0947 \u092a\u0939\u0932\u0947 \u0905\u092a\u0928\u0947 \u092a\u093e\u0920\u094d\u092f\u092a\u0941\u0938\u094d\u0924\u0915, \u0905\u0927\u093f\u0928\u093f\u092f\u092e \u0915\u0947 \u092e\u0942\u0932 \u092a\u093e\u0920 \u0914\u0930 \u0936\u093f\u0915\u094d\u0937\u0915 \u0915\u0947 \u0928\u093f\u0930\u094d\u0926\u0947\u0936 \u0938\u0947 \u092e\u093f\u0932\u093e\u0928 \u0915\u0930 \u0932\u0947\u0902\u0964 \u092a\u094d\u0930\u0936\u094d\u0928\u094b\u0902 \u0915\u093e \u092a\u093e\u0920 \u0938\u094d\u0915\u0948\u0928 \u0915\u0940 \u0917\u0908 \u092a\u094d\u0930\u0924\u093f\u0932\u093f\u092a\u093f\u092f\u094b\u0902 \u0938\u0947 OCR \u0926\u094d\u0935\u093e\u0930\u093e \u0928\u093f\u0915\u093e\u0932\u093e \u0917\u092f\u093e \u0939\u0948, \u0907\u0938\u0932\u093f\u090f \u0915\u0941\u0932 \u0936\u092c\u094d\u0926\u094b\u0902 \u092e\u0947\u0902 \u0925\u094b\u0921\u093c\u0940 \u0924\u094d\u0930\u0941\u091f\u093f \u0938\u0902\u092d\u0935 \u0939\u0948\u0964"),
];

const bodyChildren = [...howToUse];
for (const s of subjects) {
  const qs = bySubject[s.subject];
  bodyChildren.push(h1(`${s.subject} (Paper ${s.code})`));
  bodyChildren.push(bodyEn(`${s.papers} exam papers of this subject were found between ${s.session_list[0]} and ${s.session_list[s.session_list.length - 1]}; ${s.repeated_total} of its questions have been asked in two or more sessions and every one of them is answered below.`));
  qs.forEach((q, i) => {
    bodyChildren.push(...qBlock(i + 1, q));
    const a = ANS[String(q.answer_id)];
    if (a) {
      bodyChildren.push(...answerBlocks(a));
    } else {
      bodyChildren.push(new Paragraph({
        spacing: { after: 100, line: 312 },
        children: [new TextRun({
          text: "[\u0907\u0938 \u092a\u094d\u0930\u0936\u094d\u0928 \u0915\u093e \u0909\u0924\u094d\u0924\u0930 \u0909\u092a\u0932\u092c\u094d\u0927 \u0928\u0939\u0940\u0902 \u0939\u0948 - \u0915\u0943\u092a\u092f\u093e \u092a\u0941\u0928\u0903 \u0924\u094d\u0935\u0930\u093f\u0924 \u0915\u0930\u0947\u0902]",
          italics: true, size: 22, color: "707070", font: HINDI_FONT,
        })],
      }));
    }
  });
}

// ---------- document ----------
const pgSize = { width: 11906, height: 16838 };
const pgMargin = { top: 1440, bottom: 1440, left: 1701, right: 1417 };

const doc = new Document({
  creator: "Z.ai",
  title: "LL.B. 3-Year - Semester 1 - Most Repeated Questions with Hindi Model Answers",
  styles: {
    default: {
      document: {
        run: { font: EN_FONT, size: 24, color: "000000" },
        paragraph: { spacing: { line: 312 } },
      },
      heading1: {
        run: { font: EN_FONT, size: 32, bold: true, color: P.primary },
        paragraph: { spacing: { before: 360, after: 160, line: 312 }, outlineLevel: 0 },
      },
      heading2: {
        run: { font: EN_FONT, size: 28, bold: true, color: P.primary },
        paragraph: { spacing: { before: 300, after: 120, line: 312 }, outlineLevel: 1 },
      },
    },
  },
  sections: [
    { // Section 1: cover
      properties: {
        page: { size: pgSize, margin: { top: 0, bottom: 0, left: 0, right: 0 } },
      },
      children: buildCoverR1({
        title: "Semester 1 - Model Answers",
        subtitle: "LL.B. 3-Year \u00b7 \u0938\u0947\u092e\u0947\u0938\u094d\u091f\u0930 1 \u00b7 \u0939\u093f\u0902\u0926\u0940 \u092e\u0949\u0921\u0932 \u0909\u0924\u094d\u0924\u0930",
        englishLabel: "LL.B. 3-YEAR QUESTION BANK",
        metaLines: [
          `${MAP.length} most-repeated questions across ${subjects.length} Semester 1 subjects \u00b7 all answered`,
          `Every question asked in 2+ sessions \u00b7 Dec 2015 - Nov 2025 \u00b7 most-likely ranks marked`,
          "\u092a\u094d\u0930\u0924\u094d\u092f\u0947\u0915 \u0909\u0924\u094d\u0924\u0930: \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930 \u00b7 \u092e\u0941\u0916\u094d\u092f \u0935\u093f\u0935\u0947\u091a\u0928 \u00b7 \u0928\u093f\u0937\u094d\u0915\u0930\u094d\u0937",
        ],
        footerLeft: "LL.B. 3-Year Question Bank",
        footerRight: "December 2026",
        palette: { bg: P.bg, titleColor: P.cover.titleColor, subtitleColor: P.cover.subtitleColor, metaColor: P.cover.metaColor, accent: P.accent, footerColor: P.cover.footerColor },
      }),
    },
    { // Section 2: front matter (TOC) - no footer
      properties: {
        type: SectionType.NEXT_PAGE,
        page: { size: pgSize, margin: pgMargin },
      },
      children: [
        new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { before: 480, after: 360 },
          children: [new TextRun({ text: "Table of Contents", bold: true, size: 32, font: EN_FONT, color: P.primary })],
        }),
        new TableOfContents("Table of Contents", { hyperlink: true, headingStyleRange: "1-2" }),
        new Paragraph({
          spacing: { before: 200 },
          children: [new TextRun({
            text: "Note: This Table of Contents is generated via field codes. To ensure page number accuracy after editing, please right-click the TOC and select \"Update Field.\"",
            italics: true, size: 18, color: "888888", font: EN_FONT,
          })],
        }),
      ],
    },
    { // Section 3: body - Arabic page numbers from 1
      properties: {
        type: SectionType.NEXT_PAGE,
        page: { size: pgSize, margin: pgMargin, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } },
      },
      headers: {
        default: new Header({
          children: [new Paragraph({
            alignment: AlignmentType.CENTER,
            children: [new TextRun({
              text: "LL.B. 3-Year \u00b7 Semester 1 \u00b7 Most Repeated Questions \u00b7 Hindi Model Answers",
              size: 18, color: "808080", font: EN_FONT,
            })],
          })],
        }),
      },
      footers: {
        default: new Footer({
          children: [new Paragraph({
            alignment: AlignmentType.CENTER,
            children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "808080", font: EN_FONT })],
          })],
        }),
      },
      children: bodyChildren,
    },
  ],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync(OUT, buf);
  console.log("saved:", OUT, buf.length, "bytes");
  const missing = MAP.filter(q => !ANS[String(q.answer_id)]).map(q => q.question.slice(0, 50));
  if (missing.length) console.log("WARN missing answers:", missing.join(" | "));
  else console.log("all", MAP.length, "questions answered");
});
