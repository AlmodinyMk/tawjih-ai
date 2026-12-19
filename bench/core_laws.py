# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""Is each core law of a discipline in the registry? bench/core_laws.json
lists them (drafted for the person to review); each is looked for in
English and in Arabic with Tawjih's matcher. Found: a rule among the
first three for either wording (the rule and its part are printed, so a
wrong match can be seen). Not found: a candidate for a drafted rule.

    python bench/core_laws.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(next(HERE.glob("tawjih-ai-*"))))

from tawjihlib import calc, sci  # noqa: E402


def main():
    reg, rules = sci.load_registry()[0], sci.load_rules()
    laws = json.loads((HERE / "bench" / "core_laws.json").read_text(
        encoding="utf-8"))["laws"]
    found = missing = 0
    for d, items in laws.items():
        for en, ar in items:
            got = [(pid, r["id"]) for q in (en, ar) for pid, r, _ in
                   calc.match(q, reg=reg, rules=rules)]
            if got:
                found += 1
                print("%s found    %-45s %s (%s)" % (d, en, got[0][1],
                                                     got[0][0]))
            else:
                missing += 1
                print("%s MISSING  %-45s %s" % (d, en, ar))
    print("found %d, missing %d" % (found, missing))


if __name__ == "__main__":
    main()
