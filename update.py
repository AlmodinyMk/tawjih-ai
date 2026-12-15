#!/usr/bin/env python3
"""Bring a newer Tawjih or Agent Zero Lite into this folder.

    python update.py a0lite [VERSION]    # from PyPI (its authors' releases)
    python update.py tawjih [TAG]        # from Tawjih's GitHub (a tag, or main)
    python update.py check               # what is here, and whether it fits

a0lite replaces its own folder only (a0lite/), keeping the old one as
a0lite.previous until the new one passes `check`. A Tawjih release goes into
a folder of its own, tawjih-VERSION/, beside the ones already here, which
are never removed; it becomes the current one when it has the assistant
and passes `check`. Both write VERSIONS.json. Needs pip (for a0lite) or git
(for tawjih), and the network.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSIONS = HERE / "VERSIONS.json"
TAWJIH_GIT = "https://github.com/AlmodinyMk/LLM-tawjih-Model-building"
# what Tawjih's plugin relies on in A0 Lite
A0_HOOKS = {"extensions/tools.py": ["def list_tools", "def tool(", "class Result"],
            "extensions/agent.py": ["def system_prompt", "def section("],
            "core/config.py": ["def prompt("],
            "core/extensions.py": ["def after("]}


def versions():
    return json.loads(VERSIONS.read_text(encoding="utf-8"))


def save(v):
    VERSIONS.write_text(json.dumps(v, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")


def check():
    ok = True
    for rel, needs in A0_HOOKS.items():
        f = HERE / "a0lite" / rel
        text = f.read_text(encoding="utf-8") if f.is_file() else ""
        for n in needs:
            if n not in text:
                print("a0lite: %s has no %s: Tawjih's plugin needs it" % (rel, n))
                ok = False
    current = HERE / versions()["tawjih"]["folder"]
    if not (current / "tawjihlib" / "assistant.py").is_file():
        print("tawjih: no tawjihlib/assistant.py: this Tawjih has no assistant")
        ok = False
    r = subprocess.run([sys.executable, str(HERE / "tawjih-ai.py"), "--version"],
                       capture_output=True, text=True)
    print("tawjih:", (r.stdout or r.stderr).strip())
    print("a0lite:", versions()["a0lite"]["version"])
    for t in versions().get("tawjih_kept", []):
        print("kept: tawjih %s in %s/" % (t["version"], t["folder"]))
    print("fits" if ok and r.returncode == 0 else "does not fit")
    return ok and r.returncode == 0


def swap(name, new):
    old, keep = HERE / name, HERE / (name + ".previous")
    shutil.rmtree(keep, ignore_errors=True)
    old.rename(keep)
    shutil.copytree(new, old)
    if check():
        shutil.rmtree(keep)
        return True
    shutil.rmtree(old)
    keep.rename(old)
    print("kept the %s that was here" % name)
    return False


def update_a0lite(version=None):
    with tempfile.TemporaryDirectory() as t:
        spec = "a0lite" + ("==" + version if version else "")
        subprocess.run([sys.executable, "-m", "pip", "download", spec,
                        "--no-deps", "--only-binary=:all:", "-d", t, "-q"],
                       check=True)
        wheel = next(Path(t).glob("a0lite-*.whl"))
        got = wheel.name.split("-")[1]
        with zipfile.ZipFile(wheel) as z:
            z.extractall(Path(t) / "w")
        new = Path(t) / "w" / "a0lite"
        lic = next((Path(t) / "w").glob("a0lite-*.dist-info/licenses/LICENSE"))
        shutil.copy(lic, new / "LICENSE")
        v = versions()
        before = dict(v["a0lite"])
        v["a0lite"].update(version=got,
                           source="https://pypi.org/project/a0lite/%s/" % got)
        save(v)
        if not swap("a0lite", new):
            v["a0lite"] = before
            save(v)
            return 1
    print("a0lite %s" % got)
    return 0


def update_tawjih(tag=None):
    with tempfile.TemporaryDirectory() as t:
        cmd = ["git", "clone", "-q", "--depth", "1"]
        if tag:
            cmd += ["--branch", tag]
        subprocess.run(cmd + [TAWJIH_GIT, str(Path(t) / "src")], check=True)
        src = Path(t) / "src"
        sha = subprocess.run(["git", "-C", str(src), "rev-parse", "--short",
                              "HEAD"], capture_output=True, text=True).stdout.strip()
        shutil.rmtree(src / ".git")
        shutil.rmtree(src / ".github", ignore_errors=True)
        ver = re.search(r'__version__ = "([^"]+)"', (src / "tawjihlib" / "core.py")
                        .read_text(encoding="utf-8")).group(1)
        dest = HERE / ("tawjih-" + ver)
        if dest.exists():
            print("tawjih %s is already here (%s/); nothing changed" % (ver, dest.name))
            return 0
        shutil.copytree(src, dest)
    v = versions()
    entry = {"version": ver, "folder": dest.name, "with": "%s at %s" % (tag or "main", sha),
             "source": TAWJIH_GIT}
    if not (dest / "tawjihlib" / "assistant.py").is_file():
        v.setdefault("tawjih_kept", []).append(dict(entry, note="no assistant"))
        save(v)
        print("tawjih %s added in %s/, kept beside the current one (it has no "
              "assistant)" % (ver, dest.name))
        return 0
    before = v["tawjih"]
    v.setdefault("tawjih_kept", []).append(before)
    v["tawjih"] = entry
    save(v)
    if not check():
        v["tawjih"] = before
        v["tawjih_kept"].remove(before)
        v["tawjih_kept"].append(dict(entry, note="does not fit A0 Lite here"))
        save(v)
        print("tawjih %s added in %s/ but kept aside; the current one is still %s"
              % (ver, dest.name, before["version"]))
        return 1
    print("tawjih %s in %s/ is current; %s stays in %s/" % (
        ver, dest.name, before["version"], before["folder"]))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:] or ["check"]
    if a[0] == "a0lite":
        sys.exit(update_a0lite(a[1] if len(a) > 1 else None))
    if a[0] == "tawjih":
        sys.exit(update_tawjih(a[1] if len(a) > 1 else None))
    if a[0] == "check":
        sys.exit(0 if check() else 1)
    sys.exit(__doc__)
