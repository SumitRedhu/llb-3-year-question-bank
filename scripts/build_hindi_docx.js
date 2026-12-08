/**
 * Build "04 Most Repeated Questions - Hindi Answers.docx"
 * Cover: R1 (Pure Paragraph Left) + WM-1 Warm Teal palette (education report).
 * Sections: cover (margin 0) -> front matter (TOC, no footer) -> body (Arabic pages from 1).
 * Data: scripts/answer_selection.json + scripts/hindi_answers.json
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, PageNumber, NumberFormat, AlignmentType, HeadingLevel,
  WidthType, BorderStyle, ShadingType, SectionType, TableOfContents,
  TableLayoutType,
} = require("docx");

const SEL = JSON.parse(fs.readFileSync(path.join(__dirname, "answer_selection.json"), "utf-8"));
const ANS = JSON.parse(fs.readFileSync(path.join(__dirname, "hindi_answers.json"), "utf-8"));
const OUT = "/home/z/my-project/download/LLB 3-Year Question Bank/04 Most Repeated Questions - Hindi Answers.docx";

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
  const breakAfter = new Set(["...", ";:!?".split(""), ..."-_/", " ", "\t", "\u2014", "\u2013"]);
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
        if (breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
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

// ---------- assemble body ----------
const bySem = {};
for (const q of SEL) {
  (bySem[q.sem] = bySem[q.sem] || []).push(q);
}

const howToUse = [
  h1("How to Use This Guide"),
  bodyEn("This guide contains model answers in Hindi for the 86 most repeated questions of the LL.B. (Hons.) 3-Year course. The questions were identified by analysing all 431 question papers of this collection - 20 exam sessions from December 2015 to November 2025, covering every semester (1 to 6). For every subject, the questions that were repeated in the largest number of exam sessions were selected, so each entry here carries a high probability of appearing again."),
  bodyEn("Each entry shows the question exactly as it appeared in the university papers, followed by the number of sessions in which it was asked. The answer is given in Hindi in three parts: \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930 (short answer - the 2-3 sentence summary to memorise first), \u092e\u0941\u0916\u094d\u092f \u0935\u093f\u0935\u0947\u091a\u0928 (detailed answer - provisions, principles and leading cases) and \u0928\u093f\u0937\u094d\u0915\u0930\u094d\u0937 (conclusion). Difficult legal terms are followed by their English equivalent in brackets."),
  bodyEn("Use this guide together with the rest of the question bank: the 'Year N - Semester M' folders hold the full question papers of every subject, '03 Repeated Questions - Frequency Analysis.xlsx' lists every question repeated in 2 or more sessions with its exact session list, and '00 Master Index.xlsx' catalogues all 431 papers. A practical study plan: first revise the \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930 of all questions of your subject, then study the \u092e\u0941\u0916\u094d\u092f \u0935\u093f\u0935\u0947\u091a\u0928 of each, and finally test yourself against the actual papers of the last two sessions."),
  new Paragraph({
    keepNext: true,
    spacing: { before: 200, after: 80, line: 312 },
    children: [new TextRun({ text: "Collection at a glance", bold: true, size: 24, color: P.body, font: EN_FONT })],
  }),
  statsTable([
    ["Question papers analysed", 431],
    ["Exam sessions covered", 20],
    ["Questions parsed and clustered", "3,184 (2,380 distinct)"],
    ["Questions repeated in 2+ sessions", 403],
    ["Questions in this guide (with Hindi answers)", 86],
    ["Subjects covered", "36 (all six semesters)"],
  ]),
  bodyEn(""),
  new Paragraph({
    spacing: { before: 200, after: 60, line: 312 },
    children: [new TextRun({
      text: "\u0939\u093f\u0902\u0926\u0940 \u092e\u0947\u0902 \u0928\u094b\u091f", bold: true, size: 24, color: P.primary, font: HINDI_FONT,
    })],
  }),
  hindiPara("\u092f\u0939 \u092e\u093e\u0930\u094d\u0917\u0926\u0930\u094d\u0936\u093f\u0915\u093e \u0906\u0908.\u090f\u0932.\u092c\u0940. 3-\u0935\u0930\u094d\u0937\u0940\u092f \u092a\u093e\u0920\u094d\u092f\u0915\u094d\u0930\u092e \u0915\u0947 86 \u0938\u0930\u094d\u0935\u093e\u0927\u093f\u0915 \u0926\u094b\u0939\u0930\u093e\u090f \u0917\u090f \u092a\u094d\u0930\u0936\u094d\u0928\u094b\u0902 \u0915\u0947 \u0939\u093f\u0902\u0926\u0940 \u092e\u0949\u0921\u0932 \u0909\u0924\u094d\u0924\u0930 \u0926\u0947\u0924\u0940 \u0939\u0948\u0964 \u092a\u094d\u0930\u0924\u094d\u092f\u0947\u0915 \u0909\u0924\u094d\u0924\u0930 \u0924\u0940\u0928 \u092d\u093e\u0917\u094b\u0902 \u092e\u0947\u0902 \u0939\u0948 - \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930, \u092e\u0941\u0916\u094d\u092f \u0935\u093f\u0935\u0947\u091a\u0928 \u0914\u0930 \u0928\u093f\u0937\u094d\u0915\u0930\u094d\u0937\u0964 \u092a\u0939\u0932\u0947 \u0938\u092d\u0940 \u092a\u094d\u0930\u0936\u094d\u0928\u094b\u0902 \u0915\u0947 \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u0909\u0924\u094d\u0924\u0930 \u092f\u093e\u0926 \u0915\u0930\u0947\u0902, \u092b\u093f\u0930 \u0935\u093f\u0938\u094d\u0924\u093e\u0930 \u0909\u0924\u094d\u0924\u0930 \u092a\u0922\u093c\u0947\u0902 \u0914\u0930 \u0905\u0902\u0924\u093f\u092e \u092a\u093f\u091b\u0932\u0947 \u0926\u094b \u0938\u0924\u094d\u0930\u094b\u0902 \u0915\u0947 \u092a\u094d\u0930\u0936\u094d\u0928\u092a\u0924\u094d\u0930\u094b\u0902 \u0938\u0947 \u0938\u094d\u0935\u092f\u0902 \u0915\u093e \u092a\u0930\u0940\u0915\u094d\u0937\u0923 \u0915\u0930\u0947\u0902\u0964"),
  hindiPara("\u0915\u0943\u092a\u092f\u093e \u0927\u094d\u092f\u093e\u0928 \u0926\u0947\u0902: \u092f\u0947 \u0909\u0924\u094d\u0924\u0930 \u090f\u0915 \u092d\u093e\u0937\u093e-\u092e\u0949\u0921\u0932 (AI) \u0926\u094d\u0935\u093e\u0930\u093e \u092c\u0928\u093e\u090f \u0917\u090f \u0938\u0902\u0926\u0930\u094d\u092d \u0909\u0924\u094d\u0924\u0930 \u0939\u0948\u0902\u0964 \u092a\u0930\u0940\u0915\u094d\u0937\u093e \u092e\u0947\u0902 \u0932\u093f\u0916\u0928\u0947 \u0938\u0947 \u092a\u0939\u0932\u0947 \u0905\u092a\u0928\u0947 \u092a\u093e\u0920\u094d\u092f\u092a\u0941\u0938\u094d\u0924\u0915, \u0905\u0927\u093f\u0928\u093f\u092f\u092e \u0915\u0947 \u092e\u0942\u0932 \u092a\u093e\u0920 \u0914\u0930 \u0936\u093f\u0915\u094d\u0937\u0915 \u0915\u0947 \u0928\u093f\u0930\u094d\u0926\u0947\u0936 \u0938\u0947 \u092e\u093f\u0932\u093e\u0928 \u0915\u0930 \u0932\u0947\u0902\u0964 \u092a\u094d\u0930\u0936\u094d\u0928\u094b\u0902 \u0915\u093e \u092a\u093e\u0920 \u0938\u094d\u0915\u0948\u0928 \u0915\u0940 \u0917\u0908 \u092a\u094d\u0930\u0924\u093f\u0932\u093f\u092a\u093f\u092f\u094b\u0902 \u0938\u0947 OCR \u0926\u094d\u0935\u093e\u0930\u093e \u0928\u093f\u0915\u093e\u0932\u093e \u0917\u092f\u093e \u0939\u0948, \u0907\u0938\u0932\u093f\u090f \u0915\u0941\u0932 \u0936\u092c\u094d\u0926\u094b\u0902 \u092e\u0947\u0902 \u0925\u094b\u0921\u093c\u0940 \u0924\u094d\u0930\u0941\u091f\u093f \u0938\u0902\u092d\u0935 \u0939\u0948\u0964"),
];

const semTitles = {
  1: "Semester 1 (Papers 501-507)",
  2: "Semester 2 (Papers 601-606)",
  3: "Semester 3 (Papers 701-707)",
  4: "Semester 4 (Papers 801-806)",
  5: "Semester 5 (Papers 901-907)",
  6: "Semester 6 (Papers 1001-1005)",
};

const bodyChildren = [...howToUse];
for (const sem of [1, 2, 3, 4, 5, 6]) {
  const qs = bySem[sem] || [];
  if (!qs.length) continue;
  bodyChildren.push(h1(semTitles[sem]));
  let curSubject = null, qNo = 0;
  for (const q of qs) {
    if (q.subject !== curSubject) {
      curSubject = q.subject;
      qNo = 0;
      bodyChildren.push(h2(`${q.subject} (Paper ${q.code})`));
    }
    qNo += 1;
    bodyChildren.push(...questionBlock(qNo, q));
    const a = ANS[q.id];
    if (a) {
      bodyChildren.push(...answerBlocks(a));
    } else {
      bodyChildren.push(new Paragraph({
        spacing: { after: 100, line: 312 },
        children: [new TextRun({
          text: "[\u0907\u0938 \u092a\u094d\u0930\u0936\u094d\u0928 \u0915\u093e \u0909\u0924\u094d\u0924\u0930 \u0938\u092e\u0941\u092a\u093e\u0926\u093f\u0924 \u0928\u0939\u0940\u0902 \u0939\u0948 - \u0915\u0943\u092a\u092f\u093e \u092a\u0941\u0928\u0930\u094d\u092a\u094d\u0930\u093e\u092a\u094d\u0924 \u0915\u0930\u0947\u0902]",
          italics: true, size: 22, color: "707070", font: HINDI_FONT,
        })],
      }));
    }
  }
}

// ---------- document ----------
const pgSize = { width: 11906, height: 16838 };
const pgMargin = { top: 1440, bottom: 1440, left: 1701, right: 1417 };

const doc = new Document({
  creator: "Z.ai",
  title: "LL.B. 3-Year - Most Repeated Questions with Hindi Model Answers",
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
        title: "Most Repeated Questions",
        subtitle: "LL.B. 3-Year \u00b7 \u0938\u0947\u092e\u0947\u0938\u094d\u091f\u0930 1-6 \u00b7 \u0939\u093f\u0902\u0926\u0940 \u092e\u0949\u0921\u0932 \u0909\u0924\u094d\u0924\u0930",
        englishLabel: "LL.B. 3-YEAR QUESTION BANK",
        metaLines: [
          "86 most-repeated questions across 36 subjects",
          "Drawn from 431 question papers \u00b7 20 exam sessions \u00b7 Dec 2015 - Nov 2025",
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
              text: "LL.B. 3-Year \u00b7 Most Repeated Questions \u00b7 Hindi Model Answers",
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
  const missing = SEL.filter(q => !ANS[q.id]).map(q => q.id);
  if (missing.length) console.log("WARN missing answers for ids:", missing.join(","));
});
