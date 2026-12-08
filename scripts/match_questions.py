#!/usr/bin/env python3
"""Cluster repeated questions across exam sessions, per (semester, subject-code).

Input : /home/z/my-project/ocr_work/questions.json
Output: /home/z/my-project/ocr_work/freq_clusters.json   (question clusters)
        /home/z/my-project/ocr_work/subpart_clusters.json (short-note topics)

Method (leader clustering - no transitive chaining):
- group questions by (semester number, numeric paper code)
- normalise text -> token set (stopwords dropped, punctuation removed)
- a question joins an existing cluster only if it matches one of the cluster's
  two exemplars (founder + cleanest member) above threshold:
      cross-session  >= 0.74   (>= 0.85 when either side has <= 3 tokens)
      same-session   >= 0.88   (old/new syllabus variants of one session)
- otherwise it founds a new cluster
- cluster freq = number of distinct sessions
"""
import json
import re
from collections import defaultdict
from difflib import SequenceMatcher

WORK = "/home/z/my-project/ocr_work"

STOPWORDS = set("""a an the of to in on for and or is are was were be been do does
did what which who whom whose when where why how explain discusses discussed
discussion describe describes defined define write short note notes essay brief
briefly various different kinds kind types type following you your mean means
meaning under about into with without between among that this these those it
its as at by from shall will can may might must not no all each every any some
such other others more most less least than then so if because while also only
just even still yet again further once here there examine comment refer case
law laws latest statements statement help illustration""".split())

MULTI_RE = re.compile(r"[^a-z0-9 ]")

# trailing printer-code garbage inside a question's last line
RE_TAIL_FOOTER = re.compile(
    r"[.\s]*\d{4}\s*[-\u2013]\s*[A-Z]?\d{0,4}\s*[-\u2013]\s*\(\s*[PQ]\s*-?\s*[\w-]+\s*\).*$")
RE_PAGE_MARK = re.compile(r"\(\s*\d{1,2}\s*\)\s*(?:\[?\s*Turn\s*Over\s*\]?)?\s*$")
RE_TURN = re.compile(r"\[?\s*Turn\s*Over\s*\]?|\[?\s*P\.?\s*T\.?\s*O\.?\s*\]?", re.I)

OCR_FIXES = [
    (r"\bmeaii\b", "mean"),
    (r"\bmea ?n\b", "mean"),
    (r"\bpremable\b", "preamble"),
    (r"\bpremble\b", "preamble"),
    (r"\bund er\b", "under"),
    (r"\bst atutory\b", "statutory"),
    (r"\by ou\b", "you"),
    (r"\bstatu[rt]e\b", "statute"),
    (r"\bordina[nc]e\b", "ordinance"),
]


def tokens(text):
    t = text.lower()
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    t = MULTI_RE.sub(" ", t)
    return [w for w in t.split() if w not in STOPWORDS and len(w) > 1]


def clean_display(t):
    t = RE_TAIL_FOOTER.sub("", t)
    t = RE_PAGE_MARK.sub("", t)
    t = RE_TURN.sub(" ", t)
    t = re.sub(r"[\s.]*\b\d{1,2}\s*marks?\b[\s.]*$", "", t, flags=re.I)
    t = re.sub(r"[\s.]\s*\d{1,3}\s*$", "", t)
    for pat, rep in OCR_FIXES:
        t = re.sub(pat, rep, t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" .,;:-\u2013\u2014")
    return t


def is_instruction(t):
    low = t.lower()
    if len(t) < 15:
        return True
    if low.startswith(("attempt", "note:", "note :", "paper", "code-", "roll", "ll.b", "ll. b", "b.a.")):
        return True
    if "question no" in low and ("compulsory" in low or "carries" in low):
        return True
    if re.search(r"\bcarries \d+ marks", low) and len(t) < 130:
        return True
    if "maximum marks" in low or "max marks" in low or re.search(r"\btime ?:\b", low):
        return True
    if re.search(r"\b(each question|questions? carr(y|ies)|marks each)\b", low) and len(t) < 130:
        return True
    return False


def sim(a, b):
    """a, b: (token_list, joined) pairs -> similarity 0..1"""
    ta, tb = set(a[0]), set(b[0])
    if not ta or not tb:
        return 0.0
    inter = ta & tb
    jac = len(inter) / len(ta | tb)
    cont = len(inter) / min(len(ta), len(tb))
    ratio = SequenceMatcher(None, a[1], b[1]).ratio()
    return max(jac, 0.95 * cont, ratio)


def thresh_for(a, b, same_session):
    if same_session:
        return 0.88
    if min(len(a[0]), len(b[0])) <= 3:
        return 0.85
    return 0.74


JUNK_CHARS = set("\u00ab\u00bb\\~+|\u00a7{}[]<>#@$%^&*_=")


def junk_score(t):
    s = sum(1 for ch in t if ch in JUNK_CHARS)
    s += sum(1 for ch in t if ord(ch) > 127) * 2
    low = t.lower()
    s += 8 * low.count("section")
    s += 8 * low.count("unit")
    s += 8 * low.count("part -")
    n_or = len(re.findall(r"\bOR\b", t))
    if n_or > 2:
        s += 4 * (n_or - 2)
    L = len(t)
    if L < 40:
        s += (40 - L) // 2
    if L > 450:
        s += (L - 450) // 8
    if re.match(r"^[a-z]", t):
        s += 3
    return s


def sem_num(s):
    return int(re.match(r"(\d)", s).group(1))


def code_num(c):
    return re.match(r"(\d+)", c).group(1)


def group_key(q):
    sem, code, subj = sem_num(q["sem"]), code_num(q["code"]), q["subject"]
    if sem == 3 and code == "701" and subj == "Law of Crimes-II":
        code = "702"
    return sem, code


class Cluster:
    __slots__ = ("members", "exemplars", "tf")

    def __init__(self, q, text_field="text"):
        self.members = [q]
        self.exemplars = [q]
        self.tf = text_field

    def _pair(self, q):
        toks = tokens(q[self.tf])
        return toks, " ".join(toks)

    def try_join(self, q, pair, text_field="text"):
        for e in self.exemplars:
            ep = self._pair(e)
            same = e["session_sort"] == q["session_sort"]
            if sim(ep, pair) >= thresh_for(ep, pair, same):
                self.members.append(q)
                # keep the two cleanest as exemplars
                ranked = sorted(self.members, key=lambda m: junk_score(m[self.tf]))
                self.exemplars = ranked[:2]
                return True
        return False

    def canonical(self):
        ranked = sorted(self.members, key=lambda m: (junk_score(m[self.tf]), -m["session_sort"]))
        return clean_display(ranked[0][self.tf])


def cluster_leaders(items, text_field="text"):
    clusters = []
    pairs = {}
    for q in items:
        toks = tokens(q[text_field])
        pairs[id(q)] = (toks, " ".join(toks))
    for q in items:
        p = pairs[id(q)]
        joined = False
        for c in clusters:
            if c.try_join(q, p, text_field):
                joined = True
                break
        if not joined:
            clusters.append(Cluster(q, text_field))
    return clusters


def main():
    qs = json.load(open(f"{WORK}/questions.json"))
    qs = [q for q in qs if not is_instruction(q["text"])]
    print(f"questions after instruction filter: {len(qs)}")
    groups = defaultdict(list)
    for q in qs:
        groups[group_key(q)].append(q)

    out_clusters = []
    for key, items in sorted(groups.items()):
        sem, code = key
        names = defaultdict(int)
        for q in items:
            names[q["subject"]] += 1
        subject = max(names, key=lambda n: (names[n], len(n)))
        # newest sessions first so clean modern OCR founds the clusters
        items.sort(key=lambda q: (-q["session_sort"], junk_score(q["text"])))
        for c in cluster_leaders(items):
            mem = c.members
            sessions = sorted(set(m["session"] for m in mem),
                              key=lambda s: min(x["session_sort"] for x in mem if x["session"] == s))
            sorts = sorted(set(m["session_sort"] for m in mem))
            out_clusters.append({
                "sem": sem,
                "code": code,
                "subject": subject,
                "text": c.canonical(),
                "freq": len(sessions),
                "sessions": sessions,
                "session_sorts": sorts,
                "last_sort": sorts[-1],
                "members": [clean_display(m["text"]) for m in mem],
                "paper_nos": [m["paper_no"] for m in mem],
            })

    out_clusters.sort(key=lambda c: (-c["freq"], c["sem"], c["code"]))
    with open(f"{WORK}/freq_clusters.json", "w", encoding="utf-8") as f:
        json.dump(out_clusters, f, ensure_ascii=False, indent=1)

    # ---- subpart short-note topics ----
    sub_items = []
    for q in qs:
        for m in re.finditer(r"\((?:[a-h]|[ivx]{1,4})\)\s*([^()]{2,60}?)(?=\s*(?:\(|$|OR))", q["text"]):
            t = m.group(1).strip(" .,;")
            if 2 <= len(t) <= 60 and not t.lower().startswith(("attempt", "note")):
                sub_items.append({
                    "sem": sem_num(q["sem"]), "code": code_num(q["code"]),
                    "subject": q["subject"], "session": q["session"],
                    "session_sort": q["session_sort"], "topic": clean_display(t),
                })
    sub_groups = defaultdict(list)
    for s in sub_items:
        sub_groups[(s["sem"], s["code"])].append(s)
    sub_clusters = []
    for key, items in sub_groups.items():
        items.sort(key=lambda s: -s["session_sort"])
        for c in cluster_leaders(items, "topic"):
            mem = c.members
            if len(mem) < 2:
                continue
            sessions = sorted(set(m["session"] for m in mem))
            if len(sessions) < 2:
                continue
            names = defaultdict(int)
            for m in mem:
                names[m["subject"]] += 1
            subject = max(names, key=lambda n: (names[n], len(n)))
            ranked = sorted(mem, key=lambda m: (junk_score(m["topic"]), -m["session_sort"]))
            sub_clusters.append({
                "sem": key[0], "code": key[1], "subject": subject,
                "topic": ranked[0]["topic"], "freq": len(sessions), "sessions": sessions,
            })
    sub_clusters.sort(key=lambda c: (-c["freq"], c["sem"], c["code"]))
    with open(f"{WORK}/subpart_clusters.json", "w", encoding="utf-8") as f:
        json.dump(sub_clusters, f, ensure_ascii=False, indent=1)

    print(f"question clusters: {len(out_clusters)}")
    for k in (2, 3, 4, 5, 6):
        print(f"  freq>={k}: {sum(1 for c in out_clusters if c['freq'] >= k)}")
    print(f"subpart clusters: {len(sub_clusters)}  freq>=3: {sum(1 for c in sub_clusters if c['freq'] >= 3)}")
    print()
    for c in out_clusters[:15]:
        print(f"[{c['freq']}x] Sem{c['sem']} {c['subject']}: {c['text'][:95]}")


if __name__ == "__main__":
    main()
