"""Saved answers (المحفوظات): an answer of the assistant, or a deeper look
at a research item, kept with its own id (such as e1d13b) and its topic,
apart from the three-faced files. Later it can be brought into a file's
human or science face (staged), or linked into the tree: then it becomes
a file with a number (such as 1.1.7) and keeps the same id.

    tawjih saved                      the saved answers
    tawjih saved show ID              one, in its style
    tawjih saved export ID FILE       .md .html .json, and with Pandoc
                                      .docx .odt .pdf .epub
    tawjih saved bring ID --to REF --side human|science   staged
    tawjih saved link ID [--parent REF]                    a file, same id
    tawjih saved rm ID                (a person's)

Saved by: tawjih assist --keep, /keep in a chat, research deep N --keep.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path

from .core import LEVELS, Store, die, who
from .commands import stage_change
from .research import KEEP
from .styles import is_arabic, load_styles, render, terminal

SAVED_DIR = "saved"


def _dir(root):
    return Path(root) / SAVED_DIR


def new_id(st):
    nid = uuid.uuid4().hex[:6]
    while st.id_taken(nid):
        nid = uuid.uuid4().hex[:6]
    return nid


def keep(st, topic, style, parts, collected, origin, arabic=None,
         location=None, extra=None):
    """Keep an answer: saved/ID/ with head.json, parts.json and answer.md.
    Returns its id."""
    nid = new_id(st)
    d = _dir(st.root) / nid
    d.mkdir(parents=True)
    styles = load_styles(st.root)
    sty = styles.get(style) or styles["structured"]
    if arabic is None:
        arabic = is_arabic(topic + " " + json.dumps(parts, ensure_ascii=False))
    head = {"id": nid, "topic": " ".join((topic or "").split())[:200] or
            "(no topic)", "style": style, "arabic": arabic,
            "at": time.strftime("%Y-%m-%d %H:%M:%S"), "by": who(),
            "origin": origin, "sources": collected.get("sources", []),
            "changes": collected.get("changes", []),
            "trail": collected.get("trail", []), "linked": None}
    if location:                         # where its request sits (sci)
        head["location"] = location
    if extra:                            # its elements, checked (sci)
        head["extra"] = extra
    (d / "head.json").write_text(json.dumps(head, ensure_ascii=False,
                                            indent=2), encoding="utf-8")
    (d / "parts.json").write_text(json.dumps(parts, ensure_ascii=False,
                                             indent=2), encoding="utf-8")
    md = render(sty, parts, collected, arabic, "md")
    if (extra or {}).get("md"):
        md += "\n\n" + extra["md"]
    (d / "answer.md").write_text(md + "\n", encoding="utf-8")
    return nid


def all_saved(root):
    d = _dir(root)
    out = []
    for f in sorted(d.glob("*/head.json")) if d.is_dir() else []:
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except ValueError:
            continue
    return sorted(out, key=lambda h: h.get("at", ""))


def find(root, ref):
    hits = [h for h in all_saved(root) if h["id"].startswith(
        (ref or "").lower())]
    if len(hits) != 1:
        die("no single saved answer %s (tawjih saved)" % ref)
    return hits[0]


def _parts(root, nid):
    return json.loads((_dir(root) / nid / "parts.json").read_text(
        encoding="utf-8"))


def _write_head(root, head):
    (_dir(root) / head["id"] / "head.json").write_text(json.dumps(
        head, ensure_ascii=False, indent=2), encoding="utf-8")


def show(root, head, fmt="text"):
    styles = load_styles(root)
    sty = styles.get(head["style"]) or styles["structured"]
    out = render(sty, _parts(root, head["id"]), head,
                 head.get("arabic", True), fmt)
    extra = head.get("extra") or {}
    if fmt == "json" and extra.get("elements"):
        obj = json.loads(out)
        obj["elements"] = extra["elements"]
        obj["missing"] = extra.get("missing", [])
        return json.dumps(obj, ensure_ascii=False, indent=2)
    if extra.get(fmt):
        out += "\n\n" + extra[fmt]
    return out


def references(head):
    """The science face of a saved answer: where it came from."""
    ar = head.get("arabic", True)
    lines = ["%s %s [%s]" % ("محفوظ:" if ar else "Saved:", head["topic"],
                             head["id"]),
             "%s %s (%s)" % ("التاريخ:" if ar else "Date:", head["at"],
                             head.get("origin", ""))]
    if head.get("sources"):
        lines.append("")
        lines.append("المصادر:" if ar else "Sources:")
        lines += ["- " + s for s in head["sources"]]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------- export
PANDOC_TO = {".docx": "docx", ".odt": "odt", ".pdf": "pdf",
             ".epub": "epub"}


def export(root, head, out):
    """Write a saved answer to a file; its kind by the extension."""
    out = Path(out)
    ext = out.suffix.lower()
    md = (_dir(root) / head["id"] / "answer.md").read_text(encoding="utf-8")
    if ext in (".md", ".markdown", ".txt"):
        out.write_text(md, encoding="utf-8")
    elif ext == ".json":
        out.write_text(show(root, head, "json") + "\n", encoding="utf-8")
    elif ext in (".html", ".htm"):
        from .outputs import _md_to_html
        rtl = head.get("arabic", True)
        out.write_text(
            '<!DOCTYPE html>\n<html lang="%s" dir="%s"><head><meta '
            'charset="utf-8"><title>%s</title></head><body>\n%s\n</body>'
            '</html>\n' % ("ar" if rtl else "en", "rtl" if rtl else "ltr",
                           head["topic"], _md_to_html(md)),
            encoding="utf-8")
    elif ext in PANDOC_TO:
        pandoc = shutil.which("pandoc")
        if not pandoc:
            die("%s needs Pandoc (pandoc.org), which Tawjih does not bring; "
                "or export .md or .html" % ext)
        cmd = [pandoc, "-f", "markdown", "-o", str(out),
               "--metadata", "title=%s" % head["topic"]]
        if head.get("arabic", True):
            cmd += ["-V", "dir=rtl", "-V", "lang=ar", "--metadata",
                    "lang=ar"]
        if ext == ".pdf":
            engine = next((e for e in ("xelatex", "lualatex") if
                           shutil.which(e)), None)
            if not engine:
                die("a PDF with Arabic needs XeLaTeX or LuaLaTeX (and an "
                    "Arabic font such as Amiri); or export .docx or .html")
            cmd += ["--pdf-engine=" + engine]
            if head.get("arabic", True):
                cmd += ["-V", "mainfont=%s" % os.environ.get(
                    "TAWJIH_ARABIC_FONT", "Amiri")]
        r = subprocess.run(cmd, input=md, text=True, capture_output=True)
        if r.returncode:
            die("pandoc failed: %s" % r.stderr.strip()[-400:])
    else:
        die("export to .md, .html, .json, or with Pandoc .docx, .odt, "
            ".pdf, .epub")
    return out


# ------------------------------------------------------ into the files
def bring(st, head, ref, side):
    """Stage a saved answer into a file's human or science face (after
    what is there)."""
    n = st.nodes[st.resolve(ref)]
    side = {"human": "human", "بشري": "human", "science": "reading",
            "علمي": "reading", "reading": "reading"}.get(side)
    if side is None:
        die("--side is human or science (بشري، علمي)")
    md = (_dir(st.root) / head["id"] / "answer.md").read_text(
        encoding="utf-8")
    text = md if side == "human" else md.rstrip() + "\n\n" + \
        references(head)
    base = (getattr(n, side) or "").rstrip()
    f = stage_change(st, n, side, (base + "\n\n" if base else "") +
                     text.rstrip() + "\n", "saved %s: %s" % (
                         head["id"], head["topic"]))
    return n, side, f


def link(st, head, parent=None):
    """Make the saved answer a file in the tree: the same id, a number,
    its answer staged for the human face and its sources for the science
    face."""
    if head.get("linked"):
        die("%s is already linked as %s" % (head["id"], head["linked"]))
    pid = st.resolve(parent) if parent else ""
    level = st.nodes[pid].level + 1 if pid else 1
    if level > len(LEVELS):
        die("the parent is already at the deepest level")
    n = st.new_node(head["topic"][:120], level, pid, nid=head["id"])
    md = (_dir(st.root) / head["id"] / "answer.md").read_text(
        encoding="utf-8")
    stage_change(st, n, "human", md, "saved %s linked" % head["id"])
    stage_change(st, n, "reading", references(head),
                 "saved %s linked: its sources" % head["id"])
    head["linked"] = st.number(n.id)
    _write_head(st.root, head)
    return n


# ------------------------------------------------------------------ CLI
def cmd_saved(a):
    st = Store(a.project)
    root = st.root
    act = a.action
    if act == "list":
        items = all_saved(root)
        for h in items:
            print("%s  %s  %-10s %s%s" % (
                h["id"], h["at"][:16], h["style"], h["topic"],
                "  -> %s" % h["linked"] if h.get("linked") else ""))
        if not items:
            print("لا محفوظات بعد / nothing saved yet (assist --keep, /keep, "
                  "research deep N --keep)")
        return 0
    if not a.words:
        die("saved %s needs an id" % act)
    head = find(root, a.words[0])
    if act == "show":
        text = show(root, head, a.format or "text")
        print("%s [%s] — %s\n" % (head["topic"], head["id"], head["style"]))
        print(terminal(text, a.rtl or None))
        return 0
    if act == "export":
        if len(a.words) < 2:
            die("saved export ID FILE")
        out = export(root, head, a.words[1])
        print("written: %s" % out)
        return 0
    if act == "bring":
        if not a.to:
            die("saved bring ID --to REF --side human|science")
        n, side, f = bring(st, head, a.to, a.side or "science")
        print("staged for the %s face of %s (%s); apply with: tawjih stage "
              "--apply %s" % ("science" if side == "reading" else side,
                              st.number(n.id), f.name, st.number(n.id)))
        return 0
    if act == "link":
        n = link(st, head, a.parent)
        print("linked: %s [%s] %s; its faces are staged (tawjih stage "
              "--apply %s)" % (st.number(n.id), n.id, n.title,
                               st.number(n.id)))
        return 0
    if act == "rm":
        if os.environ.get("TAWJIH_ASSISTANT"):
            die("removing a saved answer is the person's")
        shutil.rmtree(_dir(root) / head["id"])
        print("removed %s: %s" % (head["id"], head["topic"]))
        return 0
    die("saved: list, show, export, bring, link, rm")


def add_saved_parser(sub):
    s = sub.add_parser("saved", aliases=["محفوظات"],
                       help="saved answers, each with its own id and topic, "
                       "apart from the files: list, show, export (md, html, "
                       "json; docx, odt, pdf with Pandoc), bring into a "
                       "face, link into the tree (the same id), rm")
    s.add_argument("action", nargs="?", default="list",
                   choices=["list", "show", "export", "bring", "link", "rm"])
    s.add_argument("words", nargs="*", metavar="ID [FILE]")
    s.add_argument("--to", metavar="REF", help="bring: the file")
    s.add_argument("--side", help="bring: human or science (default)")
    s.add_argument("--parent", metavar="REF", help="link: under this file")
    s.add_argument("--format", choices=["text", "md", "json"],
                   help="show: how")
    s.add_argument("--rtl", action="store_true",
                   help="show: lay Arabic out for a terminal that does not "
                   "(python-bidi)")
    s.set_defaults(fn=cmd_saved)


def _keep_hook(st, topic, style, parts, collected, origin):
    return keep(st, topic, style, parts, collected, origin)


KEEP[0] = _keep_hook


__all__ = ["add_saved_parser", "cmd_saved"]
