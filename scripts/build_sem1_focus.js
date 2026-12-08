/**
 * Build "LLB Semester 1 - Exam Focus Pack.docx"
 * Most Repeated + Most Likely Questions for LL.B. 3-Year Semester 1.
 * Cover: R1 (Pure Paragraph Left) + WM-1 Warm Teal palette (education report).
 * Sections: cover (margin 0) -> front matter (TOC, no footer) -> body (Arabic pages from 1).
 * Data: ocr_work/likely_sem1.json (from scripts/likely_questions.py).
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, PageNumber, NumberFormat, AlignmentType, HeadingLevel,
  WidthType, BorderStyle, ShadingType, SectionType, TableOfContents,
  TableLayoutType,
} = require("docx");

const DATA = JSON.parse(fs.readFileSync("/home/z/my-project/ocr_work/likely_sem1.json", "utf-8"));
const OUT = "/home/z/my-project/download/LLB 3-Year Question Bank/05 Semester 1 - Exam Focus Pack.docx";

// ---------- palette WM-1 (Warm Teal - education) ----------
const P = {
  bg: "F4F1E9", primary: "15857A", accent: "FF6A3B",
  body: "333333", secondary: "707070", surface: "F0EDE5",
  cover: { titleColor: "15857A", subtitleColor: "606060", metaColor: "707070", footerColor: "A0A0A0" },
};
const EN_FONT = { ascii: "Times New Roman", hAnsi: "Times New Roman" };

function safeText(v, ph) {
  if (v === undefined || v === null || String(v).trim() === "" || String(v) === "NaN") {
    return ph || "";
  }
  return String(v).trim();
}

// ---------- cover helpers (design-system.md, English-adapted) ----------
const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB };

function asciiWidthFactor(text) {
  let cjk = 0, latin = 0;
  for (const ch of text) if (/[\u4e00-\u9fff]/.test(ch)) cjk++; else latin++;
  return cjk + latin > 0 ? (cjk * 2 + latin) / (cjk + latin) : 1;
}

function splitTitleLines(title, charsPerLine) {
  if (title.length <= charsPerLine) return [title];
  const breakAfter = new Set([...",.;:!?", ..."-_/", " ", "\t", "\u2014", "\u2013"]);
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
        text: config.subtitle, size: 26, color: C.subtitleColor, font: EN_FONT,
      })],
    }));
  }
  for (const line of (config.metaLines || [])) {
    children.push(new Paragraph({
      indent: { left: padL + 200 }, spacing: { after: 80 },
      border: { left: accentLeft },
      children: [new TextRun({ text: line, size: 22, color: C.metaColor, font: EN_FONT })],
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
function caption(text) {
  return new Paragraph({
    keepNext: true,
    spacing: { before: 160, after: 80, line: 312 },
    children: [new TextRun({ text: safeText(text), bold: true, size: 21, color: P.primary, font: EN_FONT })],
  });
}
function tableNote(text) {
  return new Paragraph({
    spacing: { before: 60, after: 160, line: 280 },
    children: [new TextRun({ text: safeText(text), italics: true, size: 18, color: P.secondary, font: EN_FONT })],
  });
}

function makeTable(headers, rows, widths, opts = {}) {
  // rows: array of arrays of { text, bold, color, align }
  const cellPara = (c) => new Paragraph({
    alignment: c.align === "center" ? AlignmentType.CENTER : AlignmentType.LEFT,
    spacing: { line: 264 },
    children: [new TextRun({
      text: safeText(c.text), bold: !!c.bold, size: 20,
      color: c.color || P.body, font: EN_FONT,
    })],
  });
  const headerRow = new TableRow({
    tableHeader: true, cantSplit: true,
    children: headers.map((h, i) => new TableCell({
      width: { size: widths[i], type: WidthType.PERCENTAGE },
      margins: { top: 70, bottom: 70, left: 100, right: 100 },
      shading: { type: ShadingType.CLEAR, fill: P.primary },
      children: [new Paragraph({
        spacing: { line: 264 },
        children: [new TextRun({ text: h, bold: true, size: 20, color: "FFFFFF", font: EN_FONT })],
      })],
    })),
  });
  const dataRows = rows.map((cells, rIdx) => new TableRow({
    cantSplit: true,
    children: cells.map((c, i) => new TableCell({
      width: { size: widths[i], type: WidthType.PERCENTAGE },
      margins: { top: 60, bottom: 60, left: 100, right: 100 },
      shading: rIdx % 2 === 1 ? { type: ShadingType.CLEAR, fill: P.surface } : undefined,
      children: [cellPara(c)],
    })),
  }));
  return new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: {
      top: { style: BorderStyle.SINGLE, size: 2, color: P.primary },
      bottom: { style: BorderStyle.SINGLE, size: 2, color: P.primary },
      left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 1, color: "D5D0C8" },
      insideVertical: { style: BorderStyle.NONE },
    },
    rows: [headerRow, ...dataRows],
  });
}

// ---------- content assembly ----------
const N_SUBJECTS = DATA.subjects.length;
const N_PAPERS = DATA.subjects.reduce((a, s) => a + s.papers, 0);
const N_REPEATED = DATA.subjects.reduce((a, s) => a + s.repeated_total, 0);
const N_LIKELY = DATA.subjects.reduce((a, s) => a + s.most_likely.length, 0);
const N_HOT = DATA.hot_topics.length;
const SESS_ALL = "Dec 2015, Nov 2016, Nov 2017, May 2018, Nov 2018, Nov 2019, Jul 2021, Feb 2022, Dec 2022, May 2023, Nov 2023, Dec 2024 and Nov 2025";

let tableNo = 0;
const bodyChildren = [];

// ===== 1. How to use =====
bodyChildren.push(h1("How to Use This Pack"));
bodyChildren.push(bodyEn(
  "This pack condenses everything the question bank says about Semester 1 of the LL.B. (Hons.) 3-Year course " +
  "into one study document. It was built from " + N_PAPERS + " question papers of the seven Semester 1 subjects " +
  "(papers 501-507) across the thirteen exam sessions from December 2015 to November 2025: " + SESS_ALL + ". " +
  "For every subject it gives three things: the complete list of its repeated questions, a ranked list of the " +
  "questions most likely to appear in your upcoming exam, and the short-note topics that recur most often."));
bodyChildren.push(bodyEn(
  "Each subject chapter stands alone, so you can study one subject at a time. Within a chapter, work in this order: " +
  "first read the most likely questions and prepare them thoroughly, because they combine a strong repeat record " +
  "with a favourable gap since their last appearance; then cover the remaining repeated questions from the most " +
  "repeated table; finally revise the short-note topics the day before the exam. The question papers themselves " +
  "are in the question bank under 'Year 1 - Semester 1' - one PDF per subject, one bookmark per session."));
bodyChildren.push(bodyEn(
  "Two kinds of lists appear throughout, and they mean different things. The most repeated table is pure " +
  "evidence - it only reports what was actually asked, and how often. The most likely table is a prediction - " +
  "a probability ranking built from that evidence, shown with the reason for every judgement so you can weigh " +
  "it yourself. Treat the prediction as a study planner, not a leaked paper: the examiner is not bound by history."));
tableNo += 1;
bodyChildren.push(caption("Table " + tableNo + ": Likelihood tiers used in the prediction lists"));
bodyChildren.push(makeTable(
  ["Tier", "Meaning"],
  [
    [{ text: "Very High", bold: true, color: P.primary }, { text: "Asked in 4 or more of the subject's sessions - the examiner's standing favourite. Never skip these." }],
    [{ text: "High", bold: true, color: P.primary }, { text: "Asked in 3 sessions, or recently active with a short gap. Prepare these fully." }],
    [{ text: "Moderate", bold: true, color: P.secondary }, { text: "Asked twice, often with a long absence since - due for a return, but less certain." }],
  ],
  [16, 84]
));
bodyChildren.push(bodyEn(
  "A question printed with a trailing asterisk (*) had minor OCR damage in the scanned paper; the wording was " +
  "lightly tidied against the source page, without changing the question. Hindi model answers exist for the " +
  "top repeated questions - where a question in this pack has one, the chapter says so and gives its number " +
  "in '04 Most Repeated Questions - Hindi Answers.docx'."));

// ===== 2. Subject chapters =====
const SUBJECT_FACTS = {
  "Law of Contract": "The pattern is stable: offer and acceptance, frustration, remedies for breach and injunctions " +
    "return session after session, and the 2025 papers still asked remedies and injunctions.",
  "Family Law-I": "This is the most predictable paper of the semester - the succession rule under the Hindu " +
    "Succession Act has been asked in 7 of 12 sessions and marriage essentials in 5.",
  "Law of Crimes-I": "Few questions repeat verbatim, but the classic distinctions (murder versus culpable " +
    "homicide, riots versus affray, robbery into dacoity) anchor the paper every time they return.",
  "Constitutional Law-I": "The Preamble, Article 14 equality and minority educational rights are the backbone; " +
    "all three were asked again in November 2025.",
  "Law of Torts": "Consumer Protection Commission questions and the classic defences (volenti, defamation) " +
    "dominate the repeats; new tort topics rotate around them.",
  "Professional Ethics and Professional Accounting System": "The Bar Council cluster (establishment, powers, " +
    "professional misconduct) supplies the bulk of every paper.",
  "Company Law": "The Memorandum of Association question is the single most repeated question of the semester - " +
    "7 of 10 sessions, including November 2025.",
};

for (const s of DATA.subjects) {
  bodyChildren.push(h1(s.subject + " (Paper " + s.code + ")"));
  bodyChildren.push(bodyEn(
    s.papers + " question papers of this subject were analysed, covering " + s.sessions + " exam sessions " +
    "(the subject has " + (s.papers === s.sessions ? "one paper per session" : "two syllabus variants in some sessions") +
    "). " + s.repeated_total + " of its questions have been asked in two or more sessions, and the " +
    "short-note topics listed at the end of this chapter recur in three or more. " + safeText(SUBJECT_FACTS[s.subject])));
  bodyChildren.push(bodyEn(
    "The most repeated table below is the full evidence: every question of this subject asked in two or more " +
    "sessions, sorted by how often it was asked, with the exact sessions and the session in which it last appeared."));

  // most repeated
  tableNo += 1;
  bodyChildren.push(caption("Table " + tableNo + ": " + s.subject + " - most repeated questions (asked in 2+ sessions)"));
  bodyChildren.push(makeTable(
    ["#", "Question", "Times asked", "Sessions", "Last asked"],
    s.all_repeated.map((q, i) => [
      { text: String(i + 1), align: "center" },
      { text: safeText(q.text) + (q.cleaned ? " *" : "") },
      { text: String(q.freq), align: "center", bold: true, color: P.primary },
      { text: q.sessions.join(", "), color: P.secondary },
      { text: q.last, align: "center" },
    ]),
    [5, 42, 10, 33, 10]
  ));

  // most likely
  bodyChildren.push(h2("Most likely questions"));
  bodyChildren.push(bodyEn(
    "The questions below are ranked by likelihood for your upcoming exam. The evidence column states the " +
    "reason: how many sessions the question was asked in, when it last appeared, and how many sessions have " +
    "passed since - questions that are 'due' climb the ranking because historically they return."));
  tableNo += 1;
  bodyChildren.push(caption("Table " + tableNo + ": " + s.subject + " - most likely questions, ranked"));
  bodyChildren.push(makeTable(
    ["Rank", "Tier", "Question", "Evidence"],
    s.most_likely.map((q, i) => [
      { text: String(i + 1), align: "center" },
      { text: q.tier, bold: true, align: "center", color: q.tier === "Moderate" ? P.secondary : P.primary },
      { text: safeText(q.text) + (q.cleaned ? " *" : "") },
      { text: safeText(q.reason), color: P.secondary },
    ]),
    [6, 12, 46, 36]
  ));
  const withHindi = s.most_likely.filter(q => q.hindi_answer_id);
  if (withHindi.length) {
    bodyChildren.push(tableNote(
      "Hindi model answers for this subject: question" + (withHindi.length > 1 ? "s " : " ") +
      withHindi.map(q => String(s.most_likely.indexOf(q) + 1)).join(", ") +
      " of the ranked list (answer numbers " + withHindi.map(q => String(q.hindi_answer_id)).join(", ") +
      " in '04 Most Repeated Questions - Hindi Answers.docx')."));
  }

  // hot topics
  const hot = DATA.hot_topics.filter(t => t.subject === s.subject);
  if (hot.length) {
    bodyChildren.push(h2("Short-note topics to prepare"));
    bodyChildren.push(bodyEn(
      "Every paper of this subject carries a compulsory short-note question, and these are the topics that " +
      "have been asked three or more times. Learning each one as a crisp half-page note is the highest-return " +
      "revision you can do for the compulsory question."));
    tableNo += 1;
    bodyChildren.push(caption("Table " + tableNo + ": " + s.subject + " - recurring short-note topics"));
    bodyChildren.push(makeTable(
      ["Topic", "Times asked"],
      hot.map(t => [
        { text: safeText(t.topic) + (t.cleaned ? " *" : "") },
        { text: String(t.freq) + " sessions", align: "center", bold: true, color: P.primary },
      ]),
      [78, 22]
    ));
  }
}

// ===== 3. Exam strategy =====
bodyChildren.push(h1("Exam Strategy"));
bodyChildren.push(bodyEn(
  "The papers of every subject follow the same shape: five to six long questions, one per syllabus unit, plus " +
  "a compulsory short-note question - and that shape has not changed since 2015. So a safe preparation target " +
  "per subject is the top four to five predicted questions plus every short-note topic in its table; the unit " +
  "structure means each prepared long answer covers a full unit even if the exact wording changes."));
bodyChildren.push(bodyEn(
  "Study order across the semester: begin with the Very High questions of all seven subjects before moving " +
  "to the High ones, because a question asked in four or more sessions is the most reliable thing this bank " +
  "knows. Company Law, Family Law-I and Constitutional Law-I have the strongest patterns - if time is short, " +
  "secure those three first. Then practise the newest three papers of each subject under exam timing " +
  "(bookmarks in the subject PDFs take you straight to them), because the newest papers show the current " +
  "wording and mark distribution."));
bodyChildren.push(bodyEn(
  "While writing the exam, answer the repeated questions first - you know their full history, so you can " +
  "afford to be brisk and spend the saved time on unfamiliar questions. For the compulsory short-note " +
  "question, pick the topics from the tables above: between the chapter lists, the recurring topics cover " +
  "the large majority of everything the compulsory question has ever asked."));

// ===== 4. Method and accuracy =====
bodyChildren.push(h1("Method and Accuracy Notes"));
bodyChildren.push(bodyEn(
  "How the prediction was computed: all " + N_PAPERS + " Semester 1 papers were OCR-scanned and their " +
  "questions parsed and clustered per subject with fuzzy matching, so a question asked twice in different " +
  "wordings still counts once per session. Candidates for prediction are the " + N_REPEATED +
  " questions already repeated in two or more sessions - a question never repeated carries no evidence of a " +
  "repeat pattern. Each candidate was scored as two points per session in which it was asked, plus one point " +
  "per session missed since its last appearance (capped at four), and the top " + N_LIKELY +
  " questions across the seven subjects are printed in the ranked tables. Tiers follow the raw repeat count: " +
  "four or more sessions is Very High, three is High, two is Moderate."));
bodyChildren.push(bodyEn(
  "Accuracy limits you should know: the analysis covers sessions up to November 2025, so any exam held after " +
  "that is not reflected - if you can obtain the 2026 papers, add them (the four-command update procedure is " +
  "in '02 How to Update.pdf') and rerun the analysis to refresh every table. Question wording comes from OCR " +
  "of scanned papers; most noise was cleaned mechanically and flagged with an asterisk, but always confirm " +
  "the exact wording in the subject PDF before memorising it. Frequencies count only the papers present in " +
  "the collection; missing sessions are not counted."));
bodyChildren.push(bodyEn(
  "Finally, the obvious disclaimer: this is a study aid built entirely from public exam patterns, not a " +
  "leaked or guaranteed paper. Use it to decide what to prepare, and prepare it well - the ranking is a " +
  "probability, and only preparation turns it into marks."));

// ---------- document ----------
const pgSize = { width: 11906, height: 16838 };
const pgMargin = { top: 1440, bottom: 1440, left: 1701, right: 1417 };

const doc = new Document({
  creator: "Z.ai",
  title: "LL.B. Semester 1 - Exam Focus Pack",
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
        title: "Semester 1 Exam Focus Pack",
        subtitle: "Most Repeated and Most Likely Questions \u00b7 LL.B. (Hons.) 3-Year",
        englishLabel: "EXAM PREPARATION",
        metaLines: [
          "7 subjects \u00b7 papers 501-507 \u00b7 72 question papers analysed",
          "57 repeated questions \u00b7 " + N_LIKELY + " ranked predictions \u00b7 " + N_HOT + " recurring short-note topics",
          "Evidence: 13 exam sessions, December 2015 to November 2025",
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
            text: "Note: this Table of Contents is generated via field codes. After opening the file, right-click the TOC and choose \"Update Field\" to refresh the page numbers.",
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
              text: "LL.B. 3-Year \u00b7 Semester 1 \u00b7 Exam Focus Pack",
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
  console.log("saved:", OUT);
  console.log("tables:", tableNo, "| subjects:", N_SUBJECTS, "| papers:", N_PAPERS,
    "| repeated:", N_REPEATED, "| likely:", N_LIKELY, "| hot:", N_HOT);
});
