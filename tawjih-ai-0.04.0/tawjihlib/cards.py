"""Concept cards (بطاقات المفاهيم): the knowledge engine's own record of a
concept, in Arabic and English, with every claim carrying its evidence.

A card has six fields it cannot lack: its id, its domain and discipline
(from the registry part it sits in), its parent concept (or none), its
definition, and its version. The rest is optional and grows: laws (with
an equation when there is one), assumptions, limitations, alternatives,
applications, references, prerequisites (other cards) and worked cases.

Each claim has an evidence level, and the levels are raised only by the
rules in this module, never by a model:

  unverified   the default; anything a model wrote
  estimate     a person's estimate
  hypothesis   a person's hypothesis
  computed     every worked case of a law agrees with its equation (Tawjih
               checks it with the safe evaluator, no code is run); a case
               that disagrees takes it back down
  empirical    a measurement, with its source, recorded by a person
  proven       a reference, with its source, confirmed by a person

A worked case gives inputs and what must come out: a number (with a
tolerance), or that the case must break a limitation ("violates"), so a
case built to fail is checked as such.

    tawjih card new "قانون أوم" --en "Ohm's law" --part 06.01 --def "..."
    tawjih card add ID law "V = I R" --equation "V = I*R"
    tawjih card add ID limitation "T_surface <= 130"
    tawjih card add ID prerequisite OTHER_ID
    tawjih card case ID --law L1 --inputs I=2,R=5 --expect 10
    tawjih card check ID          the cases, and the levels they earn
    tawjih card evidence ID L1 empirical --source "lab notebook p. 12"
    tawjih card gaps ID           what the card lacks
    tawjih card order ID          what to understand first (prerequisites)
    tawjih card from RID E2       a card from a request's element
    tawjih card draft --book B | --file 1.2 | --doc PATH | --saved ID |
                      --text "..." [--ai --window 2400 --overlap 300]
                                  drafts of cards from any text, staged
    tawjih card drafts · card accept D1a2b [--part 06.01] [--into ID]
    tawjih card reject D1a2b
    tawjih dataset --source cards -o data.jsonl [--min-level computed]
                                  training pairs from checked claims only
    tawjih card show ID · tawjih card list [--part 06]

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
import os
import re
import time
import uuid
from pathlib import Path

from .core import Store, die, who
from .plus import mask_secrets
from .styles import _table, is_arabic
from .study import (
    evaluate, extract_laws, laws_by_model, load_source, names_in, norm,
    to_python,
)
from .evaluate import DATASET_SOURCES
from .sci import discipline_of, keys, load_registry, locate, records

CARDS_DIR = Path("sci") / "cards"
LEVELS = ["unverified", "estimate", "hypothesis", "computed", "empirical",
          "proven"]
LEVEL_NAMES = {"unverified": ("غير موثق", "unverified"),
               "estimate": ("تقدير", "estimate"),
               "hypothesis": ("فرضية", "hypothesis"),
               "computed": ("محسوب", "computed"),
               "empirical": ("تجريبي", "empirical"),
               "proven": ("مثبت", "proven")}
FIELDS = {"law": ("L", "القوانين", "Laws"),
          "assumption": ("A", "الافتراضات", "Assumptions"),
          "limitation": ("M", "الحدود والقيود", "Limitations"),
          "alternative": ("T", "البدائل", "Alternatives"),
          "application": ("P", "التطبيقات", "Applications"),
          "reference": ("R", "المراجع", "References")}
FIELD_WORDS = {"قانون": "law", "افتراض": "assumption", "قيد": "limitation",
               "حد": "limitation", "بديل": "alternative",
               "تطبيق": "application", "مرجع": "reference",
               "متطلب": "prerequisite", "متطلب_سابق": "prerequisite"}
COMPARE = re.compile(r"^(.*?)(<=|>=|==|!=|<|>|≤|≥)(.*)$")


# ---------------------------------------------------------------- storage
def _dir(root):
    return Path(root) / CARDS_DIR


def _path(root, cid):
    return _dir(root) / ("%s.json" % cid)


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def all_cards(root):
    d = _dir(root)
    out = []
    for f in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except ValueError:
            continue
    return out


def load(root, ref):
    """A card by its id (or the start of it) or its exact name."""
    ref = (ref or "").strip()
    hits = [c for c in all_cards(root) if c["id"].startswith(ref.lower())
            or ref in (c["name"].get("ar"), c["name"].get("en"))]
    if len(hits) != 1:
        die("no single card %s (tawjih card list)" % ref)
    return hits[0]


def save(root, card, what):
    card["version"] += 1
    card["history"].append({"version": card["version"], "at": _now(),
                            "by": who(), "what": what})
    _dir(root).mkdir(parents=True, exist_ok=True)
    _path(root, card["id"]).write_text(
        json.dumps(card, ensure_ascii=False, indent=1), encoding="utf-8")
    return card


def _new_id(root):
    st = Store(str(root))
    while True:
        cid = uuid.uuid4().hex[:6]
        if not st.id_taken(cid) and not _path(root, cid).exists():
            return cid


def _person():
    if os.environ.get("TAWJIH_ASSISTANT"):
        die("concept cards are changed by a person; the assistant reads them")


def _clean(text, n=400):
    return mask_secrets(" ".join(str(text or "").split()))[:n]


# ------------------------------------------------------------- the card
def new(root, name, part, name_en=None, parent=None, definition=None,
        definition_en=None, source=None, reg=None):
    if reg is None:
        reg, _ = load_registry()
    if part not in reg["parts"]:
        die("a card sits in a part of the registry; no part %s "
            "(tawjih sci registry)" % part)
    if not (definition or definition_en):
        die("a card needs its definition (--def or --def-en)")
    if parent:
        parent = load(root, parent)["id"]
    disc = discipline_of(part)
    card = {"id": _new_id(root),
            "name": {"ar": _clean(name, 120), "en": _clean(name_en, 120)},
            "part": part, "discipline": disc,
            "section": next(s["id"] for s in reg["sections"]
                            if disc in s["disciplines"]),
            "parent": parent,
            "definition": {"ar": _clean(definition), "en":
                           _clean(definition_en), "evidence": "unverified",
                           "source": _clean(source, 300) or None},
            "laws": [], "assumptions": [], "limitations": [],
            "alternatives": [], "applications": [], "references": [],
            "prerequisites": [], "cases": [], "version": 0, "history": []}
    return save(root, card, "made")


def _plural(field):
    return field + "s"


def add(root, card, field, text, source=None, equation=None):
    field = FIELD_WORDS.get(field, field)
    if field == "prerequisite":
        other = load(root, text)
        if other["id"] == card["id"]:
            die("a card is not its own prerequisite")
        if other["id"] in card["prerequisites"]:
            die("%s is already a prerequisite" % other["id"])
        card["prerequisites"].append(other["id"])
        if _cycle(root, card):
            card["prerequisites"].remove(other["id"])
            die("that would make the prerequisites go round")
        return save(root, card, "prerequisite %s" % other["id"])
    if field not in FIELDS:
        die("a field is one of %s, prerequisite" % ", ".join(FIELDS))
    text = _clean(text)
    if not text:
        die("%s needs a text" % field)
    items = card[_plural(field)]
    item = {"id": "%s%d" % (FIELDS[field][0], len(items) + 1), "text": text,
            "evidence": "unverified", "source": _clean(source, 300) or None,
            "by": who(), "at": _now()}
    if field == "law":
        eq = equation or text
        if "=" in eq:
            left, right = eq.split("=", 1)
            try:
                lp, rp = to_python(left), to_python(right)
            except ValueError as e:
                if equation:
                    die("the equation: %s" % e)
                lp = None
            if lp and re.fullmatch(r"\w+", lp):
                item["equation"] = {"left": lp, "python": rp,
                                    "text": eq.strip()}
            elif equation:
                die("an equation is NAME = EXPRESSION")
    if field == "limitation":
        cond = _condition(text)
        if cond:
            item["condition"] = cond
    items.append(item)
    return save(root, card, "%s %s" % (field, item["id"]))


def _condition(text):
    """A limitation that can be checked: (left, op, right) in Python, or
    None (then it stays words)."""
    m = COMPARE.match(text.replace("≤", "<=").replace("≥", ">="))
    if not m:
        return None
    try:
        return [to_python(m.group(1)), m.group(2), to_python(m.group(3))]
    except ValueError:
        return None


def _cycle(root, card):
    cards = {c["id"]: c for c in all_cards(root)}
    cards[card["id"]] = card
    state = {}

    def visit(n):
        state[n] = 1
        for m in cards.get(n, {}).get("prerequisites", []):
            if state.get(m) == 1 or (not state.get(m) and visit(m)):
                return True
        state[n] = 2
        return False
    return visit(card["id"])


# ----------------------------------------------------------- worked cases
def _inputs(text):
    out = {}
    for pair in re.split(r"[,،;\s]+", (text or "").strip()):
        if not pair:
            continue
        if "=" not in pair:
            die("--inputs NAME=NUMBER,NAME=NUMBER")
        k, v = pair.split("=", 1)
        try:
            out[k.strip()] = float(v)
        except ValueError:
            die("%s is not a number" % v)
    return out


def add_case(root, card, law, inputs, expect, tol=None, note=None):
    item = next((x for x in card["laws"] if x["id"] == law), None)
    if item is None:
        die("no law %s on %s" % (law, card["id"]))
    if "equation" not in item:
        die("%s has no equation to work a case with" % law)
    vals = _inputs(inputs)
    need = set(names_in(item["equation"]["python"]))
    if not need <= set(vals):
        die("the case needs %s" % ", ".join(sorted(need - set(vals))))
    if expect != "violates":
        try:
            expect = float(expect)
        except (TypeError, ValueError):
            die("--expect is a number, or violates (the case must break a "
                "limitation)")
    case = {"id": "C%d" % (len(card["cases"]) + 1), "law": law,
            "inputs": vals, "expect": expect, "tol": tol,
            "note": _clean(note, 200) or None, "result": None}
    card["cases"].append(case)
    return save(root, card, "case %s for %s" % (case["id"], law))


def _limits_broken(card, env):
    broken = []
    for m in card["limitations"]:
        c = m.get("condition")
        if not c or not set(names_in(c[0]) + names_in(c[2])) <= set(env):
            continue
        a, b = evaluate(c[0], env), evaluate(c[2], env)
        ok = {"<=": a <= b, ">=": a >= b, "<": a < b, ">": a > b,
              "==": abs(a - b) < 1e-9, "!=": abs(a - b) >= 1e-9}[c[1]]
        if not ok:
            broken.append(m["id"])
    return broken


def work(card, case, arabic=False):
    """One case: (passed, what happened), in English or Arabic."""
    law = next(x for x in card["laws"] if x["id"] == case["law"])
    eq = law["equation"]
    env = dict(case["inputs"])
    say = (lambda ar, en: ar) if arabic else (lambda ar, en: en)
    try:
        value = evaluate(eq["python"], env)
    except (KeyError, ValueError, ZeroDivisionError, OverflowError) as e:
        return False, say("لا تُحل: %s", "cannot work it: %s") % e
    env[eq["left"]] = value
    broken = _limits_broken(card, env)
    v = "%s = %g" % (eq["left"], value)
    if case["expect"] == "violates":
        if broken:
            return True, say("%s يخرق %s، كما هو متوقع",
                             "%s breaks %s, as expected") % (
                v, ", ".join(broken))
        return False, say("%s لا يخرق قيداً، وكان يجب",
                          "%s breaks no limitation; it was to") % v
    tol = case.get("tol")
    tol = float(tol) if tol is not None else 1e-6 * max(1.0, abs(
        case["expect"]))
    if broken:
        return False, say("%s يخرق %s", "%s breaks %s") % (
            v, ", ".join(broken))
    if abs(value - case["expect"]) <= tol:
        return True, say("%s، كما هو متوقع", "%s, as expected") % v
    return False, say("%s، لا %g", "%s, not %g") % (v, case["expect"])


def check(root, card):
    """Work every case; a law whose cases all pass is computed (unless it
    is already higher); a law with a failing case loses computed."""
    out = []
    for case in card["cases"]:
        ok, what = work(card, case)
        case["result"] = {"passed": ok, "what": what, "at": _now()}
        out.append((case["id"], case["law"], ok, what))
    for law in card["laws"]:
        mine = [c for c in card["cases"] if c["law"] == law["id"]]
        if not mine:
            continue
        if all(c["result"]["passed"] for c in mine):
            if LEVELS.index(law["evidence"]) < LEVELS.index("computed"):
                law["evidence"] = "computed"
                law["source"] = law.get("source") or \
                    "its %d worked case(s)" % len(mine)
        elif law["evidence"] == "computed":
            law["evidence"] = "unverified"
    save(root, card, "checked %d case(s)" % len(out))
    return out


# --------------------------------------------------------------- evidence
def set_evidence(root, card, item_id, level, source=None):
    """A person's label: estimate or hypothesis freely; empirical and
    proven only with a source; computed only by check."""
    if level not in LEVELS:
        die("a level is one of %s" % ", ".join(LEVELS))
    if level == "computed":
        die("computed is given by `card check`, from the worked cases")
    if level in ("empirical", "proven") and not source:
        die("%s needs --source: %s" % (level, "the measurement" if
                                         level == "empirical" else
                                         "the reference"))
    if item_id in ("D", "definition", "التعريف"):
        item = card["definition"]
    else:
        item = next((x for f in FIELDS for x in card[_plural(f)]
                     if x["id"] == item_id), None)
        if item is None:
            die("no item %s on %s" % (item_id, card["id"]))
    item["evidence"] = level
    if source:
        item["source"] = _clean(source, 300)
    item["level_by"] = who()
    return save(root, card, "%s %s" % (item_id, level))


# ----------------------------------------------------- gaps and the order
def gaps(root, card, reg=None):
    """What the card lacks: (Arabic, English) pairs."""
    if reg is None:
        reg, _ = load_registry()
    out = []
    d = card["definition"]
    if not (d.get("ar") and d.get("en")):
        out.append(("التعريف بإحدى اللغتين فقط",
                    "the definition in one language only"))
    if not card["laws"]:
        out.append(("لا قوانين", "no laws"))
    for law in card["laws"]:
        if "equation" not in law:
            out.append(("%s بلا معادلة" % law["id"],
                        "%s has no equation" % law["id"]))
        elif not any(c["law"] == law["id"] for c in card["cases"]):
            out.append(("%s بلا حالة محلولة" % law["id"],
                        "%s has no worked case" % law["id"]))
    if not card["assumptions"]:
        out.append(("لا افتراضات", "no assumptions"))
    if not card["limitations"]:
        out.append(("لا حدود", "no limitations"))
    items = [card["definition"]] + [x for f in FIELDS
                                    for x in card[_plural(f)]]
    bare = [x.get("id", "D") for x in items if not x.get("source")]
    if bare:
        out.append(("بلا مصدر: %s" % "، ".join(bare),
                    "no source: %s" % ", ".join(bare)))
    if not card["references"]:
        out.append(("لا مراجع", "no references"))
    known = {c["id"] for c in all_cards(root)}
    for p in card["prerequisites"]:
        if p not in known:
            out.append(("المتطلب %s ليس بطاقة" % p,
                        "the prerequisite %s is not a card" % p))
    return out


def order(root, card):
    """The cards to understand before this one, deepest first."""
    cards = {c["id"]: c for c in all_cards(root)}
    out, seen = [], set()

    def visit(cid):
        for p in cards.get(cid, {}).get("prerequisites", []):
            if p not in seen:
                seen.add(p)
                visit(p)
                out.append(p)
    visit(card["id"])
    return [cards[c] for c in out if c in cards]


# ---------------------------------------------------- from a request
def from_element(root, rid, eid, reg=None):
    rec = next((r for r in records(root) if r.get("id") == rid), None)
    if rec is None:
        die("no request %s" % rid)
    e = next((x for x in rec.get("elements") or [] if x["id"] == eid), None)
    if e is None:
        die("no element %s in %s" % (eid, rid))
    part = e.get("part") or (rec["parts"][0]["id"] if rec.get("parts")
                             else None)
    if not part:
        die("the element sits in no part; make the card with card new "
            "--part")
    ar = is_arabic(e["text"])
    return new(root, e["text"], part, None if ar else e["text"],
               definition=e["text"] if ar else None,
               definition_en=None if ar else e["text"], reg=reg)


# ------------------------------------------- the style's parts from a card
# Which of a style's parts a card writes, and from which of its fields
# (the person's template keeps its shape; the card fills what it can).
FILL = {
    "structured": {"summary": ["definition"],
                   "details": ["laws", "assumptions", "limitations"],
                   "open": ["gaps"]},
    "note": {"points": ["definition", "laws", "limitations"]},
    "prose": {"body": ["definition", "laws"]},
    "research": {"title": ["name"],
                 "introduction": ["definition", "prerequisites"],
                 "findings": ["laws"],
                 "discussion": ["assumptions", "limitations"]},
    "report": {"summary": ["definition"], "findings": ["laws"]},
    "steps": {"check": ["limitations"]},
    "table": {"table": ["laws", "assumptions", "limitations"]},
    "lesson": {"idea": ["definition"], "explanation": ["laws"],
               "example": ["cases"],
               "summary": ["assumptions", "limitations"]},
    "worksheet": {"title": ["name"], "objectives": ["laws"],
                  "practice": ["cases"], "checklist": ["limitations"]},
    "brief": {"answer": ["definition"]},
}
FIELD_TITLES = {"laws": ("قانون", "law"), "assumptions": ("افتراض",
                                                         "assumption"),
                "limitations": ("قيد", "limitation")}


def _lines(root, card, field, arabic):
    """A card field as lines, each with its evidence level."""
    i = 0 if arabic else 1
    lv = LEVEL_NAMES
    if field == "name":
        return [card["name"]["ar" if arabic else "en"] or card["name"]["ar"]]
    if field == "definition":
        d = card["definition"]
        text = d["ar"] if arabic and d["ar"] else (d["en"] or d["ar"])
        return ["%s (%s)" % (text, lv[d["evidence"]][i])] if text else []
    if field in ("laws", "assumptions", "limitations"):
        return ["%s (%s)" % (x["text"], lv[x["evidence"]][i])
                for x in card[field]]
    if field == "cases":
        out = []
        for c in card["cases"]:
            if not c.get("result"):         # only cases card check worked
                continue
            ok, what = work(card, c, arabic)
            out.append("%s %s: %s — %s" % ("✓" if ok else "✗", c["id"],
                                           ", ".join("%s=%g" % kv for kv in
                                                     c["inputs"].items()),
                                           what))
        return out
    if field == "prerequisites":
        names = [p["name"]["ar" if arabic else "en"] or p["name"]["ar"]
                 for p in order(root, card)]
        return ["%s %s" % ("يُفهم قبله:" if arabic else "first:",
                           ("، " if arabic else ", ").join(names))] \
            if names else []
    if field == "gaps":
        return [g[i] for g in gaps(root, card)]
    return []


def fill(root, card, style_name, style, arabic=True):
    """The parts of a style a card writes: {key: value in the part's
    kind}. Only parts the style has, and only with something in them."""
    kinds = {s[0]: s[4] for s in style["sections"] if s[3] == "model"}
    out = {}
    for key, fields in FILL.get(style_name, {}).items():
        kind = kinds.get(key)
        if not kind:
            continue
        if kind == "table":
            i = 0 if arabic else 1
            rows = []
            for f in fields:
                for x in card[f]:
                    rows.append([FIELD_TITLES[f][i], x["text"],
                                 LEVEL_NAMES[x["evidence"]][i]])
            if rows:
                out[key] = [["", "النص" if arabic else "text",
                             "الدليل" if arabic else "evidence"]] + rows
            continue
        lines = [x for f in fields for x in _lines(root, card, f, arabic)]
        if not lines:
            continue
        out[key] = lines if kind in ("bullets", "numbered", "paragraphs") \
            else " ".join(lines)
    return out


def merge(filled, parts, arabic=True):
    """The card's parts first, then what the model added to them, marked
    as the model's (unverified); the model's other parts as they are.
    Returns (parts, from_card, from_model): part keys."""
    who_ = "من النموذج، غير موثق" if arabic else "the model's, unverified"
    out = dict(parts)
    added = set()
    for key, value in filled.items():
        extra = parts.get(key)
        if value and isinstance(value[0], list):          # a table
            rows = [r for r in (extra or [])[1:] if isinstance(r, list)]
            out[key] = value + [list(r) + [who_] for r in rows]
        elif isinstance(value, list):
            more = extra if isinstance(extra, list) else \
                ([extra] if isinstance(extra, str) and extra.strip() else [])
            out[key] = value + ["%s (%s)" % (x, who_) for x in more
                                if str(x).strip()]
        else:
            more = extra.strip() if isinstance(extra, str) else ""
            out[key] = value + (" %s (%s)" % (more, who_) if more else "")
        if out[key] != value:
            added.add(key)
    model = {k for k, v in parts.items() if v and k not in filled} | added
    return out, sorted(filled), sorted(model)


# ------------------------------------------------- drafts from any text
# A draft is a proposal: staged, unverified, made from what a text says
# (its definitions and laws), by rules or (--ai) by a model reading it in
# windows. A person accepts it into a card or rejects it.
DRAFTS = Path("stage") / "cards" / "drafts.json"


def _drafts_file(root):
    return Path(root) / DRAFTS


def load_drafts(root):
    f = _drafts_file(root)
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() \
            else []
    except ValueError:
        die("%s is not readable JSON" % f)


def _save_drafts(root, drafts):
    f = _drafts_file(root)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(drafts, ensure_ascii=False, indent=1),
                 encoding="utf-8")


def windows(text, size=2400, overlap=300):
    """The text in pieces of about size characters, each starting a little
    before the last one ended, cut at a paragraph or sentence end when one
    is near."""
    if size < 200 or overlap < 0 or overlap >= size:
        die("--window is 200 or more, and --overlap less than it")
    out, i, n = [], 0, len(text)
    while i < n:
        j = min(n, i + size)
        if j < n:
            cut = max(text.rfind("\n\n", i + size // 2, j),
                      text.rfind(". ", i + size // 2, j),
                      text.rfind("。", i + size // 2, j))
            if cut > i:
                j = cut + 1
        out.append(text[i:j])
        if j >= n:
            break
        i = max(j - overlap, i + 1)
    return out


def _source(st, a):
    """What to draft from: a file's face, a book, a document, a saved
    answer, or text given; any of them."""
    given = [x for x in ("file", "book", "doc", "saved", "text")
             if getattr(a, x, None)]
    if len(given) != 1:
        die("draft from one of --file REF, --book B, --doc PATH, --saved ID, "
            "--text TEXT")
    if a.saved:
        d = Path(st.root) / "saved"
        hits = [p for p in d.glob("*/answer.md")] if d.is_dir() else []
        hits = [p for p in hits if p.parent.name.startswith(a.saved)]
        if len(hits) != 1:
            die("no single saved answer %s" % a.saved)
        head = json.loads((hits[0].parent / "head.json").read_text(
            encoding="utf-8"))
        return {"title": head.get("topic", a.saved),
                "where": "saved %s" % head["id"], "text": hits[0].read_text(
                    encoding="utf-8"), "node": None, "kind": "saved",
                "private": False, "key": head["id"]}
    if a.text:
        return {"title": "text", "where": "text given", "text": a.text,
                "node": None, "kind": "text", "private": False,
                "key": "text"}
    return load_source(st, a.file, getattr(a, "side", None), a.book, a.doc)


def draft(st, a):
    """Drafts of cards from a text, added to the staged list. Returns the
    new drafts."""
    src = _source(st, a)
    if a.ai:
        items, refused = [], 0
        for k, w in enumerate(windows(src["text"], a.window, a.overlap), 1):
            got, bad = laws_by_model(st, dict(src, text=w))
            refused += bad
            for it in got:
                it["where"] = "window %d%s" % (k, ", " + it["where"] if
                                               it.get("where") else "")
            items += got
        how = "model"
    else:
        items, _ = extract_laws(src, st.root)
        refused, how = 0, "rules"
    drafts = load_drafts(st.root)
    have = {d["id"] for d in drafts}
    new = []
    for it in items:
        text = _clean(it.get("text"), 600)
        if not text:
            continue
        did = "D" + uuid.uuid5(uuid.NAMESPACE_URL, norm(text)).hex[:4]
        if did in have:
            continue
        have.add(did)
        loc = locate(st.root, text)
        eq = it.get("equation")
        name = it.get("name") or (it.get("defines") or [""])[-1] or \
            " ".join(text.split()[:6])
        d = {"id": did, "kind": it.get("kind") or "law",
             "name": _clean(name, 120), "text": text,
             "equation": ("%s = %s" % (eq["left"], eq["python"]))
             if eq else None,
             "conditions": it.get("conditions") or [],
             "part": loc["parts"][0]["id"] if loc.get("parts") else None,
             "source": "%s — %s, %s" % (src["title"], src["where"],
                                       it.get("where") or ""),
             "from": {"kind": src.get("kind"), "where": src["where"],
                      "book": src.get("book")},
             "by": how, "evidence": "unverified", "at": _now(),
             "state": "staged"}
        drafts.append(d)
        new.append(d)
    _save_drafts(st.root, drafts)
    return new, refused


def take_draft(root, did, accept=True, part=None, into=None):
    drafts = load_drafts(root)
    d = next((x for x in drafts if x["id"] == did), None)
    if d is None:
        die("no draft %s (tawjih card drafts)" % did)
    if d["state"] != "staged":
        die("%s is already %s" % (did, d["state"]))
    card = None
    if accept:
        source = d["source"]
        if into:
            card = load(root, into)
            if d["kind"] == "definition":
                die("a definition makes a card of its own; accept it "
                    "without --into")
            card = add(root, card, "law", d["text"], source, d["equation"])
        else:
            part = part or d["part"]
            if not part:
                die("%s sits in no part; give --part (tawjih sci registry)"
                    % did)
            ar = is_arabic(d["text"])
            card = new(root, d["name"], part, None if ar else d["name"],
                       definition=d["text"] if ar else None,
                       definition_en=None if ar else d["text"],
                       source=source)
            if d["kind"] == "law" and d["equation"]:
                card = add(root, card, "law", d["text"], source,
                           d["equation"])
        d["state"], d["card"] = "accepted", card["id"]
    else:
        d["state"] = "rejected"
    d["decided_by"], d["decided_at"] = who(), _now()
    _save_drafts(root, drafts)
    return d, card


# ------------------------------------------- training data from the cards
def _ok(level, least):
    return LEVELS.index(level) >= LEVELS.index(least)


def dataset_rows(st, a):
    """Question-answer pairs from the cards, only from claims at least as
    checked as --min-level: definitions, laws with their equations, and
    their worked cases that pass. Returns (rows, sources, hint)."""
    least = getattr(a, "min_level", None) or "computed"
    rows, sources, left = [], {}, 0
    for c in all_cards(st.root):
        ar = is_arabic(c["name"]["ar"] or "")
        name = c["name"]["ar"] or c["name"]["en"]
        used = False
        d = c["definition"]
        if _ok(d["evidence"], least):
            if d["ar"]:
                rows.append(("ما هو %s؟" % c["name"]["ar"], d["ar"],
                             {"card": c["id"], "item": "D",
                              "evidence": d["evidence"]}))
            if d["en"] and c["name"]["en"]:
                rows.append(("What is %s?" % c["name"]["en"], d["en"],
                             {"card": c["id"], "item": "D",
                              "evidence": d["evidence"]}))
            used = True
        else:
            left += 1
        for law in c["laws"]:
            if not _ok(law["evidence"], least):
                left += 1
                continue
            used = True
            eq = law.get("equation")
            rows.append((("اذكر %s %s." if ar else "State %s's %s.") % (
                name, "القانون %s" % law["id"] if ar else "law " + law["id"]),
                law["text"] + ("\n%s" % eq["text"] if eq and eq["text"] !=
                               law["text"] else ""),
                {"card": c["id"], "item": law["id"],
                 "evidence": law["evidence"]}))
            for case in c["cases"]:
                r = case.get("result")
                if case["law"] != law["id"] or not r or not r["passed"]:
                    continue
                vals = ("، " if ar else ", ").join("%s=%g" % kv for kv in
                                 case["inputs"].items())
                ok, what = work(c, case, ar)
                if not ok:
                    continue
                if case["expect"] == "violates":
                    q = ("بحسب %s: هل تقع الحالة %s ضمن الحدود؟" if ar else
                         "By %s: is the case %s within the limits?") % (
                        law["text"], vals)
                    a_ = ("لا. " if ar else "No. ") + what
                else:
                    q = ("بحسب %s: احسب %s إذا كانت %s." if ar else
                         "By %s: work out %s when %s.") % (
                        law["text"], eq["left"], vals)
                    a_ = what.split("،")[0].split(",")[0]
                rows.append((q, a_, {"card": c["id"], "item": case["id"],
                                     "evidence": law["evidence"]}))
        for f in ("assumptions", "limitations"):
            for x in c[f]:
                if _ok(x["evidence"], least):
                    used = True
                    rows.append((("ما %s من %s؟" % (
                        "افتراض" if f == "assumptions" else "حد", name)
                        if ar else "Name an %s of %s." % (
                            f[:-1], name)), x["text"],
                        {"card": c["id"], "item": x["id"],
                         "evidence": x["evidence"]}))
                else:
                    left += 1
        if used:
            sources["card " + c["id"]] = "v%d" % c["version"]
    if left:
        print("%d claim(s) left out: below %s (unverified, estimates, "
              "hypotheses are never taught)" % (left, least))
    return rows, sources, ("no card claim is %s or above; check cases "
                           "(card check) or give levels with sources (card "
                           "evidence)" % least)


DATASET_SOURCES["cards"] = dataset_rows


# ------------------------------------------------------------- reading
def cards_for(root, text):
    """The cards a message names (every telling word of a card's name is
    in the message)."""
    mine = set(keys(text))
    out = []
    for c in all_cards(root):
        for nm in (c["name"].get("ar"), c["name"].get("en")):
            ks = set(keys(nm or ""))
            if ks and ks <= mine:
                out.append(c)
                break
    return out


def brief(card, arabic=True):
    """One card in a few lines, for the model and the line under an
    answer."""
    i = 0 if arabic else 1
    lv = LEVEL_NAMES
    d = card["definition"]
    lines = ["[%s] %s / %s (%s, v%d)" % (
        card["id"], card["name"]["ar"], card["name"]["en"] or "-",
        card["part"], card["version"]),
        "  %s: %s (%s)" % ("التعريف" if arabic else "definition",
                           d["ar"] if arabic and d["ar"] else d["en"] or
                           d["ar"], lv[d["evidence"]][i])]
    for f in ("law", "assumption", "limitation"):
        for x in card[_plural(f)]:
            lines.append("  %s %s (%s)" % (x["id"], x["text"],
                                           lv[x["evidence"]][i]))
    return "\n".join(lines)


def show(root, card, arabic=True, fmt="text"):
    i = 0 if arabic else 1
    md = fmt == "md"
    reg, _ = load_registry()
    L = [("# %s" if md else "%s") % ("%s / %s  [%s]" % (
        card["name"]["ar"], card["name"]["en"] or "-", card["id"]))]
    p = reg["parts"].get(card["part"], {})
    d = reg["parts"].get(card["discipline"], {})
    L.append("%s: %s %s — %s · %s v%d" % (
        "الجزء" if arabic else "part", card["part"],
        p.get("ar" if arabic else "en", ""), d.get("ar" if arabic else "en",
                                                    ""),
        "الإصدار" if arabic else "version", card["version"]))
    if card["parent"]:
        L.append("%s: %s" % ("المفهوم الأعلى" if arabic else "parent",
                             card["parent"]))
    df = card["definition"]
    L.append("%s (%s): %s%s" % (
        "التعريف" if arabic else "Definition",
        LEVEL_NAMES[df["evidence"]][i],
        df["ar"] if arabic and df["ar"] else (df["en"] or df["ar"]),
        " — %s" % df["source"] if df.get("source") else ""))
    for f, (_, t_ar, t_en) in FIELDS.items():
        items = card[_plural(f)]
        if not items:
            continue
        rows = [["", "النص" if arabic else "text",
                 "الدليل" if arabic else "evidence",
                 "المصدر" if arabic else "source"]]
        for x in items:
            rows.append([x["id"], x["text"] + (
                "   [%s]" % x["equation"]["text"] if x.get("equation") and
                x["equation"]["text"] != x["text"] else ""),
                LEVEL_NAMES[x["evidence"]][i], x.get("source") or "-"])
        L.append(("## %s\n%s" if md else "%s\n%s") % (
            t_ar if arabic else t_en, _table(rows, md)))
    if card["cases"]:
        rows = [["", "القانون" if arabic else "law",
                 "المدخلات" if arabic else "inputs",
                 "المتوقع" if arabic else "expected",
                 "النتيجة" if arabic else "result"]]
        for c in card["cases"]:
            r = c.get("result")
            rows.append([c["id"], c["law"], ", ".join(
                "%s=%g" % kv for kv in c["inputs"].items()),
                ("يخرق قيداً" if arabic else "breaks a limit")
                if c["expect"] == "violates" else "%g" % c["expect"],
                ("✓ " if r["passed"] else "✗ ") + r["what"] if r else
                ("لم تُحل" if arabic else "not worked")])
        L.append(("## %s\n%s" if md else "%s\n%s") % (
            "الحالات المحلولة" if arabic else "Worked cases",
            _table(rows, md)))
    if card["prerequisites"]:
        L.append("%s: %s" % ("المتطلبات السابقة" if arabic else
                             "Prerequisites", ", ".join(
                                 card["prerequisites"])))
    return "\n\n".join(L)


# ------------------------------------------------------------------ CLI
def cmd_card(a):
    root = Store(a.project).root
    act = a.action
    w = a.words
    if act == "list":
        cs = [c for c in all_cards(root) if not a.part or
              c["part"].startswith(a.part)]
        for c in cs:
            print("%s  %-6s v%-3d %s / %s" % (c["id"], c["part"], c["version"],
                                             c["name"]["ar"],
                                             c["name"]["en"] or "-"))
        if not cs:
            print("لا بطاقات بعد / no cards yet (tawjih card new)")
        return 0
    if act == "drafts":
        ds = [d for d in load_drafts(root) if a.all or d["state"] ==
              "staged"]
        for d in ds:
            print("%s  %-10s %-6s %-8s %s%s\n        %s" % (
                d["id"], d["kind"], d["part"] or "-", d["state"], d["name"],
                "  [%s]" % d["equation"] if d["equation"] else "",
                d["source"]))
        if not ds:
            print("no drafts staged (card draft)")
        return 0
    if act not in ("show", "gaps", "order", "draft"):
        _person()
    if act == "draft":
        st = Store(a.project)
        made, refused = draft(st, a)
        for d in made:
            print("%s  %-10s %-6s %s" % (d["id"], d["kind"], d["part"] or "-",
                                         d["text"][:90]))
        print("%d draft(s) staged (unverified); accept or reject them: card "
              "drafts, card accept ID, card reject ID%s" % (
                  len(made), "; %d refused by the check" % refused
                  if refused else ""))
        return 0
    if act in ("accept", "reject"):
        if not w:
            die("card %s DRAFT" % act)
        d, c = take_draft(root, w[0], act == "accept", a.part, a.into)
        print("%s %s%s" % (d["id"], d["state"], " -> card %s (unverified)" %
                           c["id"] if c else ""))
        return 0
    if act == "new":
        if not w:
            die("card new NAME --part ID --def TEXT")
        c = new(root, " ".join(w), a.part, a.en, a.parent, a.definition,
                a.def_en, a.source)
        print("card %s: %s (%s)" % (c["id"], c["name"]["ar"], c["part"]))
        return 0
    if act == "from":
        if len(w) < 2:
            die("card from RID EID")
        c = from_element(root, w[0], w[1])
        print("card %s from %s %s: %s (unverified)" % (c["id"], w[0], w[1],
                                                      c["name"]["ar"]))
        return 0
    if not w:
        die("card %s ID ..." % act)
    card = load(root, w[0])
    ar = a.lang != "en" if a.lang else is_arabic(card["name"]["ar"] or "")
    if act == "show":
        if a.json:
            print(json.dumps(card, ensure_ascii=False, indent=1))
        else:
            print(show(root, card, ar, a.format or "text"))
        return 0
    if act == "add":
        if len(w) < 3:
            die("card add ID FIELD TEXT")
        c = add(root, card, w[1], " ".join(w[2:]), a.source, a.equation)
        print("%s v%d" % (c["id"], c["version"]))
        return 0
    if act == "case":
        if not (a.law and a.inputs and a.expect):
            die("card case ID --law L1 --inputs a=1,b=2 --expect N|violates")
        c = add_case(root, card, a.law, a.inputs, a.expect, a.tol, a.note)
        print("%s %s" % (c["id"], c["cases"][-1]["id"]))
        return 0
    if act == "check":
        res = check(root, card)
        for cid, law, ok, what in res:
            print("%s %s %s  %s" % ("✓" if ok else "✗", cid, law, what))
        if not res:
            print("no worked cases (card case)")
        for law in card["laws"]:
            print("%s: %s" % (law["id"], LEVEL_NAMES[law["evidence"]][
                0 if ar else 1]))
        return 0 if all(r[2] for r in res) else 1
    if act == "evidence":
        if len(w) < 3:
            die("card evidence ID ITEM LEVEL [--source S]")
        c = set_evidence(root, card, w[1], w[2], a.source)
        print("%s %s: %s (v%d)" % (c["id"], w[1], w[2], c["version"]))
        return 0
    if act == "gaps":
        g = gaps(root, card)
        for x in g:
            print("• " + x[0 if ar else 1])
        if not g:
            print("لا نواقص ظاهرة" if ar else "nothing missing that shows")
        return 0
    if act == "order":
        o = order(root, card)
        for i, c in enumerate(o, 1):
            print("%d. %s %s" % (i, c["id"], c["name"]["ar"] if ar else
                                 (c["name"]["en"] or c["name"]["ar"])))
        print("%d. %s %s" % (len(o) + 1, card["id"], card["name"]["ar"] if
                             ar else (card["name"]["en"] or
                                      card["name"]["ar"])))
        return 0
    die("card: new, add, case, check, evidence, gaps, order, from, draft, "
        "drafts, accept, reject, show, list")


def add_card_parser(sub):
    s = sub.add_parser("card", aliases=["بطاقة"],
                       help="concept cards: definition, laws and equations, "
                       "assumptions, limitations, alternatives, "
                       "references, prerequisites, worked cases; each claim "
                       "with its evidence level, raised only by rules")
    s.add_argument("action", nargs="?", default="list",
                   choices=["new", "add", "case", "check", "evidence",
                            "gaps", "order", "from", "show", "list", "draft",
                            "drafts", "accept", "reject"])
    s.add_argument("words", nargs="*", metavar="ID|TEXT")
    s.add_argument("--part", help="new: the registry part (such as 06.01); "
                   "list: only these")
    s.add_argument("--en", help="new: the English name")
    s.add_argument("--parent", help="new: the parent concept's card")
    s.add_argument("--def", dest="definition", help="new: the definition")
    s.add_argument("--def-en", help="new: the definition in English")
    s.add_argument("--source", help="where a claim comes from")
    s.add_argument("--equation", help="add law: NAME = EXPRESSION")
    s.add_argument("--law", help="case: the law (L1)")
    s.add_argument("--inputs", help="case: a=1,b=2")
    s.add_argument("--expect", help="case: the number, or violates")
    s.add_argument("--tol", type=float, help="case: the tolerance")
    s.add_argument("--note", help="case: a note")
    s.add_argument("--file", help="draft: a file's face (1.2)")
    s.add_argument("--side", help="draft --file: human or science")
    s.add_argument("--book", help="draft: a deposited book")
    s.add_argument("--doc", help="draft: a document on this computer")
    s.add_argument("--saved", help="draft: a saved answer")
    s.add_argument("--text", help="draft: text given here")
    s.add_argument("--ai", action="store_true",
                   help="draft: a model reads it, window by window")
    s.add_argument("--window", type=int, default=2400,
                   help="draft --ai: characters a window (2400)")
    s.add_argument("--overlap", type=int, default=300,
                   help="draft --ai: characters shared by two windows (300)")
    s.add_argument("--into", help="accept: a law into this card")
    s.add_argument("--all", action="store_true",
                   help="drafts: accepted and rejected too")
    s.add_argument("--format", choices=["text", "md"])
    s.add_argument("--lang", choices=["ar", "en"])
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_card)


__all__ = ["add_card_parser", "cmd_card"]
