"""Reading, writing, search and reasoning: replies held to a JSON shape
(Ollama format, OpenAI-style response_format), Arabic in BM25, hybrid
search (words and meaning, fused by rank), reasoning through laws (with
SymPy and without), Docling in deposit, memories worth keeping and merged,
and the built-in assistant's compaction."""

import json
import os
import unittest
from unittest import mock

from test_plus import Plus
from test_study import PAPER_AR, Study

from tawjihlib import assistant as A
from tawjihlib import library as L
from tawjihlib import outputs as O
from tawjihlib import plus as P
from tawjihlib import providers as PR
from tawjihlib import study as S

HAS_SYMPY = S.lib("sympy") is not None


class TestStructured(Plus):
    def call(self, kind, cfg_extra=None):
        sent = {}

        def post(url, body, headers):
            sent.update(body)
            if kind == "ollama":
                return {"message": {"content": '{"answer": "ok"}'}}
            return {"choices": [{"message": {"content": '{"answer": "ok"}'
                                             }}]}
        cfg = {"kind": kind, "model": "m", "base_url": "http://localhost:1"}
        cfg.update(cfg_extra or {})
        (self.root / "providers.json").write_text(json.dumps(
            {"providers": {"p": cfg}, "default": "p"}), encoding="utf-8")
        with mock.patch.object(PR, "_post", post):
            PR.call_model(str(self.root), "p", "hi",
                          schema=A.REPLY_SCHEMA)
        return sent

    def test_ollama_gets_format(self):
        self.assertEqual(self.call("ollama")["format"], A.REPLY_SCHEMA)
        self.assertNotIn("format", self.call("ollama",
                                             {"structured": False}))

    def test_openai_style_only_when_on(self):
        self.assertNotIn("response_format", self.call("openai"))
        rf = self.call("openai", {"structured": True})["response_format"]
        self.assertEqual(rf["json_schema"]["schema"], A.REPLY_SCHEMA)

    def test_think_off_for_ollama(self):
        self.assertIs(self.call("ollama", {"think": False})["think"], False)
        self.assertNotIn("think", self.call("ollama"))

    def test_no_schema_left_behind(self):
        self.call("ollama")
        self.assertIsNone(getattr(PR._conf, "schema", None))


class TestArabicWords(unittest.TestCase):
    def test_marks_letters_and_article(self):
        self.assertEqual(O._words("الكِتَابُ"), O._words("كتاب"))
        self.assertEqual(O._words("مدرسة"), O._words("المدرسه"))
        self.assertEqual(O._words("أحمد"), O._words("احمد"))

    def test_fuse(self):
        f = O.fuse([["a", "b", "c"], ["b", "a"]])
        self.assertGreater(f["a"], f["c"])
        self.assertGreater(f["b"], f["c"])


class TestHybrid(Plus):
    def fake_embed(self, texts, model):
        # meaning: "camel" and "جمل" are one thing
        return [[1.0, 0.0] if ("camel" in t or "جمل" in t) else [0.0, 1.0]
                for t in texts]

    def test_index_books_and_hybrid_query_and_search(self):
        self.fill("1.1", reading="The camel walks in the desert for days. "
                  "It stores fat in its hump.")
        f = self.root / "book.md"
        f.write_text("# One\n\nيعيش الجمل في الصحراء أياماً طويلة بلا ماء.\n\n"
                     "Rain falls in the mountains in the winter months.\n",
                     encoding="utf-8")
        self.cli("deposit", str(f))
        with mock.patch.dict(O.EMBEDDERS, {"ollama": self.fake_embed}):
            self.cli("index", "--model", "bge-m3")
            data = json.loads((self.root / "index" / "embeddings.json"
                               ).read_text(encoding="utf-8"))
            self.assertIn("book", {c["side"] for c in data["chunks"]})
            found = P.query_passages(self.store(), "camel")
            self.assertTrue(any("الجمل" in t for _, _, t in found))
            out = self.cli("search", "camel", "--hybrid")[1]
            self.assertIn("result(s)", out)

    def test_query_without_index_is_words(self):
        self.fill("1.1", reading="The camel walks in the desert for days.")
        self.assertTrue(P.query_passages(self.store(), "camel"))


class TestReasoning(Study):
    def setUp(self):
        super().setUp()
        self.fill("1.1", reading=PAPER_AR + "\n\nويكتب القانون أيضاً "
                  "بالصورة $a = F / m$ في الكتب.\n")

    def test_solve_without_sympy(self):
        os.environ["TAWJIH_STUDY_OFF"] = "sympy"
        try:
            out = self.cli("study", "solve", "1.1", "--for", "Wk",
                           "--given", "m=2", "a=3", "d=4")[1]
        finally:
            del os.environ["TAWJIH_STUDY_OFF"]
        self.assertIn("Wk = 24", out)

    @unittest.skipUnless(HAS_SYMPY, "SymPy is not installed")
    def test_solve_backwards_and_same_laws(self):
        out = self.cli("study", "solve", "1.1", "--for", "m",
                       "--given", "F=12", "a=3")[1]
        self.assertIn("m = 4", out)
        out = self.cli("study", "laws")[1]
        self.assertIn("the same as: L2", out.replace("هو نفسه:",
                                                     "the same as:"))
        out = self.cli("study", "solve", "--for", "a")[1]
        self.assertIn("a = F/m", out)

    @unittest.skipUnless(HAS_SYMPY, "SymPy is not installed")
    def test_example_missing_value(self):
        law = {"id": "L1", "equation": {"left": "F", "python": "m * a",
                                        "formula": "F = m a"}}
        st = self.store()
        r = S.check_example(st, {}, law, {"text": ""}, {"F": 10, "m": 2})
        self.assertIn("a = 5", r["why"])

    def test_unreachable(self):
        code, out, _ = self.cli("study", "solve", "1.1", "--for", "Q",
                                "--given", "m=2")
        self.assertEqual(code, 2)


class TestDoclingDeposit(Plus):
    def test_pdf_goes_to_docling_when_installed(self):
        f = self.root / "paper.pdf"
        f.write_bytes(b"%PDF-1.4")
        with mock.patch.object(L, "docling_text",
                               lambda p, r=None: "# Paper\n\n$E = m c^2$\n"):
            out = self.cli("deposit", str(f))[1]
        self.assertIn("docling", out)

    def test_pdf_without_docling_says_so(self):
        f = self.root / "paper.pdf"
        f.write_bytes(b"%PDF-1.4")
        os.environ["TAWJIH_STUDY_OFF"] = "docling"
        try:
            code, _, err = self.cli("deposit", str(f))
        finally:
            del os.environ["TAWJIH_STUDY_OFF"]
        self.assertNotEqual(code, 0)
        self.assertIn("docling", err)


class TestMemoryKept(Plus):
    def test_passing_and_near_copies(self):
        code, out, _ = self.cli("memory", "save", "the file is in /tmp/x")
        self.assertEqual(code, 2)
        self.assertIn("not remembered", out)
        self.cli("memory", "save", "The book is written in Modern Standard "
                 "Arabic")
        out = self.cli("memory", "save", "The book is written in Modern "
                       "Standard Arabic only")[1]
        self.assertIn("updated M1", out)
        self.assertEqual(len(P.load_memory(self.root)), 1)

    def test_consolidate_is_the_persons(self):
        P.save_memory(self.root, [
            {"id": "M1", "text": "Chapter two is about grammar rules",
             "tags": ["a"], "at": "x"},
            {"id": "M2", "text": "Chapter two is about the grammar rules",
             "tags": ["b"], "at": "y"}])
        self.assertIn("M2  <-  M1", self.cli("memory", "consolidate")[1])
        self.assertEqual(self.tool("memory", "consolidate", "--apply")[0], 2)
        self.cli("memory", "consolidate", "--apply")
        items = P.load_memory(self.root)
        self.assertEqual([m["id"] for m in items], ["M2"])
        self.assertEqual(items[0]["tags"], ["a", "b"])


class TestCompaction(Plus):
    def test_long_conversation_is_summarized(self):
        prompts = []

        def ask(p):
            prompts.append(p)
            if p.startswith("Summarize"):
                return "The person asked about chapter one."
            return '{"answer": "ok"}'
        bot = A.Assistant(self.root, self.runner, backend="fake", ask=ask)
        for k in range(8):
            bot.ask("question %d %s" % (k, "x" * 400))
        self.assertTrue(bot.compact(limit=1000, keep=4))
        self.assertEqual(bot.history[0][0],
                         "summary of the conversation so far")
        self.assertEqual(len(bot.history), 5)
        self.assertEqual(len(bot.record["compactions"]), 1)
        self.assertFalse(bot.compact(limit=0))


class TestAssistantReasons(Study):
    def test_assistant_solves_with_comma_values(self):
        code, out = self.tool("study", "solve", "1.1", "--for", "Wk",
                              "--given", "m=2,a=3,d=4")
        self.assertEqual(code, 0, out)
        self.assertIn("Wk = 24", out)
        self.assertEqual(self.tool("search", "القوة", "--hybrid")[0], 0)
