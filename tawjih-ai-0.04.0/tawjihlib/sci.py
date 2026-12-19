"""The scientific and technical knowledge engine, first slice: where a
request sits (محل الطلب). Before the model sees a request, Tawjih finds:

  the stage      1 framing (systems and project basics), 2 grounding
                 (research: knowledge, laws, evidence), 3 doing (project
                 management: plans, tasks, tests), from the request's form;
  the parts      the disciplines and branches of the registry it touches
                 (sci_registry.json: 9 sections, 40 disciplines, 357
                 branches, each with a fixed number such as 07.09, and
                 sub-branches such as 01.01.02 under some, with the rules
                 a person gave in sci_rules.json, shown, never trusted);
  the links      between those parts (requires, applied in, shared);
  the style      of the answer: the person's choice first, else the one
                 that fits the stage, among the ten styles.

It is a suggestion. The person corrects it (sci fix), and a correction
counts for later requests like it. It never reaches the network, and it
never widens what the assistant may do.

    tawjih sci locate "TEXT" [--json]   where a request sits
    tawjih sci parts ID [--linked]      the requests and saved answers of a
                                        part (and of the parts linked to it)
    tawjih sci fix RID --part ID --stage N    correct a request's place
    tawjih sci registry [ID] [--check]  the registry, or one part

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
import re
import secrets
import time
from pathlib import Path

from .core import Store, die, who
from .plus import mask_secrets
from .styles import _table, is_arabic, load_styles
from .study import STOP, norm, stem, tokens

REGISTRY = Path(__file__).with_name("sci_registry.json")
SCI_DIR = "sci"
LINK_TYPES = ("requires", "applied_in", "shared")
MIN_SCORE = 1.0          # a discipline needs at least this much evidence
KEEP_RATIO = 0.3         # ... and this share of the best one's
TOP = 3

STAGES = {
    1: ("التأطير وهندسة الأنظمة", "framing and systems engineering"),
    2: ("البحث والتأصيل", "research and grounding"),
    3: ("إدارة التنفيذ", "managing the work"),
}
# the style that fits a stage, when the person chose none
STAGE_STYLE = {1: "structured", 2: "lesson", 3: "steps"}
RESEARCH_WORDS = re.compile(
    r"(?:^|\s)(?:ابحث|بحث\s+عن|دراسات\s+سابقه|اوراق|ادبيات)|"
    r"\b(?:research|literature|papers|survey\s+of|state\s+of\s+the\s+art)\b")

# words that say nothing about a part (kept in phrases, never alone)
GENERIC_WORDS = """هندسة إدارة تحليل أنظمة نظام نظم علم علوم علمي علمية نظرية
أساسيات أساس تصميم عام عامة تطبيقي تطبيقية بحث أبحاث بحثي طرق أساليب تقنية
تقنيات تكنولوجيا قانون قوانين مبدأ مبادئ دراسة أريد نريد اشرح كيف اكتب خطة
عمل يعمل تعمل الفرق كم ما هل جدول جدولة جديد جيد أفضل احسب حدد قارن مثال أحسب أختار أطبق أحسن
engineering management analysis system systems science sciences scientific
theory design general applied basic basics fundamentals methods method
technology technologies research law laws principle principles study
explain how what why work works difference good new make build write plan
use using define create calculate compare example best""".split()


# ------------------------------------------------------------------ words
def mkey(tok):
    """A word's matching key: Arabic hamza forms evened and common endings
    off (كهربائية، كهربائي، كهرباء -> كهرباء), so forms of one word meet."""
    t = tok.replace("ئ", "ء").replace("ؤ", "ء")
    if re.search(r"[؀-ۿ]", t):
        for s in ("يات", "يين", "يون", "يه", "ات", "ين", "ون", "ه", "ي"):
            if t.endswith(s) and len(t) - len(s) >= 3:
                return t[:-len(s)]
    return t


_STOPS = None


def _stops():
    global _STOPS
    if _STOPS is None:
        _STOPS = {norm(w) for w in STOP}
    return _STOPS


def keys(text):
    """The text's matching keys, in order (stop words left out)."""
    return [mkey(t) for t in tokens(text, None, _stops())]


_GENERIC = None


def _generic():
    global _GENERIC
    if _GENERIC is None:
        _GENERIC = {mkey(stem(norm(w))) for w in GENERIC_WORDS}
    return _GENERIC


# --------------------------------------------------------------- registry
_REG = {}


def load_registry(path=None):
    """The registry (cached per file and its time)."""
    p = Path(path or REGISTRY)
    stamp = (str(p), p.stat().st_mtime)
    if stamp not in _REG:
        _REG.clear()
        reg = json.loads(p.read_text(encoding="utf-8"))
        _REG[stamp] = (reg, _index(reg))
    return _REG[stamp]


def discipline_of(pid):
    return pid.split(".")[0]


def branch_of(pid):
    """A sub-branch's branch (NN.NN.NN -> NN.NN); a branch is its own."""
    return ".".join(pid.split(".")[:2])


def level_of(pid):
    """1 a discipline, 2 a branch, 3 a sub-branch."""
    return pid.count(".") + 1


RULES = Path(__file__).with_name("sci_rules.json")


_RULES = {}


def load_rules(path=None):
    """The rules a person gave for parts (sci_rules.json), or none; read
    again only when the file changes (callers read it, never change it)."""
    p = Path(path or RULES)
    if not p.is_file():
        return {"rules": {}}
    stamp = (str(p), p.stat().st_mtime_ns, p.stat().st_size)
    if _RULES.get("stamp") != stamp:
        _RULES.update(stamp=stamp, rules=json.loads(
            p.read_text(encoding="utf-8")))
    return _RULES["rules"]


def rules_of(pid, rules=None):
    """The rules of a part and of the parts under it: [(part, rule)]."""
    rules = rules if rules is not None else load_rules()
    return [(k, r) for k in sorted(rules.get("rules", {}))
            if k == pid or k.startswith(pid + ".")
            for r in rules["rules"][k]]


def shared(pid, reg):
    """The parts a "shared" link joins to this one, in the registry's
    order: where a branch with no rule of its own finds one."""
    return [ln["to"] if ln["from"] == pid else ln["from"]
            for ln in reg.get("links", []) if ln.get("type") == "shared"
            and pid in (ln["from"], ln["to"])]


def rule_index(rules=None):
    """rule id -> (part, rule)."""
    rules = rules if rules is not None else load_rules()
    return {r.get("id"): (k, r) for k, rs in rules.get("rules", {}).items()
            for r in rs if r.get("id")}


def refs_of(r):
    """The rule ids a rule says it uses, from every field ending in _refs
    (math_refs, physics_refs, ...): [(field, id)]."""
    return [(f, x) for f in sorted(r) if f.endswith("_refs")
            and isinstance(r[f], list) for x in r[f]]


def used_by(rid, rules=None):
    """The rules that name rule rid among what they use: [(part, rule)]."""
    rules = rules if rules is not None else load_rules()
    return [(k, r) for k in sorted(rules.get("rules", {}))
            for r in rules["rules"][k]
            if rid in [x for _, x in refs_of(r)]]


def graph_audit(rules=None):
    """The rules' links as a graph, for a person to read (never a
    problem of the check): how many links, the rules with none, and each
    see_also name that is not a rule here, with the rules that name it
    and the nearest rule id by spelling (difflib) as a hint."""
    import difflib
    rules = rules if rules is not None else load_rules()
    idx = rule_index(rules)
    linked, links = set(), set()
    for rid, (_, r) in idx.items():
        for _, x in refs_of(r):
            if x in idx and x != rid:
                links.add(tuple(sorted((rid, x))))
                linked |= {rid, x}
    dangling = {}
    for rid, (_, r) in sorted(idx.items()):
        for x in r.get("see_also", []):
            if x not in idx:
                dangling.setdefault(x, []).append(rid)
    ids = sorted(idx)
    return {"rules": len(idx), "links": len(links),
            "orphans": sorted(set(idx) - linked),
            "dangling": {x: {"named_by": by, "nearest": (
                difflib.get_close_matches(x, ids, n=1, cutoff=0.75) or
                [None])[0]} for x, by in sorted(dangling.items())}}


# what a formula's text shows it uses -> the mathematics rule it names
# (a hint, for the person to accept: calc audit --math)
MATH_USES = (
    (r"\blog(?:_?\d+|10|2|_e)?\s*\(|\bln\s*\(|\blog_\w", "log_definition"),
    (r"sqrt|√|\^\s*\(\s*1\s*/\s*2\s*\)|\^\s*0?\.5\b", "radical_exp_conversion"),
    (r"∫", "ftc_part_1_2"),
    (r"\bd[A-Za-zθωλ]\s*/\s*d[a-zA-Z]\b|∂", "derivative_definition"),
    (r"\binv\s*\(|\^\s*\(\s*-\s*1\s*\)|\^-1\b", "mat_inverse"),
    (r"\bC\(\s*n\s*,|\bnCk\b|\bbinom", "comb_combinations"),
    (r"\bVar\s*\(|\bvariance\b", "prob_expectation_variance"),
)


def math_suggestions(rules=None):
    """Rules outside mathematics whose formula uses an operation that a
    mathematics rule here names, without naming it: {rule id: [ids]}."""
    rules = rules if rules is not None else load_rules()
    idx = rule_index(rules)
    out = {}
    for rid, (pid, r) in sorted(idx.items()):
        if pid.split(".")[0] == "01":
            continue
        have = {x for _, x in refs_of(r)}
        f = r.get("formula", "")
        got = [m for rx, m in MATH_USES
               if m in idx and m not in have and re.search(rx, f)]
        if got:
            out[rid] = got
    return out


def audit(reg=None, rules=None, computes=None):
    """Each discipline, read for what is missing (tawjih calc audit): its branches and
    sub-branches, its rules, the branches with none (and those that a
    shared link gives one), how many compute (computes: calc.computes),
    rules with no link, the disciplines its rules link to, and the
    formulas that use mathematics they do not name."""
    reg = reg if reg is not None else load_registry()[0]
    rules = rules if rules is not None else load_rules()
    idx = rule_index(rules)
    parts = reg["parts"]
    g = graph_audit(rules)
    orphans = set(g["orphans"])
    maths = math_suggestions(rules)
    out = {}
    for d in sorted((p for p in parts if "." not in p), key=int):
        br = [p for p in parts if p.startswith(d + ".") and p.count(".") == 1]
        rs = [(p, r) for p, r in rules_of(d, rules)]
        held = {".".join(p.split(".")[:2]) for p, _ in rs}
        empty = [b for b in br if b not in held]
        linked = {}
        for _, r in rs:
            for _, x in refs_of(r):
                if x in idx and idx[x][0].split(".")[0] != d:
                    o = idx[x][0].split(".")[0]
                    linked[o] = linked.get(o, 0) + 1
        out[d] = {"ar": parts[d]["ar"], "en": parts[d]["en"],
                  "branches": len(br),
                  "sub_branches": sum(1 for p in parts if p.startswith(
                      d + ".") and p.count(".") == 2),
                  "rules": len(rs),
                  "empty": [b for b in empty if not any(
                      rules_of(q, rules) for q in shared(b, reg))],
                  "empty_shared": [b for b in empty if any(
                      rules_of(q, rules) for q in shared(b, reg))],
                  "computes": sum(1 for _, r in rs if computes and
                                  computes(r)),
                  "no_link": sum(1 for _, r in rs if r["id"] in orphans),
                  "linked_to": dict(sorted(linked.items(),
                                           key=lambda kv: -kv[1])),
                  "math_unnamed": sum(1 for _, r in rs if r["id"] in maths),
                  "drafted": sum(1 for _, r in rs if r.get("source"))}
    return out


def check_rules(reg, rules=None):
    """What is wrong with the rules file (a list; empty when sound)."""
    rules = rules if rules is not None else load_rules()
    out, seen = [], {}
    for pid, rs in rules.get("rules", {}).items():
        if pid not in reg["parts"]:
            out.append("rules for %s, which is not a part" % pid)
        for r in rs:
            rid = r.get("id")
            if not rid or not (r.get("ar") or r.get("en")):
                out.append("%s: a rule needs an id and a name" % pid)
            elif rid in seen:
                out.append("rule %s is in %s and %s" % (rid, seen[rid], pid))
            seen[rid] = pid
            if not r.get("formula"):
                out.append("%s %s: no formula" % (pid, rid))
            for f in r:
                if f.endswith("_refs") and not isinstance(r[f], list):
                    out.append("%s %s: %s is a list of rule ids"
                               % (pid, rid, f))
            if r.get("evidence", "unverified") != "unverified":
                out.append("%s %s: a rule given here stays unverified"
                           % (pid, rid))
    for pid, rs in rules.get("rules", {}).items():
        for r in rs:
            for _, m in refs_of(r):
                if m not in seen:
                    out.append("%s %s: uses %s, which is no rule here"
                               % (pid, r.get("id"), m))
    return out


def _index(reg):
    """phrase keys -> {part: strength}: 1 for a name or a keyword of the
    part, 0.5 for one telling word of a longer name; and the words known."""
    entries = {}
    gen = _generic()
    for pid, p in reg["parts"].items():
        names = [p.get("ar", ""), p.get("en", "")]
        for phrase in names + list(p.get("keywords", [])):
            ks = tuple(keys(phrase))
            if not ks or (len(ks) == 1 and ks[0] in gen):
                continue
            # a phrase cut to one word (a word of it is a stop word, as
            # «الآلي» is) tells less than the whole
            strength = 0.5 if len(ks) == 1 and len(phrase.split()) > 1 \
                else 1.0
            e = entries.setdefault(ks, {})
            e[pid] = max(e.get(pid, 0), strength)
        for name in names:               # a name's own telling words, alone
            for k in keys(name):
                if k not in gen:
                    entries.setdefault((k,), {}).setdefault(pid, 0.5)
    vocab = {k for ks in entries for k in ks}
    longest = max((len(ks) for ks in entries), default=1)
    return {"entries": entries, "vocab": vocab, "longest": longest}


def check_registry(reg):
    """What is wrong with a registry (a list; empty when it is sound)."""
    out = []
    parts = reg.get("parts") or {}
    seen = {}
    for s in reg.get("sections", []):
        for d in s.get("disciplines", []):
            if d not in parts:
                out.append("section %s names %s, which is not a part" %
                           (s.get("id"), d))
            elif d in seen:
                out.append("%s is in sections %s and %s" % (
                    d, seen[d], s.get("id")))
            seen[d] = s.get("id")
    for pid, p in parts.items():
        if not re.fullmatch(r"\d{2}(?:\.\d{2}){0,2}", pid):
            out.append("%s: a number is NN, NN.NN or NN.NN.NN" % pid)
        if not p.get("ar") or not p.get("en"):
            out.append("%s needs an Arabic and an English name" % pid)
        if "." in pid:
            up = pid.rsplit(".", 1)[0]
            if p.get("parent") != up or up not in parts:
                out.append("%s: its parent is %s" % (pid, up))
        elif pid not in seen:
            out.append("%s is in no section" % pid)
    req = {}
    for ln in reg.get("links", []):
        a, b, t = ln.get("from"), ln.get("to"), ln.get("type")
        if a not in parts or b not in parts:
            out.append("a link %s -> %s to a part that is not here" % (a, b))
        if t not in LINK_TYPES:
            out.append("a link %s -> %s of type %s (%s)" % (
                a, b, t, ", ".join(LINK_TYPES)))
        if a == b:
            out.append("%s is linked to itself" % a)
        if t == "requires":
            req.setdefault(a, []).append(b)
    state = {}

    def visit(n, path):
        state[n] = 1
        for m in req.get(n, []):
            if state.get(m) == 1:
                out.append("requires goes round: %s" % " -> ".join(
                    path + [n, m]))
            elif not state.get(m):
                visit(m, path + [n])
        state[n] = 2
    for n in sorted(req):
        if not state.get(n):
            visit(n, [])
    return out


# ------------------------------------------------------------- the stage
STAGE_STRONG = {
    1: [r"(?:^|\s)(?:اريد|نريد|اود|نود|ابغي|ابغى|احتاج|نحتاج)\s+(?:ان\s+)?"
        r"(?:ابني|نبني|بناء|اصمم|نصمم|تصميم|انشء|انشئ|ننشئ|انشاء|اطور|نطور|"
        r"تطوير|اصنع|نصنع|صنع)(?:\s|$)",
        r"^\s*(?:صمم|ابن|ابني|طور|انشئ)\s",
        r"(?:^|\s)(?:حدد|عرف|اكتب|ضع)\s+(?:لي\s+)?(?:ال)?(?:متطلبات|نطاق|"
        r"اهداف|اصحاب\s+المصلحه|حدود)",
        r"^\s*(?:design|build|develop|architect)\s",
        r"\b(?:i|we)\s+(?:want|need|plan)\s+to\s+(?:build|design|develop|"
        r"create|make)\b",
        r"^\s*(?:define|list|identify|write)\s+(?:the\s+)?(?:[\w-]+\s+){0,4}"
        r"(?:requirements|scope|stakeholders|objectives|goals)\b"],
    2: [r"^\s*(?:ما|ماذا|ماهي|ماهو|لماذا|لم|كيف|هل|متي|اين|كم|اي)(?:\s|$)",
        r"(?:^|\s)(?:اشرح|عرف|وضح|فسر|اثبت|برهن|احسب|حل|ابحث|قارن|لخص|"
        r"اذكر)(?:\s|$)",
        r"^\s*(?:what|what's|why|how|when|where|which|who|whose|is|are|"
        r"does|do|can|could|should)\b",
        r"\b(?:explain|define|prove|derive|calculate|compute|compare|"
        r"research|summari[sz]e|describe)\b"],
    3: [r"(?:^|\s)(?:ال|ل|ب)?خطه(?:\s|$)", r"(?:^|\s)(?:ال)?مهام(?:\s|$)",
        r"جدولا?\s+(?:ال)?(?:تنفيذ|زمني|اعمال)",
        r"(?:^|\s)(?:نفذ|ال?تنفيذ|ا?ختبر|نختبر)(?:\s|$)",
        r"\b(?:plan|roadmap|schedule|timeline|milestones|tasks|work\s+"
        r"breakdown|implementation\s+steps)\b",
        r"^\s*(?:implement|execute|test)\b"],
}
STAGE_WEAK = {2: [r"[؟?]\s*$"], 1: [r"(?:^|\s)(?:ال)?مشروع|\bproject\b"]}


def stages_of(text):
    """The stages a request's form shows: strong signs first; the weak
    ones (a question mark, the word project) only when there is none."""
    t = norm(text or "").replace("ـ", "")
    t = re.sub(r"[«»\"'،,.:;!]", " ", t)
    found = sorted(n for n, pats in STAGE_STRONG.items()
                   if any(re.search(p, t) for p in pats))
    if not found:
        found = sorted(n for n, pats in STAGE_WEAK.items()
                       if any(re.search(p, t) for p in pats))
    return found


# -------------------------------------------------------------- the parts
def _canon(k, vocab):
    """A key as the registry knows it: itself, or a near form of it (one
    starts with the other; five letters or more, at most three apart)."""
    if k in vocab:
        return k
    best = None
    if len(k) >= 5:
        for v in vocab:
            if len(v) >= 5 and abs(len(v) - len(k)) <= 3 and \
                    (v.startswith(k) or k.startswith(v)):
                c = (abs(len(v) - len(k)), v)
                best = c if best is None or c < best else best
    return best[1] if best else k


def match(text, reg, idx):
    """Every phrase of the registry in the text, longest first (the words
    of a matched phrase are used up)."""
    ks = [_canon(k, idx["vocab"]) for k in keys(text)]
    gen = _generic()
    out, i = [], 0
    while i < len(ks):
        for n in range(min(idx["longest"], len(ks) - i), 0, -1):
            ph = tuple(ks[i:i + n])
            pids = idx["entries"].get(ph)
            if pids:
                base = sum(0.5 if k in gen else 1.0 for k in ph) \
                    if n > 1 else 1.0
                by_d = {}
                for p, strength in pids.items():
                    d = discipline_of(p)
                    by_d[d] = max(by_d.get(d, 0), strength)
                strong = sum(1 for v in by_d.values() if v >= 1.0) or \
                    len(by_d)
                out.append({"keys": ph, "parts": sorted(pids),
                            "weights": {d: base * v / strong
                                        for d, v in by_d.items()}})
                i += n
                break
        else:
            i += 1
    return out


def parts_of(text, reg=None, idx=None):
    """The disciplines (and a branch when one stands out) the text points
    to, best first: [{"id", "discipline", "score", "words"}]."""
    if reg is None:
        reg, idx = load_registry()
    disc, branch, why = {}, {}, {}
    for m in match(text, reg, idx):
        for d, w in m["weights"].items():
            disc[d] = disc.get(d, 0) + w
            why.setdefault(d, []).append(" ".join(m["keys"]))
        for p in m["parts"]:
            if "." in p:
                w = m["weights"][discipline_of(p)]
                branch[p] = branch.get(p, 0) + w
                if level_of(p) == 3:        # it speaks for its branch too
                    b = branch_of(p)
                    branch[b] = branch.get(b, 0) + w
    ranked = sorted(disc.items(), key=lambda x: (-x[1], x[0]))
    if not ranked or ranked[0][1] < MIN_SCORE:
        return []
    top = ranked[0][1]
    out = []
    for d, score in ranked:
        if score < MIN_SCORE or score < KEEP_RATIO * top or len(out) >= TOP:
            break
        pid = _stands_out(d, branch, 2) or d
        if pid != d:                    # a sub-branch, when one stands out
            pid = _stands_out(pid, branch, 3) or pid
        out.append({"id": pid, "discipline": d, "score": round(score, 2),
                    "words": sorted(set(why[d]))})
    return out


def _stands_out(up, branch, level):
    """The part under up, at this level, whose score stands out: at least
    MIN_SCORE and above the next one; or None."""
    mine = sorted(((s, p) for p, s in branch.items()
                   if level_of(p) == level and p.startswith(up + ".")),
                  reverse=True)
    if mine and mine[0][0] >= MIN_SCORE and \
            (len(mine) == 1 or mine[1][0] < mine[0][0]):
        return mine[0][1]
    return None


def links_of(pids, reg):
    """The registry's links that touch these parts (or their disciplines)."""
    near = set(pids) | {discipline_of(p) for p in pids} | \
        {branch_of(p) for p in pids}
    return [dict(ln) for ln in reg.get("links", [])
            if ln["from"] in near or ln["to"] in near][:8]


def name_of(pid, reg, arabic=True):
    p = reg["parts"].get(pid)
    if not p:
        return pid
    nm = p["ar"] if arabic else p["en"]
    if "." in pid:
        up = [reg["parts"][q] for q in (branch_of(pid), discipline_of(pid))
              if q != pid and q in reg["parts"]]
        nm += " (%s)" % ("، " if arabic else ", ").join(
            u["ar"] if arabic else u["en"] for u in up)
    return nm


# ----------------------------------------------------- the person's word
def _sci(root):
    return Path(root) / SCI_DIR


def _read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def corrections(root):
    return _read_json(_sci(root) / "corrections.json", []) if root else []


def _corrected(root, text):
    """A correction made for a request like this one (most words shared),
    or None."""
    mine = set(keys(text))
    if not mine:
        return None
    best = None
    for c in corrections(root):
        theirs = set(c.get("keys", []))
        if not theirs:
            continue
        share = len(mine & theirs) / len(mine | theirs)
        if share >= 0.6 and (best is None or share > best[0]):
            best = (share, c)
    return best[1] if best else None


# ----------------------------------------------------------- the envelope
# later modules add a second opinion here (weights): f(root, text, reg) ->
# a guess or None; it is shown beside the rules' place, never in its stead
SUGGEST = []


def locate(root, text, reg=None):
    """Where a request sits: its stages, parts and links, as a dict (the
    envelope, غلاف الطلب). The same text, registry and corrections give the
    same envelope; its id alone is new."""
    if reg is None:
        reg, idx = load_registry()
    else:
        idx = _index(reg)
    stages, stage_by = stages_of(text), "words"
    found, parts_by = parts_of(text, reg, idx), "words"
    fixed = _corrected(root, text)
    if fixed:
        if fixed.get("parts") is not None:
            found = [{"id": p, "discipline": discipline_of(p), "score": None,
                      "words": []} for p in fixed["parts"]
                     if p in reg["parts"]]
            parts_by = "person"
        if fixed.get("stage") is not None:
            stages, stage_by = sorted(fixed["stage"]), "person"
    for f in found:
        f["by"] = parts_by
        f["ar"] = name_of(f["id"], reg, True)
        f["en"] = name_of(f["id"], reg, False)
    primary = stages[0] if stages else None
    out = {"id": "r-" + secrets.token_hex(3),
            "stage": stages, "primary": primary,
            "stage_by": stage_by if stages else None,
            "next": [2, 3] if primary == 1 else [],
            "parts": found,
            "links": links_of([f["id"] for f in found], reg),
            "registry": reg.get("version"),
            "confirmed": bool(fixed)}
    for fn in SUGGEST:
        g = fn(root, text, reg)
        if g:
            out["model"] = g
    return out


def stage_style(loc, text=""):
    """The style that fits the request's stage, or None. Only for a request
    inside the registry: an answer outside it keeps the usual default."""
    if not loc or not loc.get("primary") or not loc.get("parts"):
        return None
    if loc["primary"] == 2 and RESEARCH_WORDS.search(norm(text or "")):
        return "research"
    return STAGE_STYLE.get(loc["primary"])


def line(loc, style=None, by=None, arabic=True, root=None):
    """The one line above an answer: where the request sits, and its
    style."""
    if not loc:
        return ""
    bits = []
    if loc.get("primary"):
        n = loc["primary"]
        word = "المرحلة" if arabic else "stage"
        bits.append("%s %s (%s)" % (word, "+".join(
            str(s) for s in loc["stage"]), STAGES[n][0 if arabic else 1]))
    else:
        bits.append("المرحلة غير محددة" if arabic else "stage not clear")
    if loc.get("parts"):
        bits.append(("، " if arabic else ", ").join(
            "%s %s" % (p["id"], p["ar" if arabic else "en"])
            for p in loc["parts"]))
    else:
        bits.append("خارج السجل" if arabic else "outside the registry")
    if style:
        styles = load_styles(root)
        nm = styles.get(style, {}).get("ar" if arabic else "en", style)
        how = {"person": ("باختيارك", "your choice"),
               "project": ("افتراضي المشروع", "the project's default"),
               "stage": ("حسب المرحلة", "for the stage"),
               "problem": ("لمسألة حسابية", "for a problem to compute"),
               "default": ("الافتراضي", "the default")}.get(by)
        bits.append(("القالب: %s" if arabic else "style: %s") % nm +
                    (" (%s)" % how[0 if arabic else 1] if how else ""))
    head = "المحل" if arabic else "Where"
    tail = "  [%s]" % loc["id"]
    return "%s: %s%s" % (head, " · ".join(bits), tail)


def inside(loc):
    """A request the engine works on: its form shows a stage and its words
    a part of the registry. A command such as "add a task ..." that only
    names a word of the registry is not one."""
    return bool(loc and loc.get("primary") and loc.get("parts"))


def prompt_line(loc):
    """For the model: where Tawjih placed the request (two lines at most)."""
    if not inside(loc):
        return ""
    s = ("stage %s (%s)" % ("+".join(str(x) for x in loc["stage"]),
                           STAGES[loc["primary"]][1])
         if loc.get("primary") else "stage not clear")
    p = "; ".join("%s %s" % (x["id"], x["en"]) for x in loc["parts"]) or \
        "outside the registry"
    return ("\nWhere Tawjih placed this request (a suggestion the person may "
            "correct): %s; parts: %s." % (s, p))


# ------------------------------------------------------------ the elements
# A request's elements (عناصر الطلب): the model lists them as JSON; Tawjih
# checks every field against these sets and the registry, numbers them,
# and marks them unverified: what the model writes is never evidence.
KINDS = {"concept": ("مفهوم", "Concept"),
         "fundamental": ("أساس", "Fundamental"),
         "requirement": ("متطلب", "Requirement"),
         "clause": ("بند", "Clause"),
         "rule": ("قاعدة", "Rule")}
NEEDS = {"mandatory": ("ضروري", "Mandatory"),
         "optional": ("غير ضروري", "Optional"),
         "alternative": ("بديل", "Alternative")}
EVIDENCE = {"unverified": ("غير موثق", "unverified")}
KIND_STAGE = {"requirement": 1, "clause": 1, "concept": 2, "fundamental": 2,
              "rule": 3}
MAX_ELEMENTS = 12
# what an answer at each stage has to name, else it is said to be missing
MUST = {1: ({"requirement"}, "mandatory",
            ("متطلبات ضرورية", "mandatory requirements")),
        2: ({"concept", "fundamental"}, None,
            ("المفاهيم والأسس", "concepts and fundamentals")),
        3: ({"clause", "rule"}, None,
            ("بنود التنفيذ وقواعده", "the work's items and rules"))}


def _label_key(value, table):
    v = norm(str(value or "")).strip()
    for k, (ar, en) in table.items():
        if v in (k, norm(ar), en.lower()):
            return k
    return None


def elements_schema():
    return {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"}, "text": {"type": "string"},
        "kind": {"type": "string", "enum": list(KINDS)},
        "need": {"type": "string", "enum": list(NEEDS)},
        "stage": {"type": "integer"}, "part": {"type": "string"},
        "requires": {"type": "array", "items": {"type": "string"}},
        "alternative_to": {"type": "string"}}}}


def elements_guide(loc):
    """For the model, when the request is inside the registry."""
    if not inside(loc):
        return ""
    near = [p["id"] for p in loc["parts"]]
    near += [x for ln in loc.get("links", []) for x in (ln["from"], ln["to"])
             if x not in near]
    return ('\nAlso list the request\'s elements in "elements" (at most %d), '
            'each {"id": "E1", "text": "...", "kind": %s, "need": %s, '
            '"stage": 1|2|3, "part": a number such as %s or "", '
            '"requires": ["E2"], "alternative_to": "E3" when need is '
            'alternative}. Tawjih checks them and marks them unverified; '
            'do not present them as proven.' % (
                MAX_ELEMENTS, "|".join(KINDS), "|".join(NEEDS),
                ", ".join(near[:6])))


def check_elements(raw, loc=None, reg=None):
    """The model's elements, checked: (elements, notes). Unknown kinds,
    needs, parts and links are left out with a note; ids become E1, E2 ..."""
    if reg is None:
        reg, _ = load_registry()
    notes = []
    if raw in (None, "", []):
        return [], notes
    if not isinstance(raw, list):
        return [], ["elements: not a list"]
    items, seen = [], set()
    for x in raw:
        if not isinstance(x, dict):
            continue
        text = " ".join(str(x.get("text") or "").split())[:200]
        if not text or text in seen:
            continue
        seen.add(text)
        items.append(x)
    if len(items) > MAX_ELEMENTS:
        notes.append("elements: %d given, the first %d kept" % (
            len(items), MAX_ELEMENTS))
        items = items[:MAX_ELEMENTS]
    new_id = {}
    for i, x in enumerate(items, 1):
        if x.get("id") is not None:
            new_id.setdefault(str(x["id"]).strip(), "E%d" % i)
    out = []
    primary = (loc or {}).get("primary")
    for i, x in enumerate(items, 1):
        eid = "E%d" % i
        kind = _label_key(x.get("kind"), KINDS)
        if x.get("kind") and not kind:
            notes.append("%s: the kind %r is not one of %s" % (
                eid, x.get("kind"), ", ".join(KINDS)))
        need = _label_key(x.get("need"), NEEDS)
        if x.get("need") and not need:
            notes.append("%s: the need %r is not one of %s" % (
                eid, x.get("need"), ", ".join(NEEDS)))
        try:
            stage = int(x.get("stage"))
        except (TypeError, ValueError):
            stage = None
        if stage not in STAGES:
            stage = KIND_STAGE.get(kind) or primary
        part = str(x.get("part") or "").strip() or None
        if part and part not in reg["parts"]:
            notes.append("%s: no part %s in the registry" % (eid, part))
            part = None
        reqs = []
        for r in x.get("requires") or []:
            m = new_id.get(str(r).strip())
            if m and m != eid:
                reqs.append(m)
            else:
                notes.append("%s: requires %s, which is not an element" %
                             (eid, r))
        alt = None
        if x.get("alternative_to"):
            alt = new_id.get(str(x["alternative_to"]).strip())
            if not alt or alt == eid:
                notes.append("%s: an alternative to %s, which is not an "
                             "element" % (eid, x["alternative_to"]))
                alt = None
            elif need is None:
                need = "alternative"
        if need == "alternative" and alt is None:
            notes.append("%s: an alternative, but to what is not said" % eid)
        out.append({"id": eid, "text": mask_secrets(" ".join(
            str(x.get("text")).split())[:200]), "kind": kind, "need": need,
            "stage": stage, "part": part, "requires": reqs,
            "alternative_to": alt, "evidence": "unverified"})
    return out, notes


def missing(elements, loc, covered=()):
    """What the request's stage needs that the elements do not name (kinds
    in covered are already given, such as by a concept card)."""
    if not loc or not loc.get("parts") or not loc.get("primary"):
        return []
    out = []
    for n in loc["stage"]:
        kinds, need, label = MUST[n]
        if need is None and kinds & set(covered):
            continue
        if not any(e["kind"] in kinds and (need is None or e["need"] == need)
                   for e in elements):
            out.append(label)
    return out


def elements_block(elements, gaps=(), notes=(), arabic=True, fmt="text"):
    """The elements as a table, then what is missing; for an answer."""
    if fmt == "json" or not (elements or gaps):
        return ""
    i = 0 if arabic else 1
    head = (["المعرف", "العنصر", "النوع", "الإلزام", "المرحلة", "الجزء",
             "الدليل", "الارتباط"] if arabic else
            ["ID", "Element", "Kind", "Need", "Stage", "Part", "Evidence",
             "Links"])
    rows = [head]
    for e in elements:
        links = ["%s %s" % ("يتطلب" if arabic else "requires", r)
                 for r in e["requires"]]
        if e["alternative_to"]:
            links.append("%s %s" % ("بديل عن" if arabic else "instead of",
                                    e["alternative_to"]))
        rows.append([e["id"], e["text"],
                     KINDS[e["kind"]][i] if e["kind"] else "?",
                     NEEDS[e["need"]][i] if e["need"] else "?",
                     str(e["stage"] or "?"),
                     e["part"] or "-", EVIDENCE[e["evidence"]][i],
                     "، ".join(links) if arabic else ", ".join(links)])
    md = fmt == "md"
    parts = []
    if elements:
        title = "عناصر الطلب" if arabic else "The request's elements"
        parts.append(("## %s\n%s" if md else "%s\n%s") % (
            title, _table(rows, md)))
    if gaps:
        parts.append("%s %s" % ("لم يُغطَّ:" if arabic else "Not covered:",
                                ("، " if arabic else ", ").join(
                                    g[i] for g in gaps)))
    if notes:
        parts.append("%s %s" % ("فحص توجيه:" if arabic else "Tawjih's check:",
                                "; ".join(notes)))
    return "\n\n".join(parts)


# ------------------------------------------------------------ the record
def record(root, loc, text, style=None, by=None, saved=None,
           elements=None, gaps=None):
    """Keep the envelope in sci/requests.jsonl (the text masked and cut),
    with the request's checked elements and what they left out."""
    d = _sci(root)
    d.mkdir(parents=True, exist_ok=True)
    rec = dict(loc, text=mask_secrets(" ".join((text or "").split()))[:300],
               style=style, style_by=by, saved=saved,
               at=time.strftime("%Y-%m-%d %H:%M:%S"))
    if elements is not None:
        rec["elements"], rec["missing"] = elements, gaps or []
    with open(d / "requests.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def attach_saved(root, rid, nid):
    """Note on a request's record the saved answer that came of it."""
    recs = records(root)
    hit = False
    for r in recs:
        if r.get("id") == rid:
            r["saved"] = nid
            hit = True
    if hit:
        (_sci(root) / "requests.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs),
            encoding="utf-8")
    return hit


def records(root):
    f = _sci(root) / "requests.jsonl"
    out = []
    if f.is_file():
        for ln in f.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def fix(root, rid, parts=None, stage=None, reg=None):
    """The person's correction of a request's place: kept for that request
    and counted for requests like it."""
    if reg is None:
        reg, _ = load_registry()
    recs = records(root)
    rec = next((r for r in recs if r.get("id") == rid), None)
    if rec is None:
        die("no request %s (tawjih sci parts, or sci/requests.jsonl)" % rid)
    if parts is not None:
        bad = [p for p in parts if p not in reg["parts"]]
        if bad:
            die("not in the registry: %s (tawjih sci registry)" %
                ", ".join(bad))
    if stage is not None and any(s not in STAGES for s in stage):
        die("a stage is 1, 2 or 3")
    if parts is None and stage is None:
        die("sci fix RID --part ID ... and/or --stage N ...")
    if parts is not None:
        rec["parts"] = [{"id": p, "discipline": discipline_of(p),
                         "score": None, "words": [], "by": "person",
                         "ar": name_of(p, reg, True),
                         "en": name_of(p, reg, False)} for p in parts]
        rec["links"] = links_of(parts, reg)
    if stage is not None:
        rec["stage"] = sorted(set(stage))
        rec["primary"] = rec["stage"][0]
        rec["stage_by"] = "person"
        rec["next"] = [2, 3] if rec["primary"] == 1 else []
    rec["confirmed"] = True
    (_sci(root) / "requests.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs),
        encoding="utf-8")
    cs = [c for c in corrections(root) if c.get("rid") != rid]
    cs.append({"rid": rid, "keys": sorted(set(keys(rec.get("text", "")))),
               "parts": [p["id"] for p in rec["parts"]] if parts is not None
               else None,
               "stage": rec["stage"] if stage is not None else None,
               "by": who(), "at": time.strftime("%Y-%m-%d %H:%M:%S")})
    (_sci(root) / "corrections.json").write_text(
        json.dumps(cs, ensure_ascii=False, indent=1), encoding="utf-8")
    if rec.get("saved"):
        h = Path(root) / "saved" / rec["saved"] / "head.json"
        head = _read_json(h, None)
        if head is not None:
            head["location"] = {k: rec[k] for k in (
                "id", "stage", "primary", "stage_by", "next", "parts",
                "links", "registry", "confirmed")}
            h.write_text(json.dumps(head, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    return rec


def of_part(root, pid, linked=False, reg=None):
    """The requests and saved answers placed in a part (or in its
    discipline's branches, and with --linked in the parts linked to it)."""
    if reg is None:
        reg, _ = load_registry()
    want = {pid} | {p for p in reg["parts"] if p.startswith(pid + ".")}
    if linked:                          # one step, from the part itself
        base = set(want)
        for ln in reg.get("links", []):
            if ln["from"] in base:
                want.add(ln["to"])
            if ln["to"] in base:
                want.add(ln["from"])

    def hit(loc):
        return any(p["id"] in want or p.get("discipline") in want
                   for p in (loc or {}).get("parts", []))
    out = [dict(r, kind="request") for r in records(root) if hit(r)]
    seen = {r.get("saved") for r in out if r.get("saved")}
    d = Path(root) / "saved"
    for f in sorted(d.glob("*/head.json")) if d.is_dir() else []:
        h = _read_json(f, None)
        if h and h.get("id") not in seen and hit(h.get("location")):
            out.append({"kind": "saved", "saved": h["id"], "at": h.get("at"),
                        "style": h.get("style"), "text": h.get("topic"),
                        "id": (h.get("location") or {}).get("id")})
    return out


# ------------------------------------------------------------------ CLI
def _show_part(reg, pid, arabic):
    p = reg["parts"][pid]
    print("%s  %s / %s" % (pid, p["ar"], p["en"]))
    for b in sorted(x for x in reg["parts"]
                    if x.startswith(pid + ".")
                    and level_of(x) == level_of(pid) + 1):
        n = len(rules_of(b))
        print("  %s  %s / %s%s" % (b, reg["parts"][b]["ar"],
                                   reg["parts"][b]["en"],
                                   "  (%d rules)" % n if n else ""))
    for ln in links_of([pid], reg):
        print("  link: %s %s %s" % (ln["from"], ln["type"], ln["to"]))


def cmd_sci(a):
    act = a.action
    reg, _ = load_registry()
    if act == "registry":
        if a.check:
            probs = check_registry(reg) + check_rules(reg)
            g = graph_audit()
            if a.json:
                print(json.dumps({"problems": probs, "graph": g},
                                 ensure_ascii=False, indent=1))
                return 1 if probs else 0
            for p in probs:
                print("problem: %s" % p)
            for x, d in g["dangling"].items():
                print("see_also %s (in %s): not a rule here%s" % (
                    x, ", ".join(d["named_by"]), "; nearest: %s" %
                    d["nearest"] if d["nearest"] else ""))
            print("graph: %d links; %d of %d rules with no link; %d "
                  "see_also names not a rule (--json lists them)" % (
                      g["links"], len(g["orphans"]), g["rules"],
                      len(g["dangling"])))
            print("registry %s: %d sections, %d disciplines, %d branches, "
                  "%d sub-branches, %d links, %d rules; %s" % (
                      reg.get("version"), len(reg["sections"]),
                      sum(1 for p in reg["parts"] if level_of(p) == 1),
                      sum(1 for p in reg["parts"] if level_of(p) == 2),
                      sum(1 for p in reg["parts"] if level_of(p) == 3),
                      len(reg.get("links", [])),
                      sum(len(v) for v in load_rules()["rules"].values()),
                      "%d problems" % len(probs) if probs else "sound"))
            return 1 if probs else 0
        if a.words:
            pid = a.words[0]
            if pid not in reg["parts"]:
                die("no part %s in the registry" % pid)
            if a.json:
                print(json.dumps(dict(reg["parts"][pid], id=pid,
                                      links=links_of([pid], reg)),
                                 ensure_ascii=False, indent=1))
            else:
                _show_part(reg, pid, True)
            return 0
        if a.json:
            print(json.dumps(reg, ensure_ascii=False, indent=1))
            return 0
        for s in reg["sections"]:
            print("%s  %s / %s" % (s["id"], s["ar"], s["en"]))
            for d in s["disciplines"]:
                n = sum(1 for p in reg["parts"] if discipline_of(p) == d
                        and level_of(p) == 2)
                print("  %s  %s / %s  (%d)" % (d, reg["parts"][d]["ar"],
                                               reg["parts"][d]["en"], n))
        return 0
    if act == "rules":
        if not a.words or a.words[0] not in reg["parts"]:
            die("sci rules PART (a number from the registry, such as "
                "01.01.02)")
        got = rules_of(a.words[0])
        if not got:                 # its rule sits in a shared part
            for q in shared(a.words[0], reg):
                if rules_of(q) and not a.json:
                    print("%s has no rule of its own; shared with %s:" % (
                        a.words[0], q))
                got += rules_of(q)
        if a.json:
            print(json.dumps([dict(r, part=k) for k, r in got],
                             ensure_ascii=False, indent=1))
            return 0
        if not got:
            print("no rules under %s" % a.words[0])
            return 0
        last, idx = None, rule_index()
        for k, r in got:
            if k != last:
                print("%s  %s / %s" % (k, reg["parts"][k]["ar"],
                                       reg["parts"][k]["en"]))
                last = k
            print("  %s  %s / %s" % (r["id"], r.get("ar", ""),
                                     r.get("en", "")))
            print("      %s" % r.get("formula", ""))
            for c in r.get("conditions", []):
                print("      - %s" % c)
            if r.get("uses"):
                print("      %s: %s" % ("استعمالات", "، ".join(r["uses"])))
            for _, m in refs_of(r):
                at = idx.get(m)
                print("      uses %s%s" % (m, " (%s %s)" % (
                    at[0], at[1].get("ar", "")) if at else " (unknown)"))
            for k2, r2 in used_by(r["id"]):
                print("      used in %s (%s %s)" % (r2["id"], k2,
                                                     r2.get("ar", "")))
        print("(%d rules; as the person gave them, unverified)" % len(got))
        return 0
    if act == "locate":
        text = " ".join(a.words)
        if not text:
            die("sci locate \"TEXT\"")
        root = _root(a)
        loc = locate(root, text, reg)
        st = stage_style(loc, text)
        if a.json:
            print(json.dumps(dict(loc, style_for_stage=st),
                             ensure_ascii=False, indent=1))
        else:
            ar = is_arabic(text)
            print(line(loc, st, "stage" if st else None, ar, root))
            g = loc.get("model")
            if g:
                print("  %s: %s · %s" % (
                    "اقتراح الأوزان" if ar else "the weights suggest",
                    g["stage"] or "-",
                    ", ".join(p["id"] for p in g["parts"]) or "-"))
            for ln in loc["links"]:
                print("  %s %s %s" % (ln["from"], ln["type"], ln["to"]))
        return 0
    root = _root(a, need=True)
    if act == "parts":
        if not a.words:
            die("sci parts ID")
        pid = a.words[0]
        if pid not in reg["parts"]:
            die("no part %s in the registry" % pid)
        items = of_part(root, pid, a.linked, reg)
        for r in items:
            print("%s  %s  %-10s %s%s" % (
                r.get("id") or "-", (r.get("at") or "")[:16],
                r.get("style") or "", r.get("text") or "",
                "  [saved %s]" % r["saved"] if r.get("saved") else ""))
        if not items:
            print("nothing placed in %s yet / لا شيء في هذا الجزء بعد" % pid)
        return 0
    if act == "fix":
        if not a.words:
            die("sci fix RID --part ID ... --stage N ...")
        import os
        if os.environ.get("TAWJIH_ASSISTANT"):
            die("correcting a request's place is the person's")
        rec = fix(root, a.words[0], a.part, a.stage, reg)
        print(line(rec, rec.get("style"), rec.get("style_by"),
                   is_arabic(rec.get("text", "")), root))
        return 0
    die("sci: locate, parts, fix, registry")


def _root(a, need=False):
    if need:
        return Store(a.project).root
    import contextlib
    import io
    try:                                # locate works outside a project too
        with contextlib.redirect_stderr(io.StringIO()):
            return Store(a.project).root
    except SystemExit:
        return None


def add_sci_parser(sub):
    s = sub.add_parser("sci", aliases=["علوم"],
                       help="where a request sits: its stage (framing, "
                       "grounding, doing), the registry's disciplines and "
                       "branches, their links; correct it; the registry")
    s.add_argument("action", nargs="?", default="registry",
                   choices=["locate", "parts", "fix", "registry", "rules"])
    s.add_argument("words", nargs="*", metavar="TEXT|ID")
    s.add_argument("--json", action="store_true", help="as JSON")
    s.add_argument("--linked", action="store_true",
                   help="parts: also the parts linked to it")
    s.add_argument("--part", nargs="+", metavar="ID",
                   help="fix: the right parts (numbers from the registry)")
    s.add_argument("--stage", nargs="+", type=int, metavar="N",
                   help="fix: the right stages (1, 2, 3)")
    s.add_argument("--check", action="store_true",
                   help="registry: check it, and read its rules' links "
                   "(rules with none, see_also names not a rule)")
    s.set_defaults(fn=cmd_sci)


__all__ = ["add_sci_parser", "cmd_sci"]
