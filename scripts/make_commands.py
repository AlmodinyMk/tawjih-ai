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
HOW_TO = """## 0. How to use

### بالعربية

**مرة واحدة:** نزّل المستودع، وأنشئ مشروعاً، واربط نموذجاً (مثلاً Ollama على جهازك):

```
git clone https://github.com/AlmodinyMk/tawjih-ai
mkdir كتبي && cd كتبي
python ../tawjih-ai/tawjih-ai.py init
python ../tawjih-ai/tawjih-ai.py provider add local --kind ollama --model qwen3:8b
python ../tawjih-ai/tawjih-ai.py provider default local
python ../tawjih-ai/tawjih-ai.py index --model bge-m3      # للبحث بالمعنى (اختياري)
```

اختصار (لينكس وماك) في `~/.bashrc`، فتكتب `tawjih` بدل المسار كاملاً:

```
alias tawjih="python ~/tawjih-ai/tawjih-ai.py"
```

وعلى ويندوز استعمل `tawjih-ai.cmd` من المجلد، أو أضف المجلد إلى PATH.

**كل يوم:**

| تريد | اكتب |
|---|---|
| محادثة مع المساعد | `tawjih` |
| رسالة واحدة | `tawjih "رتّب فصول الفرع 2"` |
| مساعداً يقرأ فقط | `tawjih --profile reader` |
| مساعد توجيه المدمج بدل A0 Lite | `tawjih --builtin` |
| ما جهّزه المساعد، ثم تطبيقه | `tawjih stage --show` ثم `tawjih stage --apply 1.2` |
| أي أمر من القسم 1 | `tawjih tree`، `tawjih task list` ... |
| أمراً من أوامر A0 Lite (القسم 5) | `tawjih a0 goal "..."` |
| الرجوع عن تغيير أجراه المساعد | `tawjih release list` ثم `tawjih release rollback الاسم --yes` |
| السماح بالبحث في الإنترنت وMCP | `tawjih policy set --allow-web true --yes` و`--allow-mcp true --yes` |
| قاعدة دائمة للمساعد | `tawjih rules add "اكتب بالفصحى"`، وما يقترحه المساعد: `tawjih rules pending` |
| إجابة بقالب | «… على شكل ملاحظة» في الرسالة، أو `tawjih assist --style research`، والقوالب: `tawjih styles` |
| حفظ الإجابات | `tawjih assist --keep` أو `/keep` في المحادثة، ثم `tawjih saved` |
| محفوظة إلى وجه أو إلى الشجرة | `tawjih saved bring e1d13b --to 1.2 --side science` أو `tawjih saved link e1d13b --parent 1.1` |
| ملف Word أو PDF من محفوظة | `tawjih saved export e1d13b answer.docx` (يحتاج Pandoc) |
| دراسة بحث | `tawjih study analyze 1.2` ثم `study laws` و`study order` و`study examples --verify` |
| استدلال من القوانين | `tawjih study solve --for Wk --given m=2 a=3 d=4` |
| البحث بالمعنى والكلمات | `tawjih search "سؤال" --hybrid` (بعد `index --model bge-m3`) |
| بحث في الإنترنت، وقائمته | `tawjih research web "موضوع"` ثم `research items` و`deep 1 --style note` و`bring 1` و`drop 1` |
| سؤال عن توجيه نفسه | `tawjih about "كيف أطبق التعديلات"` |
| الإصدار 0.20.0 (المرجع) | `tawjih --tawjih 0.20.0 tree` |

**داخل Agent Zero Lite (لينكس وماك، بايثون 3.12+):** شغّله دائماً عبر توجيه (`tawjih`)، لا
`a0lite` مباشرة، وإلا بقيت إضافة توجيه نائمة. في أول مرة اختر النموذج بـ`/provider` ثم
`/model`. بعدها:

- تكلّم بالعربية، وهو يستدعي أداة `tawjih` بنفسه (القسم 4)، ويفحص توجيه كل استدعاء.
- أو اكتب أمر توجيه بنفسك: `/tree` و`/task list` و`/research papers "..."`، أو أي أمر
  بـ`/tawjih` (`/t`). هذه تعمل باسمك، لا عبر فحوص المساعد.
- الأسماء المشتركة (القسم 6) بالبادئة `t-`: `/t-init` لتوجيه، و`/init` لـA0 Lite.
- للتأكد: `/plugins` يُظهر tawjih/assistant، و`/help` يُظهر أوامر توجيه بوصف «Tawjih:».

على ويندوز يعمل المساعد المدمج بالأوامر والفحوص نفسها، بلا أوامر `/`؛ ولـA0 Lite استعمل WSL.

### In English

**Once:** clone the repository, make a project, and connect a model (for
example Ollama on your computer):

```
git clone https://github.com/AlmodinyMk/tawjih-ai
mkdir books && cd books
python ../tawjih-ai/tawjih-ai.py init
python ../tawjih-ai/tawjih-ai.py provider add local --kind ollama --model qwen3:8b
python ../tawjih-ai/tawjih-ai.py provider default local
python ../tawjih-ai/tawjih-ai.py index --model bge-m3      # search by meaning (optional)
```

With `alias tawjih="python ~/tawjih-ai/tawjih-ai.py"` (Linux, macOS) or
`tawjih-ai.cmd` (Windows):

| You want | Write |
|---|---|
| to talk to the assistant | `tawjih` |
| one message | `tawjih "tidy the chapters of branch 2"` |
| an assistant that only reads | `tawjih --profile reader` |
| Tawjih's built-in assistant, not A0 Lite | `tawjih --builtin` |
| what it staged, then apply it | `tawjih stage --show`, `tawjih stage --apply 1.2` |
| any command of section 1 | `tawjih tree`, `tawjih task list` ... |
| an A0 Lite command (section 5) | `tawjih a0 goal "..."` |
| to undo a change it made | `tawjih release list`, `tawjih release rollback NAME --yes` |
| research on the web, MCP servers | `tawjih policy set --allow-web true --yes`, `--allow-mcp true --yes` |
| a standing rule | `tawjih rules add "Write briefly"`; what the assistant proposed: `tawjih rules pending` |
| an answer in a style | "... as a note" in the message, or `tawjih assist --style research`; the styles: `tawjih styles` |
| to keep answers | `tawjih assist --keep` or `/keep` in a chat, then `tawjih saved` |
| a saved answer into a face or the tree | `tawjih saved bring e1d13b --to 1.2 --side science`, `tawjih saved link e1d13b --parent 1.1` |
| a Word or PDF file of it | `tawjih saved export e1d13b answer.docx` (needs Pandoc) |
| to study a paper | `tawjih study analyze 1.2`, then `study laws`, `study order`, `study examples --verify` |
| to reason through its laws | `tawjih study solve --for Wk --given m=2 a=3 d=4` |
| search by words and meaning | `tawjih search "question" --hybrid` (after `index --model bge-m3`) |
| web research, and its list | `tawjih research web "topic"`, then `research items`, `deep 1 --style note`, `bring 1`, `drop 1` |
| a question about Tawjih itself | `tawjih about "how do I apply staged changes"` |
| 0.20.0, the reference | `tawjih --tawjih 0.20.0 tree` |

**Inside Agent Zero Lite** (Linux, macOS, Python 3.12+): start it through
Tawjih (`tawjih`), never `a0lite` directly, or Tawjih's plugin stays off.
The first time, choose the model with `/provider` and `/model`. Then talk
in your words (it calls the `tawjih` tool, section 4, which Tawjih
checks), or type Tawjih's commands yourself: `/tree`, `/task list`,
`/tawjih ANY` (`/t`); names both have take `t-` (section 6). `/plugins`
shows tawjih/assistant when it is on. On Windows the built-in assistant
works the same way without `/` commands; for A0 Lite use WSL.
"""


def esc(text):
    return (text or "").replace("|", "\\|").replace("\n", " ").strip()


def _arg(a):
    """How one argument is written: --opt VALUE, {a,b}, NAME ..."""
    if a.option_strings:
        flag = max(a.option_strings, key=len)
        if a.nargs == 0:
            return flag
        if a.choices and not isinstance(a.choices, range):
            return "%s {%s}" % (flag, ",".join(map(str, a.choices)))
        return "%s %s" % (flag, a.metavar or a.dest.upper())
    if a.choices and isinstance(a.choices, (list, tuple)):
        word = "{%s}" % ",".join(map(str, a.choices))
    else:
        word = a.metavar or a.dest.upper()
    if a.nargs in ("*", "..."):
        return "[%s ...]" % word
    if a.nargs == "+":
        return "%s [...]" % word
    if a.nargs == "?":
        return "[%s]" % word
    return word


def _help(a):
    text = " ".join((a.help or "").split())
    try:
        text = text % {"default": a.default, "prog": "tawjih"}
    except (TypeError, ValueError, KeyError):
        pass
    return text


def usages(parser, name):
    """[(one-line usage, [(argument, help)], help)] of a command and, when
    it has subcommands of its own (hw probe, hw plan ...), of each."""
    subs = [a for a in parser._actions
            if a.__class__.__name__ == "_SubParsersAction"]
    if not subs:
        return [usage(parser, name) + ("",)]
    out = []
    helps = {c.dest: _help(c) for c in subs[0]._choices_actions}
    seen = set()
    for sub_name, sp in subs[0].choices.items():
        if id(sp) in seen:
            continue
        seen.add(id(sp))
        out.append(usage(sp, "%s %s" % (name, sub_name)) +
                   (helps.get(sub_name, ""),))
    return out


def usage(parser, name):
    """(one-line usage, [(argument, help)]) of a Tawjih command, made from
    its parser the same way on every Python."""
    pos = [a for a in parser._actions if not a.option_strings]
    opts = [a for a in parser._actions if a.option_strings and
            a.dest != "help"]
    line = "tawjih %s %s%s" % (name, " ".join(_arg(a) for a in pos),
                               " [options]" if opts else "")
    rows = [(_arg(a), _help(a)) for a in pos + opts]
    return " ".join(line.split()), rows


def tawjih_commands():
    """[(name, aliases, help, actions, parser)] from Tawjih's parser."""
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
                    " ".join((act.help or "").split()), actions, p))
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
    tw_names = {t[0] for t in tw}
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
    w("- [0. How to use · طريقة الاستعمال](#0-how-to-use)")
    w("- [1. Tawjih's command line · سطر أوامر توجيه](#1-tawjihs-command-line)")
    w("- [1b. Each command: how to write it · كيف يُكتب كل أمر]"
      "(#1b-each-command-how-to-write-it)")
    w("- [2. Statements: `do` · لغة العبارات](#2-statements-do)")
    w("- [3. The path language · لغة المسارات](#3-the-path-language)")
    w("- [4. The assistant's tool · أداة المساعد](#4-the-assistants-tool)")
    w("- [5. Agent Zero Lite's commands · أوامر Agent Zero Lite]"
      "(#5-agent-zero-lites-commands)")
    w("- [6. Names both have · الأسماء المشتركة](#6-names-both-have)")
    w("")
    w(HOW_TO)
    w("## 1. Tawjih's command line")
    w("")
    w("`python tawjih-ai.py COMMAND ...` (or `tawjih COMMAND ...`). "
      "**Assistant**: what the assistant's tool may run (the actions it may "
      "use, when only some). **In A0 Lite**: how you type it there "
      "(`/t-NAME` where A0 Lite has the name).")
    w("")
    w("| Command | Other names | What it does | Actions | Assistant | In A0 Lite |")
    w("|---|---|---|---|---|---|")
    for name, als, help_, actions, _ in tw:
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
    w("## 1b. Each command: how to write it")
    w("")
    w("Open a command to see how it is written and what each option does. "
      "`tawjih COMMAND --help` says the same in the terminal. Write "
      "`python tawjih-ai.py` in place of `tawjih` if you did not make the "
      "shortcut.")
    w("")
    w("افتح الأمر لترى كيف يُكتب وما يفعله كل خيار. و`tawjih الأمر --help` "
      "يعرض الشيء نفسه في الطرفية.")
    w("")
    for name, als, help_, actions, p in tw:
        w("<details><summary><code>%s</code>%s: %s</summary>" % (
            name, " (%s)" % ", ".join(als) if als else "",
            esc(help_).replace("<", "&lt;")))
        w("")
        blocks = usages(p, name)
        for line, rows, sub_help in blocks:
            if len(blocks) > 1:
                w("**`%s`**%s" % (line.split(" [")[0].split(" {")[0][7:],
                                  ": " + esc(sub_help) if sub_help else ""))
                w("")
            w("```")
            w(line)
            w("```")
            if rows:
                w("")
                w("| Argument | What it does |")
                w("|---|---|")
                for arg, h in rows:
                    w("| `%s` | %s |" % (arg.replace("|", "\\|"),
                                          esc(h) or "—"))
            w("")
        w("</details>")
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
    w("Examples of what the model sends · أمثلة لما يرسله النموذج:")
    w("")
    w("```")
    for ex in (["tree"], ["show", "1.2", "--type", "human"],
               ["search", "camels"], ["new", "Chapter 3", "--parent", "2"],
               ["move", "1.3", "--to", "2"],
               ["propose", "1.2", "--side", "human", "--text", "...",
                "--why", "clearer"],
               ["propose", "1.2", "--side", "human", "--replace", "old",
                "--with", "new"],
               ["task", "add", "Edit 1.2", "--ref", "1.2", "--due", "+3d"],
               ["research", "papers", "knowledge graphs"],
               ["query", "where are camels mentioned"],
               ["memory", "save", "the book uses Modern Standard Arabic"],
               ["do", "CREATE \"Notes\" UNDER 1", "--run"],
               ["delegate", "--profile", "reader", "list the late tasks"]):
        w(json.dumps({"args": ex}, ensure_ascii=False))
    w("```")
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
