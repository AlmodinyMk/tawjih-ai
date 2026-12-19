# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""How well calc.related shows the rules a person would want under an
answer: tests/data/related_requests.json (requests and the linked rules
wanted, written apart from the links, so some wanted rules are not
linked at all).

    python bench/related_match.py          measure with calc.HOPS and
                                           calc.RELATED_TOP
    python bench/related_match.py --tune   choose them on the tune half

The tune half is blocks 0, 2, 4 ... of four requests; the held-out half
is measured once, with what was chosen. A rule shown that was not
wanted costs half a hit; anything shown for a request with no rule
costs two.
"""

import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(next(HERE.glob("tawjih-ai-*"))))

from tawjihlib import calc, sci  # noqa: E402

DATA = next(HERE.glob("tawjih-ai-*")) / "tests" / "data" / \
    "related_requests.json"


def rows(part):
    d = json.loads(DATA.read_text(encoding="utf-8"))["requests"]
    return [x for i, x in enumerate(d) if (i // 4) % 2 == part]


def measure(items, hops, top, reg, rules, starts):
    m = {"shown": 0, "hits": 0, "some": 0, "wrong": 0,
         "with": sum(1 for x in items if x["want"]),
         "without": sum(1 for x in items if not x["want"])}
    for x in items:
        got = [y["rule"]["id"] for y in calc.related(
            starts[x["text"]], rules, hops, top, x["text"], reg)]
        if not x["want"]:
            m["wrong"] += bool(got)
            continue
        hit = len(set(got) & set(x["want"]))
        m["shown"] += len(got)
        m["hits"] += hit
        m["some"] += hit > 0
    return m


def score(m):
    return m["hits"] - 0.5 * (m["shown"] - m["hits"]) - 2 * m["wrong"]


def line(name, m):
    return ("%-24s wanted among shown %2d/%-2d  a wanted one shown %2d/%d  "
            "shown with no rule %d/%d" % (name, m["hits"], m["shown"],
                                          m["some"], m["with"], m["wrong"],
                                          m["without"]))


def main():
    reg, rules = sci.load_registry()[0], sci.load_rules()
    tune_rows, held = rows(0), rows(1)
    starts = {x["text"]: [r["id"] for _, r, _ in calc.match(
        x["text"], reg=reg, rules=rules)] for x in tune_rows + held}
    if "--tune" in sys.argv:
        best = max(((score(measure(tune_rows, h, t, reg, rules, starts)),
                     -h, -t, h, t) for h, t in
                    itertools.product((1, 2), (1, 2, 3, 4))))
        h, t = best[3], best[4]
        print("chosen on the tune half: hops %d, top %d" % (h, t))
        print(line("tune", measure(tune_rows, h, t, reg, rules, starts)))
        return
    print("hops %d, top %d" % (calc.HOPS, calc.RELATED_TOP))
    for name, part in (("tune", tune_rows), ("held out", held)):
        print(line(name, measure(part, calc.HOPS, calc.RELATED_TOP, reg,
                                 rules, starts)))


if __name__ == "__main__":
    main()
