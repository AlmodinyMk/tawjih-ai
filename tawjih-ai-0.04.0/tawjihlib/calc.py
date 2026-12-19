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

import ast
import json
from collections import Counter
import math
import operator
import re

from .core import die
from .styles import is_arabic
from .sci import audit, keys, load_registry, load_rules, locate, \
    math_suggestions, refs_of, rule_index, rules_of, shared
from .study import FUNCS, UNI, evaluate, lib, to_python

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


def irr(cash_flows):
    """The rate r at which the net present value of the cash flows (year
    0 first, an investment negative) is zero, found by bisection on
    -99% .. 1000%; with NPV at 10% and the payback year. ValueError when
    the flows do not change sign or no rate in the range gives zero."""
    cf = _nums(cash_flows, "cash_flows", 2)
    if not (min(cf) < 0 < max(cf)):
        raise ValueError("cash_flows: an investment (negative) and returns "
                         "(positive)")

    def npv(r):
        return sum(c / (1 + r) ** t for t, c in enumerate(cf))
    lo, hi = -0.99, 10.0
    if npv(lo) * npv(hi) > 0:
        raise ValueError("cash_flows: no rate between -99% and 1000% "
                         "gives NPV 0")
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    total, payback = 0.0, None
    for t, c in enumerate(cf):
        total += c
        if payback is None and total >= 0 and t > 0:
            payback = t
    return {"irr": round((lo + hi) / 2, 6),
            "irr_percent": round((lo + hi) / 2 * 100, 4),
            "npv_at_10_percent": round(npv(0.10), 4),
            "payback_year": payback}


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
           "ind_reorder_point": "ind_eoq_model",
           # names the person's files use for a rule here (sci registry
           # --check showed them; the person agreed, 2026-12-19)
           "econ_breakeven": "econ_break_even",
           "xdisc_bayes_theorem": "prob_bayes_theorem",
           "bio_michaelis_menten_pcr": "bio_michaelis_menten",
           "pm_fair_research_data": "rpm_research_data",
           "rd_experimental_design_loop": "rd_method_experimental_design",
           "xdisc_exp_error_analysis": "rd_meas_error_analysis",
           "rd_measurement_analysis": "rd_meas_error_analysis",
           "mech_stress_strain": "mat_stress_strain",
           "ee_power_factor": "energy_power_factor",
           "mat_selection_ashby": "mat_ashby_selection"}

# rule id -> (function, its inputs in order, those it may go without)
EXECUTORS = {
    "ds_sample_size_cochran": (cochran, ("z", "p", "e", "n_pop"),
                               ("n_pop",)),
    "ds_iqr_outlier_detection": (iqr_bounds, ("values",), ()),
    "econ_irr": (irr, ("cash_flows",), ()),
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
    if re.fullmatch(r"[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?\s*[^\d\s,.].*",
                    text) and not re.fullmatch(
                        r"[-+]?\d+(?:\.\d+)?e[-+]?\d+", text):
        return text                     # a value with its unit: run reads it
    try:
        if "," in text:
            return [float(x) for x in text.split(",") if x.strip()]
        return float(text)
    except ValueError:
        raise ValueError("%r: a number, or numbers joined by commas" % text)


def run(rid, inputs, want=None):
    """{"rule", "inputs", "result", "by"}; ValueError when it cannot. A
    rule without code of its own is computed from its formula (solve)."""
    rid = ALIASES.get(rid, rid)
    if rid not in EXECUTORS:
        idx = rule_index()
        if rid not in idx:
            raise ValueError("%s: no such rule (tawjih sci rules)" % rid)
        rule = idx[rid][1]
        notes = []
        if kelvin(rule):
            for k, v in list(inputs.items()):
                if isinstance(v, str) and temperature(v) is not None:
                    notes.append("%s = %s K" % (v, round(temperature(v),
                                                         4)))
                    inputs[k] = temperature(v)
        for k, v in list(inputs.items()):
            if isinstance(v, str):
                inputs[k], note = si(v, rule)
                notes.append(note)
        out = solve(rule, inputs, want)
        out["units"] = notes
        out["result"] = out.pop("values")
        return out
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


# ---- any rule's formula, read and solved (formula = Tawjih's reading) ----

# what makes an equation not plain algebra: derivatives, integrals, sums,
# vectors, sets, logic, or a plus-minus that is two formulas in one
NOT_ALGEBRA = re.compile(
    r"[∂∇∫∑∏∀∃∈∉⊆∪∩≡±∓→⇒⇔⟨⟩|\[\]{}'′″]|=>|<=>|->|\bd\w*\s*/\s*d\w|"
    r"\b(?:lim|max_|min_|argmin|argmax|mod|gcd|lcm|E\[|P\(|C\(|Var|Cov)\b|"
    r"\b(?:if|iff|for|where|with|and|or|has|is|choose|Every|No|Any)\b",
    re.I)
COMPARE = re.compile(r"(<=|>=|!=|==|≤|≥|≠|<|>)")
OPS = {"<=": "le", ">=": "ge", "!=": "ne", "==": "eq", "≤": "le", "≥": "ge",
       "≠": "ne", "<": "lt", ">": "gt"}
# physical constants: named in a hint when a rule needs one, never used
# unless the person gives it (F is a force or Faraday's constant, ...)
CONSTANTS = {"g": "9.80665 m/s² (gravity at the surface of the Earth)",
             "R": "8.314462618 J/(mol·K) (the gas constant)",
             "c": "299792458 m/s (light in a vacuum)",
             "h": "6.62607015e-34 J·s (Planck)",
             "k_B": "1.380649e-23 J/K (Boltzmann)",
             "G": "6.6743e-11 N·m²/kg² (gravitation)",
             "F": "96485.33212 C/mol (Faraday), if F is not a force here",
             "sigma": "5.670374419e-8 W/(m²·K⁴) (Stefan-Boltzmann)"}


MATRIX = re.compile(r"\^\s*T\b|\^\s*\(\s*-\s*1\s*\)|\u0307|ẋ|q̇|q̈")


def _py(side):
    """A side of an equation as Python, or None: not when it is not plain
    algebra, when a name came apart in the reading (n_t2g read as n_t2 *
    g), or when a name is not a plain one (Σ, a matrix)."""
    side = side.strip()
    if not side or NOT_ALGEBRA.search(side) or MATRIX.search(side):
        return None
    # a unit in brackets after a name is a note: BW (Bytes/s)
    side = re.sub(r"(?<=\w)\s+\((?=[^()]*[/ ])[^()*+\-]*\)", "", side)
    side = re.sub(r"[ΔΔ∆](?=[A-Za-z])", "Delta_", side)
    try:
        out = to_python(side)
    except ValueError:
        return None
    plain = to_python_names(side)
    for n in _names(out, True):
        if not n.isascii() or (n not in plain and n not in (
                "e", "lam", "Delta", "pi")):
            return None
    return out


def to_python_names(side):
    """The names written in a side, as study's reader spells them."""
    t = side
    for a_, b_ in UNI.items():
        if a_.isalpha():
            t = t.replace(a_, b_)
    t = t.replace("lambda_", "lam")
    return set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", t))


def _names(pyexpr, with_e=False):
    """The names a Python expression needs: names_in, and e too unless
    the formula raises e to a power (then e is Euler's number)."""
    tree = ast.parse(pyexpr, mode="eval")
    out = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and
           n.id not in FUNCS and n.id != "pi"}
    if not with_e:
        out.discard("e")
    return sorted(out)


def equations(rule):
    """The rule's formula as plain equations: [(left, right, text)] in
    Python, each side checked by study's reader. A chain a = b = c gives
    every pair; what is not algebra is left out (reported by read_rule)."""
    formula = rule.get("formula", "")
    euler = bool(re.search(r"\be\s*\^", formula))
    out, seen = [], set()
    for piece in re.split(r";|\s{2,}\(", formula):
        piece = re.sub(r"\((?:1D|SI|Turning|Laplace|Poisson|Incompressible)"
                       r"[^)]*\)", " ", piece)
        piece = re.sub(r"^\s*[A-Za-z][\w ]{0,20}:\s*", "", piece)
        sides = [x for x in re.split(r"(?<![<>!=])=(?!=)", piece)]
        if len(sides) < 2 or COMPARE.search(piece.replace("=", "")):
            continue
        approx = "≈" in piece
        sides = [x.replace("≈", "=") for x in sides]
        pys = [_py(x) for x in sides]
        for i in range(len(sides)):
            for j in range(i + 1, len(sides)):
                if pys[i] and pys[j] and len(set(_names(pys[i], True)) |
                                             set(_names(pys[j], True))) > 1 \
                        and (pys[i], pys[j]) not in seen:
                    seen.add((pys[i], pys[j]))
                    out.append({"left": pys[i], "right": pys[j],
                                "text": "%s = %s" % (sides[i].strip(),
                                                     sides[j].strip()),
                                "approx": approx, "euler": euler})
    return out


def variables(rule):
    """Every name the rule's equations use."""
    names = set()
    for q in equations(rule):
        names |= set(_names(q["left"], not q["euler"])) | \
            set(_names(q["right"], not q["euler"]))
    return sorted(names)


def _f(q, known, x=None, name=None):
    env = dict(known)
    if name is not None:
        env[name] = x
    if not q["euler"] and "e" not in env and "e" in _names(
            q["left"], True) + _names(q["right"], True):
        raise KeyError("e")
    return evaluate(q["left"], env) - evaluate(q["right"], env)


def _roots(fn):
    """The real roots of fn, by its sign changes over 0 and ±10^-12 ..
    ±10^12 (eight points a decade), each closed by bisection."""
    xs = sorted({0.0} | {s * 10 ** (k / 8) for k in range(-96, 97)
                         for s in (1, -1)})
    vals = []
    for x in xs:
        try:
            v = fn(x)
            vals.append((x, v if isinstance(v, (int, float)) and
                         math.isfinite(v) else None))
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            vals.append((x, None))
    out = []
    for (a, fa), (b, fb) in zip(vals, vals[1:]):
        if fa is None or fb is None:
            continue
        if fa == 0:
            out.append(a)
            continue
        if fa * fb > 0:
            continue
        for _ in range(200):
            m = (a + b) / 2
            try:
                fm = fn(m)
            except (ValueError, ZeroDivisionError, OverflowError):
                break
            if fa * fm <= 0:
                b, fb = m, fm
            else:
                a, fa = m, fm
        x = (a + b) / 2
        try:                            # a jump (1/x at 0) is no root
            if abs(fn(x)) <= 1e-6 * (1 + max(abs(fa), abs(fb))):
                out.append(x)
        except (ValueError, ZeroDivisionError, OverflowError):
            pass
    uniq = []
    for x in out:
        if not any(abs(x - y) <= 1e-9 * (1 + abs(y)) for y in uniq):
            uniq.append(x)
    return uniq


def _sympy_roots(q, known, x):
    """With SymPy (when installed and not turned off): the equation
    solved for x by symbols, its forms and real values given the known
    ones; None without SymPy or when it cannot."""
    sp = lib("sympy")
    if sp is None:
        return None
    text = q["left"] + " " + q["right"]
    if re.search(r"\*\*\s*\(?\s*-?\d*\.\d", text) or \
            len(re.findall(r"[-+*/]", text)) > 24:
        return None             # SymPy can hang on these: numbers then
    try:
        names = set(_names(q["left"], not q["euler"])) | \
            set(_names(q["right"], not q["euler"]))
        local = {n: sp.Symbol(n) for n in names}
        local.update({"sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos,
                      "tan": sp.tan, "log": sp.log, "ln": sp.log,
                      "exp": sp.exp, "abs": sp.Abs, "pi": sp.pi,
                      "log10": lambda v: sp.log(v, 10),
                      "log2": lambda v: sp.log(v, 2), "min": sp.Min,
                      "max": sp.Max, "floor": sp.floor,
                      "ceil": sp.ceiling})
        if q["euler"]:
            local["e"] = sp.E
        parse = __import__("sympy.parsing.sympy_parser",
                           fromlist=["parse_expr"]).parse_expr
        expr = parse(q["left"], local_dict=local) - \
            parse(q["right"], local_dict=local)
        sym = local[x]
        forms = sp.solve(expr, sym)
        subs = {local[k]: v for k, v in known.items() if k in local}
        vals = []
        for f in forms:
            v = complex(f.subs(subs).evalf())
            if abs(v.imag) <= 1e-12 * (1 + abs(v.real)):
                vals.append(v.real)
        if not vals:
            return None
        return {"values": vals, "forms": ["%s = %s" % (x, f)
                                          for f in forms]}
    except Exception:                   # SymPy could not: numbers then
        return None


def temperature(text):
    """25C, 77F or 298.15K as kelvin, or None when it carries no unit."""
    m = re.fullmatch(r"\s*([-+]?\d+(?:\.\d+)?)\s*°?\s*([CFK])\s*", text)
    if not m:
        return None
    v, u = float(m.group(1)), m.group(2)
    return v + 273.15 if u == "C" else (v - 32) * 5 / 9 + 273.15 \
        if u == "F" else v


# a rule that names its own units: a value's unit is not turned into SI
OWN_UNITS = re.compile(r"km/h|mm/h|m/min|\bmil\b|mil²|\bRPM\b|\bkWh\b|"
                       r"\bmAh\b|\bppm\b|km²|\bdBm?\b|\bmph\b|\bft\b|"
                       r"°C|\bin (?:hours|minutes|days|liters)\b", re.I)


def si(text, rule):
    """A value with its unit (100 km/h, 2.5 kg, 3 mA) in SI with Pint
    (when installed and not turned off): (number, "100 km/h = 27.78
    m/s"). ValueError when there is no Pint, the unit is not known, or the
    rule names units of its own."""
    if OWN_UNITS.search(" ".join(rule.get("conditions", [])) + " " +
                        rule.get("formula", "")):
        raise ValueError("%s names its own units: give %r as a number in "
                         "them" % (rule["id"], text))
    pint = lib("pint")
    if pint is None:
        raise ValueError("%r: a unit is read with Pint (pip install pint), "
                         "or give the number in SI" % text)
    try:
        q = pint.UnitRegistry().Quantity(text).to_base_units()
    except Exception as e:
        raise ValueError("%r: not a quantity Pint reads (%s)" % (text, e))
    return float(q.magnitude), "%s = %s %s" % (text, round(q.magnitude, 10),
                                               format(q.units, "~"))


def kelvin(rule):
    """Whether the rule asks for temperatures in kelvin."""
    return bool(re.search(r"kelvin|\bin K\b", " ".join(
        rule.get("conditions", [])) + " " + rule.get("formula", ""), re.I))


def check_conditions(rule, known):
    """Each condition clause that is only a comparison of the rule's
    names, checked: [(clause, True/False/None)]; None when it names what
    is not known or is not only a comparison (it stays the person's to
    read). Temperatures must be above 0 K when the rule asks for
    kelvin."""
    out = []
    for c in rule.get("conditions", []):
        bits = [b_.strip() for b_ in re.split(r",|;|\band\b", c)]
        if not all(COMPARE.search(b_) for b_ in bits if b_):
            bits = [c.strip()]          # a sentence: kept whole
        for clause in bits:
            clause = clause.strip()
            parts = COMPARE.split(clause)
            rest = COMPARE.sub(" ", clause)
            for n in sorted(set(known) | set(FUNCS) | {"pi"}, key=len,
                            reverse=True):
                rest = re.sub(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" %
                              re.escape(n), " ", rest)
            if len(parts) < 3 or re.search(r"[A-Za-z]{4,}", rest):
                if clause:
                    out.append((clause, None))
                continue
            sides = parts[::2]
            ops = parts[1::2]
            try:
                pys = [to_python(x) for x in sides]
                if any(set(_names(p_)) - set(known) for p_ in pys):
                    raise KeyError
                vals = [evaluate(p_, known) for p_ in pys]
            except (ValueError, KeyError, ZeroDivisionError, SyntaxError):
                out.append((clause, None))
                continue
            ok = all(getattr(operator, OPS[o])(a, b) for o, a, b in
                     zip(ops, vals, vals[1:]))
            out.append((clause, ok))
    if kelvin(rule):
        for k, v in known.items():
            if re.match(r"T(_|$)", k) and v <= 0:
                out.append(("%s > 0 K (the rule asks for kelvin)" % k, False))
    return out


def solve(rule, given, want=None):
    """Every value the rule's equations give from the given values, one
    unknown at a time (a formula read as written, else solved for its one
    missing name numerically). {"values", "steps", "conditions",
    "missing"}; ValueError when a condition fails or nothing can be
    computed."""
    known = dict(given)
    eqs = equations(rule)
    if not eqs:
        raise ValueError("%s: no plain formula to compute (only %r)" % (
            rule["id"], rule.get("formula", "")))
    before = check_conditions(rule, known)
    failed = [c for c, ok in before if ok is False]
    if failed:
        raise ValueError("outside the rule's conditions: %s" %
                         "; ".join(failed))
    steps = []
    for _ in range(len(eqs) + 1):
        moved = False
        for q in eqs:
            need = set(_names(q["left"], not q["euler"])) | \
                set(_names(q["right"], not q["euler"]))
            missing = sorted(need - set(known))
            if len(missing) != 1:
                continue
            x = missing[0]
            if q["left"] == x:          # as written: the left from the right
                try:
                    val = evaluate(q["right"], known)
                except (ValueError, ZeroDivisionError, OverflowError,
                        KeyError):
                    continue
                how = "read"
                vals = [val]
            else:
                sym = _sympy_roots(q, known, x)
                if sym:
                    vals, how = sym["values"], "solved by SymPy: %s" % \
                        " or ".join(sym["forms"])
                else:
                    try:
                        vals = _roots(lambda v: _f(q, known, v, x))
                    except KeyError:
                        continue
                    how = "solved"
                if not vals:
                    continue
            vals = sorted(vals)
            pos = [v for v in vals if v > 0]
            val = (pos or vals)[0]
            known[x] = val
            steps.append({"name": x, "value": round(val, 10),
                          "equation": q["text"], "how": how,
                          "approx": q["approx"],
                          "others": [round(v, 10) for v in vals
                                     if v != val and v > 0][:3]})
            moved = True
            if want and x == want:
                break
        if not moved or (want and want in known):
            break
    if want and want not in known:
        lack = sorted(set(variables(rule)) - set(known))
        raise ValueError("%s: cannot reach %s; give %s" % (
            rule["id"], want, ", ".join(lack) or "other values"))
    if not steps:
        lack = sorted(set(variables(rule)) - set(known))
        raise ValueError("%s: give all of its names but one (%s)%s" % (
            rule["id"], ", ".join(variables(rule)), "; constants: " + "; ".join(
                "%s = %s" % (k, CONSTANTS[k]) for k in lack
                if k in CONSTANTS) if any(k in CONSTANTS for k in lack)
            else ""))
    after = check_conditions(rule, known)
    return {"rule": rule["id"], "inputs": dict(given),
            "values": {s["name"]: s["value"] for s in steps},
            "steps": steps, "conditions": after,
            "missing": sorted(set(variables(rule)) - set(known)),
            "by": "tawjih (formula)"}


def computes(r):
    """Whether Tawjih computes a rule: its own code, or a plain formula."""
    return r["id"] in EXECUTORS or bool(equations(r))


# ---- finding rules for a request ----

# the hybrid search: BM25 on a rule's words, character trigrams for typos
# and word order, fused by their ranks (RRF), behind a gate tuned on the
# tune half of tests/data/calc_requests.json (bench/calc_match.py)
GATE = {"bm25": 2.0, "cosine": 0.4, "bm25_placed": 99.0,
        "bm25_alone": 10.0}  # 99: off; chosen by bench/calc_match.py --tune
RRF_K = 60
PRONOUN = ("ها", "هم", "هن", "كم", "نا")
_HYB = {}


def _toks(text):
    """keys, and an attached pronoun off an Arabic word (تطبيعها)."""
    out = []
    for k in keys(text):
        if re.search(r"[\u0600-\u06ff]", k):
            for p_ in PRONOUN:
                if k.endswith(p_) and len(k) - len(p_) >= 3:
                    k = k[:-len(p_)]
                    break
        out.append(k)
    return out


def _grams(text, n=3):
    t = " %s " % " ".join(_toks(text))
    return Counter(t[i:i + n] for i in range(max(1, len(t) - n + 1)))


def _hybrid_index(rules, reg):
    """[(part, rule, tokens, trigram counts)], document frequencies, the
    mean length: built once per rules and registry."""
    if _HYB.get("rules") is not rules or _HYB.get("reg") is not reg:
        docs = []
        for pid in sorted(rules.get("rules", {})):
            part = reg["parts"].get(pid, {})
            for r in rules["rules"][pid]:
                text = " ".join([r.get("ar", ""), r.get("en", ""),
                                 " ".join(r.get("keywords", [])),
                                 part.get("ar", ""), part.get("en", "")])
                g = _grams(text)
                docs.append((pid, r, _toks(text), g,
                             math.sqrt(sum(v * v for v in g.values())),
                             Counter(_toks(text))))
        df = Counter(t for d in docs for t in set(d[2]))
        avg = sum(len(d[2]) for d in docs) / max(1, len(docs))
        # held by reference: an id can be reused by another dict later
        _HYB.update(rules=rules, reg=reg, index=(docs, df, avg))
    return _HYB["index"]


def hybrid(text, reg, rules, k1=1.5, b=0.75):
    """{rule id: (part, rule, bm25, cosine)} for every rule with any
    evidence."""
    docs, df, avg = _hybrid_index(rules, reg)
    q, qg = set(_toks(text)), _grams(text)
    qn = math.sqrt(sum(v * v for v in qg.values()))
    n, out = len(docs), {}
    for pid, r, toks, grams, gn, tf in docs:
        s = 0.0
        for t in q:
            if t in tf:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * tf[t] * (k1 + 1) / (
                    tf[t] + k1 * (1 - b + b * len(toks) / avg))
        c = (sum(v * grams.get(k, 0) for k, v in qg.items()) / (qn * gn)
             if qn and gn else 0.0)
        if s > 0 or c > 0.1:
            out[r["id"]] = (pid, r, s, c)
    return out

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


def evidence(text, loc=None, reg=None, rules=None):
    """Each candidate rule's evidence, before any gate: {rule id: (part,
    rule, said, bm25, cosine, place rank or None)}."""
    reg = reg or load_registry()[0]
    rules = rules if rules is not None else load_rules()
    placed = {r["id"]: (pid, r, rank) for rank, (pid, r, _) in enumerate(
        _placed(text, loc, reg, rules, top=10 ** 6))}
    hy = hybrid(text, reg, rules)
    words = keys(text)
    out = {}
    for rid in set(placed) | set(hy):
        pid, r = (placed.get(rid) or hy.get(rid))[:2]
        bm, cs = (hy[rid][2], hy[rid][3]) if rid in hy else (0.0, 0.0)
        # a rule's single words (جودة, quality) count only where the
        # request sits; elsewhere only its phrases and name
        out[rid] = (pid, r, _said(r, words, phrases=rid not in placed),
                    bm, cs, placed[rid][2] if rid in placed else None)
    return out


def gated(ev, gate=None, top=TOP):
    """The evidence through the gate, ranked by fused ranks (RRF)."""
    gate = dict(GATE, **(gate or {}))
    feats = {rid: x for rid, x in ev.items()
             if x[2] >= 2 or (x[3] >= gate["bm25"] and x[4] >= gate["cosine"])
             or x[3] >= gate["bm25_alone"]
             or (x[5] is not None and x[3] >= gate["bm25_placed"])}
    fused = Counter()
    for i in (2, 3, 4):
        order = sorted((x for x in feats.values() if x[i] > 0),
                       key=lambda x: -x[i])
        for rank, x in enumerate(order):
            fused[x[1]["id"]] += 1 / (RRF_K + rank + 1)
    for rid, x in feats.items():
        if x[5] is not None:
            fused[rid] += 1 / (RRF_K + x[5] + 1)
    return [(feats[rid][0], feats[rid][1], round(v * 1000, 3))
            for rid, v in fused.most_common()][:top]


def match(text, loc=None, reg=None, rules=None, top=TOP, gate=None):
    """The rules a request names, best first: [(part, rule, score)]. A
    rule is kept only on evidence of its own: the request says its name
    or a phrase of it, or its words pass the gate (BM25 and trigrams),
    or a lower BM25 when the request sits in its part; the kept ones are
    ranked by the fused ranks of the four (RRF)."""
    return gated(evidence(text, loc, reg, rules), gate, top)


def _placed(text, loc=None, reg=None, rules=None, top=TOP):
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
        here = rules_of(p["id"], rules)
        if not here:            # a branch whose rule sits in another
            here = [x for q in shared(p["id"], reg)
                    for x in rules_of(q, rules)]
        for pid, r in here:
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


def _field(r, f, arabic):
    """A rule's field in the request's language: f_en for English where
    the person gave one, else f (each language apart)."""
    v = r.get(f) if arabic else (r.get(f + "_en") or r.get(f))
    return "; ".join(v) if isinstance(v, list) else v


def _notes(r, arabic, only=("conditions", "guide", "pitfalls",
                            "alternatives")):
    names = {"conditions": "conditions", "guide": "the person's guide",
             "pitfalls": "pitfalls", "alternatives": "alternatives"}
    return ["  %s: %s" % (names[f], _field(r, f, arabic)) for f in only
            if _field(r, f, arabic)]


def brief(pid, r, arabic=True, can_run=True):
    """A rule as the assistant reads it: data, marked unverified. can_run:
    whether the reader may call tawjih calc itself."""
    name = r.get("ar") if arabic else (r.get("en") or r.get("ar"))
    lines = ["[%s · %s] %s" % (r["id"], pid, name),
             "  formula: %s" % r.get("formula", "")]
    lines += _notes(r, arabic)
    names = EXECUTORS[r["id"]][1] if r["id"] in EXECUTORS else variables(r)
    if names:
        cmd = "tawjih calc run %s %s" % (
            r["id"], " ".join("%s=..." % n for n in names))
        if r["id"] not in EXECUTORS:
            cmd += " (all but the one wanted; --for NAME)"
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


# ---- the request's own numbers, computed (calc.solved) ----

# a number as a request writes it: 12, 0.5, 1.96, 8e-6, 1,000,000 is not
# one (a list of three); Arabic-Indic digits are read as well
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")
NUMBER = re.compile(r"(?<![A-Za-z0-9_.])[-−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
PAIR = re.compile(r"(?<![A-Za-z0-9_.])([A-Za-zΑ-Ωα-ω][A-Za-z0-9_]*)\s*=\s*("
                  r"[-−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"
                  r"(?:\s*,\s*[-−]?\d+(?:\.\d+)?)*)"
                  r"(?:\s*(%|[A-Za-zΩµμ°][\w/²³^·*°-]*))?")
_SEP = r"(?:\s*[,،]\s*(?:and\s+|و\s*)?|\s+and\s+|\s+و\s*)"
LIST = re.compile(r"[-−]?\d+(?:\.\d+)?(?:%s[-−]?\d+(?:\.\d+)?){2,}" % _SEP)
# what a value Tawjih did not read itself may be: a number in the request,
# as a percent, with an SI prefix, or a Celsius temperature in kelvin
SCALES = (1, 0.01, 100, 1e3, 1e6, 1e9, 1e12, 1e-3, 1e-6, 1e-9, 8, 0.125,
          1024, 1024 ** 2, 1024 ** 3)


def _float(s):
    return float(s.translate(_DIGITS).replace("−", "-"))


WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
         "seven": 7, "eight": 8, "nine": 9, "ten": 10, "single": 1,
         "double": 2, "واحد": 1, "واحدة": 1, "اثنان": 2, "اثنين": 2,
         "ثلاثة": 3, "أربعة": 4, "خمسة": 5, "عشرة": 10}


def numbers_in(text):
    """Every number the request writes, in digits or as a small word."""
    t = text.translate(_DIGITS)
    return [_float(m.group()) for m in NUMBER.finditer(t)] + [
        WORDS[w] for w in re.findall(r"\w+", t.lower()) if w in WORDS]


def stated(v, nums):
    """Whether a value is one the request states (as written, as a
    percent, with an SI prefix, in bytes or bits, or in kelvin)."""
    if isinstance(v, (list, tuple)):
        return bool(v) and all(stated(x, nums) for x in v)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    for n in nums:
        for s in SCALES:
            if math.isclose(v, n * s, rel_tol=1e-6, abs_tol=1e-12):
                return True
        if math.isclose(v, n + 273.15, rel_tol=1e-9):
            return True
    return False


def needs(r):
    """The names a rule is computed from: its code's inputs, or its
    formula's names (all but the one wanted)."""
    if r["id"] in EXECUTORS:
        return list(EXECUTORS[r["id"]][1])
    return variables(r)


def required(r):
    """The names a rule cannot be computed without: its code's inputs
    less the optional ones, or its formula's names."""
    if r["id"] in EXECUTORS:
        _, names, optional = EXECUTORS[r["id"]]
        return [n for n in names if n not in optional]
    return variables(r)


def read_pairs(text, r):
    """What Tawjih reads itself: NAME = number (or numbers) for the rule's
    own names, and a single list of numbers for a rule that takes
    values."""
    names = needs(r)
    lower = {}
    for n in names:
        lower.setdefault(n.lower(), []).append(n)
    out = {}
    t = text.translate(_DIGITS)
    for m in PAIR.finditer(t):
        key, num, unit = m.group(1), m.group(2), m.group(3)
        name = key if key in names else (
            lower[key.lower()][0] if len(lower.get(key.lower(), [])) == 1
            else None)
        if not name or name in out:
            continue
        if "," in num:
            out[name] = [_float(x) for x in num.split(",")]
        elif unit == "%":
            out[name] = _float(num) / 100
        elif unit and r["id"] not in EXECUTORS:
            out[name] = "%s %s" % (_float(num), unit)  # run reads the unit
        else:
            out[name] = _float(num)
    if "values" in names and "values" not in out:
        lists = LIST.findall(t)
        if len(lists) == 1:
            out["values"] = [_float(x) for x in NUMBER.findall(lists[0])]
    return out


def ask_inputs(text, r, have, ask):
    """The values a model reads from the request for the names Tawjih
    could not, each kept only if the request states it."""
    names = [n for n in needs(r) if n not in have]
    if not names or ask is None:
        return {}
    desc = (r.get("inputs") or {})
    lines = ["- %s%s" % (n, (": " + desc[n].get("desc", ""))
                         if isinstance(desc.get(n), dict) else "")
             for n in names]
    prompt = (
        "Read the request and give the value of each name below that the "
        "request states. Copy the numbers; do not compute or convert. "
        "When the request gives a unit, write the value as text with it "
        "(\"27 °C\", \"200 GPa\", \"5%%\"); else a number. A list of "
        "numbers is a JSON list. Use null for a name the request does not "
        "state. "
        "Reply with one JSON object and nothing else.\n\n"
        "Rule: %s\nFormula: %s\nNames:\n%s\n\nRequest: %s\n" % (
            r.get("en") or r.get("ar"), r.get("formula", ""),
            "\n".join(lines), text))
    schema = {"type": "object", "properties": {n: {} for n in names}}
    try:
        raw = ask(prompt, schema)
    except Exception:               # a model that fails reads nothing
        return {}
    try:
        got = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        m = re.search(r"\{.*\}", raw or "", re.S)
        try:
            got = json.loads(m.group()) if m else {}
        except ValueError:
            got = {}
    if not isinstance(got, dict):
        return {}
    nums, out = numbers_in(text), {}
    for n, v in got.items():
        if n not in names or v is None:
            continue
        if isinstance(v, str):
            v = _quantity(v, r)
            if v is None:
                continue
            if isinstance(v, str):      # a number with its unit: run reads it
                if stated(_float(NUMBER.match(v).group()), nums):
                    out[n] = v
                continue
        if isinstance(v, list):
            if all(isinstance(x, (int, float)) and not isinstance(x, bool)
                   for x in v) and stated(v, nums):
                out[n] = [float(x) for x in v]
        elif stated(v, nums):
            out[n] = float(v)
    return out


def _quantity(v, r):
    """A value a model wrote as text: a number, a percent (a fraction), or
    a number with its unit for a rule computed from its formula; None
    when it is none of these."""
    v = v.strip().translate(_DIGITS).replace("−", "-")
    m = re.fullmatch(r"([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*(.*)", v)
    if not m:
        return None
    num, unit = _float(m.group(1)), m.group(2).strip()
    if not unit:
        return num
    if unit == "%":
        return num / 100
    if r["id"] in EXECUTORS:
        return None                     # the code takes plain numbers
    return "%s %s" % (m.group(1), unit)


# a request that asks for a number: two numbers or more, and a question
# or a word that asks to compute or find one
ASKS = re.compile(r"[?؟]|(?:^|[\s(«\"])(?:احسب|أحسب|اوجد|أوجد|حل)\s|"
                  r"\b(?:calculate|compute|find|solve|work\s+out)\b", re.I)


def asks_number(text):
    """Whether a request gives numbers and asks for one computed."""
    return len(numbers_in(text or "")) >= 2 and bool(ASKS.search(text or ""))


def solved(text, loc=None, ask=None, top=TOP):
    """The request's first rule that Tawjih computes from the request's own
    numbers: [{"part", "rule", "inputs", "read", "result"}] or []. Tawjih
    reads NAME = number and lists itself; ask(prompt, schema) -> JSON
    text, when given, reads the rest, and a value the request does not
    state is dropped. A rule that cannot be computed from them is left
    out: nothing is guessed."""
    out, asked = [], 0
    found = match(text, loc, top=top)
    # a rule with its own code first: two rules of one idea, one computed
    found.sort(key=lambda x: x[1]["id"] not in EXECUTORS)
    for pid, r, _ in found:
        if not computes(r) or out:
            continue
        inputs = read_pairs(text, r)
        read = sorted(inputs)
        short = set(needs(r)) - set(inputs) if r["id"] in EXECUTORS \
            else len(set(needs(r)) - set(inputs)) != 1
        # two reads at most, and none for a request that states no number
        if short and ask is not None and asked < 2 and NUMBER.search(text):
            asked += 1
            inputs.update(ask_inputs(text, r, inputs, ask))
        if not inputs:
            continue
        try:
            res = run(r["id"], dict(inputs))
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            continue
        if not res.get("result"):
            continue
        out.append({"part": pid, "rule": r, "inputs": inputs, "read": read,
                    "result": res})
    return out


def _short(v):
    if isinstance(v, float):
        return "%.6g" % v
    if isinstance(v, list):
        return "[%s]" % ", ".join(_short(x) for x in v[:20]) + (
            " ..." if len(v) > 20 else "")
    if isinstance(v, dict):
        return "{%s}" % ", ".join("%s: %s" % (k, _short(x))
                                  for k, x in v.items())
    return str(v)


def computed_line(found, arabic=True):
    """The line under an answer: what Tawjih computed, from which
    numbers. Written by Tawjih, never by the model."""
    return "\n".join("%s %s (%s): %s → %s · %s" % (
        "محسوب بتوجيه:" if arabic else "Computed by Tawjih:",
        s["rule"]["id"], s["part"],
        ", ".join("%s = %s" % (k, _short(v)) for k, v in s["inputs"].items()),
        ", ".join("%s = %s" % (k, _short(v))
                  for k, v in s["result"]["result"].items()),
        "حساب توجيه، والقاعدة غير مُتحقَّق منها" if arabic else
        "Tawjih's arithmetic; the rule is unverified") for s in found)


def solved_block(found, arabic=True):
    """The computed rules for the assistant's prompt."""
    out = []
    for s in found:
        r, res = s["rule"], s["result"]
        name = r.get("ar") if arabic else (r.get("en") or r.get("ar"))
        out.append("[%s · %s] %s" % (r["id"], s["part"], name))
        out.append("  formula: %s" % r.get("formula", ""))
        out.append("  given (%s): %s" % (
            "computed above, linked from %s" % s["from"] if s.get("from")
            else "from the request", ", ".join(
            "%s = %s" % (k, _short(v)) for k, v in s["inputs"].items())))
        for st in res.get("steps", []):
            out.append("  step: %s from %s -> %s" % (
                st["name"], st["equation"], _short(st["value"])))
        out.append("  result: %s" % ", ".join(
            "%s = %s" % (k, _short(v)) for k, v in res["result"].items()))
        for u in res.get("units", []):
            if u:
                out.append("  unit: %s" % u)
        for c, ok in res.get("conditions", []):
            out.append("  condition %s: %s" % (
                "met" if ok else "failed" if ok is False else "not checked",
                c))
        out.append("  by: %s (arithmetic; the rule itself is unverified)"
                   % res.get("by", "tawjih"))
    return "\n".join(out)


# ---- the rules linked to the ones found (calc.related) ----

# how far and how many: chosen by bench/related_match.py --tune on the
# tune half of tests/data/related_requests.json (the first linked rule
# was wanted 12 of 14 times; the second and third mostly were not;
# --hops and --top show more). A link is the person's, from a rule's *_refs; every rule stays unverified.
HOPS = 1
RELATED_TOP = 1
# the order they are shown in: what the rule itself names as related,
# what it uses, what names it as related, what uses it
KINDS = ("related", "uses", "related_by", "used_by")
_GRAPH = {}


def _graph(rules):
    """rule id -> [(id, kind)]: related_refs read both ways (the
    person's cross references: "related" from the rule that names it,
    "related_by" back), every other *_refs field as "uses" and
    "used_by"; held by reference to the rules."""
    key = id(rules)
    if key in _GRAPH and _GRAPH[key][0] is rules:
        return _GRAPH[key][1]
    idx = rule_index(rules)
    g = {}
    for rid, (_, r) in idx.items():
        for f, x in refs_of(r):
            if x in idx and x != rid:
                rel = f == "related_refs"
                g.setdefault(rid, []).append((x, "related" if rel else
                                              "uses"))
                g.setdefault(x, []).append((rid, "related_by" if rel else
                                            "used_by"))
    for rid in g:                     # one link of each kind, in order
        seen, out = set(), []
        for x, how in g[rid]:
            if (x, how) not in seen:
                seen.add((x, how))
                out.append((x, how))
        g[rid] = out
    _GRAPH.clear()
    _GRAPH[key] = (rules, g)
    return g


def related(start, rules=None, hops=HOPS, top=RELATED_TOP, text=None,
            reg=None):
    """The rules linked to the rule ids in start, nearest first: [{"part",
    "rule", "path": [start id, ..., its id], "how": [...]}]. In KINDS
    order: a rule the start rule names as related, one it uses (its
    mathematics, say), one that names it as related, one that uses it; within a kind, one
    linked to an earlier start rule (start is in the matcher's order)
    first, then one linked from more of them; then, given the request's
    text, the one nearer to its words (BM25, then character trigrams);
    then its number. Nothing for an empty start: a request that names no
    rule gets no linked rule."""
    rules = rules if rules is not None else load_rules()
    idx, g = rule_index(rules), _graph(rules)
    start = [x for x in start if x in idx]
    near = {}
    if text and start:
        reg = reg if reg is not None else load_registry()[0]
        near = {k: (v[2], v[3]) for k, v in hybrid(text, reg, rules).items()}
    seen = set(start)
    out, frontier = [], [(x, [x], [], i) for i, x in enumerate(start)]
    for _ in range(max(0, hops)):
        cand = {}
        for rid, path, how, origin in frontier:
            for x, kind in g.get(rid, []):
                if x in seen:
                    continue
                c = cand.setdefault(x, {"path": path + [x],
                                        "how": how + [kind], "n": 0,
                                        "kind": len(KINDS),
                                        "origin": origin})
                c["n"] += 1
                if (KINDS.index(kind), origin) < (c["kind"], c["origin"]):
                    c.update(kind=KINDS.index(kind), origin=origin,
                             path=path + [x], how=how + [kind])
        ranked = sorted(cand.items(), key=lambda kv: (
            kv[1]["kind"], kv[1]["origin"], -kv[1]["n"],
            -near.get(kv[0], (0, 0))[0], -near.get(kv[0], (0, 0))[1],
            [int(n) for n in idx[kv[0]][0].split(".")], kv[0]))
        for x, c in ranked:
            seen.add(x)
            if len(out) < top:
                out.append({"part": idx[x][0], "rule": idx[x][1],
                            "path": c["path"], "how": c["how"]})
        if len(out) >= top:
            break
        frontier = [(x, c["path"], c["how"], c["origin"])
                    for x, c in ranked]
    return out


def related_computed(found, linked):
    """A linked rule computed from what was given and computed already,
    where its names are all there (its code), or all but one (its
    formula): [{"part", "rule", "inputs", "result", "from"}]. Nothing is
    guessed: a name it needs that is not there leaves it out."""
    have = {}
    for s in found:
        have.update({k: v for k, v in s["inputs"].items()})
        have.update({k: v for k, v in s["result"]["result"].items()
                     if isinstance(v, (int, float)) and
                     not isinstance(v, bool)})
    out = []
    for x in linked:
        r = x["rule"]
        if not computes(r):
            continue
        given = {k: have[k] for k in needs(r) if k in have}
        lack = set(required(r)) - set(given)
        if not given or (lack if r["id"] in EXECUTORS else len(lack) > 1):
            continue
        try:
            res = run(r["id"], dict(given))
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            continue
        if res.get("result"):
            out.append({"part": x["part"], "rule": r, "inputs": given,
                        "result": res, "from": x["path"][0]})
    return out


def related_brief(linked, arabic=True):
    """The linked rules for the assistant's prompt: data, unverified, each
    with its conditions and pitfalls in the request's language."""
    out = []
    for x in linked:
        r = x["rule"]
        out.append("[%s · %s] %s  (%s)" % (r["id"], x["part"],
                                          _name(r, arabic),
                                          " -> ".join(x["path"])))
        out.append("  formula: %s" % r.get("formula", ""))
        out += _notes(r, arabic, ("conditions", "pitfalls"))
        if computes(r):
            out.append("  Tawjih computes it from: %s" % ", ".join(
                required(r)))
    return "\n".join(out)


def related_plan(start, linked, done, arabic=True, reg=None, rules=None):
    """The order of work for a request whose rules link to others (the
    agent plan, completed): the first rule and its place, the disciplines
    it reaches, what Tawjih computed, what a linked rule still needs to
    be computed, and the caveats to keep. {"primary", "disciplines",
    "computed", "needs", "steps"}; None without a rule. Written by
    Tawjih from the registry, never by the model."""
    rules = rules if rules is not None else load_rules()
    idx = rule_index(rules)
    start = [x for x in start if x in idx]
    if not start:
        return None
    reg = reg if reg is not None else load_registry()[0]
    pid, first = idx[start[0]]

    def disc(p):
        d = p.split(".")[0]
        part = reg["parts"].get(d, {})
        return d, part.get("ar") if arabic else (part.get("en") or
                                                part.get("ar"))
    discs = []
    for p in [idx[x][0] for x in start] + [x["part"] for x in linked]:
        if disc(p) not in discs:
            discs.append(disc(p))
    computed = [s["rule"]["id"] for s in done]
    have = set()
    for s in done:
        have |= set(s["inputs"]) | set(s["result"]["result"])
    need = {}
    for x in linked:
        r = x["rule"]
        if r["id"] in computed or not computes(r):
            continue
        lack = [n for n in required(r) if n not in have]
        if lack:
            need[r["id"]] = lack
    steps = ["%s: %s (%s) %s" % ("القاعدة الأولى" if arabic else
                                 "First rule", first["id"], pid,
                                 _name(first, arabic)),
             "%s: %s" % ("التخصصات التي يمسها" if arabic else
                         "Disciplines it reaches", ", ".join(
                             "%s %s" % d for d in discs))]
    if computed:
        steps.append("%s: %s" % ("حسبه توجيه" if arabic else
                                 "Computed by Tawjih", ", ".join(computed)))
    for rid, lack in need.items():
        steps.append("%s %s: %s%s" % (
            "يُحسب" if arabic else "Computes", rid,
            ("إن أُعطي " if arabic else "given ") + ", ".join(lack),
            "" if rid in EXECUTORS else (" (كلها عدا المطلوب منها)" if
                                         arabic else " (all but the one "
                                         "wanted)")))
    steps.append("اجمع جواباً واحداً يحفظ شروط كل قاعدة وأخطاءها الشائعة"
                 if arabic else "One answer that keeps every rule's "
                 "conditions and pitfalls")
    return {"primary": first["id"], "part": pid,
            "disciplines": [d for d, _ in discs], "computed": computed,
            "needs": need, "steps": steps}


def _name(r, arabic):
    return r.get("ar") if arabic else (r.get("en") or r.get("ar"))


def related_line(linked, arabic=True):
    """The line under an answer: the rules linked to the ones it used,
    and through which. Written by Tawjih, never by the model."""
    if not linked:
        return ""
    sep = "؛ " if arabic else "; "
    via = " ← " if arabic else " <- "
    return "%s %s" % (
        "قواعد متصلة (غير متحقَّق منها):" if arabic else
        "Related rules (unverified):",
        sep.join("%s (%s) %s%s%s" % (
            x["rule"]["id"], x["part"], _name(x["rule"], arabic), via,
            via.join(reversed(x["path"][:-1]))) for x in linked))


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
        by_formula = [(pid, r) for pid, rs in load_rules()["rules"].items()
                      for r in rs if r["id"] not in EXECUTORS and
                      equations(r)]
        if a.all:
            for pid, r in sorted(by_formula):
                print("%-30s %-9s %s  (%s)" % (r["id"], pid, r.get("ar", ""),
                                               ", ".join(variables(r))))
        print("(%d rules in Tawjih's code; %d from their formulas%s)" % (
            len(EXECUTORS), len(by_formula), "" if a.all else
            ": --all lists them"))
        return 0
    if a.action == "show":
        if not a.words or a.words[0] not in idx:
            die("calc show RULE (an id from tawjih sci rules)")
        pid, r = idx[a.words[0]]
        if a.json:
            print(json.dumps(dict(r, part=pid, computes=computes(r),
                                  equations=[q["text"] for q in
                                             equations(r)]),
                             ensure_ascii=False, indent=1))
            return 0
        print(brief(pid, r, True))
        for q in equations(r):
            print("  equation read: %s" % q["text"])
        for k, v in (r.get("inputs") or {}).items():
            print("  input %s (%s): %s" % (k, v.get("type", ""),
                                           v.get("desc", "")))
        return 0
    if a.action in ("match", "plan"):
        text = " ".join(a.words)
        if not text:
            die("calc %s \"TEXT\"" % a.action)
        found = match(text, top=a.top or TOP)
        if a.action == "plan":
            found = plan(found)
        try:
            done = compute_all([(w[0], _inputs(w[1:]))
                                for w in (a.with_ or [])])
        except ValueError as e:
            die(str(e))
        steps = [{"order": i + 1, "part": pid, "rule": r["id"],
                  "name": r.get("ar"), "score": round(s, 2),
                  "computes": computes(r),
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
            if a.for_ and not a.then:
                out = [run(a.words[0], _inputs(a.words[1:]), a.for_)]
            else:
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
            for st in r.get("steps", []):
                print("    %s from %s (%s%s)%s" % (
                    st["name"], st["equation"], st["how"],
                    ", approximate" if st["approx"] else "",
                    "; also %s" % st["others"] if st["others"] else ""))
            for c, ok in r.get("conditions", []):
                print("  condition %s: %s" % (
                    {True: "holds", False: "FAILS", None: "not checked"}[ok],
                    c))
            for u in r.get("units", []):
                print("  unit: %s" % u)
            if r.get("missing"):
                print("  not computed (not given): %s" % ", ".join(
                    r["missing"]))
        print("(arithmetic by Tawjih; the rule itself is unverified)")
        return 0
    if a.action == "audit":
        reg = load_registry()[0]
        rules = load_rules()
        if a.math:
            sug = math_suggestions(rules)
            if a.json:
                print(json.dumps(sug, ensure_ascii=False, indent=1))
                return 0
            idx = rule_index(rules)
            for rid, ms in sug.items():
                print("%-34s %-9s %s\n    %s" % (
                    rid, idx[rid][0], ", ".join(ms),
                    idx[rid][1].get("formula", "")))
            print("%d rules use mathematics they do not name (a hint: "
                  "the formula's text, for the person to accept)" %
                  len(sug))
            return 0
        rep = audit(reg, rules, computes)
        if a.words:
            rep = {d: v for d, v in rep.items() if d in a.words}
        if a.json:
            print(json.dumps(rep, ensure_ascii=False, indent=1))
            return 0
        for d, v in rep.items():
            print("%s %s: %d branches, %d rules (%d compute, %d drafted), "
                  "%d with no link, %d use maths they do not name; "
                  "linked to %d disciplines%s%s" % (
                      d, v["ar"], v["branches"], v["rules"], v["computes"],
                      v["drafted"], v["no_link"], v["math_unnamed"],
                      len(v["linked_to"]),
                      "; no rule: " + ", ".join(v["empty"])
                      if v["empty"] else "",
                      "; rule in a shared part: " + ", ".join(
                          v["empty_shared"]) if v["empty_shared"] else ""))
        print("%d disciplines; branches with no rule: %d (and %d whose rule "
              "sits in a shared part)" % (
                  len(rep), sum(len(v["empty"]) for v in rep.values()),
                  sum(len(v["empty_shared"]) for v in rep.values())))
        return 0
    if a.action == "related":
        if not a.words:
            die("calc related RULE ... | calc related \"TEXT\"")
        idx_all = rule_index()
        start = [w for w in a.words if w in idx_all]
        if len(start) != len(a.words):
            start = [r["id"] for _, r, _ in match(" ".join(a.words),
                                                  top=TOP)]
        text = None if start == a.words else " ".join(a.words)
        linked = related(start, hops=a.hops, top=a.top or RELATED_TOP,
                         text=text)
        arabic = is_arabic(" ".join(a.words)) if text else True
        steps = related_plan(start, linked, [], arabic)
        if a.json:
            print(json.dumps({"from": start, "related": [
                {"rule": x["rule"]["id"], "part": x["part"],
                 "path": x["path"], "how": x["how"],
                 "computes": computes(x["rule"])} for x in linked],
                "plan": steps}, ensure_ascii=False, indent=1))
            return 0
        if not start:
            print("no rule here for this request")
            return 0
        print("from: %s" % ", ".join(start))
        for x in linked:
            print("%-30s %-9s %s  (%s)" % (x["rule"]["id"], x["part"],
                                           x["rule"].get("ar", ""),
                                           " -> ".join(x["path"])))
        if not linked:
            print("no linked rule")
        for i, st in enumerate(steps["steps"] if steps else []):
            print("%d. %s" % (i + 1, st))
        print("(links the person gave; every rule unverified)")
        return 0
    die("calc: list, show, run, match, plan, related, audit")


def add_calc_parser(sub):
    s = sub.add_parser("calc", aliases=["احسب"],
                       help="the rules at work: find a request's rules, "
                       "order them, and compute those Tawjih has the "
                       "code for")
    s.add_argument("action", nargs="?", default="list",
                   choices=["list", "show", "run", "match", "plan",
                            "related", "audit"])
    s.add_argument("words", nargs="*", metavar="RULE|NAME=VALUE|TEXT")
    s.add_argument("--then", nargs="+", action="append",
                   metavar="RULE|NAME=VALUE",
                   help="run: then this rule, given the last values")
    s.add_argument("--with", dest="with_", nargs="+", action="append",
                   metavar="RULE|NAME=VALUE",
                   help="plan: also compute this rule with these inputs "
                   "(again for another)")
    s.add_argument("--for", dest="for_", metavar="NAME",
                   help="run: the value wanted (else every one it can)")
    s.add_argument("--top", type=int, default=None,
                   help="match, plan: how many rules (default %d); "
                   "related: how many linked (default %d)" % (
                       TOP, RELATED_TOP))
    s.add_argument("--math", action="store_true",
                   help="audit: the rules whose formula uses mathematics "
                   "they do not name")
    s.add_argument("--hops", type=int, default=HOPS,
                   help="related: how many links away (default %d)" % HOPS)
    s.add_argument("--all", action="store_true",
                   help="list: also the rules computed from their formulas")
    s.add_argument("--json", action="store_true", help="as JSON")
    s.set_defaults(fn=cmd_calc)


__all__ = ["add_calc_parser", "cmd_calc", "calc_block", "solved",
           "solved_block", "asks_number", "computed_line", "related",
           "related_brief", "related_line", "related_computed",
           "related_plan", "required"]
calc_block = block
