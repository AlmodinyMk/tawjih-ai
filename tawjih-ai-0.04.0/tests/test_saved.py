"""Saved answers: their own id and topic, apart from the three-faced
files; brought into a face (staged) or linked into the tree with the same
id; exported; and the references, diagrams and terminal layout that go
with the styles."""

import json
import os
import shutil
import unittest
from unittest import mock

from test_plus import Plus

from tawjihlib import assistant as A
from tawjihlib import saved as V
from tawjihlib import styles as S

REPLY = json.dumps({"answer": {
    "summary": "قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع.",
    "details": ["F = m a"], "open": [], "next": ""}}, ensure_ascii=False)


class Saved(Plus):
    def keep_one(self, **kw):
        replies = ['{"tawjih": ["show", "1.1"]}', REPLY]
        kw.setdefault("style", "structured")    # REPLY is structured
        bot = A.Assistant(self.root, self.runner, backend="fake",
                          ask=lambda p: replies.pop(0), **kw)
        bot.keep = True
        out = bot.ask("ما قانون نيوتن الثاني؟")
        return bot, out


class TestKeep(Saved):
    def test_kept_apart_with_its_own_id(self):
        bot, out = self.keep_one()
        nid = bot.record["messages"][0]["saved"]
        self.assertRegex(nid, r"^[0-9a-f]{6}$")
        self.assertIn("حُفظ %s" % nid, out)
        self.assertNotIn(nid, self.store().nodes)       # not a file
        out = self.cli("saved")[1]
        self.assertIn(nid, out)
        self.assertIn("ما قانون نيوتن الثاني؟", out)
        out = self.cli("saved", "show", nid)[1]
        self.assertIn("الخلاصة", out)
        self.assertIn("ملف توجيه / Tawjih file 1.1", out)  # a reference

    def test_keep_last_in_a_chat(self):
        replies = [REPLY]
        bot = A.Assistant(self.root, self.runner, backend="fake",
                          ask=lambda p: replies.pop(0))
        self.assertIsNone(bot.keep_last())
        bot.ask("ما قانون نيوتن؟")
        nid = bot.keep_last("قانون نيوتن")
        self.assertEqual(V.find(self.root, nid)["topic"], "قانون نيوتن")


class TestIntoTheFiles(Saved):
    def test_bring_into_a_face(self):
        bot, _ = self.keep_one()
        nid = bot.record["messages"][0]["saved"]
        out = self.cli("saved", "bring", nid, "--to", "1.1", "--side",
                       "human")[1]
        self.assertIn("staged for the human face of 1.1", out)
        self.cli("saved", "bring", nid, "--to", "1.1")
        st = self.store()
        n = st.nodes[st.resolve("1.1")]
        staged = json.loads((self.root / "stage" / (
            "%s.reading.json" % n.id)).read_text(encoding="utf-8"))
        self.assertIn("محفوظ:", staged["text"])
        self.assertIn(nid, staged["text"])

    def test_link_keeps_the_same_id(self):
        bot, _ = self.keep_one()
        nid = bot.record["messages"][0]["saved"]
        out = self.cli("saved", "link", nid, "--parent", "1.1")[1]
        self.assertIn("1.1.1 [%s]" % nid, out)
        st = self.store()
        self.assertIn(nid, st.nodes)
        self.assertEqual(st.number(nid), "1.1.1")
        self.assertEqual(V.find(self.root, nid)["linked"], "1.1.1")
        self.assertNotEqual(self.cli("saved", "link", nid)[0], 0)
        # a new file never takes a saved id
        self.assertTrue(st.id_taken(nid))

    def test_the_assistant_may_not_remove(self):
        bot, _ = self.keep_one()
        nid = bot.record["messages"][0]["saved"]
        os.environ["TAWJIH_ASSISTANT"] = "builtin"
        try:
            self.assertNotEqual(self.cli("saved", "rm", nid)[0], 0)
        finally:
            del os.environ["TAWJIH_ASSISTANT"]
        self.cli("saved", "rm", nid)
        self.assertEqual(V.all_saved(self.root), [])


class TestExport(Saved):
    def test_md_html_json(self):
        bot, _ = self.keep_one()
        nid = bot.record["messages"][0]["saved"]
        for ext in ("md", "html", "json"):
            f = self.root / ("out." + ext)
            self.cli("saved", "export", nid, str(f))
            text = f.read_text(encoding="utf-8")
            self.assertIn("F = m a", text)
        self.assertIn('dir="rtl"', (self.root / "out.html").read_text(
            encoding="utf-8"))

    def test_docx_needs_pandoc(self):
        bot, _ = self.keep_one()
        nid = bot.record["messages"][0]["saved"]
        with mock.patch.object(shutil, "which", lambda n: None):
            code, _, err = self.cli("saved", "export", nid,
                                    str(self.root / "a.docx"))
        self.assertNotEqual(code, 0)
        self.assertIn("Pandoc", err)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is not here")
    def test_docx_with_pandoc(self):
        bot, _ = self.keep_one()
        nid = bot.record["messages"][0]["saved"]
        f = self.root / "a.docx"
        self.cli("saved", "export", nid, str(f))
        self.assertTrue(f.stat().st_size > 1000)


class TestRendering(Saved):
    def test_mermaid_and_terminal(self):
        st = S.load_styles()
        out = S.render(st["lesson"], {"idea": "x", "diagram":
                                      "graph TD\n A-->B"}, {}, fmt="md")
        self.assertIn("```mermaid\ngraph TD\n A-->B\n```", out)
        self.assertEqual(S.terminal("نص", rtl=False), "نص")
        with mock.patch("importlib.import_module",
                        side_effect=ImportError):
            self.assertEqual(S.terminal("نص", rtl=True), "نص")
