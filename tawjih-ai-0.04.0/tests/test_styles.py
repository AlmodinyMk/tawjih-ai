"""Answer styles: chosen by the person (the message, the conversation, the
project's default), filled by the model as JSON, with the sources and
changes written by Tawjih from the calls really made."""

import json

from test_plus import Plus

from tawjihlib import assistant as A
from tawjihlib import plus as P
from tawjihlib import styles as S


class Styles(Plus):
    def bot(self, replies, **kw):
        self.prompts = []

        def ask(p):
            self.prompts.append(p)
            return replies.pop(0)
        return A.Assistant(self.root, self.runner, backend="fake", ask=ask,
                           **kw)


class TestChoosing(Styles):
    def test_words_in_the_message(self):
        for msg, want in [("اكتبها على شكل ملاحظة", "note"),
                          ("ردّ علي بشكل بحث علمي", "research"),
                          ("اشرحها بصيغة نثرية", "prose"),
                          ("لخصها في جدول", None),
                          ("على شكل خطوات من فضلك", "steps"),
                          ("answer as a research paper", "research"),
                          ("explain it in prose", "prose"),
                          ("style: brief", "brief"),
                          ("اصنع ورقة عمل عن الحركة", "worksheet"),
                          ("اكتب ملاحظة عن الفصل", "note"),
                          ("اكتب مقدمة للفصل", None),
                          ("make a worksheet on motion", "worksheet"),
                          ("what is in chapter one?", None)]:
            self.assertEqual(S.find_style(self.root, msg), want, msg)

    def test_order_message_then_chosen_then_default(self):
        self.assertEqual(S.pick_style(self.root, "hi"), "structured")
        self.cli("styles", "default", "note")
        self.assertEqual(S.pick_style(self.root, "hi"), "note")
        self.assertEqual(S.pick_style(self.root, "hi", "report"), "report")
        self.assertEqual(S.pick_style(self.root, "على شكل مختصر",
                                      "report"), "brief")

    def test_the_assistant_cannot_set_the_default(self):
        import os
        os.environ["TAWJIH_ASSISTANT"] = "builtin"
        try:
            self.assertNotEqual(self.cli("styles", "default", "note")[0], 0)
        finally:
            del os.environ["TAWJIH_ASSISTANT"]


class TestAnswers(Styles):
    def test_model_parts_and_tawjih_sources_and_changes(self):
        bot = self.bot([
            '{"tawjih": ["tree"]}',
            '{"tawjih": ["propose", "1.1", "--side", "human", "--text", '
            '"Notes.", "--why", "asked"]}',
            json.dumps({"answer": {
                "summary": "اقترحتُ نصاً للملف 1.1.",
                "details": ["قرأتُ الشجرة", "رحّلتُ النص"],
                "open": [], "next": "tawjih stage --apply 1.1",
                "sources": ["a made-up source"]}}, ensure_ascii=False)])
        out = bot.ask("اقترح نصاً للملف 1.1")
        self.assertTrue(out.startswith("الخلاصة\nاقترحتُ"))
        self.assertIn("الأدلة والمصادر\n• tawjih tree", out)
        self.assertIn("ما تغيّر\n• رُحّل / staged: tawjih propose", out)
        self.assertNotIn("made-up", out)        # sources are Tawjih's
        self.assertNotIn("ما لم يُحسم", out)     # empty: left out
        rec = json.loads(bot.file.read_text(encoding="utf-8"))
        self.assertEqual(rec["messages"][0]["style"], "structured")

    def test_style_reaches_the_model_and_its_schema(self):
        bot = self.bot(['{"answer": {"points": ["one", "two"]}}'])
        out = bot.ask("what is there? as a note")
        self.assertIn('"points": [...]', self.prompts[0])
        self.assertIn("points", bot.schema["properties"]["answer"][
            "properties"])
        self.assertTrue(out.startswith("Note\n• one"))

    def test_research_and_table_and_formats(self):
        st = S.load_styles()
        out = S.render(st["research"], {"title": "T", "abstract": "A",
                                        "findings": ["f1"]},
                       {"sources": ["tawjih show 1.1"]}, arabic=False)
        self.assertTrue(out.startswith("T\n\nAbstract\nA"))
        self.assertIn("References\n1. tawjih show 1.1", out)
        md = S.render(st["table"], {"summary": "s", "table": [
            ["a", "b"], ["1", "2"]]}, {}, fmt="md")
        self.assertIn("| a | b |\n|---|---|\n| 1 | 2 |", md)
        js = json.loads(S.render(st["brief"], {"answer": "x"}, {},
                                 fmt="json"))
        self.assertEqual(js["answer"]["answer"], "x")

    def test_plain_text_stays_as_it_is(self):
        bot = self.bot(["مرحباً"])
        self.assertEqual(bot.ask("hi"), "مرحباً")


class TestOwnStyle(Styles):
    def test_project_style_and_a_broken_one(self):
        P.save_assist(self.root, {"styles": {
            "minutes": {"ar": "محضر", "words": ["محضر"],
                        "sections": [["decisions", "القرارات", "Decisions",
                                      "model", "numbered"],
                                     ["changes", "ما تغيّر", "Changed",
                                      "tawjih", "bullets"]]},
            "bad": {"sections": [["x", "", "", "tawjih", "text"]]}}})
        self.assertIn("minutes", S.load_styles(self.root))
        self.assertNotIn("bad", S.load_styles(self.root))
        self.assertEqual(S.find_style(self.root, "على شكل محضر"), "minutes")
        bot = self.bot(['{"answer": {"decisions": ["d1"]}}'])
        self.assertIn("القرارات\n1. d1", bot.ask("على شكل محضر"))
        out = self.cli("styles", "show", "minutes")[1]
        self.assertIn("decisions", out)


class TestA0Lite(Styles):
    def test_plugin_tells_a0_lite_the_styles_and_default(self):
        import os
        import tempfile
        from unittest import mock
        from tawjihlib.cli import build_parser
        build_parser()
        self.cli("styles", "default", "lesson")
        with mock.patch.dict(os.environ, {"A0LITE_HOME": tempfile.mkdtemp()}):
            d = A.install_a0_plugin(self.root)
        code = (d / "extensions" / "tawjih.py").read_text(encoding="utf-8")
        compile(code, "plugin", "exec")
        ns = {"os": os, "PROJECT": str(self.root)}
        i = code.index("STYLES = ")
        exec(code[i:code.index("\n", i)], ns)
        exec(code[code.index("def style_note"):code.index("def standing")],
             ns)
        note = ns["style_note"]()
        self.assertIn("in the style lesson", note)
        self.assertIn("research (title > Abstract", note)
        self.assertIn("lesson: The idea > Explanation", note)
