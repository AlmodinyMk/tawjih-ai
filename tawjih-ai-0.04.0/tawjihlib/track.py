"""The control and development layer (طبقة التحكم والتطوير): independent of
the three stages, it works on them. For a placed request (sci) and its
elements it keeps:

  the status    of each element: planned, active, done, blocked, dropped;
  indicators    a target, an actual value and a unit; the deviation is
                worked out by Tawjih;
  gates         a control point with a criterion, guarding the way out of a
                stage: while it has not passed, no element of a later stage
                may become active or done;
  changes       to an element, with why; applied only when a person
                approves, and the element then gets a new version (the old
                one stays in its history);
  development   improvements Tawjih proposes by fixed rules (a gate that
                failed, a large deviation, a blocked element, what the
                stage needs and is missing); a person accepts one, and it
                becomes a new request linked to this one.

The report is written by Tawjih from these records, never by the model: no
model can make up progress or a gate's result. Only a person changes them;
the assistant reads the report.

    tawjih track RID                                     the report
    tawjih track RID --status E2=done
    tawjih track RID --indicator "charging time" --target 4 --actual 5 --unit h
    tawjih track RID --gate "design review" --criterion "..." --stage 1 --result pass
    tawjih track RID --change E3 --what "..." --why "..."
    tawjih track RID --decide C1 approve|reject
    tawjih track RID --improve accept|dismiss D1

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import hashlib
import json
import os
import re
import time
from pathlib import Path

from .core import Store, die, who
from .plus import mask_secrets
from .styles import _table, is_arabic
from .sci import (
    KINDS, NEEDS, STAGES, locate, missing, record, records,
)

TRACK_DIR = Path("sci") / "track"
STATUS = {"planned": ("مخطط", "planned"), "active": ("جارٍ", "active"),
          "done": ("منجز", "done"), "blocked": ("متوقف", "blocked"),
          "dropped": ("ملغى", "dropped")}
STATUS_WORDS = {"مخطط": "planned", "جار": "active", "جاري": "active",
                "منجز": "done", "متوقف": "blocked", "ملغى": "dropped",
                "ملغي": "dropped"}
RESULTS = {"pending": ("معلّقة", "pending"), "pass": ("عبرت", "passed"),
           "fail": ("لم تعبر", "failed")}
DEVIATION = 0.10            # a deviation over 10% of the target is flagged
RID = re.compile(r"\br-[0-9a-f]{6}\b")


# ------------------------------------------------------------- the record
def _path(root, rid):
    return Path(root) / TRACK_DIR / ("%s.json" % rid)


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def load(root, rid):
    """The request's control record, made from its sci record the first
    time. None when the request was never placed."""
    f = _path(root, rid)
    if f.is_file():
        return json.loads(f.read_text(encoding="utf-8"))
    rec = next((r for r in records(root) if r.get("id") == rid), None)
    if rec is None:
        return None
    return {"rid": rid, "text": rec.get("text", ""),
            "stage": rec.get("stage", []), "parts": rec.get("parts", []),
            "parent": rec.get("parent"),
            "elements": {e["id"]: dict(e, status="planned", version=1,
                                       history=[])
                         for e in rec.get("elements") or []},
            "indicators": [], "gates": [], "changes": [],
            "improvements": {}, "log": []}


def save(root, t):
    f = _path(root, t["rid"])
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(t, ensure_ascii=False, indent=1),
                 encoding="utf-8")


def _log(t, what):
    t["log"].append({"at": _now(), "by": who(), "what": what})


def _person_only():
    if os.environ.get("TAWJIH_ASSISTANT"):
        die("the control layer is changed by a person; the assistant reads "
            "its report")


# ---------------------------------------------------------- the controls
def _gate_holds(t, stage):
    """The gate that stops work at this stage: one guarding an earlier
    stage that has not passed (pending or failed); None when none does."""
    for g in t["gates"]:
        if g["stage"] < stage and g["result"] != "pass":
            return g
    return None


def set_status(t, eid, status):
    if eid not in t["elements"]:
        die("no element %s in %s" % (eid, t["rid"]))
    status = STATUS_WORDS.get(status, status)
    if status not in STATUS:
        die("a status is one of %s" % ", ".join(STATUS))
    e = t["elements"][eid]
    if status in ("active", "done"):
        g = _gate_holds(t, e.get("stage") or 1)
        if g:
            die("%s is at stage %s; the gate %s (%s) has not passed: %s" % (
                eid, e.get("stage"), g["id"], g["name"], g["criterion"]))
    e["history"].append({"at": _now(), "by": who(), "status": e["status"]})
    e["status"] = status
    _log(t, "%s %s" % (eid, status))


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def set_indicator(t, name, target=None, actual=None, unit=None):
    name = " ".join(str(name).split())
    if not name:
        die("an indicator needs a name")
    ind = next((i for i in t["indicators"] if i["name"] == name or
                i["id"] == name), None)
    if ind is None:
        if target is None:
            die("a new indicator needs --target")
        ind = {"id": "I%d" % (len(t["indicators"]) + 1), "name": name,
               "target": None, "actual": None, "unit": unit or "",
               "history": []}
        t["indicators"].append(ind)
    else:
        ind["history"].append({"at": _now(), "target": ind["target"],
                               "actual": ind["actual"]})
    if target is not None:
        ind["target"] = target
    if actual is not None:
        ind["actual"] = actual
    if unit is not None:
        ind["unit"] = unit
    ind["by"], ind["at"] = who(), _now()
    _log(t, "indicator %s" % ind["id"])
    return ind


def deviation(ind):
    """(actual - target) / target, when both are numbers and the target
    is not zero; else None."""
    a, g = _num(ind.get("actual")), _num(ind.get("target"))
    if a is None or g is None or g == 0:
        return None
    return (a - g) / abs(g)


def set_gate(t, name, criterion=None, stage=None, result=None):
    name = " ".join(str(name).split())
    g = next((x for x in t["gates"] if x["name"] == name or
              x["id"] == name), None)
    if g is None:
        if not criterion:
            die("a new gate needs --criterion (what passing means)")
        try:
            stage = int(stage) if stage is not None else \
                (t["stage"][0] if t["stage"] else 1)
        except ValueError:
            die("a gate's --stage is 1, 2 or 3")
        if stage not in STAGES:
            die("a gate's --stage is 1, 2 or 3")
        g = {"id": "G%d" % (len(t["gates"]) + 1), "name": name,
             "criterion": mask_secrets(criterion), "stage": stage,
             "result": "pending", "history": []}
        t["gates"].append(g)
    elif criterion:
        g["criterion"] = mask_secrets(criterion)
    if result is not None:
        result = {"pass": "pass", "passed": "pass", "عبرت": "pass",
                  "fail": "fail", "failed": "fail", "لم تعبر": "fail",
                  "pending": "pending"}.get(result)
        if result is None:
            die("a gate's --result is pass, fail or pending")
        g["history"].append({"at": _now(), "by": who(),
                             "result": g["result"]})
        g["result"] = result
    _log(t, "gate %s %s" % (g["id"], g["result"]))
    return g


def ask_change(t, eid, what, why):
    if eid not in t["elements"]:
        die("no element %s in %s" % (eid, t["rid"]))
    if not what or not why:
        die("a change needs --what (the new text) and --why")
    c = {"id": "C%d" % (len(t["changes"]) + 1), "element": eid,
         "what": mask_secrets(" ".join(what.split()))[:200],
         "why": mask_secrets(" ".join(why.split()))[:300],
         "state": "pending", "asked_by": who(), "at": _now()}
    t["changes"].append(c)
    _log(t, "change %s on %s asked" % (c["id"], eid))
    return c


def decide(t, cid, verdict):
    c = next((x for x in t["changes"] if x["id"] == cid), None)
    if c is None:
        die("no change %s in %s" % (cid, t["rid"]))
    if c["state"] != "pending":
        die("%s is already %s" % (cid, c["state"]))
    verdict = {"approve": "approved", "accept": "approved",
               "reject": "rejected"}.get(verdict)
    if verdict is None:
        die("--decide CID approve|reject")
    c["state"], c["decided_by"], c["decided_at"] = verdict, who(), _now()
    if verdict == "approved":
        e = t["elements"][c["element"]]
        e["history"].append({"at": _now(), "by": who(), "version":
                             e["version"], "text": e["text"],
                             "change": cid})
        e["text"], e["version"] = c["what"], e["version"] + 1
    _log(t, "change %s %s" % (cid, verdict))
    return c


# ----------------------------------------------------------- development
def _did(source):
    return "D" + hashlib.sha1(source.encode("utf-8")).hexdigest()[:4]


def proposals(t):
    """Improvements by fixed rules: {id: {what, why (Arabic), what_en,
    why_en, source}}."""
    out = {}

    def add(source, what, why, what_en, why_en):
        out[_did(source)] = {"what": what, "why": why, "what_en": what_en,
                             "why_en": why_en, "source": source}
    for g in t["gates"]:
        if g["result"] == "fail":
            add("gate:%s:%d" % (g["id"], len(g["history"])),
                "أعد العمل على المرحلة %d حتى تعبر %s: %s" % (
                    g["stage"], g["name"], g["criterion"]),
                "%s لم تعبر" % g["id"],
                "rework stage %d until %s passes: %s" % (
                    g["stage"], g["name"], g["criterion"]),
                "%s did not pass" % g["id"])
    for i in t["indicators"]:
        d = deviation(i)
        if d is not None and abs(d) > DEVIATION:
            add("ind:%s:%s:%s" % (i["id"], i["target"], i["actual"]),
                "راجع %s: الفعلي %s والمستهدف %s %s" % (
                    i["name"], i["actual"], i["target"], i["unit"]),
                "%s منحرف %+.0f%% عن المستهدف" % (i["id"], d * 100),
                "review %s: actual %s, target %s %s" % (
                    i["name"], i["actual"], i["target"], i["unit"]),
                "%s is %+.0f%% off its target" % (i["id"], d * 100))
    for eid, e in t["elements"].items():
        if e["status"] == "blocked":
            alts = [x for x, y in t["elements"].items()
                    if y.get("alternative_to") == eid and
                    y["status"] not in ("dropped", "done")]
            if alts:
                add("blocked:%s" % eid,
                    "فعّل البديل %s بدل %s: %s" % (alts[0], eid, e["text"]),
                    "%s متوقف" % eid,
                    "take up the alternative %s instead of %s: %s" % (
                        alts[0], eid, e["text"]), "%s is blocked" % eid)
            else:
                add("blocked:%s" % eid, "فكّ توقف %s: %s" % (eid, e["text"]),
                    "%s متوقف" % eid,
                    "unblock %s: %s" % (eid, e["text"]),
                    "%s is blocked" % eid)
    loc = {"stage": t["stage"], "primary": t["stage"][0] if t["stage"]
           else None, "parts": t["parts"]}
    for ar, en in missing(list(t["elements"].values()), loc):
        add("missing:%s" % en, "غطِّ: %s" % ar, "تحتاجه المرحلة",
            "cover: %s" % en, "the stage needs %s" % en)
    return out


def improve(root, t, verdict, did):
    props = proposals(t)
    if did not in props:
        die("no proposed improvement %s (tawjih track %s)" % (did, t["rid"]))
    if did in t["improvements"]:
        die("%s is already %s" % (did, t["improvements"][did]["state"]))
    p = dict(props[did], by=who(), at=_now())
    if verdict == "accept":
        loc = locate(root, p["what"])
        loc["parent"] = t["rid"]
        new = record(root, loc, p["what"], None, None)
        p.update(state="accepted", request=new["id"])
    elif verdict == "dismiss":
        p["state"] = "dismissed"
    else:
        die("--improve accept|dismiss DID")
    t["improvements"][did] = p
    _log(t, "improvement %s %s" % (did, p["state"]))
    return p


# ---------------------------------------------------------------- report
def report(t, arabic=True, fmt="text"):
    """The control report, from the records alone."""
    i = 0 if arabic else 1
    md = fmt == "md"
    L = []

    def title(ar, en):
        L.append(("## %s" if md else "%s") % (ar if arabic else en))
    els = t["elements"]
    head = ("تقرير المتابعة" if arabic else "Control report") + \
        " — %s" % t["rid"]
    L.append(("# %s" if md else "%s") % head)
    L.append(t.get("text", ""))
    counts = {}
    for e in els.values():
        counts[e["status"]] = counts.get(e["status"], 0) + 1
    must = [e for e in els.values() if e.get("need") == "mandatory"]
    done = sum(1 for e in must if e["status"] == "done")
    title("الحالة", "Status")
    if els:
        L.append(("، " if arabic else ", ").join(
            "%s %d" % (STATUS[s][i], n) for s, n in sorted(counts.items())))
        if must:
            L.append(("الضروري المنجز: %d من %d" if arabic else
                      "Mandatory done: %d of %d") % (done, len(must)))
    else:
        L.append("لا عناصر لهذا الطلب" if arabic else
                 "This request has no elements")
    if els:
        title("العناصر", "Elements")
        rows = [["المعرف", "العنصر", "النوع", "الإلزام", "المرحلة", "الحالة",
                 "الإصدار"] if arabic else
                ["ID", "Element", "Kind", "Need", "Stage", "Status",
                 "Version"]]
        for eid, e in els.items():
            rows.append([eid, e["text"],
                         KINDS[e["kind"]][i] if e.get("kind") else "?",
                         NEEDS[e["need"]][i] if e.get("need") else "?",
                         str(e.get("stage") or "?"), STATUS[e["status"]][i],
                         str(e["version"])])
        L.append(_table(rows, md))
    title("المؤشرات", "Indicators")
    if t["indicators"]:
        rows = [["المعرف", "المؤشر", "المستهدف", "الفعلي", "الانحراف"]
                if arabic else ["ID", "Indicator", "Target", "Actual",
                                "Deviation"]]
        for ind in t["indicators"]:
            d = deviation(ind)
            rows.append([ind["id"], ind["name"],
                         "%s %s" % (ind["target"], ind["unit"]),
                         ("%s %s" % (ind["actual"], ind["unit"]))
                         if ind["actual"] is not None else
                         ("لم يُقَس" if arabic else "not measured"),
                         "%+.0f%%" % (d * 100) if d is not None else "-"])
        L.append(_table(rows, md))
    else:
        L.append("لم يُقَس شيء بعد" if arabic else "Nothing measured yet")
    title("نقاط التحكم", "Gates")
    if t["gates"]:
        rows = [["المعرف", "النقطة", "تحرس المرحلة", "المعيار", "النتيجة"]
                if arabic else ["ID", "Gate", "Guards stage", "Criterion",
                                "Result"]]
        for g in t["gates"]:
            rows.append([g["id"], g["name"], str(g["stage"]),
                         g["criterion"], RESULTS[g["result"]][i]])
        L.append(_table(rows, md))
    else:
        L.append("لا نقاط تحكم" if arabic else "No gates")
    if t["changes"]:
        title("التغييرات", "Changes")
        state = {"pending": ("بانتظار قرارك", "waiting for you"),
                 "approved": ("طُبّق", "applied"),
                 "rejected": ("رُفض", "rejected")}
        for c in t["changes"]:
            L.append("%s %s %s: %s — %s (%s)" % (
                "-" if md else "•", c["id"], c["element"], c["what"],
                c["why"], state[c["state"]][i]))
    props = proposals(t)
    open_ = {k: v for k, v in props.items() if k not in t["improvements"]}
    title("التطوير", "Development")
    if open_:
        for k, v in sorted(open_.items(), key=lambda x: x[1]["source"]):
            L.append("%s %s %s (%s)" % (
                "-" if md else "•", k, v["what"] if arabic else v["what_en"],
                v["why"] if arabic else v["why_en"]))
    for k, v in t["improvements"].items():
        L.append("%s %s %s — %s%s" % (
            "-" if md else "•", k, v["what"] if arabic else
            v.get("what_en", v["what"]),
            {"accepted": ("قُبل", "accepted"), "dismissed": (
                "تُرك", "dismissed")}[v["state"]][i],
            " → %s" % v["request"] if v.get("request") else ""))
    if not open_ and not t["improvements"]:
        L.append("لا مقترحات" if arabic else "Nothing proposed")
    return "\n\n".join(x for x in L if x)


def reports_for(root, text, arabic=None, fmt="text"):
    """The reports of the placed requests a message names (r-xxxxxx), for
    the assistant to read; in the message's language (its ids left out,
    since their Latin letters would tip the count)."""
    if arabic is None:
        arabic = is_arabic(RID.sub(" ", text or ""))
    out = []
    for rid in dict.fromkeys(RID.findall(text or "")):
        t = load(root, rid)
        if t is not None:
            out.append(report(t, arabic, fmt))
    return out


# ------------------------------------------------------------------ CLI
def cmd_track(a):
    root = Store(a.project).root
    t = load(root, a.rid)
    if t is None:
        die("no placed request %s (tawjih sci parts, sci/requests.jsonl)" %
            a.rid)
    changing = any([a.status, a.indicator, a.gate, a.change, a.decide,
                    a.improve])
    if changing:
        _person_only()
        # a gate passed in the same call frees the statuses after it
        if a.gate:
            set_gate(t, a.gate, a.criterion, a.stage, a.result)
        if a.indicator:
            set_indicator(t, a.indicator, a.target, a.actual, a.unit)
        if a.change:
            ask_change(t, a.change, a.what, a.why)
        if a.decide:
            decide(t, a.decide[0], a.decide[1])
        for s in a.status or []:
            if "=" not in s:
                die("--status E2=done")
            eid, st = s.split("=", 1)
            set_status(t, eid.strip(), st.strip())
        if a.improve:
            improve(root, t, a.improve[0], a.improve[1])
        save(root, t)
    if a.json:
        print(json.dumps(dict(t, proposals=proposals(t)), ensure_ascii=False,
                         indent=1))
    else:
        print(report(t, is_arabic(t.get("text", "")) if a.lang is None
                     else a.lang == "ar", a.format or "text"))
    return 0


def add_track_parser(sub):
    s = sub.add_parser("track", aliases=["متابعة"],
                       help="the control and development layer of a placed "
                       "request: status of its elements, indicators, gates, "
                       "changes (approved by a person), proposed "
                       "improvements; the report")
    s.add_argument("rid", metavar="RID", help="the request (r-xxxxxx)")
    s.add_argument("--status", nargs="+", metavar="E=STATUS",
                   help="planned, active, done, blocked, dropped")
    s.add_argument("--indicator", metavar="NAME")
    s.add_argument("--target")
    s.add_argument("--actual")
    s.add_argument("--unit")
    s.add_argument("--gate", metavar="NAME")
    s.add_argument("--criterion")
    s.add_argument("--stage", help="the stage a gate guards (1, 2, 3)")
    s.add_argument("--result", help="pass, fail or pending")
    s.add_argument("--change", metavar="EID")
    s.add_argument("--what", help="change: the element's new text")
    s.add_argument("--why", help="change: why")
    s.add_argument("--decide", nargs=2, metavar=("CID", "approve|reject"))
    s.add_argument("--improve", nargs=2, metavar=("accept|dismiss", "DID"))
    s.add_argument("--format", choices=["text", "md"])
    s.add_argument("--lang", choices=["ar", "en"])
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_track)


__all__ = ["add_track_parser", "cmd_track"]
