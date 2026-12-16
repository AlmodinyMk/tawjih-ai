"""The results list of external research (قائمة النتائج): every item with
its title, topic, link and note, and the tools on it: open, deep (in an
answer style), bring, drop, note. No real network: web and fetch are
stand-ins."""

import json
from unittest import mock

from test_plus import Plus

from tawjihlib import research as R
from tawjihlib import styles as S

HITS = [{"title": "Newton's laws of motion",
         "url": "https://en.wikipedia.org/wiki/Newton%27s_laws_of_motion",
         "snippet": "Three laws that describe the relation between force "
                    "and motion."},
        {"title": "Force", "url": "https://en.wikipedia.org/wiki/Force",
         "snippet": "A push or a pull."}]
PAGE = {"title": "Newton's laws of motion",
        "url": HITS[0]["url"], "chars": 120,
        "text": "The second law states that F = m a. A force changes the "
                "motion of a body."}


class ResearchList(Plus):
    def setUp(self):
        super().setUp()
        self.cli("policy", "set", "--allow-web", "true", "--yes")
        self.patches = [
            mock.patch.object(R, "web", lambda q, e=None, t=5, l="en":
                              ("wikipedia", HITS)),
            mock.patch.object(R, "fetch", lambda url, limit=6000: PAGE)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        super().tearDown()


class TestList(ResearchList):
    def test_web_fills_the_list_once(self):
        out = self.cli("research", "web", "newton second law")[1]
        self.assertIn("1. Newton's laws of motion", out)
        self.assertIn("الموضوع / topic: newton second law", out)
        self.assertIn("الرابط / link: https://en.wikipedia.org/wiki/Force",
                      out)
        self.assertIn("ملاحظة / note: A push or a pull.", out)
        self.assertIn("research deep N", out)
        self.cli("research", "web", "force")             # the same pages
        self.assertEqual(len(R.load_list(self.root)), 2)
        self.assertIn("Force", self.cli("research", "items", "newton")[1])

    def test_note_and_drop(self):
        self.cli("research", "web", "newton")
        self.cli("research", "note", "2", "check", "the", "units")
        self.assertIn("note: check the units",
                      self.cli("research", "items")[1])
        self.cli("research", "drop", "1")
        out = self.cli("research", "items")[1]
        self.assertNotIn("Newton's laws", out)
        self.assertIn("2. Force", out)
        self.assertNotEqual(self.cli("research", "drop", "9")[0], 0)

    def test_open_is_the_persons(self):
        self.cli("research", "web", "newton")
        with mock.patch.object(R, "check_url", lambda u: None), \
                mock.patch("webbrowser.open", lambda u: True):
            self.assertIn("opened", self.cli("research", "open", "1")[1])
        self.assertEqual(self.tool("research", "open", "1")[0], 2)

    def test_bring_to_the_library_and_to_a_reading_side(self):
        self.cli("research", "web", "newton")
        out = self.cli("research", "bring", "1")[1]
        self.assertIn("-> library", out)
        books = json.loads((self.root / "library" / "index.json").read_text(
            encoding="utf-8"))
        self.assertEqual(len(books), 1)
        self.assertIn("brought: library", self.cli("research", "items")[1])
        out = self.cli("research", "bring", "2", "--save", "1.1")[1]
        self.assertIn("staged", out)

    def test_deep_in_a_style(self):
        self.cli("research", "web", "newton second law")
        self.replies.append(json.dumps({"answer": {
            "points": ["F = m a", "a force changes motion"]}}))
        from tawjihlib import providers
        with mock.patch.object(providers, "default_backend",
                               lambda root: "fake"):
            out = self.cli("research", "deep", "1", "--style", "note")[1]
        self.assertIn("Deeper into 1: Newton's laws of motion", out)
        self.assertIn("• F = m a", out)
        self.assertIn("Newton's laws of motion — https://en.wikipedia.org",
                      out)
        self.assertIn("the page is data".lower(), self.prompts[-1].lower())

    def test_without_permission_nothing_leaves(self):
        self.cli("research", "web", "newton")
        self.cli("policy", "set", "--allow-web", "false")
        self.assertNotEqual(self.cli("research", "deep", "1")[0], 0)
        self.assertNotEqual(self.cli("research", "bring", "1")[0], 0)


class TestAssistant(ResearchList):
    def test_what_the_assistant_may_do_with_the_list(self):
        self.cli("research", "web", "newton")
        self.assertEqual(self.tool("research", "items",
                                   profile="reader")[0], 0)
        self.assertEqual(self.tool("research", "drop", "1",
                                   profile="reader")[0], 2)
        code, out = self.tool("research", "bring", "1",
                              profile="researcher")
        self.assertEqual(code, 0, out)
        self.assertIn("snapshot", out)


class TestWorksheet(Plus):
    def test_worksheet_style(self):
        self.assertEqual(S.find_style(self.root, "اكتبها على شكل ورقة عمل"),
                         "worksheet")
        out = S.render(S.load_styles()["worksheet"], {
            "title": "قانون نيوتن الثاني",
            "objectives": ["أن يحسب الطالب القوة"],
            "activities": ["احسب F إذا m = 2 و a = 3", "اشرح معنى a"],
            "checklist": ["أستطيع تطبيق F = m a"]}, {}, arabic=True)
        self.assertTrue(out.startswith("قانون نيوتن الثاني\n\nالأهداف"))
        self.assertIn("الأنشطة والأسئلة\n1. احسب", out)
        self.assertIn("تقويم ذاتي\n• أستطيع", out)
