#!/usr/bin/env python3
"""Bring a domain spec into the registry: its subdomains become sub-branches
(NN.NN.NN) of a branch, and its rules go into sci_rules.json under them.

    python scripts/import_domain.py SPEC.py --into 01.01 [--dry-run]

SPEC.py is a person's file holding one dict such as ALGEBRA_DOMAIN_SPEC =
{...}: "ar", "en", "keywords" and "subdomains", each subdomain with "ar",
"en" and "rules" (id, name_ar, name_en, formula, conditions, uses). It is
read as data (ast.literal_eval), never run.

What it writes:

  the registry   each subdomain a sub-branch with the next free number
                 under the branch (a number is never reused), its names,
                 and its rules' names as words that point to it; the
                 domain's keywords added to the branch, except those that
                 would pull requests elsewhere (listed, for the person);
  the rules      tawjihlib/sci_rules.json: each rule under its sub-branch,
                 as the person wrote it, marked unverified.

A subdomain already there (same Arabic name under the branch) keeps its
number and is updated. Then run `tawjih sci registry --check`.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import argparse
import ast
import json
import re
import sys
from pathlib import Path

TOP = Path(__file__).resolve().parent.parent
VERSIONS = json.loads((TOP / "VERSIONS.json").read_text(encoding="utf-8"))
TAWJIH = TOP / VERSIONS["tawjih"]["folder"]
sys.path.insert(0, str(TAWJIH))

from tawjihlib.sci import _generic, keys  # noqa: E402

REGISTRY = TAWJIH / "tawjihlib" / "sci_registry.json"
RULES = TAWJIH / "tawjihlib" / "sci_rules.json"

# single words that name more than one thing across the registry's fields:
# as a lone keyword they would pull requests away from their place
AMBIGUOUS = {
    # Arabic
    "تحليل", "قوى", "حلقات", "حقول", "زمر", "اتصال", "مساحة", "حجم", "زاوية",
    "مربع", "دائرة", "مستقيم", "محيط", "ميل", "مستطيل", "مضلع", "تطابق",
    "تشابه", "توازي", "تعامد", "إحداثيات", "ديكارتي", "قطبي", "انحناء",
    "أسطح", "منحنيات", "تدرج", "تباعد", "التفاف", "متجهات", "معادلات",
    "متباينات", "جذور", "أسس", "تحويل خطي", "فضاء متجهي", "المميز",
    "أشجار", "رسوم بيانية", "اتحاد", "تقاطع", "متممة", "عدد العناصر",
    "الارتباط", "الاستقلال", "تباين", "منوال", "وسيط", "أويلر", "لاغرانج",
    "جاكوبي", "الاستيفاء", "الأمثلة", "الازدواجية", "تخصيص الموارد",
    "تشفير", "RSA", "غاوس", "توصيل", "تدفق", "تردد", "مرونة", "تداخل",
    "اندماج", "شغل", "تصادمات", "تكافؤ", "مول", "تركيز", "امتصاص",
    "انتشار", "تثبيط", "نانو", "تحفيز", "بنزين", "طيات", "ثبات", "كسر",
    "متانة", "تشكل", "قطع", "تشبع", "بيتا", "ملف", "مكثف", "ممانعة",
    "انزلاق", "ثنائي", "عزل", "قواطع", "مرحلات", "صمامات", "تطعيم",
    "شوائب", "تخطيط", "نحاس", "التسريع", "سجلات", "تظليل", "ذاكرة",
    "تخزين", "مقاطعات", "التزامن", "الجمود", "ترحيل", "صفحات", "مؤقتات",
    "المراقبة", "اضطرابات", "تناسبي", "لايقين", "مناور", "أعمدة", "توقف",
    "تصريف", "إضاءة", "إضافات", "انضغاط", "تناسب", "مقياس", "محركات",
    "احتكاك", "عزوم", "حفريات", "مواصلات", "تماسك", "تعدين", "جناح",
    "صدمة", "رافع", "خطي", "دفة", "تخصيص", "نقل", "اختناق", "لين",
    "تنبؤية", "كومة", "مخطط", "تزامن", "خيوط", "استعلام", "تطبيع", "فهارس",
    "تأخير", "توجيه", "إجماع", "تسلسلية", "تسريع", "تجزئة", "اقتران",
    "تفرع", "دمج", "فرع", "حاويات", "ليتل", "عينات", "تقييس", "معيارية",
    "ارتباط", "الثقة", "الدعم", "العنقدة", "فهرسة", "أوركسترا", "داشبورد",
    "بايز", "شذوذ", "الانتباه", "التجزئة", "سياسة", "سياق", "الهلوسة",
    "تقليم", "التعديل", "خلية", "طلب", "قراءة", "شاذ", "تشتت", "نفاد",
    "توريد", "هدر",
    # English
    "equations", "inequalities", "exponents", "powers", "radicals", "roots",
    "identities", "factoring", "sequences", "series", "vectors", "groups",
    "rings", "fields", "line", "area", "perimeter", "volume", "angle",
    "square", "circle", "rectangle", "polygon", "triangle", "congruence",
    "similarity", "parallel", "perpendicular", "coordinates", "cartesian",
    "polar", "slope", "curvature", "substitution", "continuity", "gradient",
    "divergence", "curl", "differentiation", "limits", "homogeneous",
    "graphs", "trees", "set", "union", "intersection", "complement",
    "independence", "correlation", "mean", "median", "mode", "jacobi",
    "duality", "resource allocation", "cryptography", "rsa", "stability",
    "frequency", "nucleus", "reflection", "collisions", "symmetry",
    "inhibition", "mole", "diffusion", "slip", "scaling", "bus", "via",
    "isolation", "moments", "forming", "casting", "cutoff", "saturation",
    "sensitivity", "latency", "throughput", "speedup", "bandwidth",
    "memory", "threads", "registers", "warp", "occupancy", "real-time",
    "proportional", "steel", "aggregate", "proportion", "deflection",
    "curing", "consolidation", "coordination", "relays", "folds", "faults",
    "mining", "fatigue", "springs", "bolts", "creep", "synchronization",
    "parallelism", "assembly", "transportation", "foundations", "drainage",
    "rms", "control", "feedback", "measurement", "efficiency", "torque",
    "resonance", "radiation", "convection", "conduction", "dynamics",
    "statics", "equilibrium", "transformer", "transistor", "cache",
    "pipeline", "kernel", "sensor", "concrete", "dsp", "pitch", "roll",
    "yaw", "array", "graph", "heap", "functional", "cohesion", "structural",
    "strategy", "adapter", "behavioral", "branch", "merge", "sla", "ir",
    "cp", "forecasting", "indexing", "normalization", "api", "sampling",
    "encoding", "standardization", "support", "confidence", "bi",
    "streaming", "partitioning", "bayes", "eigen", "snowflake", "shuffle",
    "attention", "sigmoid", "adam", "ridge", "lasso", "recall", "precision",
    "cellular", "offline", "framing", "planner", "verifier", "heuristic",
    "ids", "ips", "rl", "ner", "sigma", "edge",
}


def _target(node):
    t = node.target if isinstance(node, ast.AnnAssign) else node.targets[0]
    return getattr(t, "id", "")


def read_spec(path, name=None):
    """The dict a spec file assigns (the first, or the one named), read as
    data."""
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    names = []
    for node in tree.body:
        value = getattr(node, "value", None)
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and \
                isinstance(value, ast.Dict):
            names.append(_target(node))
            if name is None or _target(node) == name:
                try:
                    return ast.literal_eval(value)
                except ValueError:
                    if name:
                        sys.exit("%s: %s is not plain data" % (path, name))
    sys.exit("%s: no dict%s assigned in it%s" % (
        path, " " + name if name else "",
        " (it has: %s)" % ", ".join(names) if names else ""))


def _known(reg):
    """phrase keys -> the parts that already have them."""
    out = {}
    for pid, p in reg["parts"].items():
        for ph in [p.get("ar", ""), p.get("en", "")] + p.get("keywords", []):
            k = tuple(keys(ph))
            if k:
                out.setdefault(k, set()).add(pid)
    return out


def sort_keywords(words, branch, reg):
    """(taken, skipped with a reason)."""
    known = _known(reg)
    gen = _generic()
    taken, skipped = [], []
    disc = branch.split(".")[0]
    for w in sorted(words, key=lambda x: (not re.search(r"[\u0600-\u06ff]",
                                                        x), x)):
        k = tuple(keys(w))
        if not k:
            skipped.append((w, "no telling word"))
        elif w.strip().lower() in AMBIGUOUS or w.strip() in AMBIGUOUS:
            skipped.append((w, "names more than one thing"))
        elif len(k) == 1 and k[0] in gen:
            skipped.append((w, "a general word"))
        elif known.get(k) and any(p.split(".")[0] != disc
                                  for p in known[k]):
            skipped.append((w, "already points to %s" % ", ".join(
                sorted(known[k]))))
        elif known.get(k):
            skipped.append((w, "already there (%s)" % ", ".join(
                sorted(known[k]))))
        elif any(tuple(keys(t)) == k for t in taken):
            skipped.append((w, "given twice"))
        else:
            taken.append(w)
    return taken, skipped


def _rule(r):
    """A rule as the rules file keeps it."""
    out = {"id": r["id"], "ar": r.get("name_ar", ""),
           "en": r.get("name_en", ""), "formula": r.get("formula", ""),
           "conditions": list(r.get("conditions", [])),
           "uses": list(r.get("uses", []))}
    for f in sorted(r):
        if (f.endswith("_refs") or f.endswith("_used")) and r[f]:
            out[f] = list(r[f])
    out["evidence"] = "unverified"
    return out


def _names(r):
    """A rule's names, and each without what is in brackets."""
    out = []
    for f in ("name_ar", "name_en"):
        n = (r.get(f) or "").strip()
        short = re.sub(r"\s*\([^)]*\)", "", n).strip()
        out += [x for x in (n, short) if x and x not in out]
    return out


def _bare(name):
    """A name without what is in brackets, for matching."""
    return tuple(keys(re.sub(r"\([^)]*\)", " ", name or "")))


def match_branches(specs, disc, reg, given=None):
    """{domain key: branch}: given by the person (--map), else the branch
    of the same name, else the one branch whose whole name is inside the
    domain's (علم المعادن in علم المعادن والبلورات)."""
    out, missing = {}, []
    branches = {pid: p for pid, p in reg["parts"].items()
                if pid.startswith(disc + ".") and pid.count(".") == 1}
    for key, d in specs.items():
        if given and key in given:
            out[key] = given[key]
            continue
        hit = [pid for pid, p in branches.items()
               if _bare(p["ar"]) == _bare(d.get("ar"))
               or _bare(p["en"]) == _bare(d.get("en"))]
        if not hit:
            hit = [pid for pid, p in branches.items()
                   if (_bare(p["ar"]) and set(_bare(p["ar"])) <=
                       set(_bare(d.get("ar"))))
                   or (_bare(p["en"]) and set(_bare(p["en"])) <=
                       set(_bare(d.get("en"))))]
        if len(hit) == 1:
            out[key] = hit[0]
        else:
            missing.append("%s (%s / %s)%s" % (
                key, d.get("ar"), d.get("en"),
                " could be " + " or ".join(hit) if hit else ""))
    return out, missing


def import_domain(spec, br, reg, rules):
    """Put one domain under branch br: its subdomains as sub-branches, or
    its rules on the branch itself."""
    b = reg["parts"][br]
    subs = spec.get("subdomains", {})
    # a rule's name points to its own sub-branch, not to the branch
    rule_keys = {tuple(keys(n)) for sub in subs.values()
                 for r in sub.get("rules", []) for n in _names(r)}
    rule_keys |= {tuple(keys(sub.get(f, "")))
                  for sub in subs.values() for f in ("ar", "en")}
    domain_words = [w for w in spec.get("keywords", [])
                    if tuple(keys(w)) not in rule_keys]
    if not subs:
        domain_words += [n for r in spec.get("rules", []) for n in _names(r)]
    taken, skipped = sort_keywords(domain_words, br, reg)

    children = {p["ar"]: pid for pid, p in reg["parts"].items()
                if pid.startswith(br + ".") and pid.count(".") == 2}
    used = [int(pid.rsplit(".", 1)[1]) for pid in reg["parts"]
            if pid.startswith(br + ".") and pid.count(".") == 2]
    nxt = max(used or [0]) + 1
    for sub in subs.values():
        pid = children.get(sub["ar"])
        if not pid:
            pid = "%s.%02d" % (br, nxt)
            nxt += 1
        words = []
        for r in sub.get("rules", []):
            words += _names(r)
        reg_now = dict(reg, parts={k: v for k, v in reg["parts"].items()
                                   if k != pid})
        w_taken, w_skipped = sort_keywords([w for w in words if w], br,
                                           reg_now)
        # a rule's name the branch already has moves to the sub-branch
        moved = [w for w, why in w_skipped
                 if why == "already there (%s)" % br]
        for w in moved:
            k = tuple(keys(w))
            b["keywords"] = [x for x in b.get("keywords", [])
                             if tuple(keys(x)) != k]
        w_taken += moved
        w_skipped = [x for x in w_skipped if x[0] not in moved]
        reg["parts"][pid] = {"ar": sub["ar"], "en": sub["en"],
                             "parent": br, "keywords": w_taken}
        rules["rules"][pid] = [_rule(r) for r in sub.get("rules", [])]
        print("  %s %s / %s: %d rules, %d words%s" % (
            pid, sub["ar"], sub["en"], len(rules["rules"][pid]),
            len(w_taken), "" if not w_skipped else "; not added: " +
            ", ".join("%s (%s)" % x for x in w_skipped)))
    if not subs and spec.get("rules"):
        rules["rules"][br] = [_rule(r) for r in spec["rules"]]
        print("  %s: %d rules on the branch itself" % (
            br, len(rules["rules"][br])))

    b.setdefault("keywords", []).extend(taken)
    print("  branch words added: %s" % (", ".join(taken) or "-"))
    for w, why in skipped:
        print("  not added: %s (%s)" % (w, why))


V2 = {"ai_action_guide": "guide", "action_guide": "guide",
      "pitfalls": "pitfalls", "alternatives": "alternatives",
      "inputs_schema": "inputs", "stage": "order"}


def enrich(spec, reg, rules):
    """A file of rules keyed by id (rule_id, ai_action_guide, pitfalls,
    alternatives, inputs_schema, keywords): adds these to rules already
    in the rules file, and the words to the rule's part, sorted as
    always. A rule that is not there is listed, not added."""
    from tawjihlib.calc import ALIASES
    idx = {r["id"]: (pid, r) for pid, rs in rules["rules"].items()
           for r in rs}
    for rid, r in spec.items():
        rid = r.get("rule_id", rid)
        if rid in ALIASES:
            print("  %s is %s here" % (rid, ALIASES[rid]))
            rid = ALIASES[rid]
        if rid not in idx:
            print("  %s: no such rule here (import its domain first)" % rid)
            continue
        pid, have = idx[rid]
        for f, to in V2.items():
            if r.get(f):
                v = r[f]
                have[to] = list(v) if isinstance(v, (list, tuple)) else v
        if r.get("cross_refs"):
            given = {x for v in r["cross_refs"].values() for x in v}
            known = {x for f in have if f.endswith("_refs")
                     for x in have[f]}
            if given - known:
                print("  %s: cross_refs not in its *_refs: %s" % (
                    rid, ", ".join(sorted(given - known))))
        if r.get("keywords"):            # all of them, for calc.match
            have["keywords"] = sorted(set(have.get("keywords", [])) |
                                      set(r["keywords"]))
        have["evidence"] = "unverified"
        taken, skipped = sort_keywords(list(r.get("keywords", [])), pid, reg)
        reg["parts"][pid].setdefault("keywords", []).extend(taken)
        print("  %s %s: %s; words added: %s%s" % (
            pid, rid, ", ".join(sorted(t for f, t in V2.items()
                                       if r.get(f))) or "-",
            ", ".join(taken) or "-", "" if not skipped else
            "; not added: " + ", ".join("%s (%s)" % x for x in skipped)))


def main():
    # Arabic names print on a Windows console too (cp1252 and the like)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--into", metavar="NN.NN",
                    help="the branch the domain goes under, or the "
                         "discipline (NN) for a file of several domains, "
                         "each matched to its branch by name")
    ap.add_argument("--map", action="append", default=[],
                    metavar="KEY=NN.NN",
                    help="send domain KEY of a file of several to branch "
                         "NN.NN, when its name does not say which")
    ap.add_argument("--name", metavar="VAR",
                    help="which dict of the file, when it has several")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", type=Path, default=REGISTRY,
                    help="another registry file (for tests)")
    ap.add_argument("--rules", type=Path, default=RULES,
                    help="another rules file (for tests)")
    a = ap.parse_args()
    reg = json.loads(a.registry.read_text(encoding="utf-8"))
    rules = json.loads(a.rules.read_text(encoding="utf-8")) if \
        a.rules.is_file() else {
            "about": "Rules a person gave for parts of the registry "
                     "(formula, conditions, uses), as written, each "
                     "unverified: Tawjih shows them and checks their "
                     "shape, not their truth.",
            "version": "1.0", "rules": {}}
    spec = read_spec(a.spec, a.name)
    todo = None
    if spec and all(isinstance(v, dict) and "rule_id" in v
                    for v in spec.values()):
        print("rules to enrich  <-  %s" % Path(a.spec).name)
        enrich(spec, reg, rules)
        todo = []
    elif not a.into:
        sys.exit("--into: the branch (or discipline) the domain goes to")
    many = "ar" not in spec and spec and all(
        isinstance(v, dict) and "ar" in v for v in spec.values())
    if todo is not None:
        pass
    elif many:
        if not re.fullmatch(r"\d{2}", a.into) or a.into not in reg["parts"]:
            sys.exit("--into: a file of several domains goes into a "
                     "discipline, such as 02")
        given = {}
        for m in a.map:
            k, _, v = m.partition("=")
            if k not in spec or not re.fullmatch(
                    re.escape(a.into) + r"\.\d{2}", v) or \
                    v not in reg["parts"]:
                sys.exit("--map %s: a domain of the file = a branch of %s"
                         % (m, a.into))
            given[k] = v
        where, missing = match_branches(spec, a.into, reg, given)
        if missing:
            sys.exit("no single branch of %s has the name of: %s"
                     % (a.into, "; ".join(missing)))
        todo = [(spec[k], where[k]) for k in spec]
    else:
        if not re.fullmatch(r"\d{2}\.\d{2}", a.into) or \
                a.into not in reg["parts"]:
            sys.exit("--into: a branch of the registry, such as 01.01")
        todo = [(spec, a.into)]
    for one, br in todo:
        b = reg["parts"][br]
        print("%s %s / %s  <-  %s (%s)" % (br, b["ar"], b["en"],
                                           one.get("ar"), Path(a.spec).name))
        import_domain(one, br, reg, rules)

    if a.dry_run:
        print("(dry run: nothing written)")
        return
    reg["parts"] = dict(sorted(reg["parts"].items(),
                               key=lambda x: [int(n) for n in
                                              x[0].split(".")]))
    rules["rules"] = dict(sorted(rules["rules"].items()))
    a.registry.write_text(json.dumps(reg, ensure_ascii=False, indent=1) +
                          "\n", encoding="utf-8")
    a.rules.write_text(json.dumps(rules, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
    print("written: %s, %s" % (a.registry.name, a.rules.name))


if __name__ == "__main__":
    main()
