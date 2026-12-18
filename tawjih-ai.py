#!/usr/bin/env python3
"""Tawjih AI (توجيه الذكي): Tawjih and Agent Zero Lite in one folder.

    python tawjih-ai.py                 # the assistant, in the project here
    python tawjih-ai.py -p BOOKS        # ... in the project BOOKS
    python tawjih-ai.py "a message"     # one message
    python tawjih-ai.py --builtin       # Tawjih's own assistant, not A0 Lite
    python tawjih-ai.py tree            # any tawjih command: all of Tawjih
    python tawjih-ai.py --tawjih 0.20.0 tree   # the kept 0.20.0, as released

On Linux and macOS with Python 3.12+, the assistant is Agent Zero Lite
(a0lite/) with Tawjih's plugin: its only tool is a tawjih command that
Tawjih checks. On Windows, or with older Python, it is the assistant built
into Tawjih, with the same tool and the same rules.

Tawjih: CC BY-NC-SA 4.0, Mohammed Khalid Almodiny.
Agent Zero Lite: MIT, Agent Zero, s.r.o. (a0lite/LICENSE).
"""

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSIONS = json.loads((HERE / "VERSIONS.json").read_text(encoding="utf-8"))


def folder(args):
    """The Tawjih to run: the current one (with the assistant), or one kept
    beside it, by --tawjih VERSION before the command. After the command
    --tawjih is the command's own (judge run --tawjih: Tawjih's assistant
    answers), so it is left there."""
    if args[:1] == ["--tawjih"]:
        want = args[1] if len(args) > 1 else ""
        del args[:2]
        for t in [VERSIONS["tawjih"]] + VERSIONS.get("tawjih_kept", []):
            if t["version"] == want:
                return HERE / t["folder"], t is not VERSIONS["tawjih"]
        sys.exit("no Tawjih %s here; there are: %s" % (want, ", ".join(
            t["version"] for t in [VERSIONS["tawjih"]] +
            VERSIONS.get("tawjih_kept", []))))
    return HERE / VERSIONS["tawjih"]["folder"], False


ARGS = sys.argv[1:]
TAWJIH, KEPT = folder(ARGS)
sys.path.insert(0, str(TAWJIH))
os.environ.setdefault("TAWJIH_A0LITE", str(HERE / "a0lite"))

from tawjihlib.cli import build_parser, main  # noqa: E402

try:
    from tawjihlib.assistant import a0_command  # noqa: E402
except ImportError:                     # a kept Tawjih without the assistant
    a0_command = None


def commands():
    sub = next(a for a in build_parser()._actions
               if a.__class__.__name__ == "_SubParsersAction")
    return set(sub.choices)


def argv_for(args):
    """A tawjih command line passes through; anything else is the
    assistant: -p and --backend/--model kept, the rest one message."""
    known = commands()
    rest, head, i = [], [], 0
    builtin = False
    while i < len(args):
        a = args[i]
        if a in ("-p", "--project") and i + 1 < len(args):
            head += [a, args[i + 1]]
            i += 2
            continue
        if a.startswith("--project="):
            head.append(a)
        elif a == "--builtin":
            builtin = True
        elif not rest and a in known | {"-h", "--help", "--version"}:
            return head + args[i:]
        else:
            rest.append(a)
        i += 1
    if not builtin and a0_command() and not any(
            r in ("--backend", "--model") or r.startswith(("--backend=",
                                                            "--model="))
            for r in rest):
        return head + ["assist", "--a0lite"] + rest
    return head + ["assist"] + rest


if __name__ == "__main__":
    if KEPT or a0_command is None:      # the kept one: its commands as they are
        sys.argv = [sys.argv[0]] + ARGS
    else:
        sys.argv = [sys.argv[0]] + argv_for(ARGS)
    sys.exit(main())
