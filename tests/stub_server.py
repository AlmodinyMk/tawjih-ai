import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
LOG = sys.argv[2]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers()
        self.wfile.write(b'{"data":[{"id":"stub"}]}')
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with open(LOG, "a") as f: f.write(json.dumps(body) + "\n")
        msgs = body["messages"]
        tool_msgs = [m for m in msgs if m.get("role") == "tool"]
        if not tool_msgs:
            delta = {"tool_calls": [{"index": 0, "id": "c1", "type": "function",
                     "function": {"name": "tawjih", "arguments": json.dumps({"args": ["tree"]})}}]}
        elif len(tool_msgs) == 1:
            delta = {"tool_calls": [{"index": 0, "id": "c2", "type": "function",
                     "function": {"name": "tawjih", "arguments": json.dumps({"args": ["run", "1"]})}}]}
        else:
            delta = {"content": "DONE. tool said: " + str(tool_msgs[0]["content"])[:300].replace("\n", " | ")}
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        ev = {"choices": [{"index": 0, "delta": delta}]}
        self.wfile.write(("data: " + json.dumps(ev) + "\n\ndata: [DONE]\n\n").encode())
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
