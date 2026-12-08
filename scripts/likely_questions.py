#!/usr/bin/env python3
"""Semester 1 'most likely questions' analysis for the LL.B. 3-Year bank.

Method (transparent, evidence-based, no guessing):
  1. Universe: every exam session in which the subject had a paper (from
     master.json), ordered oldest -> newest. Last known session = Nov 2025.
  2. Candidates: questions already repeated in 2+ sessions (freq_clusters).
     A question never repeated has no evidence of a repeat pattern.
  3. For each candidate:
       gap   = number of the subject's sessions since it last appeared
               (0 = asked in the most recent session Nov 2025)
       score = 2 x times-asked + min(gap, 4)
     Tiers: freq >= 4 -> "Very High"; freq >= 3 -> "High"; else "Moderate".
  4. Reason strings are generated from the actual session list only.

Output: ocr_work/likely_sem1.json  (consumed by build_freq_xlsx.py and
build_sem1_focus.js).
"""
import json
import re
import unicodedata

WORK = "/home/z/my-project/ocr_work"
SELECTION = ("/home/z/my-project/repo-stage/llb-3-year-question-bank"
             "/data/answer_selection.json")

clusters = json.load(open(f"{WORK}/freq_clusters.json"))
subparts = json.load(open(f"{WORK}/subpart_clusters.json"))
master = json.load(open(f"{WORK}/master.json"))
answers = json.load(open(SELECTION))  # list of {id, sem, subject, question, ...}


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


# --- light, deterministic OCR cleanup (safe fixes only; cleaned text is
#     flagged so the reader knows the wording was tidied, not rewritten) ---
PAGE_ARTIFACTS = [
    (re.compile(r"\[?P\.?\s?T\.?\s?O\.?[\[\]0-9A-Za-z()\-]*\]?"), ""),  # [P.T.0. 9622-P-3-Q-9
    (re.compile(r"\s\d{4}[-_~][\w\s~x]*$"), ""),           # 9622- ~ / 9622_3150
    (re.compile(r"\s3x8=\d+\s.*$"), ""),                   # 3x8=24 9622_3150
    (re.compile(r"\sTl\s*\[.*$"), ""),                      # . Tl [P.T.0 ...
    (re.compile(r"\s(14\s)?9626[-\sP].*$"), ""),           # 9626 3 (3) 9626 tails
    (re.compile(r"[\s_~|]+$"), ""),                       # trailing _ ~ | chars
    (re.compile(r"\s[xX]$"), ""),                         # standalone trailing x
    (re.compile(r"^\|+\s*"), ""),                          # leading | Duties...
    (re.compile(r",\s*ioe\.?$"), "."),                     # 1986, ioe.
    (re.compile(r"Refer to Case Law and il$"), "Refer to case law"),
]
WORD_FIXES = [
    # (OCR damage -> reading, verified against the source page OCR)
    ("Define Memorandum of association and what are the",
     "Define Memorandum of Association. What are the circumstances under "
     "which the alteration of object clause is permissible"),
    ("in U person be treated as Is freedom of Press India ? Explain how "
     "this Fund protected by the Indian Constitution ?",
     "Is freedom of Press an absolute Fundamental Right in India? Explain "
     "how this Fundamental Right is protected by the Indian Constitution"),
    ("Stale Bar Council", "State Bar Council"),
    ("the tt powers", "the powers"),
    ("Discuss tt powers", "Discuss the powers"),
    ("the relative Importance ofeachsource", "the relative importance of each source"),
    ("essential conditions of a y under The Hindu Marriage Act",
     "essential conditions of a marriage under the Hindu Marriage Act"),
    ("Hindu Minorit and Guardianship Act, 1956, 1 Discuss the Capacity ofa "
     "Hindu Female to take and giv a child in Adoption under The Hindu "
     "Adoption and Maintenance Act, 1956, 14 9622",
     "Hindu Minority and Guardianship Act, 1956. Discuss the capacity of a "
     "Hindu female to take and give a child in adoption under the Hindu "
     "Adoption and Maintenance Act, 1956"),
    ("State the general rule of succession under the Hindu Succession Act, "
     "1956, What are the provisions",
     "State the general rule of succession under the Hindu Succession Act, "
     "1956. What are the provisions"),
    ("fundamental duties. &. Discuss", "fundamental duties. Discuss"),
    ("the importance to the Preamble", "the importance of the Preamble"),
    ("Defacto Guardian", "De facto Guardian"),
    ("14 of the Indian constitution", "Article 14 of the Indian Constitution"),
    ("What do you mean by N refer to case laws. the essentials of negligence and",
     "What do you mean by Negligence? Explain the essentials of negligence "
     "and refer to case laws"),
    ("vicarious liability Agent", "vicarious liability of an Agent"),
    ("punish contem f subordinate", "punish contempt of subordinate"),
    ("illustrationslustrations", "illustrations"),
    ("ultra-virus", "ultra vires"),
    ("ultra virus", "ultra vires"),
    ("the conce f corporate entity", "the concept of corporate entity"),
    ("the power of company Law Tribunal under the companies Act-2013",
     "the powers of the Company Law Tribunal under the Companies Act, 2013"),
    ("Define Proposal\u2019", "Define 'Proposal'"),
]


def clean_text(s):
    """Return (cleaned_text, was_cleaned). Safe mechanical OCR cleanup only."""
    orig = s
    s = s.replace("\x00", "")
    for pat, rep in PAGE_ARTIFACTS:
        s = pat.sub(rep, s)
    for a, b in WORD_FIXES:
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s).strip()
    s = s.rstrip(".,")
    if s and s[-1].isalpha():
        s += "."
    return s, s != orig


HOT_SPECIFIC = [
    ("Freedom of Press Se at tac", "Freedom of Press"),
    ("Assault eat", "Assault"),
    ("Void marriage ory ferate", "Void marriage"),
    ("Bigamy ae Unit-V Explain the following", "Bigamy"),
    ("Essential ingredients of Defamation AME % Sra wa",
     "Essential ingredients of Defamation"),
    ("Receiver gg27-A-37004", "Receiver"),
    ("Bar Council of India areca fatter ofeag", "Bar Council of India"),
    ("Cruelty issues of maintenance and alimony",
     "Cruelty, issues of maintenance and alimony"),
    ("Defacto Guardian", "De facto Guardian"),
    ("Injuria Sine Damnum", "Injuria Sine Damnum"),
    ("Doctrine or Ultra Vires", "Doctrine of Ultra Vires"),
    ("Nominal Damages \\ Penalty", "Nominal Damages / Penalty"),
    ("dete\u2019 ing", "determining"),
    ("dete' ing", "determining"),
    ("contem f court", "contempt of court"),
]
HOT_GENERIC = [
    (re.compile(r"\s\d{4}[-_~\u2014\u2013][\w\s~x\u2014\u2013-]*$"), ""),   # 9625- _\u2014 / 9622_3150
    (re.compile(r"\s3x8=\d+\s?.*$"), ""),                       # 3x8=24 ...
    (re.compile(r"\s\d{4}$"), ""),                                   # 9622
    (re.compile(r"\s\d+\s+\d+\s*[A-Za-z]?\s*[a-y]?\s*$"), ""),    # 2 14 D y
    (re.compile(r"\s[a-z]{1,3}(\s[a-z]{1,3}){0,2}\.?$"), ""),        # Se at tac / aia at / ea
    (re.compile(r"\s[a-z]{2,6}\s[A-Z]{2,6}\.?$"), ""),               # ieeer STENT
    (re.compile(r"\s[a-z]{3,8}\s[\u201c\u201d\"] [a-z]{2,6}\.?$"), ""),  # amarante \u201cfetes (quote required)
    (re.compile(r"\s[A-Z]{2,6}(\s[A-Z]{2,3})+\s*$"), ""),            # PTAA AT ATA
    (re.compile(r"\s*,?\s*PART-B\.?$"), ""),
]


def clean_hot(s):
    """Clean a short-note topic fragment (bilingual OCR noise)."""
    orig = s
    s = s.replace("\x00", "")
    edge = re.compile(r"^[\s_|*<>=]+|[\s_|*<>=]+$")
    s = edge.sub("", s)
    for a, b in HOT_SPECIFIC:
        s = s.replace(a, b)
    for _ in range(2):  # two passes: junk often layers (code, then caps, then tail)
        for pat, rep in HOT_GENERIC:
            s = pat.sub(rep, s)
        s = edge.sub("", s)
    s = re.sub(r"\s+", " ", s).strip().rstrip(".,")
    return s, s != orig

# Hindi-answer lookup: sem1 questions only, keyed by normalized text
hindi_map = {}
for a in answers:
    if a.get("sem") == 1:
        hindi_map.setdefault(norm(a.get("question", "")), a["id"])

# --- session universe per subject (sem "1st" in master) ---
SUBJ_ORDER = ["Law of Contract", "Family Law-I", "Law of Crimes-I",
              "Constitutional Law-I", "Law of Torts",
              "Professional Ethics and Professional Accounting System",
              "Company Law"]
CODES = {"Law of Contract": "501", "Family Law-I": "502", "Law of Crimes-I": "503",
         "Constitutional Law-I": "504", "Law of Torts": "505",
         "Professional Ethics and Professional Accounting System": "506",
         "Company Law": "507"}

subj_sessions = {}   # subject -> ordered session list
subj_papers = {}
for p in master:
    if p["sem"] != "1st":
        continue
    subj_sessions.setdefault(p["subject"], set()).add((p["session_sort"], p["session"]))
    subj_papers[p["subject"]] = subj_papers.get(p["subject"], 0) + 1

for s in subj_sessions:
    subj_sessions[s] = [name for _, name in sorted(subj_sessions[s])]

TOP_N = 8


def reason_text(c, sess_universe, gap):
    freq = c["freq"]
    first, last = c["sessions"][0], c["sessions"][-1]
    span = f"{first} to {last}"
    if gap == 0:
        return (f"Asked in {freq} sessions ({span}) including the most recent "
                f"one ({last}) - an active examiner favourite.")
    if gap == 1:
        return (f"Asked in {freq} sessions ({span}); skipped the most recent "
                f"session only - a strong repeat candidate.")
    return (f"Asked in {freq} sessions ({span}); not asked in the last {gap} "
            f"sessions - historically it returns, so it is due.")


out = {
    "generated": "2026-12-08",
    "scope": "LL.B. 3-Year, Semester 1",
    "method_note": ("Candidates are questions already repeated in 2+ of the "
                    "subject's exam sessions (Dec 2015 - Nov 2025). Likelihood "
                    "combines how often a question was asked with how many "
                    "sessions have passed since it last appeared. It is a "
                    "study aid, not a guarantee of what will be asked."),
    "subjects": [],
    "hot_topics": [],
}

for subject in SUBJ_ORDER:
    sess_u = subj_sessions[subject]
    sess_idx = {s: i for i, s in enumerate(sess_u)}
    reps = [c for c in clusters if c["sem"] == 1 and c["subject"] == subject
            and c["freq"] >= 2]
    ranked = []
    for c in reps:
        gap = len(sess_u) - 1 - sess_idx[c["sessions"][-1]]
        score = 2 * c["freq"] + min(gap, 4)
        tier = ("Very High" if c["freq"] >= 4 else
                "High" if c["freq"] >= 3 else "Moderate")
        hid = hindi_map.get(norm(c["text"]))
        ctext, was_cleaned = clean_text(c["text"])
        ranked.append({
            "text": ctext,
            "cleaned": was_cleaned,
            "freq": c["freq"],
            "sessions": c["sessions"],
            "last": c["sessions"][-1],
            "gap": gap,
            "score": score,
            "tier": tier,
            "reason": reason_text(c, sess_u, gap),
            "hindi_answer_id": hid,
        })
    ranked.sort(key=lambda x: -x["score"])
    out["subjects"].append({
        "subject": subject,
        "code": CODES[subject],
        "papers": subj_papers[subject],
        "sessions": len(sess_u),
        "session_list": sess_u,
        "repeated_total": len(reps),
        "most_likely": ranked[:TOP_N],
        "all_repeated": ranked,
    })

# --- hot short-note topics (sem 1, freq >= 3) ---
ht = [c for c in subparts if c["sem"] == 1 and c["freq"] >= 3]
ht.sort(key=lambda c: (-c["freq"], c["subject"]))
hot_out = []
for c in ht:
    topic, was_cleaned = clean_hot(c["topic"])
    if not topic:
        continue
    hot_out.append({
        "subject": c["subject"],
        "topic": topic,
        "cleaned": was_cleaned,
        "freq": c["freq"],
        "sessions": c["sessions"],
    })
out["hot_topics"] = hot_out

json.dump(out, open(f"{WORK}/likely_sem1.json", "w"), ensure_ascii=False, indent=1)

# ---------------- verification printout ----------------
print("== Semester 1 most-likely analysis ==")
for s in out["subjects"]:
    print(f"\n{s['subject']} ({s['code']}): {s['papers']} papers, "
          f"{s['sessions']} sessions, {s['repeated_total']} repeated")
    print("  sessions:", ", ".join(s["session_list"]))
    for i, q in enumerate(s["most_likely"], 1):
        ha = f" | Hindi ans #{q['hindi_answer_id']}" if q["hindi_answer_id"] else ""
        print(f"  {i}. [{q['tier']}] f={q['freq']} gap={q['gap']} score={q['score']} "
              f"last={q['last']}{ha}")
        print(f"     {q['text'][:95]}")
print(f"\nhot topics (sem 1, 3+ sessions): {len(out['hot_topics'])}")
for t in out["hot_topics"][:12]:
    print(f"  f={t['freq']} [{t['subject'][:26]:26}] {t['topic'][:60]}")
