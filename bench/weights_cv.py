"""The envelope's weights measured: the numbers of the paper
(tawjih-ai-0.04.0/docs/weights-paper.md), reproducible.

    python bench/weights_cv.py [--json]

It measures, on the labeled requests in tests/data:

  1. the 40 unseen requests, with the weights trained on the registry
     alone, then on the registry and the 100 tuned requests;
  2. five-fold cross-validation over all 140 (the weights retrained on
     four folds each time, a fixed shuffle);
  3. the requests where the rules and "both" disagree (for McNemar's test);

each with a 95% Wilson interval. The rules were tuned on the first 100
requests, so their numbers on those (and in the cross-validation) are
optimistic; the 40 unseen requests are the fair comparison.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
import math
import os
import random
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAWJIH = HERE.parent / "tawjih-ai-0.04.0"
sys.path.insert(0, str(TAWJIH))

from tawjihlib import sci, weights as W   # noqa: E402

DATA = TAWJIH / "tests" / "data"
KINDS = ("rules", "weights", "both")


def wilson(k, n, z=1.96):
    """The 95% Wilson score interval of k successes in n."""
    if not n:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def _file(d, name, rows):
    f = os.path.join(d, name)
    with open(f, "w", encoding="utf-8") as fh:
        json.dump({"requests": rows}, fh, ensure_ascii=False)
    return f


def measure(train_rows, test_rows, reg):
    """Counts (not shares) of top1, top3 and stage for rules, weights and
    both, with the weights trained on the registry and train_rows."""
    with tempfile.TemporaryDirectory() as d:
        data = [_file(d, "train.json", train_rows)] if train_rows else []
        w = W.train(None, data, reg)
        m = W.evaluate(w, _file(d, "test.json", test_rows), reg)
    n = len(test_rows)
    return {k: {x: round(v * n) for x, v in m[k].items()} for k in KINDS}, w


def main():
    reg, _ = sci.load_registry()
    tuned = json.loads((DATA / "sci_requests.json").read_text(
        encoding="utf-8"))["requests"]
    unseen = json.loads((DATA / "sci_requests_unseen.json").read_text(
        encoding="utf-8"))["requests"]
    out = {"registry": reg.get("version")}

    for name, rows in (("unseen, weights from the registry", []),
                       ("unseen, weights from the registry and tuned",
                        tuned)):
        c, _ = measure(rows, unseen, reg)
        out[name] = {k: dict(c[k], top1_ci=wilson(c[k]["top1"],
                                                    len(unseen)))
                     for k in KINDS}
        out[name]["n"] = len(unseen)

    rows = tuned + unseen
    random.Random(7).shuffle(rows)
    tot = {k: {"top1": 0, "top3": 0, "stage": 0} for k in KINDS}
    for i in range(5):
        test = rows[i::5]
        train = [r for j, r in enumerate(rows) if j % 5 != i]
        c, _ = measure(train, test, reg)
        for k in KINDS:
            for x in tot[k]:
                tot[k][x] += c[k][x]
    out["five-fold, all"] = {k: dict(tot[k], top1_ci=wilson(
        tot[k]["top1"], len(rows))) for k in KINDS}
    out["five-fold, all"]["n"] = len(rows)

    _, w = measure(tuned, [], reg)
    gained = lost = 0
    for r in unseen:
        loc = sci.locate(None, r["text"], reg)
        g = W.guess(w, r["text"], reg)
        rules = [p["discipline"] for p in loc["parts"]]
        both = rules or [p["discipline"] for p in g["parts"]]

        def ok(got):
            if not r["parts"]:
                return not got
            return bool(got) and got[0] in r["parts"]
        gained += ok(both) and not ok(rules)
        lost += ok(rules) and not ok(both)
    out["unseen, both against rules"] = {"both right, rules wrong": gained,
                                         "rules right, both wrong": lost}

    w = W.train(None, [str(DATA / "sci_requests.json"),
                       str(DATA / "sci_elements.json")], reg)
    e = W.evaluate(w, str(DATA / "sci_elements_unseen.json"), reg)
    out["elements, unseen"] = e["elements"]

    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    for name, m in out.items():
        if name == "registry":
            print("registry", m)
            continue
        print("\n" + name)
        if isinstance(m, dict) and "rules" in m:
            for k in KINDS:
                print("  %-8s top1 %3d/%d %s  top3 %3d  stage %3d" % (
                    k, m[k]["top1"], m["n"], m[k]["top1_ci"], m[k]["top3"],
                    m[k]["stage"]))
        else:
            print("  ", m)


if __name__ == "__main__":
    main()
