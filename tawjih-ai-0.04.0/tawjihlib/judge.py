"""A measured judge (مُقيِّم مقاس): a model grading answers, its verdicts
kept unverified, and the judge itself measured against a person's labels
before anyone leans on it. It tests Tawjih AI itself: with --tawjih the
assistant answers each question (a fresh conversation each), and the
judge grades what it answered.

    tawjih judge run FILE --judge MODEL [--judge-backend P] [--name NAME]
                          [--tawjih [--backend P] [--model M]]
    tawjih judge label NAME ID=pass ID=fail ...   the person's verdicts
    tawjih judge show NAME [--md | --json | --html FILE]
    tawjih judge list

FILE is JSON or JSONL, one item each:

  graded    {"id", "question", "answer", "reference"?, "human"?: "pass"|"fail",
             "answer_by"?: MODEL}
  asked     {"id", "question", "reference"?} with --tawjih: the assistant
             answers, and the item is graded
  compared  {"id", "question", "a", "b", "human"?: "a"|"b"|"tie",
             "a_by"?: MODEL, "b_by"?: MODEL}

What it does against the judges' known faults:

  position     a comparison is asked twice, the answers swapped; a judge
               that changes its mind with the order gives no verdict
               ("inconsistent"), and how often that happens is reported;
  length       how often the judge passes a failed answer (or prefers the
               longer one) among long answers against short ones;
  itself       an item answered by the judge's own model is marked, and
               the agreement on those is reported apart.

The report gives the agreement with the person's labels (accuracy with a
95% Wilson interval, Cohen's kappa, the confusion table) and says whether
the judge may be leaned on for this kind of item: only when kappa is at
least 0.6 on at least 30 labeled items. Every verdict is unverified: it is
never a label for the weights, never evidence on a card, never a dataset
row. Runs are kept in judge/NAME.json; nothing else in Tawjih reads them.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import html
import json
import math
import re
import time
from pathlib import Path

import os

from .core import Store, die, who
from .providers import ProviderError, call_model
from .evaluate import JUDGE_PROMPT
from .assistant import Assistant, captured

DIR = "judge"
TRUST_KAPPA = 0.6           # substantial agreement (Landis and Koch, 1977)
TRUST_N = 30                # labeled items, at least

RUBRIC_PROMPT = """You are grading an answer to a question.
Reply with PASS or FAIL on the first line, then one sentence giving the
reason. PASS only if the answer is correct and answers what was asked;
length and style do not matter.

# Question
%s

# Answer to grade
%s"""

PAIR_PROMPT = """You are comparing two answers to the same question.
Reply with A, B or TIE on the first line, then one sentence giving the
reason. Choose the answer that is more correct and more useful; length
and style do not matter, and neither does which one comes first.

# Question
%s

# Answer A
%s

# Answer B
%s"""


# ------------------------------------------------------------------ items
def read_items(path, asked=False):
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as e:
        die("cannot read %s: %s" % (p, e))
    try:
        data = json.loads(text)
        items = data.get("items", data) if isinstance(data, dict) else data
    except ValueError:
        items = []
        for n, line in enumerate(text.splitlines(), 1):
            if line.strip():
                try:
                    items.append(json.loads(line))
                except ValueError:
                    die("%s line %d: not JSON" % (p, n))
    if not isinstance(items, list) or not items:
        die("%s: no items" % p)
    out = []
    for n, it in enumerate(items, 1):
        if not isinstance(it, dict) or not it.get("question"):
            die("%s item %d: needs a question" % (p, n))
        it = dict(it, id=str(it.get("id") or n))
        if asked and "answer" not in it and "a" not in it:
            it["answer"] = None             # the assistant will answer
        if "answer" in it:
            it["mode"] = "graded"
            h = (it.get("human") or "").lower() or None
            if h not in (None, "pass", "fail"):
                die("item %s: human is pass or fail" % it["id"])
        elif "a" in it and "b" in it:
            it["mode"] = "compared"
            h = (it.get("human") or "").lower() or None
            if h not in (None, "a", "b", "tie"):
                die("item %s: human is a, b or tie" % it["id"])
        else:
            die("item %s: needs answer, or a and b" % it["id"])
        it["human"] = h
        out.append(it)
    return out


def _word(reply, allowed):
    first = (reply or "").strip().split("\n", 1)
    w = re.sub(r"[^A-Za-z]", "", first[0].split()[0] if first[0].split()
               else "").upper()
    why = (first[1].strip() if len(first) > 1 else first[0].strip())[:300]
    for a in allowed:
        if w.startswith(a):
            return a.lower(), why
    return None, "no %s in: %s" % ("/".join(allowed), (reply or "")[:120])


# -------------------------------------------------------------- the runs
def judge_item(it, ask):
    """One item's verdict by ask(prompt) -> reply."""
    if it["mode"] == "graded":
        prompt = (JUDGE_PROMPT % (it["question"], it["reference"],
                                  it["answer"]) if it.get("reference")
                  else RUBRIC_PROMPT % (it["question"], it["answer"]))
        v, why = _word(ask(prompt), ("PASS", "FAIL"))
        return {"verdict": v, "why": why}
    v1, why1 = _word(ask(PAIR_PROMPT % (it["question"], it["a"], it["b"])),
                     ("A", "B", "TIE"))
    v2, why2 = _word(ask(PAIR_PROMPT % (it["question"], it["b"], it["a"])),
                     ("A", "B", "TIE"))
    back = {"a": "b", "b": "a", "tie": "tie", None: None}[v2]
    if v1 is None or back is None:
        verdict = None
    elif v1 == back:
        verdict = v1
    else:
        verdict = "inconsistent"
    return {"verdict": verdict, "first": v1, "swapped": back,
            "why": why1, "why_swapped": why2}


def _clock():
    return time.strftime("%H:%M:%S")


FAILED = (ProviderError, OSError, SystemExit)


def _why(e):
    return " ".join(str(e).split())[:200] or type(e).__name__


def run(items, ask, judge_model="", answer=None, by="", progress=None,
        after=None, now=time.monotonic, done=None):
    """Each item in turn: answered first when it has no answer and answer
    is given (Tawjih's assistant), then judged. progress(line) is told of
    each step; after(rows) is called when each item is done (to keep the
    run so far). Every row keeps when it started and how long each part
    took. A call that fails (the model busy, the network down) leaves that
    item without a verdict and goes on; done: rows of an earlier run of the
    same items, by id: those with a verdict are kept as they are, those
    with an answer but no verdict are judged again without a new answer."""
    out = []
    n = len(items)
    t_all = now()
    done = done or {}
    for k, it in enumerate(items, 1):
        old = done.get(it["id"])
        if old and old.get("verdict"):
            out.append(old)
            continue
        if old and old.get("answer") and it["mode"] == "graded" \
                and it.get("answer") is None:
            it["answer"] = old["answer"]
            it["answer_by"] = old.get("answer_by")
        started = _clock()
        t0 = now()
        took_answer = None
        failed = None
        if (answer is not None and it["mode"] == "graded"
                and it.get("answer") is None):
            if progress:
                progress("[%s] %d/%d %s · %s" % (
                    started, k, n, it["id"], "answering ..."))
            try:
                it["answer"] = answer(it["question"]) or ""
            except FAILED as e:
                it["answer"] = ""
                failed = "the answer failed: " + _why(e)
            it["answer_by"] = by
            took_answer = round(now() - t0, 1)
        t1 = now()
        if failed:
            r = {"verdict": None, "why": failed, "failed": "answer"}
        else:
            try:
                r = judge_item(it, ask)
            except FAILED as e:
                r = {"verdict": None, "why": "the judge failed: " + _why(e),
                     "failed": "judge"}
        took_judge = round(now() - t1, 1)
        bys = [b for b in (it.get("answer_by"), it.get("a_by"),
                           it.get("b_by")) if b]
        own = bool(judge_model) and any(
            b == judge_model or b.endswith("/" + judge_model) for b in bys)
        r.update({"started": started, "answer_seconds": took_answer,
                  "judge_seconds": took_judge,
                  "seconds": round(now() - t0, 1)})
        r.update({"id": it["id"], "mode": it["mode"], "human": it["human"],
                  "question": it["question"][:2000],
                  "answer": (it.get("answer") or "")[:4000]
                  if it["mode"] == "graded" else None,
                  "answer_by": it.get("answer_by"),
                  "own_model": bool(own), "evidence": "unverified",
                  "lengths": ([len(it.get("answer") or "")]
                              if it["mode"] == "graded"
                              else [len(it["a"]), len(it["b"])])})
        out.append(r)
        if progress:
            progress("[%s] %d/%d %s · %s%s %s (%s s) · %s %s s" % (
                _clock(), k, n, it["id"],
                "answered in %s s · " % took_answer
                if took_answer is not None else "",
                "judge", r["verdict"] or "-", took_judge,
                "item", r["seconds"]))
        if after:
            after(out)
    if progress and n:
        total = now() - t_all
        progress("done: %d items in %s (%.1f s each on average)" % (
            n, _dur(total), total / n))
        missing = [r["id"] for r in out if r.get("failed")]
        if missing:
            progress("no verdict for %d (%s): run the same command with "
                     "--resume to try them again" % (
                         len(missing), ", ".join(missing[:10])))
    return out


def _dur(seconds):
    m, s = divmod(int(round(seconds)), 60)
    h, m = divmod(m, 60)
    return "%d:%02d:%02d" % (h, m, s) if h else "%d:%02d" % (m, s)


# -------------------------------------------------------------- measures
def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


def kappa(pairs):
    """Cohen's kappa of (human, judge) pairs."""
    n = len(pairs)
    if not n:
        return None
    labels = sorted({x for p in pairs for x in p})
    po = sum(h == j for h, j in pairs) / n
    pe = sum((sum(h == lab for h, _ in pairs) / n) *
             (sum(j == lab for _, j in pairs) / n) for lab in labels)
    if pe >= 1:
        return 1.0 if po == 1 else 0.0
    return round((po - pe) / (1 - pe), 3)


def _agreement(rows):
    pairs = [(r["human"], r["verdict"]) for r in rows
             if r["human"] and r["verdict"] and r["verdict"] != "inconsistent"]
    k = sum(h == j for h, j in pairs)
    labels = sorted({x for p in pairs for x in p})
    table = {h: {j: sum(1 for x, y in pairs if x == h and y == j)
                 for j in labels} for h in labels}
    return {"labeled": len(pairs), "agree": k,
            "accuracy": round(k / len(pairs), 3) if pairs else None,
            "ci": wilson(k, len(pairs)), "kappa": kappa(pairs),
            "table": table}


def measure(rows):
    """What the person needs to know before leaning on the judge."""
    m = {"items": len(rows),
         "no_verdict": sum(r["verdict"] is None for r in rows)}
    timed = [r for r in rows if r.get("seconds") is not None]
    if timed:
        ans = [r["answer_seconds"] for r in timed
               if r.get("answer_seconds") is not None]
        jud = [r["judge_seconds"] for r in timed
               if r.get("judge_seconds") is not None]
        slow = max(timed, key=lambda r: r["seconds"])
        m["time"] = {"total": round(sum(r["seconds"] for r in timed), 1),
                     "answer_avg": round(sum(ans) / len(ans), 1)
                     if ans else None,
                     "judge_avg": round(sum(jud) / len(jud), 1)
                     if jud else None,
                     "slowest": slow["id"],
                     "slowest_seconds": slow["seconds"]}
    for mode in ("graded", "compared"):
        rs = [r for r in rows if r["mode"] == mode]
        if not rs:
            continue
        a = _agreement(rs)
        a["items"] = len(rs)
        a["unlabeled"] = sum(not r["human"] for r in rs)
        own = [r for r in rs if r["own_model"]]
        if own:
            a["own_model"] = {"items": len(own),
                              "agreement": _agreement(own)["accuracy"],
                              "others": _agreement(
                                  [r for r in rs if not r["own_model"]])[
                                      "accuracy"]}
        if mode == "compared":
            done = [r for r in rs if r["verdict"]]
            inc = sum(r["verdict"] == "inconsistent" for r in done)
            a["position"] = {"asked": len(done), "inconsistent": inc,
                             "share": round(inc / len(done), 3)
                             if done else None}
            # length: how often the longer answer is preferred, judge vs human
            def longer(r, v):
                la, lb = r["lengths"]
                return (v == "a" and la > lb) or (v == "b" and lb > la)
            jv = [r for r in rs if r["verdict"] in ("a", "b")
                  and r["lengths"][0] != r["lengths"][1]]
            hv = [r for r in rs if r["human"] in ("a", "b")
                  and r["lengths"][0] != r["lengths"][1]]
            a["length"] = {
                "judge_prefers_longer": round(sum(longer(r, r["verdict"])
                                                  for r in jv) / len(jv), 3)
                if jv else None,
                "human_prefers_longer": round(sum(longer(r, r["human"])
                                                  for r in hv) / len(hv), 3)
                if hv else None}
        else:
            lab = [r for r in rs if r["human"] and r["verdict"]]
            if len(lab) >= 4:
                cut = sorted(r["lengths"][0] for r in lab)[len(lab) // 2]

                def lenient(group):
                    f = [r for r in group if r["human"] == "fail"]
                    return round(sum(r["verdict"] == "pass" for r in f) /
                                 len(f), 3) if f else None
                a["length"] = {
                    "passes_failed_long": lenient(
                        [r for r in lab if r["lengths"][0] >= cut]),
                    "passes_failed_short": lenient(
                        [r for r in lab if r["lengths"][0] < cut])}
        ok = (a["kappa"] is not None and a["labeled"] >= TRUST_N
              and a["kappa"] >= TRUST_KAPPA)
        a["trust"] = "measured" if ok else "not established"
        m[mode] = a
    return m


# ------------------------------------------------------------- showing
def _preview(r, n=100):
    """The answer itself, without the placement line Tawjih puts first."""
    text = r.get("answer") or r.get("question") or ""
    head, _, rest = text.partition("\n\n")
    if rest and head.startswith(("المحل:", "Where:")):
        text = rest
    return " ".join(text.split())[:n]

def _disagreed(rows):
    """Labeled items where the judge gave another verdict (not those it
    could not decide: those count under position)."""
    return [r for r in rows if r["human"] and r["verdict"]
            and r["verdict"] not in ("inconsistent", r["human"])]


def _pc(v):
    return "-" if v is None else "%.0f%%" % (v * 100)


def _ci(ci):
    return "-" if ci[0] is None else "%.0f–%.0f%%" % (ci[0] * 100,
                                                      ci[1] * 100)


NAMES = {"graded": ("graded answers", "إجابات مقيَّمة"),
         "compared": ("compared answers", "إجابات مقارنة")}


def report_lines(run_, arabic=False):
    m = run_["measures"]
    i = 1 if arabic else 0
    L = []
    L.append("%s: %s · %s %s · %s" % (
        "التقييم" if arabic else "run", run_["name"],
        "الحَكَم" if arabic else "judge", run_["judge"], run_["at"]))
    L.append(("%d عنصراً، بلا حكم: %d · كل حكم غير موثق" if arabic else
              "%d items, no verdict: %d · every verdict unverified") % (
                  m["items"], m["no_verdict"]))
    t = m.get("time")
    if t:
        L.append(("الوقت: %s · متوسط الإجابة %s ث · متوسط الحكم %s ث · "
                  "الأبطأ %s (%s ث)" if arabic else
                  "time: %s · answer %s s on average · judge %s s on "
                  "average · slowest %s (%s s)") % (
                      _dur(t["total"]), t["answer_avg"] if t["answer_avg"]
                      is not None else "-", t["judge_avg"] if t["judge_avg"]
                      is not None else "-", t["slowest"],
                      t["slowest_seconds"]))
    for mode in ("graded", "compared"):
        a = m.get(mode)
        if not a:
            continue
        L.append("")
        L.append("## %s (%d)" % (NAMES[mode][i], a["items"]))
        if a["labeled"]:
            L.append(("الاتفاق مع تصنيفك: %d من %d (%s، مجال 95%%: %s)، "
                      "كابا %s" if arabic else
                      "agreement with your labels: %d of %d (%s, 95%% CI "
                      "%s), kappa %s") % (
                          a["agree"], a["labeled"], _pc(a["accuracy"]),
                          _ci(a["ci"]), a["kappa"]))
            labels = sorted(a["table"])
            L.append("    %-6s" % ("أنت\\الحكم" if arabic else "you\\judge")
                     + "".join("%7s" % x for x in labels))
            for h in labels:
                L.append("    %-6s" % h + "".join(
                    "%7d" % a["table"][h].get(j, 0) for j in labels))
        else:
            L.append("لا تصنيفات منك: الاتفاق غير مقيس" if arabic else
                     "no labels of yours: agreement not measured")
        if a.get("unlabeled"):
            L.append(("بلا تصنيف: %d" if arabic else "unlabeled: %d") %
                     a["unlabeled"])
        p = a.get("position")
        if p:
            L.append(("الموضع: غيّر الحكم رأيه بتبديل الترتيب في %d من %d "
                      "(%s)" if arabic else
                      "position: changed its mind when the order was swapped"
                      " in %d of %d (%s)") % (p["inconsistent"], p["asked"],
                                              _pc(p["share"])))
        ln = a.get("length")
        if ln and mode == "compared":
            L.append(("الطول: يفضّل الحكم الأطول %s، وأنت %s" if arabic else
                      "length: the judge prefers the longer %s, you %s") % (
                          _pc(ln["judge_prefers_longer"]),
                          _pc(ln["human_prefers_longer"])))
        elif ln:
            L.append(("الطول: يُنجح الحكم إجابات رسبت عندك: الطويلة %s، "
                      "القصيرة %s" if arabic else
                      "length: the judge passes answers you failed: long %s, "
                      "short %s") % (_pc(ln["passes_failed_long"]),
                                     _pc(ln["passes_failed_short"])))
        own = a.get("own_model")
        if own:
            L.append(("نموذج الحكم نفسه أجاب %d: الاتفاق فيها %s، وفي غيرها %s"
                      if arabic else
                      "answered by the judge's own model: %d; agreement there "
                      "%s, elsewhere %s") % (own["items"],
                                             _pc(own["agreement"]),
                                             _pc(own["others"])))
        if a["trust"] == "measured":
            L.append(("الحكم: اتفاق كبير على هذه المجموعة (كابا ≥ %.1f، %d "
                      "تصنيفاً فأكثر). يصلح فرزاً أولياً لمثلها، وأحكامه تبقى "
                      "غير موثقة." if arabic else
                      "verdict: substantial agreement on this set (kappa ≥ "
                      "%.1f, %d labels or more). Fit to sort items like "
                      "these first; its verdicts stay unverified.") % (
                          TRUST_KAPPA, TRUST_N))
        else:
            L.append(("الحكم: الثقة غير ثابتة (تحتاج كابا ≥ %.1f على %d "
                      "تصنيفاً فأكثر). لا يُعتمد عليه هنا." if arabic else
                      "verdict: trust not established (needs kappa ≥ %.1f "
                      "on %d labels or more). Do not lean on it here.") % (
                          TRUST_KAPPA, TRUST_N))
    todo = [r for r in run_["rows"] if not r["human"]]
    if todo:
        L.append("")
        L.append("## %s (%d): tawjih judge label %s ID=%s" % (
            "لتصنّفها" if arabic else "to label", len(todo), run_["name"],
            "pass|fail" if todo[0]["mode"] == "graded" else "a|b|tie"))
        for r in todo[:20]:
            L.append("- %s: %s %s · %s" % (
                r["id"], "الحكم" if arabic else "judge", r["verdict"] or "-",
                _preview(r)))
    dis = _disagreed(run_["rows"])
    if dis:
        L.append("")
        L.append("## %s (%d)" % ("خالفك فيها" if arabic else
                                 "where it disagreed with you", len(dis)))
        for r in dis[:20]:
            L.append("- %s: %s %s, %s %s · %s" % (
                r["id"], "أنت" if arabic else "you", r["human"],
                "الحكم" if arabic else "judge", r["verdict"], r["why"][:120]))
    return L


def to_md(run_, arabic=False):
    return "\n".join(report_lines(run_, arabic)) + "\n"


def to_html(run_, arabic=False):
    """One page, no outside files: the measures and every item."""
    m = run_["measures"]
    e = html.escape
    rows = []
    for r in run_["rows"]:
        agree = (r["human"] and r["verdict"] and
                 r["verdict"] == r["human"])
        cls = "" if not r["human"] or not r["verdict"] else (
            "ok" if agree else "no")
        qa = "<details><summary dir='auto'>%s</summary><p dir='auto'>%s</p>" \
            "</details>" % (e((r.get("question") or "")[:120]),
                            e(r.get("answer") or "")) \
            if r.get("question") else ""
        secs = lambda v: "-" if v is None else "%s" % v
        rows.append("<tr class='%s'><td>%s</td><td>%s</td><td>%s</td>"
                    "<td>%s</td><td>%s</td><td><bdi>%s</bdi></td>"
                    "<td><bdi>%s</bdi></td><td><bdi>%s</bdi></td>"
                    "<td dir='auto'>%s%s</td></tr>" % (
                        cls, e(r["id"]), e(r["mode"]), e(r["human"] or "-"),
                        e(r["verdict"] or "-"),
                        "●" if r["own_model"] else "",
                        e(r.get("started") or "-"),
                        secs(r.get("answer_seconds")),
                        secs(r.get("judge_seconds")), qa, e(r["why"])))
    cards = []
    for mode in ("graded", "compared"):
        a = m.get(mode)
        if not a:
            continue
        bar = int((a["accuracy"] or 0) * 100)
        extra = ""
        if a.get("position"):
            extra += "<p>%s: <bdi>%s</bdi></p>" % (
                "تغيّر بتبديل الترتيب" if arabic else
                "changed when swapped", _pc(a["position"]["share"]))
        labels = sorted(a["table"])
        conf = ("<table class='conf'><tr><th>%s</th>%s</tr>%s</table>" % (
            "أنت \\ الحَكَم" if arabic else "you \\ judge",
            "".join("<th>%s</th>" % e(j) for j in labels),
            "".join("<tr><th>%s</th>%s</tr>" % (e(h), "".join(
                "<td><bdi>%d</bdi></td>" % a["table"][h].get(j, 0)
                for j in labels)) for h in labels))) if labels else ""
        if a.get("own_model"):
            o = a["own_model"]
            extra += "<p>%s <bdi>%d</bdi>: <bdi>%s</bdi> · %s <bdi>%s</bdi>" \
                "</p>" % ("أجاب نموذجه" if arabic else "its own model",
                          o["items"], _pc(o["agreement"]),
                          "غيره" if arabic else "others", _pc(o["others"]))
        cards.append(
            "<section><h2>%s</h2><p class='big'><bdi>%s</bdi></p>"
            "<div class='bar'><span style='width:%d%%'></span></div>"
            "<p>%s <bdi>%d/%d</bdi> · %s <bdi>%s</bdi> · kappa "
            "<bdi>%s</bdi></p>%s%s<p class='%s'>%s</p>"
            "</section>" % (
                e(NAMES[mode][1 if arabic else 0]), _pc(a["accuracy"]), bar,
                "اتفاق" if arabic else "agreement", a["agree"], a["labeled"],
                "مجال 95%" if arabic else "95% CI", _ci(a["ci"]),
                a["kappa"], extra, conf,
                "good" if a["trust"] == "measured" else "warn",
                e(("موثوق على هذه المجموعة" if arabic else
                   "measured: fit to sort first") if a["trust"] == "measured"
                  else ("الثقة غير ثابتة" if arabic else
                        "trust not established"))))
    def lst(title, rs, show):
        if not rs:
            return ""
        return "<h2>%s <bdi>(%d)</bdi></h2><ul>%s</ul>" % (
            e(title), len(rs), "".join("<li dir='auto'><b>%s</b> %s</li>" % (
                e(r["id"]), e(show(r))) for r in rs[:50]))
    todo = [r for r in run_["rows"] if not r["human"]]
    lines = lst(("لتصنّفها: tawjih judge label %s ID=…" if arabic else
                 "To label: tawjih judge label %s ID=…") % run_["name"], todo,
                lambda r: "%s %s · %s" % (
                    "الحَكَم" if arabic else "judge", r["verdict"] or "-",
                    _preview(r, 160)))
    lines += lst("خالفك فيها" if arabic else "Where it disagreed with you",
                 _disagreed(run_["rows"]),
                 lambda r: "%s %s · %s %s · %s" % (
                     "أنت" if arabic else "you", r["human"],
                     "الحَكَم" if arabic else "judge", r["verdict"],
                     r["why"][:160]))
    return """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s"><head><meta charset="utf-8">
<title>%(title)s</title>
<style>
body{font-family:system-ui,"Noto Sans Arabic",sans-serif;margin:2rem auto;
max-width:960px;padding:0 1rem;color:#1d1d1f;background:#fafafa}
h1{font-size:1.4rem}section{display:inline-block;vertical-align:top;
width:280px;margin:.5rem;padding:1rem;border-radius:10px;background:#fff;
box-shadow:0 1px 3px #0002}.big{font-size:2rem;margin:.2rem 0}
.bar{height:8px;background:#e5e5ea;border-radius:4px}.bar span{display:block;
height:8px;background:#0a84ff;border-radius:4px}.good{color:#1a7f37}
.warn{color:#b35900}table{border-collapse:collapse;width:100%%;
margin-top:1rem;background:#fff}td,th{border-bottom:1px solid #eee;
padding:.35rem .5rem;font-size:.9rem;text-align:start}tr.ok td:nth-child(4)
{color:#1a7f37}tr.no td:nth-child(4){color:#c00;font-weight:600}
table.conf{width:auto;margin:.5rem 0}.conf td,.conf th{text-align:center;
padding:.2rem .6rem}ul{background:#fff;border-radius:10px;padding:1rem 2rem}
li{margin:.2rem 0}h2{font-size:1.05rem}
.note{color:#666;font-size:.85rem}
</style></head><body>
<h1>%(title)s</h1>
<p class="note">%(note)s</p>
%(cards)s
%(lines)s
<table><tr><th>id</th><th>%(mode)s</th><th>%(you)s</th><th>%(judge)s</th>
<th>%(own)s</th><th>%(at_)s</th><th>%(ans_s)s</th><th>%(jud_s)s</th>
<th>%(why)s</th></tr>
%(rows)s
</table>
<p class="note">Tawjih · tawjih judge · %(at)s</p>
</body></html>
""" % {"lang": "ar" if arabic else "en", "dir": "rtl" if arabic else "ltr",
       "title": e(("تقييم الحَكَم: %s" if arabic else "Judge: %s") %
                  run_["name"]),
       "note": e(("كل حكم غير موثق. الحَكَم: %s" % run_["judge"] if arabic
                  else "Every verdict is unverified. Judge: %s" %
                  run_["judge"]) + (" · " + report_lines(run_, arabic)[2]
                                    if m.get("time") else "")),
       "cards": "\n".join(cards), "lines": lines, "rows": "\n".join(rows),
       "mode": "النوع" if arabic else "kind",
       "you": "أنت" if arabic else "you",
       "judge": "الحَكَم" if arabic else "judge",
       "own": "نموذجه" if arabic else "own model",
       "why": "السبب" if arabic else "why", "at": e(run_["at"]),
       "at_": "البدء" if arabic else "started",
       "ans_s": "الإجابة (ث)" if arabic else "answer (s)",
       "jud_s": "الحكم (ث)" if arabic else "judge (s)"}


# ------------------------------------------------------------------ CLI
def _dir(root):
    return Path(root) / DIR


def _name_ok(name):
    if not re.fullmatch(r"[\w.-]{1,64}", name or "", re.UNICODE):
        die("judge: a name of letters, digits, . _ - (up to 64)")
    return name


def load_run(root, name):
    p = _dir(root) / (_name_ok(name) + ".json")
    if not p.is_file():
        die("no judge run '%s' (tawjih judge list)" % name)
    return json.loads(p.read_text(encoding="utf-8"))


def save_run(root, r):
    d = _dir(root)
    d.mkdir(parents=True, exist_ok=True)
    (d / (r["name"] + ".json")).write_text(json.dumps(
        r, ensure_ascii=False, indent=1), encoding="utf-8")


def label(r, pairs):
    """The person's verdicts on items of a run: {id: verdict}."""
    rows = {x["id"]: x for x in r["rows"]}
    for rid, v in pairs.items():
        if rid not in rows:
            die("no item '%s' in %s" % (rid, r["name"]))
        v = v.lower()
        ok = ("pass", "fail") if rows[rid]["mode"] == "graded" else \
            ("a", "b", "tie")
        if v not in ok:
            die("item %s: %s" % (rid, " or ".join(ok)))
        rows[rid]["human"] = v
        rows[rid]["human_by"] = who()
    r["measures"] = measure(r["rows"])
    return r


def cmd_judge(a, rerun=None):
    st = Store(a.project)
    root = st.root
    ar = bool(getattr(a, "arabic", False))
    if a.action == "run":
        if not a.args:
            die("judge run FILE --judge MODEL")
        if not a.judge:
            die("judge run: --judge MODEL (the model that grades)")
        items = read_items(a.args[0], asked=a.tawjih)
        answer_fn, by = None, ""
        if any(it["mode"] == "graded" and it.get("answer") is None
               for it in items):
            runner = captured(rerun)
            by = "tawjih:%s/%s" % (a.backend or "", a.model or "")

            def answer(q):              # a fresh conversation for each
                bot = Assistant(root, runner, backend=a.backend or None,
                                model=a.model or "")
                return bot.ask(q)
            answer_fn = answer
            if a.judge in (a.model or "",):
                print("! the judge is the model that answered: its own "
                      "answers are marked, and measured apart", flush=True)
        backend = a.judge_backend or getattr(a, "backend", None)

        def ask(prompt):
            reply, _ = call_model(root, backend, prompt, a.judge)
            return reply
        name = _name_ok(a.name or time.strftime("run-%Y%m%d-%H%M%S"))
        old = _dir(root) / (name + ".json")
        done = None
        if old.is_file():
            if not a.resume:
                die("a run named '%s' exists: --resume to go on with it, "
                    "or another --name" % name)
            prev = json.loads(old.read_text(encoding="utf-8"))
            done = {x["id"]: x for x in prev["rows"]}
            print("resuming %s: %d of %d have a verdict" % (
                name, sum(1 for x in prev["rows"] if x.get("verdict")),
                len(items)), flush=True)
        r = {"name": name, "judge": a.judge, "backend": backend or "",
             "file": Path(a.args[0]).name, "by": who(),
             "at": time.strftime("%Y-%m-%d %H:%M:%S"),
             "tawjih": bool(a.tawjih), "items": len(items),
             "rows": [], "measures": measure([])}

        def keep(rows):                 # the run so far, after each item
            r["rows"] = rows
            r["measures"] = measure(rows)
            save_run(root, r)
        print("%s · %d %s · %s %s" % (
            r["at"], len(items), "items", "judge", a.judge), flush=True)
        run(items, ask, a.judge, answer=answer_fn, by=by,
            progress=lambda line: print(line, flush=True), after=keep,
            done=done)
        r["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_run(root, r)
        print()
        print("\n".join(report_lines(r, ar)))
        return 0
    if a.action == "label":
        if os.environ.get("TAWJIH_ASSISTANT"):
            die("the labels are the person's")
        if len(a.args) < 2:
            die("judge label NAME ID=pass ID=fail ...")
        r = load_run(root, a.args[0])
        pairs = {}
        for x in a.args[1:]:
            if "=" not in x:
                die("judge label NAME ID=VERDICT")
            k, v = x.split("=", 1)
            pairs[k.strip()] = v.strip()
        save_run(root, label(r, pairs))
        print("\n".join(report_lines(r, ar)))
        return 0
    if a.action == "show":
        if not a.args:
            die("judge show NAME")
        r = load_run(root, a.args[0])
        if a.json:
            print(json.dumps(r["measures"], ensure_ascii=False, indent=1))
        elif a.html:
            Path(a.html).write_text(to_html(r, ar), encoding="utf-8")
            print(a.html)
        else:
            print(to_md(r, ar), end="")
        return 0
    if a.action == "list":
        d = _dir(root)
        for p in sorted(d.glob("*.json")) if d.is_dir() else []:
            r = json.loads(p.read_text(encoding="utf-8"))
            ms = [r["measures"].get(m) for m in ("graded", "compared")]
            ms = [m for m in ms if m]
            print("%-24s %-20s %s" % (r["name"], r["judge"], " · ".join(
                "%s %s kappa %s" % (_pc(m["accuracy"]), m["trust"],
                                    m["kappa"]) for m in ms)))
        return 0
    die("judge: run, label, show, list")


def add_judge_parser(sub, rerun=None):
    s = sub.add_parser("judge", aliases=["حكم"],
                       help="a measured judge: a model grades or compares "
                       "answers (verdicts unverified), and the judge is "
                       "measured against your labels (agreement, kappa, "
                       "position, length, its own answers)")
    s.add_argument("action", choices=["run", "label", "show", "list"])
    s.add_argument("args", nargs="*", metavar="FILE|NAME")
    s.add_argument("--judge", metavar="MODEL", help="run: the model that "
                   "grades")
    s.add_argument("--judge-backend", metavar="PROVIDER",
                   help="run: its provider (default: the project's)")
    s.add_argument("--name", help="run: the run's name")
    s.add_argument("--resume", action="store_true",
                   help="run: go on with the run of this --name: keep what "
                   "has a verdict, judge again what has an answer only")
    s.add_argument("--tawjih", action="store_true",
                   help="run: Tawjih's assistant answers the questions that "
                   "have no answer, then the judge grades them")
    s.add_argument("--backend", metavar="PROVIDER",
                   help="run --tawjih: the assistant's provider")
    s.add_argument("--model", metavar="MODEL",
                   help="run --tawjih: the assistant's model")
    s.add_argument("--html", metavar="FILE", help="show: one page")
    s.add_argument("--json", action="store_true", help="show: the measures")
    s.add_argument("--arabic", "--ar", action="store_true",
                   help="the report in Arabic")
    s.set_defaults(fn=lambda a: cmd_judge(a, rerun))


__all__ = ["add_judge_parser", "cmd_judge"]
