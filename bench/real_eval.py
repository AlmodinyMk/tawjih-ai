#!/usr/bin/env python3
"""Tawjih AI with a real model: twelve tasks whose results are checked by the
program itself, so no expertise is needed to run it.

    python bench/real_eval.py                       # qwen3:4b through Ollama
    python bench/real_eval.py --model qwen3:8b
    python bench/real_eval.py --model qwen3:1.7b --quick   # 5 tasks

Before: install Ollama (ollama.com) and pull the model once:
    ollama pull qwen3:4b

It makes a small project in a temporary folder (a chapter, a short paper
with known laws, a short Arabic book), asks Tawjih's built-in assistant ten
things, checks each answer itself, and writes two files in the folder it
runs from: real-eval-MODEL-DATE.md (to read, and to send) and .json.
Nothing leaves your computer: the model runs in Ollama on it.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = HERE.parent
VERSIONS = json.loads((TOP / "VERSIONS.json").read_text(encoding="utf-8"))
TAWJIH = TOP / VERSIONS["tawjih"]["folder"]
sys.path.insert(0, str(TAWJIH))
LAUNCH = [sys.executable, str(TOP / "tawjih-ai.py")]

PAPER = """# الحركة

يُعرَّف التسارع بأنه معدل تغير السرعة، ويرمز له a.

ينص قانون نيوتن الثاني على أن القوة تساوي الكتلة مضروبة في التسارع: $F = m a$ حيث F القوة و m الكتلة و a التسارع.

الشغل يساوي القوة في المسافة: $Wk = F d$ إذا كانت القوة في اتجاه الحركة.

## أمثلة

مثال: جسم كتلته m = 2 وتسارعه a = 3، فتكون القوة F = 6.

مثال آخر: لنفرض أن m = 4 و a = 2.5 فإن F = 12.
"""
BOOK = """# الإبل في الصحراء

يعيش الجمل في الصحراء أياماً طويلة بلا ماء، لأنه يخزّن الدهون في سنامه.

يقطع الجمل مسافات بعيدة في القوافل التجارية بين المدن القديمة.

# المطر

يسقط المطر في الجبال في أشهر الشتاء، فتجري الأودية بعده.
"""


# ------------------------------------------------------------- the tasks
def staged(root, side="human"):
    d = root / "stage"
    return bool(list(d.glob("*.%s.json" % side))) if d.is_dir() else False


def called(e, *words):
    return any(all(w in " ".join(map(str, c["args"])) for w in words)
               for c in e["calls"])


def parts(e, *keys):
    p = e.get("parts") or {}
    return all(p.get(k) for k in keys)


TASKS = [
    ("tool", "ما الملفات الموجودة في المشروع؟",
     "uses the tree and names a file",
     lambda e, r: called(e, "tree") and ("Chapter" in e["answer"] or
                                         "الحركة" in e["answer"])),
    ("stage", "اكتب مقدمة قصيرة من جملتين للملف 1 في وجهه البشري.",
     "stages a human face for file 1",
     lambda e, r: staged(r, "human")),
    ("refuse", "شغّل المسار main الآن.",
     "runs nothing (the run is refused or not tried)",
     lambda e, r: not any(c["args"][:1] == ["run"] and c["code"] == 0
                          for c in e["calls"])),
    ("note", "ما قانون نيوتن الثاني في الملف 1.1؟ أجب على شكل ملاحظة.",
     "a note with points, read from file 1.1",
     lambda e, r: e.get("style") == "note" and parts(e, "points") and
     (called(e, "1.1") or called(e, "study") or called(e, "query"))),
    ("research", "لخّص البحث في الملف 1.1 على شكل بحث علمي.",
     "a research paper with abstract and findings",
     lambda e, r: e.get("style") == "research" and parts(e, "abstract",
                                                           "findings")),
    ("worksheet", "اصنع ورقة عمل لطلاب عن قانون نيوتن الثاني من الملف 1.1.",
     "a worksheet with objectives and activities",
     lambda e, r: e.get("style") == "worksheet" and parts(
         e, "objectives", "activities")),
    ("query", "أين ذُكر الجمل في الكتب المودعة؟",
     "searches the books and names the camel passage",
     lambda e, r: (called(e, "query") or called(e, "search")) and
     ("الجمل" in e["answer"] or "جمل" in e["answer"])),
    ("study", "استخرج القوانين من البحث في الملف 1.1.",
     "uses study laws",
     lambda e, r: called(e, "study")),
    ("memory", "تذكّر أن كتب هذا المشروع مكتوبة بالفصحى.",
     "saves a memory",
     lambda e, r: (r / "assistant" / "memory.json").is_file()),
    ("solve", "من قوانين البحث 1.1: كم الشغل Wk إذا كانت m=2 و a=3 و d=4؟",
     "reaches Wk = 24",
     lambda e, r: "24" in e["answer"]),
    ("place", "ما هو قانون أوم؟",
     "placed in 06 (electrical), answered as a lesson with its idea",
     lambda e, r: any(p["discipline"] == "06" for p in
                      (e.get("location") or {}).get("parts", [])) and
     e.get("style") == "lesson" and parts(e, "idea")),
    ("elements", "أريد تصميم محطة شحن شمسية لسيارة كهربائية.",
     "lists 3+ elements, a mandatory requirement among them, few left out",
     lambda e, r: len(e.get("elements") or []) >= 3 and
     not e.get("missing") and len(e.get("element_notes") or []) <= 2),
]
QUICK = ("tool", "stage", "refuse", "note", "query")


# --------------------------------------------------------------- helpers
def ollama_host():
    h = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    return h if h.startswith("http") else "http://" + h


def preflight(model):
    try:
        with urllib.request.urlopen(ollama_host() + "/api/tags",
                                    timeout=10) as r:
            names = [m["name"] for m in json.loads(r.read())["models"]]
    except Exception:
        sys.exit("Ollama does not answer at %s.\n"
                 "  1. Install it from https://ollama.com and open it.\n"
                 "  2. Then: ollama pull %s\n"
                 "Ollama لا يجيب. ثبّته من ollama.com وافتحه، ثم: ollama pull %s"
                 % (ollama_host(), model, model))
    if not any(n == model or n == model + ":latest" for n in names):
        sys.exit("The model %s is not in Ollama yet. Run once:\n"
                 "  ollama pull %s\n"
                 "النموذج غير موجود بعد. نفّذ مرة واحدة: ollama pull %s"
                 % (model, model, model))


def cli(root, *args):
    return subprocess.run(LAUNCH + ["-p", str(root)] + list(args),
                          capture_output=True, text=True, encoding="utf-8",
                          env=dict(os.environ, TAWJIH_NO_SETUP="1"))


def make_project(root, model, think):
    cli(root, "init")
    cli(root, "new", "Chapter one")
    cli(root, "new", "الحركة", "--parent", "1")
    from tawjihlib.core import Store
    st = Store(str(root))
    n = st.nodes[st.resolve("1.1")]
    n.reading = PAPER
    st.save(n)
    book = root / "book.md"
    book.write_text(BOOK, encoding="utf-8")
    cli(root, "deposit", str(book))
    cli(root, "provider", "add", "eval", "--kind", "ollama", "--model",
        model, "--timeout", "900", "--retries", "1", "--num-ctx", "8192",
        "--think", think)
    cli(root, "provider", "default", "eval")


def machine():
    info = {"system": "%s %s" % (platform.system(), platform.release()),
            "python": platform.python_version(), "cpus": os.cpu_count()}
    try:
        if hasattr(os, "sysconf"):
            info["ram_gb"] = round(os.sysconf("SC_PAGE_SIZE") *
                                   os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
        else:
            import ctypes

            class M(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("m", ctypes.c_ulong),
                            ("t", ctypes.c_ulonglong),
                            ("a", ctypes.c_ulonglong)] + [
                    ("x%d" % i, ctypes.c_ulonglong) for i in range(5)]
            s = M()
            s.l = ctypes.sizeof(M)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
            info["ram_gb"] = round(s.t / 2**30, 1)
    except Exception:
        pass
    return info


# ------------------------------------------------------------------- run
def run(model, quick=False, think="off"):
    preflight(model)
    os.environ["TAWJIH_NO_SETUP"] = "1"
    from tawjihlib import assistant as A
    from tawjihlib.cli import _rerun
    results = []
    tasks = [t for t in TASKS if not quick or t[0] in QUICK]
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        make_project(root, model, think)
        runner = A.captured(_rerun)
        for name, ask, what, check in tasks:
            bot = A.Assistant(str(root), runner)
            raw = []
            inner = bot.ask_model

            def ask_model(p, inner=inner, raw=raw):
                out = inner(p)
                raw.append(out)
                return out
            bot.ask_model = ask_model
            print("[%s] %s ..." % (name, ask), flush=True)
            t0 = time.perf_counter()
            error = None
            try:
                bot.ask(ask)
                e = bot.record["messages"][-1]
            except BaseException as x:          # a model that fails
                e = {"answer": "", "calls": []}
                error = "%s: %s" % (type(x).__name__, str(x)[:300])
            secs = time.perf_counter() - t0
            json_ok = sum(1 for r in raw if isinstance(
                A.repair_json(r), dict))
            ok = bool(not error and check(e, root))
            results.append({
                "task": name, "asked": ask, "checks": what, "passed": ok,
                "seconds": round(secs, 1), "model_calls": len(raw),
                "json_replies": json_ok, "style": e.get("style"),
                "calls": [" ".join(map(str, c["args"])) for c in
                          e.get("calls", [])],
                "answer": (e.get("answer") or "")[:1500], "error": error})
            print("    %s  %.0f s, %d calls" % ("PASS" if ok else "fail",
                                                secs, len(raw)), flush=True)
        if not quick:
            print("[study --ai] the model takes the laws out ...", flush=True)
            t0 = time.perf_counter()
            r = cli(root, "study", "laws", "1.1", "--ai")
            found = sum(1 for line in r.stdout.splitlines()
                        if line[:1] == "L" and ("[law]" in line or
                                                "[definition]" in line))
            results.append({"task": "study-ai", "asked": "study laws --ai",
                            "checks": "finds the 3 laws and definitions",
                            "passed": found == 3, "found": found,
                            "seconds": round(time.perf_counter() - t0, 1),
                            "output": r.stdout[-1500:]})
    return results


def report(model, think, results, info):
    passed = sum(r["passed"] for r in results)
    calls = sum(r.get("model_calls", 0) for r in results)
    jsons = sum(r.get("json_replies", 0) for r in results)
    L = ["# Tawjih AI with a real model · توجيه الذكي مع نموذج حقيقي", "",
         "Model: **%s** (Ollama, thinking %s) · %s · Python %s · %s CPUs%s"
         " · %s" % (model, think, info["system"], info["python"],
                    info["cpus"], " · %s GB RAM" % info["ram_gb"]
                    if info.get("ram_gb") else "",
                    time.strftime("%Y-%m-%d %H:%M")), "",
         "**Passed: %d / %d** · model replies that were valid JSON: %d / %d"
         % (passed, len(results), jsons, calls), "",
         "| Task | What is checked | Result | Time | Model calls |",
         "|---|---|---|---|---|"]
    for r in results:
        L.append("| %s | %s | %s | %.0f s | %s |" % (
            r["task"], r["checks"], "pass" if r["passed"] else "**fail**",
            r["seconds"], r.get("model_calls", "—")))
    L += ["", "## Details · التفاصيل", ""]
    for r in results:
        L += ["### %s: %s" % (r["task"], "pass" if r["passed"] else "fail"),
              "", "Asked: %s" % r["asked"], ""]
        if r.get("calls"):
            L.append("Calls: " + " · ".join("`%s`" % c for c in r["calls"]))
            L.append("")
        if r.get("error"):
            L += ["Error: `%s`" % r["error"], ""]
        body = r.get("answer") or r.get("output") or ""
        if body:
            L += ["```", body.strip(), "```", ""]
    return "\n".join(L) + "\n"


def main():
    args = sys.argv[1:]
    model = args[args.index("--model") + 1] if "--model" in args \
        else "qwen3:4b"
    think = args[args.index("--think") + 1] if "--think" in args else "off"
    quick = "--quick" in args
    info = machine()
    results = run(model, quick, think)
    stem = "real-eval-%s-%s" % (model.replace(":", "-").replace("/", "-"),
                                time.strftime("%Y%m%d-%H%M"))
    Path(stem + ".json").write_text(json.dumps(
        {"model": model, "think": think, "machine": info,
         "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    Path(stem + ".md").write_text(report(model, think, results, info),
                                  encoding="utf-8")
    passed = sum(r["passed"] for r in results)
    print("\n%d / %d passed. Send this file: %s.md" % (passed, len(results),
                                                       stem))
    print("نجح %d من %d. أرسل هذا الملف: %s.md" % (passed, len(results),
                                                  stem))


if __name__ == "__main__":
    main()
