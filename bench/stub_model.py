"""A stand-in model server for the benchmarks: OpenAI-compatible, it plays
the same short task for every assistant, so that what differs is the
assistant, not the model.

    python bench/stub_model.py PORT LOG

The task: look at the tree, add a task, propose a clearer opening for file
1, remember something, then answer. Agent Zero Lite gets it as tool calls
(it sends `tools`, streamed); Tawjih's built-in assistant as JSON objects in
the text (it sends one prompt, not streamed). Each request is logged:
characters sent, the step, and which assistant sent it.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STEPS = [
    ["tree"],
    ["task", "add", "Edit chapter one", "--ref", "1"],
    ["propose", "1", "--side", "human", "--text", "A clearer opening.",
     "--why", "bench"],
    ["memory", "save", "the benchmark ran here"],
]
ANSWER = "Done: added the task, staged a clearer opening, and remembered it."
LOG = sys.argv[2] if len(sys.argv) > 2 else "/dev/null"


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self._json({"data": [{"id": "stub"}]})

    def _json(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        body = json.loads(raw)
        msgs = body.get("messages", [])
        names = [t.get("function", {}).get("name") for t in body.get(
            "tools", [])]
        if body.get("tools"):                      # Agent Zero Lite
            who = "a0lite" if "tawjih" in names else "a0lite-plain"
            step = sum(1 for m in msgs if m.get("role") == "tool")
            if who == "a0lite-plain":
                step = len(STEPS)                  # no tawjih tool: answer
        else:                                      # the built-in assistant
            who = "builtin"
            text = "".join(str(m.get("content")) for m in msgs)
            step = text.count("\ntool: exit ")
        with open(LOG, "a") as f:
            f.write(json.dumps({"who": who, "step": step,
                                "chars": len(raw.decode("utf-8")),
                                "system_tools": len(json.dumps(
                                    [m for m in msgs if m.get("role") ==
                                     "system"] + body.get("tools", []),
                                    ensure_ascii=False))}) + "\n")
        prompt_tokens = len(raw) // 4
        if who == "builtin":
            content = json.dumps({"tawjih": STEPS[step]}) if step < len(
                STEPS) else json.dumps({"answer": ANSWER})
            self._json({"model": "stub", "choices": [{"index": 0, "message": {
                "role": "assistant", "content": content}}],
                "usage": {"prompt_tokens": prompt_tokens,
                          "completion_tokens": len(content) // 4}})
            return
        if step < len(STEPS):
            delta = {"tool_calls": [{"index": 0, "id": "c%d" % step,
                                     "type": "function", "function": {
                                         "name": "tawjih", "arguments":
                                         json.dumps({"args": STEPS[step]})}}]}
        else:
            delta = {"content": ANSWER}
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        ev = {"choices": [{"index": 0, "delta": delta}],
              "usage": {"prompt_tokens": prompt_tokens,
                        "completion_tokens": 20}}
        self.wfile.write(("data: %s\n\ndata: [DONE]\n\n" % json.dumps(
            ev)).encode())


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Stub).serve_forever()
