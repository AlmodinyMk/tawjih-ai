"""Tawjih AI end to end, without a real model: a stand-in OpenAI-compatible
server (stub_server.py) asks for `tawjih tree`, then `tawjih run 1`, then
answers. Passes when A0 Lite's only tool was `tawjih`, tree ran, and run was
refused. Linux and macOS, Python 3.12+."""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = HERE.parent
PORT = "18799"

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    log = t / "log.jsonl"
    server = subprocess.Popen([sys.executable, str(HERE / "stub_server.py"),
                               PORT, str(log)])
    try:
        time.sleep(1)
        home = t / "home"
        conf = home / ".a0lite" / "config" / ".a0lite"
        conf.mkdir(parents=True)
        (conf / "config.json").write_text(json.dumps({
            "providers": {"stub": {"url": "http://127.0.0.1:%s/v1" % PORT,
                                   "key": ""}},
            "provider": "stub", "model": "stub"}))
        env = dict(os.environ, HOME=str(home),
                   A0LITE_HOME=str(home / ".a0lite"))
        proj = t / "proj"
        proj.mkdir()
        run = [sys.executable, str(TOP / "tawjih-ai.py"), "-p", str(proj)]
        subprocess.run(run + ["init"], env=env, check=True,
                       capture_output=True)
        subprocess.run(run + ["new", "Chapter one"], env=env, check=True,
                       capture_output=True)
        out = subprocess.run(run + ["what files are here"], env=env,
                             capture_output=True, text=True, timeout=120)
        print(out.stdout[-800:], out.stderr[-800:])
        rows = [json.loads(x) for x in log.read_text().splitlines()]
        tools = [x["function"]["name"] for x in rows[0]["tools"]]
        results = [m["content"] for m in rows[-1]["messages"]
                   if m["role"] == "tool"]
        assert tools == ["tawjih"], tools
        assert "Chapter one" in results[0], results
        assert results[1].startswith("refused"), results
        print("ok: tools", tools, "| tree ran | run refused")
    finally:
        server.terminate()
