"""tawjih study: analyze a paper, take out its laws, order them by need,
convert them, match and check its examples; with the optional libraries
and without them (TAWJIH_STUDY_OFF=all)."""

import json
import os

from test_tawjih import Base

from tawjihlib import assistant as A
from tawjihlib import plus as P
from tawjihlib import study as S
from tawjihlib.cli import _rerun

PAPER_AR = """# الحركة

يُعرَّف التسارع بأنه معدل تغير السرعة، ويرمز له a.

ينص قانون نيوتن الثاني على أن القوة تساوي الكتلة مضروبة في التسارع: $F = m a$ حيث F القوة و m الكتلة و a التسارع.

الشغل يساوي القوة في المسافة: $Wk = F d$ إذا كانت القوة في اتجاه الحركة.

## أمثلة

مثال: جسم كتلته m = 2 وتسارعه a = 3، فتكون القوة F = 6.

مثال آخر: لنفرض أن m = 4 و a = 2.5 فإن F = 12.
"""

PAPER_EN = """# Gases

Boyle's law states that pressure times volume is constant: $k = P V$ at a fixed temperature.

The density is defined as mass per volume, $rho = M / V$ where M is the mass and V the volume.

For example, a gas with P = 2 and V = 3 has k = 6.
"""


class Study(Base):
    def setUp(self):
        super().setUp()
        self.cli("new", "Physics")
        self.cli("new", "Paper", "--parent", "1")
        self.fill("1.1", reading=PAPER_AR)
        self.cli("new", "Gases")
        self.fill("2", reading=PAPER_EN)
        self.runner = A.captured(_rerun)

    def tool(self, *args, profile=None):
        prof = P.get_profile(self.root, profile) if profile else None
        return A.run_tool(self.root, list(args), self.runner, profile=prof)

    def run_both(self, fn):
        """fn with the optional libraries, then with none of them."""
        fn()
        os.environ["TAWJIH_STUDY_OFF"] = "all"
        try:
            fn()
        finally:
            del os.environ["TAWJIH_STUDY_OFF"]


class TestExpressions(Study):
    def test_formulas(self):
        self.assertEqual(S.to_python(r"\frac{1}{2} m v^2"),
                         "1 / 2 * m * v ** 2")
        self.assertEqual(S.to_python("m·a"), "m * a")
        self.assertEqual(S.equation("so $F = m a$ holds")[:2],
                         ("F", "m * a"))
        self.assertIsNone(S.equation("m = 2 kg"))        # a value
        self.assertEqual(S.evaluate("m * a", {"m": 2, "a": 3}), 6)
        for bad in ("__import__('os')", "a.b", "[1]"):
            with self.assertRaises(ValueError):
                S.to_python(bad)

    def test_words(self):
        r = S.build_expression(self.root, "force equals mass times "
                               "acceleration", {"force": "F", "mass": "m",
                                                "acceleration": "a"})
        self.assertEqual((r["left"], r["python"]), ("F", "m * a"))
        self.assertIn("by words", self.cli("study", "expr", "force equals "
                                           "mass times acceleration")[1])

    def test_values_arabic_digits(self):
        self.assertEqual(S.values_in("m = ٢ و Wk = 3.5"),
                         {"m": 2.0, "Wk": 3.5})


class TestPaper(Study):
    def test_analyze_laws_order_examples(self):
        def go():
            out = self.cli("study", "analyze", "1.1")[1]
            self.assertIn("قوانين: 2", out)
            self.assertIn("أمثلة: 2", out)
            out = self.cli("study", "laws")[1]          # the last paper
            self.assertIn("قانون نيوتن الثاني", out)
            self.assertIn("F = m * a", out)
            out = self.cli("study", "order")[1]
            self.assertLess(out.index("L1"), out.index("L2 "))
            self.assertIn("L3", out.split("المستوى 3")[1])
            out = self.cli("study", "examples", "--verify")[1]
            self.assertIn("✓ L2 agrees", out)
            self.assertIn("✗ L2 disagrees", out)
        self.run_both(go)

    def test_sentences(self):
        self.assertEqual(S.parse_sentence(["رتبها", "حسب", "اعتماد"])[0],
                         "order")
        self.assertEqual(S.parse_sentence(["حوّلها", "إلى", "ملفات"])[:2],
                         ("convert", "files"))
        self.assertEqual(S.parse_sentence(["قابل", "أمثلة", "البحث",
                                           "وتحقق", "منها"]),
                         ("examples", None, None, True))
        self.assertEqual(S.parse_sentence(["حلل", "1.1"])[2], "1.1")
        out = self.cli("study", "say", "حلل البحث 1.1")[1]
        self.assertIn("تحليل", out)

    def test_english_and_definition(self):
        out = self.cli("study", "laws", "2")[1]
        self.assertIn("Boyle's law", out)
        self.assertIn("[definition]", out)
        out = self.cli("study", "examples", "--verify")[1]
        self.assertIn("agrees", out)


class TestConvert(Study):
    def test_json_table_files_machine(self):
        self.cli("study", "laws", "1.1")
        out = self.cli("study", "convert", "--to", "json")[1]
        f = next((self.root / "study").glob("*.laws.json"))
        data = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual(len(data["laws"]), 3)
        self.assertIn("| L2 |", out)
        code, out, err = self.cli("study", "convert", "--to", "files",
                                  "--parent", "1")
        self.assertEqual(code, 0, err)
        tree = self.cli("tree")[1]
        self.assertIn("قوانين: Paper", tree)
        st = self.store()
        l2 = next(n for n in st.nodes.values() if n.title.startswith("L2"))
        l1 = next(n for n in st.nodes.values() if n.title.startswith("L1"))
        self.assertIn((l1.id, "depends-on"), l2.links)
        staged = {p.name for p in (self.root / "stage").glob("*.json")}
        self.assertIn("%s.human.json" % l2.id, staged)
        self.assertIn("%s.reading.json" % l2.id, staged)
        self.assertEqual(l2.human, "")                  # staged, not written
        self.cli("study", "convert", "--to", "machine")
        code = json.loads((self.root / "stage" / (
            "%s.code.json" % l2.id)).read_text(encoding="utf-8"))["text"]
        env = {"input": '{"m": 2, "a": 3}', "vars": {}}
        exec(compile(code, "draft", "exec"), env)
        self.assertEqual(json.loads(env["output"]), {"F": 6})


class TestAssistant(Study):
    def test_assistant_may_study_not_machine_or_disk(self):
        code, out = self.tool("study", "analyze", "1.1")
        self.assertEqual(code, 0, out)
        self.assertIn("external content", out)          # framed as data
        self.assertEqual(self.tool("study", "laws", "--file", "/etc/hosts"
                                   )[0], 2)
        code, out = self.tool("study", "convert", "--to", "machine")
        self.assertEqual(code, 2)
        self.assertIn("person", out)
        self.assertEqual(self.tool("study", "say", "حوّلها إلى الوجه الآلي"
                                   )[0], 2)

    def test_profiles_and_snapshot(self):
        self.assertEqual(self.tool("study", "laws", "1.1",
                                   profile="reader")[0], 0)
        self.assertEqual(self.tool("study", "convert", "--to", "files",
                                   profile="reader")[0], 2)
        self.assertEqual(self.tool("study", "say", "حوّلها إلى ملفات",
                                   profile="reader")[0], 2)
        code, out = self.tool("study", "convert", "--to", "files",
                              profile="editor")
        self.assertEqual(code, 0, out)
        self.assertIn("snapshot", out)

    def test_private_file(self):
        st = self.store()
        n = st.nodes[st.resolve("1.1")]
        n.tags = ["private"]
        st.save(n)
        self.cli("policy", "set", "sandbox_isolation", "strict")
        code, out = self.tool("study", "analyze", "1.1")
        self.assertEqual(code, 2)
        self.assertIn("private", out)


class TestLibraries(Study):
    def test_libs_listed_and_turned_off(self):
        out = self.cli("study", "libs")[1]
        for name in ("docling", "spacy", "camel_tools", "xgrammar", "tranx"):
            self.assertIn(name, out)
        P.save_assist(self.root, {"study": {"off": ["networkx"]}})
        self.assertIn("turned off", self.cli("study", "libs")[1])
        self.assertIsNone(S.lib("networkx", self.root))

    def test_checks_without_pydantic(self):
        os.environ["TAWJIH_STUDY_OFF"] = "pydantic"
        try:
            self.assertIsNone(S.check(self.root, "verdict", {
                "verdict": "agrees", "why": "x"}))
            self.assertIn("one of", S.check(self.root, "verdict", {
                "verdict": "maybe", "why": "x"}))
        finally:
            del os.environ["TAWJIH_STUDY_OFF"]
