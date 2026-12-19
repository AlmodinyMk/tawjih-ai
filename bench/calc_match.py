"""How well tawjih calc finds a request's rules, on
tests/data/calc_requests.json: the rule wanted first (top1), among the
first three (top3), and requests that name no rule given one anyway.

The gate's thresholds are chosen on the tune half only (blocks 0, 2, 4
... of four items), by top1 minus twice the wrong ones (a rule pushed
into an ordinary question costs more than a rule missed); the held-out
half is measured once, with the chosen gate.

    python bench/calc_match.py            the numbers, with plain TF-IDF
                                          and cosine as a baseline (its
                                          floor chosen on the tune half)
    python bench/calc_match.py --tune     choose the gate again (prints it)
    python bench/calc_match.py --near     asking the person when the gate
                                          keeps nothing but a lower gate
                                          would (measured, not used: it
                                          asked only requests with no rule)

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import itertools
import math
from collections import Counter
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(next(HERE.glob("tawjih-ai-*"))))

from tawjihlib import calc, sci  # noqa: E402

DATA = next(HERE.glob("tawjih-ai-*")) / "tests" / "data" / \
    "calc_requests.json"


def rows(part):
    d = json.loads(DATA.read_text(encoding="utf-8"))["requests"]
    return [x for i, x in enumerate(d) if (i // 4) % 2 == part]


def measure(fn, items):
    pos = [x for x in items if x["want"]]
    neg = [x for x in items if not x["want"]]
    got = {x["text"]: fn(x["text"]) for x in items}
    return {"top1": sum(1 for x in pos if got[x["text"]][:1] and
                        got[x["text"]][0] in x["want"]),
            "top3": sum(1 for x in pos if set(got[x["text"]][:3]) &
                        set(x["want"])),
            "wrong": sum(1 for x in neg if got[x["text"]]),
            "with": len(pos), "without": len(neg)}


def line(name, m):
    return "%-28s top1 %2d/%d  top3 %2d/%d  wrong on no-rule %2d/%d" % (
        name, m["top1"], m["with"], m["top3"], m["with"], m["wrong"],
        m["without"])


def tune(items, reg, rules):
    ev = {x["text"]: calc.evidence(x["text"], None, reg, rules)
          for x in items}
    best = None
    for b, c, bp, ba in itertools.product(
            (2, 3, 4, 5, 6, 8, 10), (0.0, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4),
            (0, 1, 2, 3, 4, 6, 99), (5, 6, 7, 8, 10, 12, 99)):
        g = {"bm25": b, "cosine": c, "bm25_placed": bp, "bm25_alone": ba}
        m = measure(lambda q: [r["id"] for _, r, _ in calc.gated(
            ev[q], g)], items)
        score = m["top1"] - 2 * m["wrong"]
        if best is None or score > best[0]:
            best = (score, g, m)
    return best


def tfidf_index(reg, rules):
    """Plain TF-IDF over the same text the matcher reads (a rule's names,
    keywords and its part's names), for a baseline: no gate, no place."""
    docs, df, _ = calc._hybrid_index(rules, reg)
    n = len(docs)
    idf = {t: math.log(n / c) for t, c in df.items()}
    vecs = []
    for d in docs:
        v = {t: (1 + math.log(c)) * idf[t] for t, c in d[5].items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append((d[1]["id"], {t: x / norm for t, x in v.items()}))
    return idf, vecs


def tfidf(text, index, floor, top=3):
    idf, vecs = index
    q = Counter(calc._toks(text))
    qv = {t: (1 + math.log(c)) * idf[t] for t, c in q.items() if t in idf}
    qn = math.sqrt(sum(x * x for x in qv.values())) or 1.0
    got = sorted(((sum(x * v.get(t, 0) for t, x in qv.items()) / qn, rid)
                  for rid, v in vecs), reverse=True)
    return [rid for s, rid in got[:top] if s >= floor]


def near(text, reg, rules, scale, top=2):
    """When the gate keeps no rule: the rules a gate scale times as low
    keeps, to ask the person which one they mean."""
    ev = calc.evidence(text, None, reg, rules)
    if calc.gated(ev):
        return []
    return calc.gated(ev, {k: v * scale for k, v in calc.GATE.items()},
                      top)


def near_measure(items, scale, reg, rules):
    """Asking near the gate: when it keeps nothing, a missed rule offered
    (gain), a request with no rule asked about (cost)."""
    m = {"asked": 0, "offered": 0, "asked_no_rule": 0, "missed": 0}
    for x in items:
        if calc.match(x["text"], reg=reg, rules=rules):
            continue
        got = [r["id"] for _, r, _ in near(x["text"], reg, rules, scale)]
        m["asked"] += bool(got)
        if x["want"]:
            m["missed"] += 1
            m["offered"] += bool(set(got) & set(x["want"]))
        else:
            m["asked_no_rule"] += bool(got)
    return m


def main():
    reg, rules = sci.load_registry()[0], sci.load_rules()
    tune_rows, held = rows(0), rows(1)
    if "--near" in sys.argv:
        res = {f: near_measure(tune_rows, f, reg, rules)
               for f in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)}
        f = max(res, key=lambda k: (res[k]["offered"] -
                                    res[k]["asked_no_rule"], k))
        for k, m in res.items():
            print("tune, scale %.1f: %s" % (k, m))
        print("chosen: %.1f; held out: %s" % (f, near_measure(
            held, f, reg, rules)))
        return
    if "--tune" in sys.argv:
        score, g, m = tune(tune_rows, reg, rules)
        print("gate chosen on the tune half: %s" % g)
        print(line("tune, chosen gate", m))
        return
    placed = lambda q: [r["id"] for _, r, _ in  # noqa: E731
                        calc._placed(q, None, reg, rules)]
    now = lambda q: [r["id"] for _, r, _ in  # noqa: E731
                     calc.match(q, reg=reg, rules=rules)]
    index = tfidf_index(reg, rules)
    floor = max(((lambda m: m["top1"] - 2 * m["wrong"])(measure(
        lambda q: tfidf(q, index, fl), tune_rows)), fl)
        for fl in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5))[1]
    print("gate: %s; TF-IDF floor chosen on the tune half: %s" % (
        calc.GATE, floor))
    for name, part in (("tune", tune_rows), ("held out", held)):
        print(name)
        print("  " + line("by place and phrases (old)", measure(placed,
                                                                 part)))
        print("  " + line("TF-IDF and cosine (plain)", measure(
            lambda q: tfidf(q, index, floor), part)))
        print("  " + line("hybrid with the gate", measure(now, part)))


if __name__ == "__main__":
    main()
