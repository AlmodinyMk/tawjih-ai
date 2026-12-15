#!/usr/bin/env python3
"""Write COMMANDS.md: every command of Tawjih AI in one file, made from the
programs themselves so that it cannot drift from them.

    python scripts/make_commands.py           # write COMMANDS.md
    python scripts/make_commands.py --check   # exit 1 if it is out of date

It reads Tawjih's command line (its parser), the assistant's allowlist and
profiles, the statement and path-language tables of Tawjih's README, and
Agent Zero Lite's own `help` (the copy in a0lite/, Python 3.12+).
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TOP = Path(__file__).resolve().parent.parent
VERSIONS = json.loads((TOP / "VERSIONS.json").read_text(encoding="utf-8"))
TAWJIH = TOP / VERSIONS["tawjih"]["folder"]
sys.path.insert(0, str(TAWJIH))

from tawjihlib.cli import build_parser  # noqa: E402
from tawjihlib import assistant as A  # noqa: E402
from tawjihlib import plus as P  # noqa: E402

OUT = TOP / "COMMANDS.md"


def esc(text):
    return (text or "").replace("|", "\\|").replace("\n", " ").strip()


def tawjih_commands():
    """[(name, aliases, help, actions)] from Tawjih's parser."""
    parser = build_parser()
    sub = next(a for a in parser._actions
               if a.__class__.__name__ == "_SubParsersAction")
    aliases = {}
    for name, p in sub.choices.items():
        aliases.setdefault(id(p), []).append(name)
    out = []
    for act in sub._choices_actions:
        p = sub.choices[act.dest]
        names = aliases[id(p)]
        actions = []
        for x in p._actions:
            if x.option_strings or not x.choices:
                continue
            if isinstance(x.choices, (list, tuple)):
                actions = [str(c) for c in x.choices]
                break
        out.append((act.dest, [n for n in names if n != act.dest],
                    " ".join((act.help or "").split()), actions))
    return out


def readme_table(heading, first_col):
    """The first table under a heading of Tawjih's README whose header
    starts with first_col."""
    text = (TAWJIH / "README.md").read_text(encoding="utf-8")
    i = text.index(heading)
    j = text.find("\n## ", i + len(heading))
    part = text[i:j if j > 0 else None]
    lines = part.splitlines()
    for k, line in enumerate(lines):
        if line.startswith("| " + first_col):
            rows = []
            for line2 in lines[k:]:
                if not line2.startswith("|"):
                    break
                rows.append(line2)
            return "\n".join(rows)
    raise SystemExit("no table '%s' under '%s' in the README" % (first_col,
                                                                  heading))


def a0_commands():
    """[(names, help)] of Agent Zero Lite's own commands, from its help."""
    main = TOP / "a0lite" / "__main__.py"
    py = sys.executable if sys.version_info >= (3, 12) else None
    if not py:
        for cand in ("python3.13", "python3.12"):
            from shutil import which
            if which(cand):
                py = which(cand)
                break
    if not py:
        raise SystemExit("Agent Zero Lite's help needs Python 3.12 or newer")
    with tempfile.TemporaryDirectory() as home:
        env = dict(os.environ, HOME=home, A0LITE_HOME=home + "/.a0lite")
        env.pop("TAWJIH_ASSIST", None)
        r = subprocess.run([py, str(main), "help"], cwd=home, env=env,
                           capture_output=True, text=True, timeout=120)
    out = []
    for line in r.stdout.splitlines():
        m = re.match(r"\s+(/\S.*?)\s{2,}(.*)", line)
        if m:
            names = [n.strip().lstrip("/") for n in m.group(1).split(",")]
            out.append((names, m.group(2).strip()))
    if not out:
        raise SystemExit("Agent Zero Lite's help listed no commands:\n" +
                         r.stdout + r.stderr)
    return out


def build():
    tw = tawjih_commands()
    a0 = a0_commands()
    a0_names = {n for names, _ in a0 for n in names}
    tw_names = {name for name, *_ in tw}
    typed = {n for n, _ in A.tawjih_commands()}
    L = []
    w = L.append
    w("# Commands of Tawjih AI · أوامر توجيه الذكي")
    w("")
    w("Every command in one place: Tawjih's command line, its statement "
      "language (`do`) and path language, the assistant's one tool, and "
      "Agent Zero Lite's own commands. Made by `scripts/make_commands.py` "
      "from the programs themselves (Tawjih AI %s, Agent Zero Lite %s); do "
      "not edit it by hand." % (VERSIONS["tawjih"]["version"],
                                VERSIONS["a0lite"]["version"]))
    w("")
    w("كل الأوامر في مكان واحد: سطر أوامر توجيه، ولغة العبارات (`do`) ولغة "
      "المسارات، وأداة المساعد الوحيدة، وأوامر Agent Zero Lite نفسها. يُولَّد "
      "هذا الملف من البرامج نفسها بـ`scripts/make_commands.py`، فلا تعدّله "
      "يدوياً.")
    w("")
    w("- [1. Tawjih's command line · سطر أوامر توجيه](#1-tawjihs-command-line)")
    w("- [2. Statements: `do` · لغة العبارات](#2-statements-do)")
    w("- [3. The path language · لغة المسارات](#3-the-path-language)")
    w("- [4. The assistant's tool · أداة المساعد](#4-the-assistants-tool)")
    w("- [5. Agent Zero Lite's commands · أوامر Agent Zero Lite]"
      "(#5-agent-zero-lites-commands)")
    w("- [6. Names both have · الأسماء المشتركة](#6-names-both-have)")
    w("")
    w("## 1. Tawjih's command line")
    w("")
    w("`python tawjih-ai.py COMMAND ...` (or `tawjih COMMAND ...`). "
      "**Assistant**: what the assistant's tool may run (the actions it may "
      "use, when only some). **In A0 Lite**: how you type it there "
      "(`/t-NAME` where A0 Lite has the name).")
    w("")
    w("| Command | Other names | What it does | Actions | Assistant | In A0 Lite |")
    w("|---|---|---|---|---|---|")
    for name, als, help_, actions in tw:
        spec = A.ALLOW.get(name)
        if spec is None:
            ass = "—"
        elif spec.get("actions"):
            ass = ", ".join(spec["actions"])
        elif spec.get("nopos"):
            ass = "to list"
        else:
            ass = "yes"
        if name in typed:
            there = "`/t-%s`" % name if name in a0_names else "`/%s`" % name
        else:
            there = "—"
        w("| `%s` | %s | %s | %s | %s | %s |" % (
            name, ", ".join("`%s`" % x for x in als), esc(help_),
            esc(", ".join(actions)), ass, there))
    w("")
    w("## 2. Statements: `do`")
    w("")
    w("`tawjih do 'STATEMENTS' [--run] [--yes]`, in English or Arabic, "
      "separated by a new line, `/`, `;` or `؛`. Without `--run` they are "
      "only shown. The assistant may run them; each is checked as the "
      "command it becomes, and %s stay a person's." % ", ".join(
          sorted(__import__("tawjihlib.script", fromlist=["x"]).DESTRUCTIVE)))
    w("")
    w(readme_table("## Management statements: `do`", "Statement"))
    w("")
    w("Controlling runs, schedules, servers, jobs and releases:")
    w("")
    w(readme_table("## Controlling runs: `ctl`, `ps`, `--skip`, `--from`",
                   "Statement"))
    w("")
    w("## 3. The path language")
    w("")
    w("`tawjih produce NAME STATEMENTS` (or `PATH name ...` in `do`), with "
      "`,` between statements:")
    w("")
    w(readme_table("## Cross-tree production", "Write"))
    w("")
    w("## 4. The assistant's tool")
    w("")
    w("The assistant (built in, or A0 Lite with Tawjih's plugin) has one "
      "tool, `tawjih`, whose `args` is a command line as a list, such as "
      "`[\"tree\"]`. Tawjih checks it first: the command, each option, the "
      "action, the profile, private files. Never: %s." % ", ".join(
          "`%s`" % x for x in sorted(A.NEVER)))
    w("")
    w("| Command | Options it may give | Actions |")
    w("|---|---|---|")
    for cmd, spec in A.ALLOW.items():
        w("| `%s` | %s | %s |" % (
            cmd, ", ".join("`%s`" % o for o in spec.get("opts", {})) or "—",
            ", ".join(spec.get("actions") or ()) or (
                "to list" if spec.get("nopos") else "—")))
    w("")
    w("Profiles (`tawjih assist --profile NAME`; your own in "
      "`tawjih.assist.json`):")
    w("")
    w("| Profile | Allows | Denies |")
    w("|---|---|---|")
    for name, p in P.PROFILES.items():
        w("| `%s` | %s | %s |" % (name, ", ".join(p.get("allow", [])),
                                  ", ".join(p.get("deny", [])) or "—"))
    w("")
    w("## 5. Agent Zero Lite's commands")
    w("")
    w("`/NAME` inside A0 Lite; `tawjih a0 NAME ...` from Tawjih (Linux and "
      "macOS). With Tawjih's plugin on (`tawjih assist --a0lite`), Tawjih's "
      "commands are there too (section 1), and `/tawjih ANY COMMAND` "
      "(`/t`, `/توجيه`).")
    w("")
    w("| Command | Other names | What it does | Also a Tawjih command? |")
    w("|---|---|---|---|")
    for names, help_ in a0:
        both = [n for n in names if n in tw_names]
        w("| `/%s` | %s | %s | %s |" % (
            names[0], ", ".join("`/%s`" % n for n in names[1:]), esc(help_),
            ", ".join("`%s` (Tawjih's is `/t-%s`)" % (n, n) for n in both)
            or "—"))
    w("")
    w("## 6. Names both have")
    w("")
    w("They are kept apart, never merged · تبقى منفصلة ولا تُدمج:")
    w("")
    w("| Name | Tawjih's | Agent Zero Lite's |")
    w("|---|---|---|")
    for n in sorted(a0_names & tw_names):
        w("| `%s` | `tawjih %s` · in A0 Lite `/t-%s` | `/%s` · from Tawjih "
          "`tawjih a0 %s` |" % (n, n, n, n, n))
    w("")
    return "\n".join(L)


if __name__ == "__main__":
    text = build()
    if "--check" in sys.argv:
        old = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if old != text:
            sys.exit("COMMANDS.md is out of date: run python "
                     "scripts/make_commands.py")
        print("COMMANDS.md is up to date")
    else:
        OUT.write_text(text, encoding="utf-8")
        print("wrote %s" % OUT.name)
