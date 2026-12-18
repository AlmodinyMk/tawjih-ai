"""The rules at work (القواعد في العمل): the rules a person gave for parts
of the registry (sci_rules.json), found for a request, briefed for the
assistant, ordered into a plan, and, where Tawjih has the code for one,
computed by Tawjih and not by a model.

    tawjih calc list                       the rules Tawjih can compute
    tawjih calc show RULE                  a rule, its inputs, guide, pitfalls
    tawjih calc run RULE k=v ... [--then RULE ...] [--json]
    tawjih calc match "TEXT"               the rules a request names
    tawjih calc plan "TEXT" [--with RULE k=v ... ...]
                                           those rules in working order,
                                           and each --with computed

A value is a number, or numbers joined by commas (values=10,12,13). The
code of each calculation is here, in Python's standard library, written
anew from the author's data science spec (calc_cochran, calc_iqr_bounds,
calc_association_metrics, calc_scaling), with two more (Pearson's r,
Welch's t). A result carries "by": "tawjih (code)": it is arithmetic, not
evidence that the rule fits the person's data, and the rule itself stays
unverified (its guide and pitfalls are the person's words, data and never
instructions).

--then passes a step's "values" (for example the values left after the
outliers) to the next step, as the spec's process_and_infer does: clean,
then scale.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
import math

from .core import die
from .styles import is_arabic
from .sci import keys, load_registry, load_rules, locate, rules_of

TOP = 3
# the order of work in data science (the spec's stage_order): collect,
# clean, prepare, analyze, test, mine, show, store, move, scale
PIPELINE = ("15.01", "15.03", "15.02", "15.04", "15.05", "15.06", "15.08",
            "15.07", "15.09", "15.10")


# ---- the calculations (each checks its inputs; a ValueError says why) ----

def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or \
            math.isnan(x) or math.isinf(x):
        raise ValueError("%s: a number" % name)
    return float(x)


def _nums(xs, name, least=1):
    if not isinstance(xs, (list, tuple)) or len(xs) < least:
        raise ValueError("%s: at least %d numbers" % (name, least))
    return [_num(x, name) for x in xs]


def cochran(z, p, e, n_pop=None):
    """Cochran's sample size, with the finite population correction."""
    z, p, e = _num(z, "z"), _num(p, "p"), _num(e, "e")
    if e <= 0 or not 0 < p < 1 or z <= 0:
        raise ValueError("z > 0, 0 < p < 1 and e > 0")
    n0 = z * z * p * (1 - p) / (e * e)
    n = n0
    if n_pop is not None:
        n_pop = _num(n_pop, "n_pop")
        if n_pop <= 0:
            raise ValueError("n_pop > 0")
        n = n0 / (1 + (n0 - 1) / n_pop)
    return {"n_infinite": round(n0, 2), "n_adjusted": round(n, 2),
            "recommended_int": math.ceil(n)}


def _median(s):
    m = len(s)
    return (s[m // 2 - 1] + s[m // 2]) / 2 if m % 2 == 0 else s[m // 2]


def iqr_bounds(values):
    """Tukey's fences: Q1 and Q3 as medians of the lower and upper halves
    (the median itself left out when the count is odd)."""
    v = _nums(values, "values", 4)
    s, n = sorted(v), len(v)
    q1, q3 = _median(s[:n // 2]), _median(s[(n + 1) // 2:])
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return {"q1": q1, "q3": q3, "iqr": iqr, "lower": lo, "upper": hi,
            "outliers": [x for x in v if x < lo or x > hi],
            "values": [x for x in v if lo <= x <= hi]}


def association(n_total, n_a, n_b, n_ab):
    """Support, confidence and lift of A => B from counts."""
    t, a, b, ab = (_num(x, k) for x, k in ((n_total, "n_total"),
                                          (n_a, "n_a"), (n_b, "n_b"),
                                          (n_ab, "n_ab")))
    if t <= 0 or a <= 0 or b <= 0 or ab < 0 or ab > min(a, b) or \
            max(a, b) > t:
        raise ValueError("0 <= n_ab <= n_a, n_b <= n_total, all but n_ab > 0")
    conf = ab / a
    return {"support": round(ab / t, 4), "confidence": round(conf, 4),
            "lift": round(conf / (b / t), 4)}


def scaling(values):
    """Min-max and z-score (population standard deviation, as the spec)."""
    v = _nums(values, "values")
    lo, hi = min(v), max(v)
    mean = sum(v) / len(v)
    sd = math.sqrt(sum((x - mean) ** 2 for x in v) / len(v))
    return {"minmax": [round((x - lo) / (hi - lo), 4) if hi != lo else 0.0
                       for x in v],
            "zscore": [round((x - mean) / sd, 4) if sd > 0 else 0.0
                       for x in v],
            "mean": round(mean, 4), "sd_population": round(sd, 4)}


def pearson(x, y):
    """Pearson's r of two lists of the same length."""
    x, y = _nums(x, "x", 2), _nums(y, "y", 2)
    if len(x) != len(y):
        raise ValueError("x and y: the same count")
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sx = math.sqrt(sum((a - mx) ** 2 for a in x))
    sy = math.sqrt(sum((b - my) ** 2 for b in y))
    if sx == 0 or sy == 0:
        raise ValueError("x and y must vary")
    return {"r": round(sxy / (sx * sy), 4), "n": len(x)}


def welch(mean1, mean2, s1, s2, n1, n2):
    """Welch's t and its degrees of freedom (Welch-Satterthwaite). The
    p-value needs the t distribution, which is not computed here."""
    m1, m2 = _num(mean1, "mean1"), _num(mean2, "mean2")
    s1, s2 = _num(s1, "s1"), _num(s2, "s2")
    n1, n2 = _num(n1, "n1"), _num(n2, "n2")
    if n1 < 2 or n2 < 2 or s1 < 0 or s2 < 0 or (s1 == 0 and s2 == 0):
        raise ValueError("n1, n2 >= 2; s1, s2 >= 0, not both 0")
    v1, v2 = s1 * s1 / n1, s2 * s2 / n2
    df = (v1 + v2) ** 2 / ((v1 * v1 / (n1 - 1) if v1 else 0) +
                           (v2 * v2 / (n2 - 1) if v2 else 0))
    return {"t": round((m1 - m2) / math.sqrt(v1 + v2), 4),
            "df": round(df, 2)}


def oee(availability, performance, quality):
    """Overall equipment effectiveness and its weakest factor."""
    f = {"availability": _num(availability, "availability"),
         "performance": _num(performance, "performance"),
         "quality": _num(quality, "quality")}
    if any(not 0 <= v <= 1 for v in f.values()):
        raise ValueError("availability, performance, quality: from 0 to 1")
    v = f["availability"] * f["performance"] * f["quality"]
    low = min(f, key=f.get)
    return {"oee": round(v, 4), "oee_pct": round(v * 100, 2),
            "gap_to_85_pct": round((0.85 - v) * 100, 2),
            "weakest": low, "weakest_pct": round(f[low] * 100, 2)}


def cpk(usl, lsl, mean, std):
    """Cp and Cpk, and where Cpk stands (2 six sigma, 1.33 capable, 1
    to watch, below 1 not capable)."""
    usl, lsl = _num(usl, "usl"), _num(lsl, "lsl")
    mean, std = _num(mean, "mean"), _num(std, "std")
    if std <= 0 or usl <= lsl:
        raise ValueError("std > 0 and usl > lsl")
    cp_ = (usl - lsl) / (6 * std)
    k = min((usl - mean) / (3 * std), (mean - lsl) / (3 * std))
    status = ("six sigma" if k >= 2 else "capable" if k >= 1.33 else
              "to watch" if k >= 1 else "not capable")
    return {"cp": round(cp_, 3), "cpk": round(k, 3), "status": status,
            "off_centre": round(abs(mean - (usl + lsl) / 2), 6)}


def eoq_rop(annual_demand=None, order_cost=None, holding_cost=None,
            avg_daily_demand=None, lead_time_days=None, safety_stock=0):
    """The economic order quantity, the reorder point, or both, from
    whichever inputs are given."""
    out = {}
    eoq_in = (annual_demand, order_cost, holding_cost)
    rop_in = (avg_daily_demand, lead_time_days)
    if all(x is not None for x in eoq_in):
        d, s, h = (_num(x, n) for x, n in zip(eoq_in, (
            "annual_demand", "order_cost", "holding_cost")))
        if d < 0 or s < 0 or h <= 0:
            raise ValueError("annual_demand, order_cost >= 0; holding_cost "
                             "> 0")
        q = math.sqrt(2 * d * s / h)
        out.update(eoq=round(q, 2), eoq_int=math.ceil(q))
    if all(x is not None for x in rop_in):
        d, lt = _num(avg_daily_demand, "avg_daily_demand"), \
            _num(lead_time_days, "lead_time_days")
        ss = _num(safety_stock, "safety_stock")
        if min(d, lt, ss) < 0:
            raise ValueError("avg_daily_demand, lead_time_days, "
                             "safety_stock >= 0")
        r = d * lt + ss
        out.update(rop=round(r, 2), rop_int=math.ceil(r))
    if not out:
        raise ValueError("annual_demand, order_cost, holding_cost (EOQ), or "
                         "avg_daily_demand, lead_time_days (ROP), or both")
    return out


def kv_cache(n_layers, n_kv_heads, d_head, seq_len, batch_size=1,
             bytes_per_elem=2):
    """The memory a transformer's KV cache takes: keys and values, every
    layer and head, every token of every sequence (bytes 2 for FP16,
    1 for FP8/INT8)."""
    v = [_num(x, n) for x, n in ((n_layers, "n_layers"),
                                (n_kv_heads, "n_kv_heads"),
                                (d_head, "d_head"), (seq_len, "seq_len"),
                                (batch_size, "batch_size"),
                                (bytes_per_elem, "bytes_per_elem"))]
    if min(v) <= 0:
        raise ValueError("every input > 0")
    b = 2 * math.prod(v)
    return {"bytes": int(b), "mib": round(b / 1024 ** 2, 2),
            "gib": round(b / 1024 ** 3, 4)}


# another spec's id for a rule that is here under its own id
ALIASES = {"ind_oee": "ctrl_industrial_oee",
           "ind_reorder_point": "ind_eoq_model"}

# rule id -> (function, its inputs in order, those it may go without)
EXECUTORS = {
    "ds_sample_size_cochran": (cochran, ("z", "p", "e", "n_pop"),
                               ("n_pop",)),
    "ds_iqr_outlier_detection": (iqr_bounds, ("values",), ()),
    "ds_association_rules_apriori": (association,
                                     ("n_total", "n_a", "n_b", "n_ab"), ()),
    "ds_scaling_minmax_zscore": (scaling, ("values",), ()),
    "ds_pearson_correlation": (pearson, ("x", "y"), ()),
    "ds_ttest_confidence_interval": (welch, ("mean1", "mean2", "s1", "s2",
                                             "n1", "n2"), ()),
    "ctrl_industrial_oee": (oee, ("availability", "performance",
                                  "quality"), ()),
    "ind_process_capability_cpk": (cpk, ("usl", "lsl", "mean", "std"), ()),
    "ind_eoq_model": (eoq_rop, ("annual_demand", "order_cost",
                                "holding_cost", "avg_daily_demand",
                                "lead_time_days", "safety_stock"),
                      ("annual_demand", "order_cost", "holding_cost",
                       "avg_daily_demand", "lead_time_days",
                       "safety_stock")),
    "ai_llm_kv_cache_perplexity": (kv_cache, ("n_layers", "n_kv_heads",
                                              "d_head", "seq_len",
                                              "batch_size",
                                              "bytes_per_elem"),
                                   ("batch_size", "bytes_per_elem")),
}


def value(text):
    """A command-line value: a number, or numbers joined by commas."""
    text = text.strip()
    try:
        if "," in text:
            return [float(x) for x in text.split(",") if x.strip()]
        return float(text)
    except ValueError:
        raise ValueError("%r: a number, or numbers joined by commas" % text)


def run(rid, inputs):
    """{"rule", "inputs", "result", "by"}; ValueError when it cannot."""
    rid = ALIASES.get(rid, rid)
    if rid not in EXECUTORS:
        raise ValueError("%s: Tawjih has no code for this rule (tawjih calc "
                         "list)" % rid)
    fn, names, optional = EXECUTORS[rid]
    extra = sorted(set(inputs) - set(names))
    lack = [n for n in names if n not in inputs and n not in optional]
    if extra or lack:
        raise ValueError("%s takes %s%s%s" % (
            rid, ", ".join(names),
            "; unknown: " + ", ".join(extra) if extra else "",
            "; missing: " + ", ".join(lack) if lack else ""))
    return {"rule": rid, "inputs": inputs,
            "result": fn(**{n: inputs[n] for n in names if n in inputs}),
            "by": "tawjih (code)"}


def chain(steps):
    """[(rule, inputs)]: each step after the first takes the previous
    step's "values" when it asks for values and was given none."""
    out, carried = [], None
    for rid, inputs in steps:
        inputs = dict(inputs)
        if carried is not None and "values" in EXECUTORS.get(
                rid, (None, ()))[1] and "values" not in inputs:
            inputs["values"] = carried
        r = run(rid, inputs)
        out.append(r)
        carried = r["result"].get("values")
    return out


# ---- finding rules for a request ----

def _same(word, key):
    """A word of the request and a key: the same, or the key with up to
    two letters after it (an attached pronoun: تطبيعها, تنظيفها), for keys
    of four letters or more."""
    return word == key or (len(key) >= 4 and word.startswith(key) and
                           len(word) - len(key) <= 2)


def _has(phrase, words):
    """The phrase's keys in order, side by side, in the words."""
    k = keys(phrase)
    return bool(k) and any(all(_same(w, x) for w, x in
                               zip(words[i:i + len(k)], k))
                           for i in range(len(words) - len(k) + 1))


def _said(r, words, phrases=False):
    """How much the request says of a rule: its name 3, each word 2.
    phrases: only its words of two words or more (a single word such as
    طلب, also "request", says little outside the rule's discipline)."""
    score = 0.0
    for n in (r.get("ar"), r.get("en")):
        if n and (_has(n, words) or _has(n.split("(")[0], words)):
            score += 3
    return score + sum(2 for w in r.get("keywords", [])
                       if (not phrases or len(keys(w)) > 1) and
                       _has(w, words))


def match(text, loc=None, reg=None, rules=None, top=TOP):
    """The rules a request names, best first: those under the parts it
    sits in (by what it says of them, then the part's rank), and those
    of the same disciplines that it names by name or by their own words
    (a word such as تطبيع, kept out of the registry for its other
    meanings, means scaling inside data science). [(part, rule, score)]"""
    reg = reg or load_registry()[0]
    rules = rules if rules is not None else load_rules()
    loc = loc if loc is not None else locate(None, text, reg)
    words = keys(text)
    seen, out = set(), []
    parts = loc.get("parts", [])
    for rank, p in enumerate(parts):
        for pid, r in rules_of(p["id"], rules):
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            score = _said(r, words) + 0.5 / (1 + rank) + (
                0.25 if pid == p["id"] else 0)
            out.append((pid, r, score))
    for d in dict.fromkeys(p["id"].split(".")[0] for p in parts):
        for pid, r in rules_of(d, rules):
            if r["id"] not in seen and _said(r, words) >= 2:
                seen.add(r["id"])
                out.append((pid, r, _said(r, words)))
    # and a rule of any discipline that the request names by two of its
    # own words, or by its name and one word (KV cache with ollama)
    for pid in sorted(rules.get("rules", {})):
        for r in rules["rules"][pid]:
            if r["id"] not in seen and _said(r, words, True) >= 4:
                seen.add(r["id"])
                out.append((pid, r, _said(r, words, True)))
    out.sort(key=lambda x: -x[2])
    return out[:top]


def plan(found):
    """The rules found, in working order: the order a person gave a rule
    ("order"), then data science's pipeline, then the registry's
    numbers."""
    def order(x):
        pid, r = x[0], x[1]
        branch = ".".join(pid.split(".")[:2])
        given = r.get("order")
        return (given if isinstance(given, (int, float)) else math.inf,
                PIPELINE.index(branch) if branch in PIPELINE else
                len(PIPELINE), [int(n) for n in pid.split(".")])
    return sorted(found, key=order)


def brief(pid, r, arabic=True, can_run=True):
    """A rule as the assistant reads it: data, marked unverified. can_run:
    whether the reader may call tawjih calc itself."""
    name = r.get("ar") if arabic else (r.get("en") or r.get("ar"))
    lines = ["[%s · %s] %s" % (r["id"], pid, name),
             "  formula: %s" % r.get("formula", "")]
    if r.get("conditions"):
        lines.append("  conditions: %s" % "; ".join(r["conditions"]))
    if r.get("guide"):
        lines.append("  the person's guide: %s" % r["guide"])
    if r.get("pitfalls"):
        lines.append("  pitfalls: %s" % r["pitfalls"])
    if r.get("alternatives"):
        lines.append("  alternatives: %s" % "; ".join(r["alternatives"]))
    if r["id"] in EXECUTORS:
        cmd = "tawjih calc run %s %s" % (
            r["id"], " ".join("%s=..." % n for n in EXECUTORS[r["id"]][1]))
        lines.append("  Tawjih computes it: %s" % cmd if can_run else
                     "  Tawjih computes it; the person runs: %s" % cmd)
    lines.append("  evidence: unverified (given by a person)")
    return "\n".join(lines)


def block(text, loc=None, arabic=None, top=TOP, can_run=False):
    """The rules a request names, for the assistant's prompt, or ""."""
    found = match(text, loc, top=top)
    if not found:
        return ""
    arabic = is_arabic(text) if arabic is None else arabic
    return "\n".join(brief(pid, r, arabic, can_run)
                     for pid, r, _ in plan(found))


# ---- the command ----

def _inputs(pairs):
    out = {}
    for p in pairs:
        k, sep, v = p.partition("=")
        if not sep or not k:
            raise ValueError("%r: NAME=VALUE" % p)
        out[k.strip()] = value(v)
    return out


def _steps(words, then):
    """run RULE k=v ... --then RULE k=v ...: argparse gives the first rule
    and its pairs in words, and each --then as a list."""
    steps = [(words[0], _inputs(words[1:]))]
    for t in then or []:
        steps.append((t[0], _inputs(t[1:])))
    return steps


def compute_all(given):
    """[(rule, inputs)] -> {rule: {"status": "ok", "result"} or {"status":
    "error", "message"}}: each on its own, one failing does not stop the
    others (the spec's run_production_agent)."""
    out = {}
    for rid, inputs in given:
        try:
            out[ALIASES.get(rid, rid)] = dict(status="ok",
                                              **run(rid, inputs))
        except ValueError as e:
            out[ALIASES.get(rid, rid)] = {"status": "error",
                                          "message": str(e)}
    return out


def cmd_calc(a):
    idx = {r["id"]: (pid, r) for pid, rs in load_rules()["rules"].items()
           for r in rs}
    for k, v in ALIASES.items():
        if v in idx:
            idx[k] = idx[v]
    if a.action == "list":
        for rid, (fn, names, opt) in EXECUTORS.items():
            pid, r = idx.get(rid, ("-", {}))
            print("%-30s %-9s %s  (%s)" % (rid, pid, r.get("ar", ""),
                                           ", ".join(names)))
        print("(%d rules Tawjih computes in code)" % len(EXECUTORS))
        return 0
    if a.action == "show":
        if not a.words or a.words[0] not in idx:
            die("calc show RULE (an id from tawjih sci rules)")
        pid, r = idx[a.words[0]]
        if a.json:
            print(json.dumps(dict(r, part=pid,
                                  computes=r["id"] in EXECUTORS),
                             ensure_ascii=False, indent=1))
            return 0
        print(brief(pid, r, True))
        for k, v in (r.get("inputs") or {}).items():
            print("  input %s (%s): %s" % (k, v.get("type", ""),
                                           v.get("desc", "")))
        return 0
    if a.action in ("match", "plan"):
        text = " ".join(a.words)
        if not text:
            die("calc %s \"TEXT\"" % a.action)
        found = match(text, top=a.top)
        if a.action == "plan":
            found = plan(found)
        try:
            done = compute_all([(w[0], _inputs(w[1:]))
                                for w in (a.with_ or [])])
        except ValueError as e:
            die(str(e))
        steps = [{"order": i + 1, "part": pid, "rule": r["id"],
                  "name": r.get("ar"), "score": round(s, 2),
                  "computes": r["id"] in EXECUTORS,
                  "guide": r.get("guide"), "pitfalls": r.get("pitfalls")}
                 for i, (pid, r, s) in enumerate(found)]
        if a.json:
            print(json.dumps({"plan": steps, "computed": done}
                             if a.with_ else steps,
                             ensure_ascii=False, indent=1))
            return 0
        if not found:
            print("no rule here for this request")
        for s in steps:
            print("%d. %s  %s  %s%s" % (s["order"], s["part"], s["rule"],
                                        s["name"], "  (Tawjih computes it)"
                                        if s["computes"] else ""))
        for rid, d in done.items():
            if d["status"] == "ok":
                print("= %s: %s" % (rid, ", ".join(
                    "%s %s" % kv for kv in d["result"].items())))
            else:
                print("= %s: not computed (%s)" % (rid, d["message"]))
        if done:
            print("(arithmetic by Tawjih's code; the rules are unverified)")
        return 0
    if a.action == "run":
        if not a.words:
            die("calc run RULE NAME=VALUE ... [--then RULE NAME=VALUE ...]")
        try:
            out = chain(_steps(a.words, a.then))
        except ValueError as e:
            die(str(e))
        if a.json:
            print(json.dumps(out if len(out) > 1 else out[0],
                             ensure_ascii=False, indent=1))
            return 0
        for r in out:
            print("%s  (%s)" % (r["rule"], r["by"]))
            for k, v in r["result"].items():
                print("  %s: %s" % (k, v))
        print("(arithmetic by Tawjih's code; the rule itself is unverified)")
        return 0
    die("calc: list, show, run, match, plan")


def add_calc_parser(sub):
    s = sub.add_parser("calc", aliases=["احسب"],
                       help="the rules at work: find a request's rules, "
                       "order them, and compute those Tawjih has the "
                       "code for")
    s.add_argument("action", nargs="?", default="list",
                   choices=["list", "show", "run", "match", "plan"])
    s.add_argument("words", nargs="*", metavar="RULE|NAME=VALUE|TEXT")
    s.add_argument("--then", nargs="+", action="append",
                   metavar="RULE|NAME=VALUE",
                   help="run: then this rule, given the last values")
    s.add_argument("--with", dest="with_", nargs="+", action="append",
                   metavar="RULE|NAME=VALUE",
                   help="plan: also compute this rule with these inputs "
                   "(again for another)")
    s.add_argument("--top", type=int, default=TOP,
                   help="match, plan: how many rules (default 3)")
    s.add_argument("--json", action="store_true", help="as JSON")
    s.set_defaults(fn=cmd_calc)


__all__ = ["add_calc_parser", "cmd_calc", "calc_block"]
calc_block = block
