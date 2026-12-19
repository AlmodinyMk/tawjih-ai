"""The envelope's weighted input and output system (نظام الإدخال والإخراج
في التغليف بالأوزان): a model Tawjih trains from labeled examples, beside
the rules of sci, never in their place.

Each of these is a head of one multinomial Naive Bayes model written in
Python's standard library:

  input   stage      of a request: 1, 2, 3 or none;
          discipline of a request: one of the registry's, or none;
          branch     within the discipline: one of its branches (sub-branches count with their branch);
          kind/need  of an element of the envelope's content: concept,
                     fundamental, requirement, clause, rule; mandatory,
                     optional, alternative;
  output  style      the answer's template among the styles, learned from
                     the ones the person chose (never the stage's default).

Its examples come from:

  the registry      every part's names and keywords (discipline, branch);
  labeled files     --data FILE: {"requests": [{text, stage, parts}],
                    "elements": [{text, kind, need}]};
  the person's word the requests a person placed or corrected (sci fix),
                    and the styles they chose for their answers;
  concept cards     the person's own: a definition is a concept, a law a
                    rule, an assumption a fundamental, a limitation a
                    clause.

What a model wrote is never an example: elements in sci/requests.jsonl
are the model's and unverified, so they are left out. The weights are a
JSON file (sci/weights.json): counts, readable and diffable, that anyone
can check. `--eval FILE` measures the rules, the weights and the two
together on the same requests and keeps the numbers in the file.

The weights only suggest: sci locate shows their guess beside the rules'
(as "model"), and the place an answer uses stays the rules' or the
person's. Training and exporting are a person's.

    tawjih weights train [--data FILE ...] [--eval FILE] [--out PATH]
    tawjih weights eval --data FILE        rules, weights, both
    tawjih weights locate "TEXT"           the weights' guess
    tawjih weights element "TEXT"          an element's kind and need
    tawjih weights show
    tawjih weights export DIR              weights.json and a model card

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
import math
import os
import re
import time
from pathlib import Path

from .core import Store, die, who
from .study import norm
from .sci import (_generic, KINDS, NEEDS, SCI_DIR, STAGE_STRONG, STAGE_WEAK,
                  STAGES, SUGGEST, corrections, discipline_of, keys,
                  load_registry, locate, name_of, records)
from .cards import all_cards

FORMAT = "tawjih-envelope-nb/1"
FILE = "weights.json"
ALPHA = 0.5                 # smoothing
MIN_P = 0.35                # stage, kind, need: below this, not known
LEAD = 1.5                  # a discipline: this many times the next one
FLOOR = 2.46                # ... and at least this many times an even
                            # share (0.06 of 41 disciplines, chosen on the
                            # tuned requests, 2026-12-18): it keeps its
                            # meaning as disciplines are added
HEADS = ("stage", "disc", "branch", "kind", "need", "style")
UNIFORM = ("disc", "branch")    # their prior: even
CARD_KIND = {"definition": "concept", "laws": "rule",
             "assumptions": "fundamental", "limitations": "clause"}


# ---------------------------------------------------------------- features
def _form(text):
    t = norm(text or "").replace("ـ", "")
    return re.sub(r"[«»\"'،,.:;!]", " ", t)


def features(text, form=True, words=True):
    """The words (keys and pairs of keys; words that say nothing about a
    part left out) and, with form, the request's form: its first words, a
    question mark, the stage signs of sci."""
    ks = [k for k in keys(text) if k not in _generic()] if words else []
    out = ["w:" + k for k in ks]
    out += ["b:%s_%s" % (a, b) for a, b in zip(ks, ks[1:])]
    if form:
        t = _form(text)
        raw = re.findall(r"[^\W\d_]+", t)
        out += ["f:" + w for w in raw[:2]]
        if re.search(r"[؟?]\s*$", t):
            out.append("q")
        for table, tag in ((STAGE_STRONG, "s"), (STAGE_WEAK, "v")):
            for n, pats in table.items():
                for i, p in enumerate(pats):
                    if re.search(p, t):
                        out.append("%s:%d.%d" % (tag, n, i))
    return out


# ----------------------------------------------------------------- the model
def _head():
    return {"prior": {}, "total": {}, "counts": {}}


def _add(head, label, feats, w=1.0):
    if not feats:
        return
    head["prior"][label] = head["prior"].get(label, 0) + w
    c = head["counts"].setdefault(label, {})
    for f in feats:
        c[f] = c.get(f, 0) + w
    head["total"][label] = head["total"].get(label, 0) + w * len(feats)


def scores(head, feats):
    """[(label, probability)], best first; [] when no feature is known."""
    vocab = head.get("vocab")
    if vocab is None:
        vocab = head["vocab"] = {f for c in head["counts"].values()
                                 for f in c}
    known = [f for f in feats if f in vocab]
    if not known or not head["prior"]:
        return []
    v = len(vocab)
    n = sum(head["prior"].values())
    k = len(head["prior"])
    logs = {}
    for lab, pr in head["prior"].items():
        c, tot = head["counts"].get(lab, {}), head["total"].get(lab, 0)
        # disciplines and branches: every class as likely before the words
        # (how many words the registry has for one says nothing of how often
        # it is asked about)
        s = math.log(1 / k) if head.get("uniform") else math.log(pr / n)
        for f in known:
            s += math.log((c.get(f, 0) + ALPHA) / (tot + ALPHA * v))
        logs[lab] = s
    top = max(logs.values())
    ex = {k: math.exp(s - top) for k, s in logs.items()}
    z = sum(ex.values())
    return sorted(((k, e / z) for k, e in ex.items()),
                  key=lambda x: (-x[1], x[0]))


def _parts_labels(parts):
    """A request's labels: its disciplines (shared) and its branches."""
    ds, bs = [], []
    for p in parts or []:
        pid = p["id"] if isinstance(p, dict) else str(p)
        d = discipline_of(pid)
        if d not in ds:
            ds.append(d)
        if "." in pid:
            bs.append(pid)
    return ds, bs


def _req(heads, text, stage, parts, w=1.0):
    if stage is not None:
        lab = str(sorted(stage)[0]) if stage else "none"
        _add(heads["stage"], lab, features(text), w)
    f = features(text, form=False)
    if parts is not None:
        ds, bs = _parts_labels(parts)
        if not ds:
            _add(heads["disc"], "none", f, w)
        for d in ds:
            _add(heads["disc"], d, f, w / len(ds))
        for b in bs:
            _add(heads["branch"], b, f, w / len(bs))


def _elem(heads, text, kind=None, need=None, w=1.0):
    f = features(text, form=False)
    if kind in KINDS:
        _add(heads["kind"], kind, f, w)
    if need in NEEDS:
        _add(heads["need"], need, f, w)


def _labeled(path):
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        die("cannot read %s: %s" % (path, e))
    if isinstance(d, list):
        d = {"requests": d}
    return d.get("requests") or [], d.get("elements") or []


def train(root=None, data=(), reg=None):
    """The weights, from the registry, labeled files, the person's placed
    requests and their concept cards."""
    if reg is None:
        reg, _ = load_registry()
    heads = {h: _head() for h in HEADS}
    for h in UNIFORM:
        heads[h]["uniform"] = True
    seen = {"registry": 0, "data": 0, "person": 0, "cards": 0,
            "styles": 0}
    for pid, p in reg["parts"].items():
        for phrase in [p.get("ar", ""), p.get("en", "")] + \
                list(p.get("keywords", [])):
            if keys(phrase):
                _req(heads, phrase, None, [pid])
                seen["registry"] += 1
    for path in data:
        reqs, elems = _labeled(path)
        for r in reqs:
            _req(heads, r["text"], r.get("stage", []), r.get("parts", []))
        for e in elems:
            _elem(heads, e["text"], e.get("kind"), e.get("need"))
        seen["data"] += len(reqs) + len(elems)
    if root:
        # the requests the person corrected; a correction carried over to
        # a request like it (sci._corrected) is not a new label
        fixed = {c.get("rid") for c in corrections(root)}
        for r in records(root):
            if r.get("style") and r.get("style_by") == "person":
                _add(heads["style"], r["style"],
                     features(r.get("text", "")))
                seen["styles"] += 1
            if not r.get("confirmed") or r.get("id") not in fixed:
                continue            # the rules' guess teaches nothing new
            by_person = r.get("stage_by") == "person"
            parts_person = any(p.get("by") == "person"
                               for p in r.get("parts", []))
            _req(heads, r.get("text", ""),
                 r.get("stage") if by_person else None,
                 r.get("parts") if parts_person else None, 2.0)
            seen["person"] += 1
        for c in all_cards(root):
            for field, kind in CARD_KIND.items():
                items = [c[field]] if field == "definition" else \
                    c.get(field) or []
                for it in items:
                    for txt in (it.get("text"), it.get("ar"), it.get("en")):
                        if txt:
                            _elem(heads, txt, kind)
                            seen["cards"] += 1
    for h in heads.values():
        h["prior"] = {k: round(v, 4) for k, v in sorted(h["prior"].items())}
        h["total"] = {k: round(v, 4) for k, v in sorted(h["total"].items())}
        h["counts"] = {k: {f: round(x, 4) for f, x in sorted(c.items())}
                       for k, c in sorted(h["counts"].items())}
    return {"format": FORMAT, "registry": reg.get("version"),
            "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"), "by": who(),
            "alpha": ALPHA, "examples": seen,
            "data": [Path(p).name for p in data], "heads": heads}


def _path(root, out=None):
    if out:
        return Path(out)
    return Path(root) / SCI_DIR / FILE


def save(w, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = dict(w, heads={k: {x: y for x, y in h.items() if x != "vocab"}
                           for k, h in w["heads"].items()})
    path.write_text(json.dumps(clean, ensure_ascii=False, indent=0,
                               sort_keys=True), encoding="utf-8")


_CACHE = {}


def _read(p):
    """(weights, None) or (None, what is wrong with the file)."""
    stamp = (str(p), p.stat().st_mtime)
    if stamp not in _CACHE:
        try:
            w = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return None, "%s: cannot be read (%s)" % (p, e)
        if not isinstance(w, dict) or w.get("format") != FORMAT:
            return None, "%s: not Tawjih's envelope weights (%s)" % (
                p, FORMAT)
        _CACHE.clear()
        _CACHE[stamp] = w
    return _CACHE[stamp], None


def load(root=None, path=None, quiet=False):
    """The weights, or None. A broken or foreign file stops the command,
    or with quiet gives None."""
    p = Path(path) if path else (_path(root) if root else None)
    if p is None or not p.is_file():
        return None
    w, err = _read(p)
    if err and not quiet:
        die(err)
    return w


# ------------------------------------------------------------ the guesses
def guess(w, text, reg=None):
    """The weights' place for a request: {"stage", "parts", "p"}."""
    if reg is None:
        reg, _ = load_registry()
    st = scores(w["heads"]["stage"], features(text))
    f = features(text, form=False)
    stage = None
    if st and st[0][1] >= MIN_P and st[0][0] != "none":
        stage = int(st[0][0])
    parts = []
    ds = scores(w["heads"]["disc"], f)
    lead = ds[0][1] / ds[1][1] if len(ds) > 1 and ds[1][1] else 99.0
    floor = FLOOR / max(1, len(w["heads"]["disc"].get("prior") or ds))
    if ds and ds[0][0] != "none" and ds[0][1] >= floor and lead >= LEAD:
        bs = scores(w["heads"]["branch"], f)
        for d, p in ds[:3]:
            if d == "none" or (parts and p < ds[0][1] / 3):
                break
            mine = [(b, q) for b, q in bs if discipline_of(b) == d]
            pid = mine[0][0] if mine and mine[0][1] >= 0.2 else d
            if pid in reg["parts"]:
                parts.append({"id": pid, "discipline": d, "p": round(p, 3),
                              "ar": name_of(pid, reg, True),
                              "en": name_of(pid, reg, False)})
    sy = scores(w["heads"].get("style") or _head(), features(text))
    return {"stage": stage,
            "stage_p": round(st[0][1], 3) if st else None,
            "parts": parts,
            "style": sy[0][0] if sy and sy[0][1] >= MIN_P else None,
            "by": "weights",
            "registry_changed": w.get("registry") != reg.get("version")}


def element(w, text):
    """An element's kind and need by the weights, each with its
    probability (None when they do not know)."""
    f = features(text, form=False)
    out = {}
    for head in ("kind", "need"):
        s = scores(w["heads"][head], f)
        out[head] = s[0][0] if s and s[0][1] >= MIN_P else None
        out[head + "_p"] = round(s[0][1], 3) if s else None
    return out


def _suggest(root, text, reg):
    """For sci.locate: the weights' guess, when the project has weights. A
    broken or foreign file gives no guess; it never stops the request."""
    if not root or os.environ.get("TAWJIH_WEIGHTS_OFF"):
        return None
    w = load(root, quiet=True)
    return guess(w, text, reg) if w else None


SUGGEST.append(_suggest)


# -------------------------------------------------------------- measuring
def evaluate(w, path, reg=None):
    """Rules, weights, and both (the rules' parts, else the weights'; the
    rules' stage), on labeled requests: top1, top3 (disciplines) and stage, as shares."""
    if reg is None:
        reg, _ = load_registry()
    reqs, elems = _labeled(path)
    tally = {k: {"top1": 0, "top3": 0, "stage": 0}
             for k in ("rules", "weights", "both")}
    for r in reqs:
        loc = locate(None, r["text"], reg)
        g = guess(w, r["text"], reg)
        rules = [p["discipline"] for p in loc["parts"]]
        mine = [p["discipline"] for p in g["parts"]]
        rs, ws = loc["primary"], g["stage"]
        # both: the rules' parts, else the weights'; the stage stays the
        # rules' (their "none" is an answer, not a gap)
        for k, got, st in (("rules", rules, rs), ("weights", mine, ws),
                           ("both", rules or mine, rs)):
            want = r.get("parts") or []
            if want:
                tally[k]["top1"] += bool(got) and got[0] in want
                tally[k]["top3"] += any(x in want for x in got)
            else:
                tally[k]["top1"] += not got
                tally[k]["top3"] += not got
            tally[k]["stage"] += (st in r["stage"]) if r.get("stage") \
                else st is None
    n = len(reqs) or 1
    out = {"file": Path(path).name, "requests": len(reqs),
           "trained_on": Path(path).name in w.get("data", []),
           "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    for k, t in tally.items():
        out[k] = {x: round(v / n, 3) for x, v in t.items()}
    if elems:
        hit = {"kind": 0, "need": 0}
        cnt = {"kind": 0, "need": 0}
        for e in elems:
            g = element(w, e["text"])
            for h in hit:
                if e.get(h):
                    cnt[h] += 1
                    hit[h] += g[h] == e[h]
        out["elements"] = {h: round(hit[h] / cnt[h], 3) if cnt[h] else None
                           for h in hit}
        out["elements"]["count"] = len(elems)
        for h in hit:                   # always the most common label
            labs = [e[h] for e in elems if e.get(h)]
            out["elements"][h + "_baseline"] = round(max(
                labs.count(x) for x in set(labs)) / len(labs), 3) \
                if labs else None
    return out


def _pc(v):
    return "-" if v is None else "%.0f%%" % (v * 100)


def _say_eval(m, arabic=True):
    lines = [m["file"] + ":"]
    warn = ("  (تدرّبت الأوزان على هذا الملف: القياس ليس على بيانات جديدة)"
            if arabic else "  (the weights were trained on this file: not "
            "a measure on new data)") if m.get("trained_on") else ""
    if m["requests"]:
        lines = ["%s: %d %s" % (m["file"], m["requests"],
                                "طلباً" if arabic else "requests"),
                 "%-8s %6s %6s %6s" % ("", "top1", "top3", "stage")]
        for k in ("rules", "weights", "both"):
            lines.append("%-8s %5.0f%% %5.0f%% %5.0f%%" % (
                k, m[k]["top1"] * 100, m[k]["top3"] * 100,
                m[k]["stage"] * 100))
    if m.get("elements"):
        e = m["elements"]
        lines.append("elements (%d): kind %s (always the commonest: %s), "
                     "need %s (always the commonest: %s)" % (
                         e["count"], _pc(e["kind"]),
                         _pc(e.get("kind_baseline")), _pc(e["need"]),
                         _pc(e.get("need_baseline"))))
    return "\n".join(lines) + ("\n" + warn if warn else "")


# ------------------------------------------------------------- the card
CARD = """---
license: cc-by-nc-sa-4.0
language:
- ar
- en
library_name: tawjih
tags:
- text-classification
- naive-bayes
- arabic
- tawjih
pipeline_tag: text-classification
---

# The envelope's weighted input and output system · نظام الإدخال والإخراج في التغليف بالأوزان

Weights that place a request in Tawjih's knowledge registry (%(registry)s):
its stage (1 framing, 2 grounding, 3 doing), its discipline and branch
(the registry's disciplines and branches), the kind and need of its elements, and the
answer's style, learned from the styles a person chose.
A multinomial Naive Bayes model in Python's standard library: the file
holds counts, not floats from a network, so anyone can read and check it.

أوزان تضع الطلب في سجل المعرفة في توجيه: مرحلته (1 التأطير، 2 التأصيل،
3 التنفيذ)، وتخصصه وفرعه (تخصصات السجل وفروعه)، ونوع عناصره وإلزامها،
وقالب الإجابة، مما اختاره الشخص من القوالب.
نموذج Naive Bayes بمكتبة Python القياسية: الملف عدّادات يقرؤها أي أحد.

## Trained on · بيانات التدريب

%(examples)s

Trained %(trained_at)s. What a model wrote is never an example.
لا يُتخذ ما كتبه نموذج مثالاً.

## Measured · القياس

%(eval)s

`rules` are Tawjih's own rules (sci), `weights` this file, `both` the rules
first and the weights when the rules find nothing. The weights suggest;
the rules and the person decide.

`rules` قواعد توجيه، و`weights` هذا الملف، و`both` القواعد أولاً ثم الأوزان
حين لا تجد القواعد شيئاً. الأوزان تقترح، والقرار للقواعد وللشخص.

## Use · الاستعمال

```
tawjih weights locate "كيف يعمل المحول الكهربائي؟" --weights weights.json
tawjih weights element "يجب ألا يتجاوز الجهد 400 فولت" --weights weights.json
```

Part of Tawjih · https://github.com/AlmodinyMk/tawjih-ai
Copyright (c) 2026 Mohammed Khalid Almodiny · CC BY-NC-SA 4.0
"""


def card(w):
    ex = w["examples"]
    exs = "\n".join("- %s: %d" % (k, v) for k, v in ex.items())
    if w.get("data"):
        exs += "\n- files: %s" % ", ".join(w["data"])
    evs = []
    for m in w.get("eval", []):
        evs.append("```\n%s\n```" % _say_eval(m, False))
    return CARD % {"registry": w.get("registry"), "examples": exs,
                   "trained_at": w["trained_at"],
                   "eval": "\n\n".join(evs) or "Not measured yet "
                   "(tawjih weights train --eval FILE)."}


# ------------------------------------------------------------------ CLI
def _person():
    if os.environ.get("TAWJIH_ASSISTANT"):
        die("training and exporting the weights is a person's")


def _root(a):
    import contextlib
    import io
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return Store(a.project).root
    except SystemExit:
        return None


def _get(a, root):
    w = load(root, a.weights)
    if w is None:
        die("no weights (tawjih weights train)")
    return w


def cmd_weights(a):
    act = a.action
    root = _root(a)
    reg, _ = load_registry()
    if act == "train":
        _person()
        if root is None and not a.out:
            die("weights train: in a project, or with --out PATH")
        w = train(None if a.public else root, a.data or [], reg)
        w["eval"] = [evaluate(w, p, reg) for p in a.eval or []]
        path = _path(root, a.out)
        save(w, path)
        ex = w["examples"]
        print("%s: registry %d, data %d, person %d, cards %d, styles %d" % (
            path, ex["registry"], ex["data"], ex["person"], ex["cards"],
            ex["styles"]))
        for m in w["eval"]:
            print(_say_eval(m))
        return 0
    w = _get(a, root)
    if act == "eval":
        if not a.data:
            die("weights eval --data FILE")
        for p in a.data:
            m = evaluate(w, p, reg)
            print(json.dumps(m, indent=1) if a.json else _say_eval(m))
        return 0
    if act == "locate":
        text = " ".join(a.words)
        if not text:
            die("weights locate \"TEXT\"")
        g = guess(w, text, reg)
        if a.json:
            print(json.dumps(g, ensure_ascii=False, indent=1))
            return 0
        ar = bool(re.search(r"[؀-ۿ]", text))
        st = ("%s %d (%s, p=%.2f)" % ("المرحلة" if ar else "stage",
                                      g["stage"],
                                      STAGES[g["stage"]][0 if ar else 1],
                                      g["stage_p"])
              if g["stage"] else ("المرحلة غير محددة" if ar else
                                  "stage not clear"))
        ps = ("، " if ar else ", ").join("%s %s (p=%.2f)" % (
            p["id"], p["ar" if ar else "en"], p["p"]) for p in g["parts"]) \
            or ("لا تعرف" if ar else "not known")
        sty = g.get("style")
        print("%s: %s · %s%s" % ("الأوزان" if ar else "weights", st, ps,
                                 " · %s %s" % ("القالب" if ar else "style",
                                               sty) if sty else ""))
        return 0
    if act == "element":
        text = " ".join(a.words)
        if not text:
            die("weights element \"TEXT\"")
        g = element(w, text)
        if a.json:
            print(json.dumps(g, ensure_ascii=False))
        else:
            print("kind: %s (p=%s) · need: %s (p=%s)" % (
                g["kind"] or "?", g["kind_p"], g["need"] or "?",
                g["need_p"]))
        return 0
    if act == "show":
        info = {k: w[k] for k in ("format", "registry", "trained_at", "by",
                                  "examples", "data")}
        info["labels"] = {h: len(w["heads"][h]["prior"]) for h in HEADS}
        info["eval"] = w.get("eval", [])
        print(json.dumps(info, ensure_ascii=False, indent=1))
        return 0
    if act == "export":
        _person()
        if not a.words:
            die("weights export DIR")
        ex = w["examples"]
        mine = ex.get("person", 0) + ex.get("cards", 0) + ex.get("styles", 0)
        if mine and not a.with_mine:
            die("these weights learned from your own requests, cards or "
                "styles (%d examples): their words are in the file. Train "
                "with --out PATH outside the project (registry and labeled "
                "files only) for a public copy, or export --with-mine" % mine)
        d = Path(a.words[0])
        d.mkdir(parents=True, exist_ok=True)
        save(w, d / FILE)
        (d / "README.md").write_text(card(w), encoding="utf-8")
        print("%s, %s" % (d / FILE, d / "README.md"))
        return 0
    die("weights: train, eval, locate, element, show, export")


def add_weights_parser(sub):
    s = sub.add_parser("weights", aliases=["أوزان"],
                       help="the envelope's weighted input and output "
                       "system: a model trained from labeled examples "
                       "that suggests a request's stage and parts, an "
                       "element's kind and need, and the answer's style, "
                       "measured against the rules")
    s.add_argument("action", choices=["train", "eval", "locate", "element",
                                      "show", "export"])
    s.add_argument("words", nargs="*", metavar="TEXT|DIR")
    s.add_argument("--data", nargs="+", metavar="FILE",
                   help="labeled examples (train), or requests to "
                   "measure on (eval)")
    s.add_argument("--eval", nargs="+", metavar="FILE",
                   help="train: measure on these and keep the numbers")
    s.add_argument("--out", metavar="PATH",
                   help="train: write here (default sci/weights.json)")
    s.add_argument("--weights", metavar="PATH",
                   help="use these weights, not the project's")
    s.add_argument("--json", action="store_true", help="as JSON")
    s.add_argument("--with-mine", action="store_true",
                   help="export: also weights that learned from your own "
                   "requests, cards and styles (their words are in them)")
    s.add_argument("--public", action="store_true",
                   help="train: the registry and labeled files only, not "
                   "the project's requests, cards and styles")
    s.set_defaults(fn=cmd_weights)


__all__ = ["add_weights_parser", "cmd_weights"]
