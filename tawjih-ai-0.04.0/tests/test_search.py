"""research web across engines: Exa, a chain the person chooses (within the
policy's), what a failure does (stop, next, local), one address found by
two engines shown once, the pages' full text (by Tawjih, or through
r.jina.ai only when asked), and every result unverified. A stand-in
server answers as each engine would; no real network."""

import json
import os
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from test_tawjih import Base

from tawjihlib import research as R

SEEN = []
PAGE = ("<html><head><title>Ohm</title></head><body><p>V = I R, the law of "
        "Georg Ohm.</p></body></html>")


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body, ctype="application/json", code=200):
        data = body.encode() if isinstance(body, str) else json.dumps(
            body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

    def hits(self, name):
        base = "http://127.0.0.1:%d" % self.server.server_address[1]
        return [{"title": "Ohm's law", "url": base + "/page",
                 "content": "from %s" % name},
                {"title": "Only " + name, "url": base + "/only-" + name,
                 "content": "x"}]

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        SEEN.append(("GET", u.path, dict(self.headers)))
        if u.path == "/search":                         # SearXNG
            self._send({"results": self.hits("searxng")})
        elif u.path == "/brave":
            self._send({"web": {"results": [
                {"title": h["title"], "url": h["url"],
                 "description": h["content"]}
                for h in self.hits("brave")]}})
        elif u.path == "/page" or u.path.startswith("/only-"):
            self._send(PAGE, "text/html")
        elif u.path.startswith("/jina/"):
            self._send("JINA TEXT of " + u.path[6:], "text/plain")
        else:
            self._send({"error": "down"}, code=503)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        body = json.loads(self.rfile.read(int(self.headers[
            "Content-Length"])))
        SEEN.append(("POST", u.path, dict(self.headers), body))
        if u.path == "/exa":
            self._send({"results": [{"title": h["title"], "url": h["url"],
                                     "text": h["content"]}
                                    for h in self.hits("exa")]})
        elif u.path == "/tavily":
            self._send({"results": self.hits("tavily")})
        else:
            self._send({"error": "down"}, code=503)


class Engines(Base):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Stub)
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.env = {"TAWJIH_RESEARCH_ALLOW_LOCAL": "1",
                   "SEARXNG_URL": cls.base,
                   "TAWJIH_BRAVE_URL": cls.base + "/brave",
                   "TAWJIH_TAVILY_URL": cls.base + "/tavily",
                   "TAWJIH_EXA_URL": cls.base + "/exa",
                   "TAWJIH_JINA_URL": cls.base + "/jina/",
                   "BRAVE_API_KEY": "k-brave-123456", "EXA_API_KEY":
                   "k-exa-1234567", "TAVILY_API_KEY": "k-tav-1234567"}
        cls.patch = mock.patch.dict(os.environ, cls.env)
        cls.patch.start()
        os.environ.pop("TAWJIH_SEARCH", None)

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        super().setUp()
        self.cli("new", "Chapter one")
        self.fill("1", human="قانون أوم: الجهد يساوي التيار في المقاومة.")
        self.cli("policy", "set", "--allow-web", "true", "--yes")
        SEEN.clear()

    def web(self, *args):
        return self.cli("research", "web", "ohm law", *args)

    def last_record(self):
        return R.research_records(self.root)[-1]


class TestExa(Engines):
    def test_exa(self):
        code, out, err = self.web("--engine", "exa")
        self.assertEqual(code, 0, err)
        self.assertIn("Only exa", out)
        post = [s for s in SEEN if s[0] == "POST"][0]
        heads = {k.lower(): v for k, v in post[2].items()}
        self.assertEqual(heads.get("x-api-key"), "k-exa-1234567")
        self.assertEqual(post[3], {"query": "ohm law", "numResults": 5})
        self.assertEqual(self.last_record()["engine"], "exa")


class TestChain(Engines):
    def test_stop_by_default(self):
        with mock.patch.dict(os.environ, {"TAWJIH_BRAVE_URL":
                                          self.base + "/down"}):
            code, _, err = self.web("--chain", "brave,exa")
        self.assertNotEqual(code, 0)
        self.assertIn("no engine answered: brave", err)
        self.assertFalse(any(s[1] == "/exa" for s in SEEN))  # not asked

    def test_next_says_so(self):
        with mock.patch.dict(os.environ, {"TAWJIH_BRAVE_URL":
                                          self.base + "/down"}):
            code, out, _ = self.web("--chain", "brave,exa", "--on-fail",
                                    "next")
        self.assertEqual(code, 0)
        self.assertIn("answered: exa; failed: brave", out)
        rec = self.last_record()
        self.assertEqual(rec["engine"], "exa")
        self.assertTrue(rec["failed"][0].startswith("brave:"))

    def test_local_when_all_fail(self):
        with mock.patch.dict(os.environ, {"TAWJIH_BRAVE_URL":
                                          self.base + "/down"}):
            code, out, _ = self.cli("research", "web", "قانون أوم",
                                    "--chain", "brave", "--on-fail",
                                    "local")
        self.assertEqual(code, 0)
        self.assertIn("this computer's files only", out)
        self.assertIn("الجهد يساوي التيار", out)

    def test_local_leaves_out_the_machine_face_and_private_files(self):
        self.fill("1", machine="print('قانون أوم سر الآلة')")
        self.cli("new", "Chapter two")
        self.fill("2", human="قانون أوم في ملف خاص")
        self.cli("tag", "2", "private")
        with mock.patch.dict(os.environ, {"TAWJIH_BRAVE_URL":
                                          self.base + "/down"}):
            code, out, _ = self.cli("research", "web", "قانون أوم",
                                    "--chain", "brave", "--on-fail",
                                    "local")
        self.assertEqual(code, 0)
        self.assertIn("الجهد يساوي التيار", out)
        self.assertNotIn("سر الآلة", out)
        self.assertNotIn("ملف خاص", out)

    def test_merge_shows_an_address_once(self):
        code, out, _ = self.web("--chain", "searxng,brave", "--merge")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("Ohm's law"), 1)
        self.assertIn("[searxng+brave]", out)
        self.assertIn("Only searxng", out)
        self.assertIn("Only brave", out)
        srcs = self.last_record()["sources"]
        self.assertEqual(srcs[0]["engines"], ["searxng", "brave"])

    def test_without_merge_the_first_that_answers(self):
        self.web("--chain", "searxng,brave")
        self.assertFalse(any(s[1] == "/brave" for s in SEEN))

    def test_unknown_engine(self):
        self.assertNotEqual(self.web("--chain", "google")[0], 0)
        self.assertNotEqual(self.web("--engine", "exa", "--chain",
                                     "brave")[0], 0)


class TestPolicy(Engines):
    def test_the_policys_chain_is_the_most_allowed(self):
        self.cli("policy", "set", "--search-chain", "searxng,brave")
        self.assertEqual(self.web()[0], 0)               # its chain
        self.assertTrue(any(s[1] == "/search" for s in SEEN))
        code, _, err = self.web("--chain", "exa")
        self.assertNotEqual(code, 0)
        self.assertIn("does not allow exa", err)
        self.assertNotEqual(self.web("--engine", "tavily")[0], 0)
        code, _, err = self.cli("policy", "set", "--search-chain",
                                "searxng,exa")
        self.assertNotEqual(code, 0)                     # widening
        self.assertEqual(self.cli("policy", "set", "--search-chain",
                                  "searxng")[0], 0)      # narrowing

    def test_on_fail_cannot_be_loosened(self):
        self.cli("policy", "set", "--search-on-fail", "stop")
        code, _, err = self.web("--chain", "brave,exa", "--on-fail", "next")
        self.assertNotEqual(code, 0)
        self.assertIn("would loosen it", err)
        self.assertNotEqual(self.cli("policy", "set", "--search-on-fail",
                                     "next")[0], 0)      # needs --yes

    def test_still_needs_allow_web(self):
        self.cli("policy", "set", "--allow-web", "false")
        code, _, err = self.web("--chain", "exa")
        self.assertNotEqual(code, 0)
        self.assertEqual([s for s in SEEN if s[1] == "/exa"], [])


class TestFullText(Engines):
    def test_by_tawjih(self):
        code, out, _ = self.web("--engine", "searxng", "--full")
        self.assertEqual(code, 0)
        self.assertIn("V = I R, the law of Georg Ohm.", out)
        self.assertFalse(any(s[1].startswith("/jina") for s in SEEN))
        self.assertEqual(self.last_record()["extract"], "tawjih")

    def test_through_jina_only_when_asked(self):
        code, out, _ = self.web("--engine", "searxng", "--extract", "jina")
        self.assertEqual(code, 0)
        self.assertIn("JINA TEXT of http://127.0.0.1", out)
        self.assertEqual(self.last_record()["extract"], "jina")


class TestUnverified(Engines):
    def test_said_and_kept(self):
        out = self.web("--engine", "searxng")[1]
        self.assertIn("unverified", out)
        _, hits, _ = R.web_chain("ohm", ["searxng"])
        self.assertTrue(all(h["evidence"] == "unverified" for h in hits))


class TestOwnSearxng(Base):
    def test_the_persons_own_instance_may_be_local(self):
        with mock.patch.dict(os.environ, {"SEARXNG_URL":
                                          "http://127.0.0.1:8888"}):
            os.environ.pop("TAWJIH_RESEARCH_ALLOW_LOCAL", None)
            R.check_url("http://127.0.0.1:8888/search?q=x")    # allowed
            with self.assertRaises(SystemExit):
                R.check_url("http://127.0.0.1:9999/other")     # not
