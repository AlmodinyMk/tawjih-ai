"""Where a request sits (sci): the registry, the stage, the parts, the
style that fits, the person's corrections, and the assistant's use of it.

The cases in TestWhatWentWrongBefore are the requests a keyword wrapper
placed wrongly (a letter match inside a word, a word of two fields, a
request outside the registry): none of them may come back."""

import json
import os
import re
import time
import unittest
from pathlib import Path
from unittest import mock

from test_plus import Plus

from tawjihlib import assistant as A
from tawjihlib import sci
from tawjihlib import styles as S

DATA = Path(__file__).with_name("data")


def where(text):
    return sci.locate(None, text)


def discs(text):
    return [p["discipline"] for p in where(text)["parts"]]


class TestRegistry(Plus):
    def test_the_list_as_given(self):
        reg, _ = sci.load_registry()
        self.assertEqual(len(reg["sections"]), 9)
        self.assertEqual(sum(1 for p in reg["parts"] if "." not in p), 56)
        self.assertEqual(sum(1 for p in reg["parts"] if p.count(".") == 1),
                         492)
        self.assertEqual(reg["parts"]["07.09"]["ar"], "إلكترونيات القدرة")
        self.assertEqual(reg["parts"]["06.01"]["en"], "Electric Circuits")
        self.assertEqual(reg["parts"]["40.08"]["ar"], "الأدلة التجريبية")
        self.assertEqual(sci.check_registry(reg), [])

    def test_the_same_name_twice_is_a_shared_link(self):
        reg, _ = sci.load_registry()
        self.assertIn({"from": "02.09", "to": "05.06", "type": "shared"},
                      reg["links"])

    def test_the_check_finds_what_is_wrong(self):
        reg = {"sections": [{"id": "S1", "disciplines": ["01"]}],
               "parts": {"01": {"ar": "أ", "en": "a"},
                         "01.01": {"ar": "ب", "en": "b", "parent": "01"},
                         "01.02": {"ar": "ج", "en": "c", "parent": "02"},
                         "03": {"ar": "د", "en": "d"}},
               "links": [{"from": "01.01", "to": "01.02",
                          "type": "requires"},
                         {"from": "01.02", "to": "01.01",
                          "type": "requires"},
                         {"from": "01.01", "to": "09", "type": "shared"},
                         {"from": "01", "to": "03", "type": "likes"}]}
        probs = "\n".join(sci.check_registry(reg))
        for want in ("01.02: its parent", "03 is in no section",
                     "goes round", "not here", "of type likes"):
            self.assertIn(want, probs)

    def test_cli(self):
        code, out, _ = self.cli("sci", "registry", "--check")
        self.assertEqual(code, 0)
        self.assertIn("56 disciplines, 492 branches", out)
        self.assertIn("sub-branches", out)
        out = self.cli("sci", "registry", "07.09")[1]
        self.assertIn("07.09 requires 06.01", out)
        out = self.cli("sci", "registry", "07")[1]
        self.assertIn("07.01  أشباه الموصلات / Semiconductors", out)
        self.assertNotEqual(self.cli("sci", "registry", "99.99")[0], 0)


class TestWhatWentWrongBefore(Plus):
    def test_a_letter_inside_a_word_is_not_a_word(self):
        self.assertEqual(discs("ما هو قانون أوم؟")[0], "06")    # not «أو»
        self.assertEqual(discs("كم عمرك؟"), [])                  # not «الكم»
        self.assertEqual(discs("please explain the main idea"), [])  # ai

    def test_a_word_of_two_fields_is_read_with_its_neighbour(self):
        self.assertEqual(discs("كيف تعمل الخلية الشمسية؟")[0], "07")
        self.assertNotIn("18", discs("كيف تعمل الخلية الشمسية؟"))

    def test_outside_the_registry_is_said(self):
        for t in ("قدرة الإنسان على التعلم", "أريد مطعماً جيداً في تبوك",
                  "Who won the football match yesterday?"):
            self.assertEqual(where(t)["parts"], [], t)
        self.assertEqual(where("أريد مطعماً جيداً في تبوك")["stage"], [])

    def test_a_project_is_framing_first(self):
        loc = where("أريد تصميم محطة شحن شمسية لسيارة كهربائية")
        self.assertEqual(loc["stage"], [1])
        self.assertEqual(loc["next"], [2, 3])
        self.assertEqual(loc["parts"][0]["id"], "06.07")
        self.assertIn("04", [p["discipline"] for p in loc["parts"]])

    def test_a_word_is_not_cut(self):
        loc = where("نحتاج وحدات قياس دقيقة للتجربة")
        self.assertEqual(loc["parts"][0]["id"], "24.01")


class TestStage(Plus):
    def test_the_form_of_the_request(self):
        for text, want in [
                ("ما الفرق بين التيار المتردد والمستمر؟", [2]),
                ("صمم نظام ري ذكي", [1]),
                ("حدد المتطلبات الوظيفية لتطبيق", [1]),
                ("اكتب خطة لاختبار البرنامج", [3]),
                ("ضع جدولاً زمنياً للمشروع", [3]),
                ("كيف أختبر تحمل الخادم؟", [2, 3]),
                ("Design a heat exchanger", [1]),
                ("Create a project schedule", [3]),
                ("Define the requirements of the app", [1, 2]),
                ("the project", [1]),           # a weak sign alone
                ("نص عادي", [])]:
            self.assertEqual(sci.stages_of(text), want, text)

    def test_the_same_request_the_same_place(self):
        a, b = where("اشرح انتقال الحرارة بالحمل"), \
            where("اشرح انتقال الحرارة بالحمل")
        a.pop("id"), b.pop("id")
        self.assertEqual(a, b)


class TestMeasured(Plus):
    """The labeled requests. The first set was used to tune the
    registry's words; the second was not (an estimate on new requests).
    The floors keep what was measured from going back."""

    def score(self, name):
        reg, _ = sci.load_registry()
        rows = json.loads((DATA / name).read_text(encoding="utf-8"))[
            "requests"]
        top1 = top3 = stage = 0
        t0 = time.perf_counter()
        for r in rows:
            loc = sci.locate(None, r["text"])
            got = [p["discipline"] for p in loc["parts"]]
            for p in loc["parts"]:
                self.assertIn(p["id"], reg["parts"])     # never made up
            if r["parts"]:
                top1 += bool(got) and got[0] in r["parts"]
                top3 += any(g in r["parts"] for g in got)
            else:
                top1 += not got
                top3 += not got
            stage += (loc["primary"] in r["stage"]) if r["stage"] else \
                loc["primary"] is None
        ms = (time.perf_counter() - t0) * 1000 / len(rows)
        n = len(rows)
        return top1 / n, top3 / n, stage / n, ms

    def test_the_tuned_set(self):
        top1, top3, stage, ms = self.score("sci_requests.json")
        self.assertGreaterEqual(top1, 0.95)
        self.assertGreaterEqual(top3, 0.98)
        self.assertGreaterEqual(stage, 0.98)
        self.assertLess(ms, 50)

    def test_the_unseen_set(self):
        top1, top3, stage, _ = self.score("sci_requests_unseen.json")
        self.assertGreaterEqual(top1, 0.70)
        self.assertGreaterEqual(stage, 0.95)


class TestStyle(Plus):
    def test_the_style_that_fits_the_stage(self):
        self.assertEqual(sci.stage_style(where("ما هو قانون أوم؟")),
                         "lesson")
        t = "ابحث عن أوراق في إلكترونيات القدرة"
        self.assertEqual(sci.stage_style(where(t), t), "research")
        self.assertEqual(sci.stage_style(where("صمم نظام ري ذكي")),
                         "structured")
        self.assertEqual(sci.stage_style(
            where("اكتب خطة لاختبار البرنامج")), "steps")
        self.assertIsNone(sci.stage_style(where("كم عمرك؟")))  # outside

    def test_the_persons_choice_comes_first(self):
        m = "ما هو قانون أوم؟ على شكل ملاحظة"
        self.assertEqual(S.pick_style_by(self.root, m, None, "lesson"),
                         ("note", "person"))
        self.assertEqual(S.pick_style_by(self.root, "x", "table", "lesson"),
                         ("table", "person"))
        self.assertEqual(S.pick_style_by(self.root, "x", None, "lesson"),
                         ("lesson", "stage"))
        self.cli("styles", "default", "brief")
        self.assertEqual(S.pick_style_by(self.root, "x", None, "lesson"),
                         ("brief", "project"))


LESSON = json.dumps({"answer": {
    "idea": "قانون أوم: الجهد يساوي التيار في المقاومة.",
    "explanation": "V = I R"}}, ensure_ascii=False)


class TestInTheAssistant(Plus):
    def bot(self, replies, **kw):
        self.prompts = []

        def ask(p):
            self.prompts.append(p)
            return replies.pop(0)
        return A.Assistant(self.root, self.runner, backend="fake", ask=ask,
                           **kw)

    def test_the_place_the_style_the_record(self):
        bot = self.bot([LESSON])
        out = bot.ask("ما هو قانون أوم؟")
        self.assertTrue(out.startswith("المحل: المرحلة 2"), out)
        self.assertIn("06.01 الدوائر الكهربائية", out)
        self.assertIn("القالب: شرح تعليمي (حسب المرحلة)", out)
        self.assertIn("V = I R", out)
        self.assertIn("Where Tawjih placed this request", self.prompts[0])
        entry = bot.record["messages"][0]
        self.assertEqual(entry["style"], "lesson")
        self.assertEqual(entry["location"]["parts"][0]["id"], "06.01")
        rec = sci.records(self.root)[-1]
        self.assertEqual(rec["id"], entry["location"]["id"])
        self.assertEqual(rec["style"], "lesson")

    def test_outside_the_registry_no_line(self):
        bot = self.bot(['{"answer": "hello"}'])
        out = bot.ask("كم عمرك؟")
        self.assertFalse(out.startswith("المحل"))
        self.assertNotIn("Where Tawjih placed", self.prompts[0])

    def test_a_command_that_names_a_word_is_not_placed(self):
        # "benchmark" is a word of 16.15, but this is a command, no stage
        t = ("Add a task to edit chapter one, propose a clearer opening for "
             "file 1, and remember that the benchmark ran here.")
        self.assertTrue(where(t)["parts"])
        self.assertFalse(sci.inside(where(t)))
        bot = self.bot(['{"answer": "done"}'])
        out = bot.ask(t)
        self.assertNotIn("Where Tawjih placed", self.prompts[0])
        self.assertNotIn('"elements"', self.prompts[0])
        self.assertFalse(out.startswith("Where"))

    def test_it_can_be_turned_off(self):
        (self.root / "tawjih.assist.json").write_text(
            json.dumps({"sci": {"off": True}}), encoding="utf-8")
        bot = self.bot(['{"answer": "x"}'])
        bot.ask("ما هو قانون أوم؟")
        self.assertIsNone(bot.record["messages"][0]["location"])
        self.assertEqual(sci.records(self.root), [])

    def test_saved_with_its_place_and_found_by_part(self):
        bot = self.bot([LESSON])
        bot.keep = True
        bot.ask("ما هو قانون أوم؟")
        nid = bot.record["messages"][0]["saved"]
        head = json.loads((self.root / "saved" / nid / "head.json")
                          .read_text(encoding="utf-8"))
        self.assertEqual(head["location"]["parts"][0]["id"], "06.01")
        out = self.cli("sci", "parts", "06")[1]
        self.assertIn("[saved %s]" % nid, out)
        self.assertEqual(out.count("ما هو قانون أوم"), 1)  # not twice
        self.assertIn("nothing placed", self.cli("sci", "parts", "07")[1])
        self.assertIn(nid, self.cli("sci", "parts", "07", "--linked")[1])

    def test_keep_later_in_a_chat(self):
        bot = self.bot([LESSON])
        bot.ask("ما هو قانون أوم؟")
        nid = bot.keep_last()
        self.assertEqual(sci.records(self.root)[-1]["saved"], nid)

    def test_secrets_are_not_kept(self):
        with mock.patch.dict(os.environ, {"MY_API_TOKEN": "abcd1234efgh"}):
            bot = self.bot([LESSON])
            bot.ask("ما هو قانون أوم؟ abcd1234efgh")
        self.assertNotIn("abcd1234efgh", (self.root / "sci" /
                                          "requests.jsonl").read_text(
                                              encoding="utf-8"))

    def test_the_assistant_cannot_reach_it(self):
        code, out = self.tool("sci", "locate", "x")
        self.assertEqual(code, 2)                      # not in ALLOW
        code, out = self.tool("sci", "fix", "r-000000", "--part", "01")
        self.assertEqual(code, 2)


class TestOfPart(Plus):
    def test_linked_is_one_step_whatever_the_order_of_links(self):
        reg = {"parts": {"01": {}, "02": {}, "03": {}},
               "links": [{"from": "02", "to": "03", "type": "requires"},
                         {"from": "01", "to": "02", "type": "requires"}]}
        for i, pid in enumerate(("01", "02", "03")):
            sci.record(self.root, {"id": "r-00000%d" % i, "stage": [2],
                                   "primary": 2, "parts": [
                                       {"id": pid, "discipline": pid}]},
                       "x")
        got = {r["id"] for r in sci.of_part(self.root, "01", True, reg)}
        self.assertEqual(got, {"r-000000", "r-000001"})   # not 03
        reg["links"].reverse()
        got = {r["id"] for r in sci.of_part(self.root, "01", True, reg)}
        self.assertEqual(got, {"r-000000", "r-000001"})


class TestCorrections(Plus):
    def placed(self, text="كيف يعمل المحول في الشبكة؟"):
        replies = ['{"answer": {"idea": "x"}}']
        bot = A.Assistant(self.root, self.runner, backend="fake",
                          ask=lambda p: replies.pop(0))
        bot.ask(text)
        return bot.record["messages"][0]["location"]["id"]

    def test_fix_and_it_counts_for_requests_like_it(self):
        rid = self.placed()
        code, out, _ = self.cli("sci", "fix", rid, "--part", "06.06",
                                "--stage", "2")
        self.assertEqual(code, 0)
        self.assertIn("06.06", out)
        rec = sci.records(self.root)[-1]
        self.assertTrue(rec["confirmed"])
        self.assertEqual(rec["parts"][0]["by"], "person")
        again = sci.locate(self.root, "كيف يعمل المحول في الشبكة؟")
        self.assertEqual([p["id"] for p in again["parts"]], ["06.06"])
        self.assertEqual(again["stage_by"], "person")
        other = sci.locate(self.root, "ما هو قانون أوم؟")
        self.assertEqual(other["parts"][0]["by"], "words")

    def test_fix_refuses_what_is_not_there(self):
        rid = self.placed()
        self.assertNotEqual(self.cli("sci", "fix", rid, "--part",
                                     "99.99")[0], 0)
        self.assertNotEqual(self.cli("sci", "fix", rid, "--stage",
                                     "4")[0], 0)
        self.assertNotEqual(self.cli("sci", "fix", "r-nothere", "--stage",
                                     "2")[0], 0)
        self.assertNotEqual(self.cli("sci", "fix", rid)[0], 0)


class TestLocateCli(Plus):
    def test_line_and_json(self):
        out = self.cli("sci", "locate", "What is Ohm's law?")[1]
        self.assertIn("Where: stage 2", out)
        self.assertIn("06.01 Electric Circuits", out)
        out = self.cli("sci", "locate", "--json", "اشرح التكامل بالتجزئة")[1]
        loc = json.loads(out)
        self.assertEqual(loc["parts"][0]["id"], "01.03.03")   # sub-branch
        self.assertEqual(loc["style_for_stage"], "lesson")
        self.assertEqual(sci.records(self.root), [])   # locate keeps nothing


class TestElements(Plus):
    RAW = [{"id": "a", "text": "قدرة شحن 7 kW", "kind": "متطلب",
            "need": "ضروري", "part": "06.07", "requires": ["b"]},
           {"id": "b", "text": "قانون أوم", "kind": "fundamental",
            "need": "mandatory", "part": "06.01", "evidence": "proven"},
           {"id": "c", "text": "بطارية تخزين", "kind": "clause",
            "alternative_to": "a"},
           {"id": "d", "text": "ربط بالشبكة", "kind": "clause",
            "need": "alternative"},
           {"id": "x", "text": "شيء", "kind": "idea", "part": "99.01",
            "requires": ["zz"]},
           {"id": "y", "text": "قانون أوم", "kind": "concept"}]

    def test_checked_not_trusted(self):
        els, notes = sci.check_elements(self.RAW)
        self.assertEqual([e["id"] for e in els], ["E1", "E2", "E3", "E4",
                                                  "E5"])   # a twin dropped
        self.assertEqual(els[0]["kind"], "requirement")    # Arabic label
        self.assertEqual(els[0]["requires"], ["E2"])        # renumbered
        self.assertEqual(els[2]["need"], "alternative")
        self.assertEqual(els[2]["alternative_to"], "E1")
        self.assertTrue(all(e["evidence"] == "unverified" for e in els))
        self.assertIsNone(els[4]["kind"])
        self.assertIsNone(els[4]["part"])
        text = " ".join(notes)
        for want in ("E4: an alternative, but to what", "the kind 'idea'",
                     "no part 99.01", "requires zz"):
            self.assertIn(want, text)

    def test_at_most_twelve(self):
        els, notes = sci.check_elements(
            [{"text": "e%d" % i, "kind": "concept"} for i in range(20)])
        self.assertEqual(len(els), 12)
        self.assertIn("the first 12 kept", notes[0])
        self.assertEqual(sci.check_elements("not a list")[1],
                         ["elements: not a list"])

    def test_what_the_stage_needs(self):
        loc = where("أريد تصميم محطة شحن شمسية لسيارة كهربائية")
        els, _ = sci.check_elements(self.RAW)
        self.assertEqual(sci.missing(els, loc), [])
        only = [e for e in els if e["kind"] != "requirement"]
        self.assertEqual(sci.missing(only, loc)[0][0], "متطلبات ضرورية")
        self.assertEqual(sci.missing([], where("ما هو قانون أوم؟"))[0][1],
                         "concepts and fundamentals")
        self.assertEqual(sci.missing([], where("كم عمرك؟")), [])


PLAN = json.dumps({"answer": {
    "summary": "محطة شحن شمسية.", "details": ["ألواح ومحول وشاحن"],
    "elements": TestElements.RAW[:4]}}, ensure_ascii=False)


class TestElementsInTheAssistant(Plus):
    bot = TestInTheAssistant.bot

    def test_the_table_after_the_answer(self):
        bot = self.bot([PLAN])
        out = bot.ask("أريد تصميم محطة شحن شمسية لسيارة كهربائية")
        self.assertIn("elements", bot.schema["properties"]["answer"][
            "properties"])
        self.assertIn('"elements"', self.prompts[0])
        self.assertIn("عناصر الطلب", out)
        self.assertIn("قدرة شحن 7 kW", out)
        self.assertIn("غير موثق", out)
        self.assertNotIn("لم يُغطَّ", out)
        rec = sci.records(self.root)[-1]
        self.assertEqual(len(rec["elements"]), 4)
        self.assertEqual(rec["missing"], [])
        self.assertNotIn("elements", bot.record["messages"][0]["parts"])

    def test_brief_says_only_what_is_missing(self):
        bot = self.bot([json.dumps({"answer": {"answer": "نعم"}})])
        out = bot.ask("أريد تصميم محطة شحن شمسية باختصار")
        self.assertNotIn("عناصر الطلب", out)
        self.assertIn("لم يُغطَّ: متطلبات ضرورية", out)

    def test_outside_no_elements_asked(self):
        bot = self.bot(['{"answer": "hello"}'])
        bot.ask("كم عمرك؟")
        self.assertNotIn("elements", bot.schema["properties"]["answer"][
            "properties"])

    def test_saved_with_its_elements(self):
        bot = self.bot([PLAN])
        bot.keep = True
        bot.ask("أريد تصميم محطة شحن شمسية لسيارة كهربائية")
        nid = bot.record["messages"][0]["saved"]
        self.assertIn("عناصر الطلب", self.cli("saved", "show", nid)[1])
        obj = json.loads(self.cli("saved", "show", nid, "--format",
                                  "json")[1].split("\n", 2)[2])
        self.assertEqual(obj["elements"][0]["id"], "E1")
        md = (self.root / "saved" / nid / "answer.md").read_text(
            encoding="utf-8")
        self.assertIn("| E1 | قدرة شحن 7 kW", md)


class TestEachLanguageApart(unittest.TestCase):
    """Arabic text is Arabic and English text English: every part's
    Arabic name has Arabic letters (an acronym may stay beside them), no
    English name has any, and the line above an answer joins with the
    comma of its own language."""

    def test_the_registry_names(self):
        reg = sci.load_registry()[0]
        ar = re.compile("[\u0600-\u06FF]")
        for pid, p in reg["parts"].items():
            self.assertTrue(ar.search(p["ar"]), (pid, p["ar"]))
            self.assertFalse(ar.search(p["en"]), (pid, p["en"]))

    def test_the_line_above_an_answer(self):
        reg = sci.load_registry()[0]
        for text, arabic in (
                ("ما العلاقة بين الموثوقية وتحليل شجرة الأعطال وإدارة "
                 "المخاطر؟", True),
                ("How much KV cache memory does a model need with 32 "
                 "layers and FP16?", False)):
            loc = sci.locate(None, text, reg)
            self.assertGreater(len(loc["parts"]), 1)
            line = sci.line(loc, arabic=arabic)
            self.assertEqual("،" in line, arabic, line)
            if not arabic:
                self.assertFalse(re.search("[\u0600-\u06FF]", line), line)


class TestSubBranches(Plus):
    """A third level: sub-branches (NN.NN.NN) under a branch, and the rules
    a person gave for them (sci_rules.json), shown, never trusted."""

    def test_the_registry_holds_them(self):
        reg, _ = sci.load_registry()
        subs = [p for p in reg["parts"] if p.count(".") == 2]
        self.assertGreaterEqual(len(subs), 10)
        self.assertEqual(reg["parts"]["01.01.02"]["en"], "Linear Algebra")
        self.assertEqual(reg["parts"]["01.01.02"]["parent"], "01.01")
        self.assertEqual(sci.check_registry(reg), [])
        self.assertEqual(sci.check_rules(reg), [])
        bad = dict(reg, parts=dict(reg["parts"], **{"01.01.99": {
            "ar": "س", "en": "x", "parent": "01"}}))
        self.assertIn("01.01.99: its parent is 01.01",
                      sci.check_registry(bad))

    def test_a_request_finds_its_sub_branch(self):
        for text, want in (("اشرح قاعدة السلسلة في الاشتقاق", "01.03.02"),
                           ("كيف أطبق قاعدة كرامر لحل نظام معادلات",
                            "01.01.02"),
                           ("ما هي بديهيات الزمرة", "01.01.03"),
                           ("ما نظرية فيثاغورس؟", "01.02.01"),
                           ("What is L'Hôpital's rule", "01.03.01")):
            self.assertEqual(where(text)["parts"][0]["id"], want, text)
        # elsewhere, as before
        self.assertEqual(where("ما قانون أوم؟")["parts"][0]["id"], "06.01")

    def test_a_branch_gathers_its_sub_branches(self):
        sci.record(self.root, {"id": "r-0000b1", "stage": [2], "primary": 2,
                               "parts": [{"id": "01.03.02",
                                          "discipline": "01"}]}, "x")
        self.assertEqual([r["id"] for r in sci.of_part(self.root, "01.03")],
                         ["r-0000b1"])
        self.assertEqual(sci.of_part(self.root, "01.02"), [])
        reg, _ = sci.load_registry()
        self.assertEqual(sci.name_of("01.03.02", reg, False),
                         "Differential Calculus (Calculus, Mathematics)")

    def test_rules(self):
        code, out, _ = self.cli("sci", "rules", "01.01.02")
        self.assertEqual(code, 0)
        self.assertIn("cramers_rule", out)
        self.assertIn("det(A) != 0", out)
        self.assertIn("unverified", out)
        code, out, _ = self.cli("sci", "rules", "01.01", "--json")
        got = json.loads(out)
        self.assertEqual({r["part"] for r in got},
                         {"01.01.01", "01.01.02", "01.01.03"})
        self.assertEqual({r["evidence"] for r in got}, {"unverified"})
        self.assertNotEqual(self.cli("sci", "rules", "99.99")[0], 0)
        out = self.cli("sci", "registry", "01.01")[1]
        self.assertIn("01.01.02  الجبر الخطي / Linear Algebra  (8 rules)",
                      out)

    def test_rules_stay_unverified_and_unique(self):
        reg, _ = sci.load_registry()
        rules = {"rules": {"01.01.01": [
            {"id": "a", "ar": "س", "formula": "x", "evidence": "proven"},
            {"id": "a", "ar": "ص", "formula": "y"}],
            "99.01.01": [{"id": "b", "ar": "ع", "formula": ""}]}}
        probs = sci.check_rules(reg, rules)
        for want in ("stays unverified", "rule a is in", "not a part",
                     "no formula"):
            self.assertTrue(any(want in p for p in probs), want)


class TestMathRefs(Plus):
    """A rule names the mathematics it uses; the reverse is found."""

    def test_physics_names_its_mathematics(self):
        reg = sci.load_registry()[0]
        self.assertEqual(sci.check_rules(reg), [])
        idx = sci.rule_index()
        self.assertEqual(idx["em_lorentz_force"][0], "02.03")
        self.assertEqual(idx["vec_cross_product"][0], "01.01.02")
        users = {r["id"] for _, r in sci.used_by("vec_cross_product")}
        self.assertLessEqual({"dyn_torque_rotational", "em_lorentz_force"},
                             users)
        # several disciplines name one rule: Ohm's from 02.03
        self.assertLessEqual({"echem_nernst", "ee_thevenin_norton",
                              "elx_ipc2221_trace_width"},
                             {r["id"] for _, r in
                              sci.used_by("em_ohm_kirchhoff")})

    def test_the_rules_cli_shows_both_ways(self):
        out = self.cli("sci", "rules", "02.03")[1]
        self.assertIn("uses vec_cross_product (01.01.02", out)
        out = self.cli("sci", "rules", "01.01.02")[1]
        self.assertIn("used in em_lorentz_force (02.03", out)


class TestGraphAudit(Plus):
    """sci.graph_audit: the rules' links, read for a person."""

    def test_links_orphans_and_names_that_are_not_rules(self):
        rules = {"rules": {"01.01": [
            {"id": "econ_break_even", "related_refs": ["b"]},
            {"id": "b"}, {"id": "alone", "see_also": ["econ_breakeven",
                                                      "zzz"]}]}}
        g = sci.graph_audit(rules)
        self.assertEqual((g["rules"], g["links"]), (3, 1))
        self.assertEqual(g["orphans"], ["alone"])
        self.assertEqual(g["dangling"]["econ_breakeven"],
                         {"named_by": ["alone"],
                          "nearest": "econ_break_even"})
        self.assertIsNone(g["dangling"]["zzz"]["nearest"])

    def test_in_the_check_without_failing_it(self):
        code, out, err = self.cli("sci", "registry", "--check")
        self.assertEqual(code, 0, err)
        self.assertIn("graph: ", out)
        self.assertIn("; sound", out)
        code, out, err = self.cli("sci", "registry", "--check", "--json")
        self.assertEqual(code, 0, err)
        d = json.loads(out)
        self.assertEqual(d["problems"], [])
        self.assertGreater(d["graph"]["links"], 0)


class TestAudit(Plus):
    """sci.audit (tawjih calc audit): each discipline read for what is missing."""

    def test_every_branch_has_a_rule_or_a_shared_one(self):
        from tawjihlib.calc import computes
        rep = sci.audit(computes=computes)
        self.assertEqual(len(rep), 56)
        self.assertEqual(sum(len(v["empty"]) for v in rep.values()), 0)
        self.assertIn("36.05", rep["36"]["empty_shared"])
        self.assertGreater(rep["40"]["drafted"], 0)
        code, out, err = self.cli("calc", "audit", "38")
        self.assertEqual(code, 0, err)
        self.assertIn("38 ", out)
        self.assertIn("rule in a shared part: 38.04", out)

    def test_a_branch_finds_its_rule_in_a_shared_part(self):
        reg, _ = sci.load_registry()
        self.assertIn("35.08.01", sci.shared("36.05", reg))
        code, out, err = self.cli("sci", "rules", "36.05")
        self.assertEqual(code, 0, err)
        self.assertIn("qual_fmea_rpn", out)

    def test_mathematics_a_formula_uses_and_does_not_name(self):
        rules = {"rules": {
            "01.01.01": [{"id": "log_definition"}],
            "02.01": [{"id": "a", "formula": "y = log10(x)"},
                      {"id": "b", "formula": "y = log10(x)",
                       "math_refs": ["log_definition"]},
                      {"id": "c", "formula": "logistic growth N"}]}}
        self.assertEqual(sci.math_suggestions(rules),
                         {"a": ["log_definition"]})

    def test_drafted_rules_say_who_wrote_them(self):
        idx = sci.rule_index()
        self.assertIn("drafted by Claude", idx["econ_irr"][1]["source"])
        self.assertEqual(idx["econ_irr"][1]["evidence"], "unverified")
        self.assertIn("num_bisection", idx["econ_irr"][1]["math_refs"])
        self.assertNotIn("source", idx["econ_npv_roi"][1])


class TestImportDomain(Plus):
    """scripts/import_domain.py: a person's domain spec read as data."""

    SPEC = '''X_SPEC = {
    "ar": "الجبر", "en": "Algebra",
    "keywords": {"قيم ذاتية", "حقول", "groups", "eigenvalues", "Product Rule"},
    "subdomains": {
        "one": {"ar": "فرع تجريبي", "en": "Trial Part", "rules": [
            {"id": "t_rule", "name_ar": "قاعدة تجريبية خاصة",
             "name_en": "Product Rule", "formula": "a*b",
             "conditions": ["a > 0"], "uses": ["x"]}]}}}
'''

    def run_import(self, *extra):
        into = [] if "--into" in extra else ["--into", "01.01"]
        import shutil
        import subprocess
        import sys
        reg = Path(self.dir) / "reg.json"
        if not reg.exists():
            shutil.copy(sci.REGISTRY, reg)
        rules = Path(self.dir) / "rules.json"
        spec = Path(self.dir) / "spec.py"
        spec.write_text(self.SPEC, encoding="utf-8")
        script = Path(__file__).resolve().parents[2] / "scripts" / \
            "import_domain.py"
        r = subprocess.run([sys.executable, "-I", str(script), str(spec)] +
                           into + ["--registry", str(reg),
                                   "--rules", str(rules)] + list(extra),
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout, reg, rules

    PLACE = '''Y_RULES_V2 = {
    "y_one": {"rule_id": "y_one", "subtopic_ar": "بند تجريبي أول",
              "subtopic_en": "First Trial Item", "title_ar": "عنوان أول",
              "title_en": "First Title", "formula": "z = a + b",
              "conditions_ar": ["شرط"], "conditions_en": ["a condition"],
              "cross_refs": {"y": ["y_two", "y_elsewhere"]},
              "keywords": ["بند تجريبي فريد"]},
    "y_two": {"rule_id": "y_two", "subtopic_ar": "بند تجريبي ثان",
              "subtopic_en": "Second Trial Item", "formula": "w = 2 * a"}}
'''

    def test_links_only(self):
        import subprocess
        import sys
        rules = Path(self.dir) / "rules.json"
        rules.write_text(json.dumps({"rules": {"01.01": [
            {"id": "econ_break_even"}, {"id": "y", "see_also": [
                "econ_breakeven", "nowhere"]}]}}), encoding="utf-8")
        script = Path(__file__).resolve().parents[2] / "scripts" / \
            "import_domain.py"
        r = subprocess.run([sys.executable, "-I", str(script), "--links",
                            "--rules", str(rules)], capture_output=True,
                           text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        y = json.loads(rules.read_text(encoding="utf-8"))["rules"][
            "01.01"][1]
        # another name for a rule here (calc.ALIASES) becomes a link
        self.assertEqual(y["related_refs"], ["econ_break_even"])
        self.assertEqual(y["see_also"], ["nowhere"])

    def test_a_new_discipline_of_rules_keyed_by_id(self):
        self.SPEC = self.PLACE
        out, reg, rules = self.run_import(
            "--into", "99", "--create", "تخصص تجريبي|Trial Discipline|S2")
        r = json.loads(reg.read_text(encoding="utf-8"))
        self.assertEqual(r["parts"]["99"]["en"], "Trial Discipline")
        self.assertEqual(r["parts"]["99.01"]["ar"], "بند تجريبي أول")
        self.assertEqual(r["parts"]["99.02"]["en"], "Second Trial Item")
        got = json.loads(rules.read_text(encoding="utf-8"))["rules"]
        one = got["99.01"][0]
        # each language in its own field; a rule here is checked, the
        # other kept as see_also
        self.assertEqual(one["conditions_en"], ["a condition"])
        self.assertEqual(one["related_refs"], ["y_two"])
        self.assertEqual(one["see_also"], ["y_elsewhere"])
        self.assertEqual(sci.check_registry(r), [])

    def test_words_numbers_and_rules(self):
        out, reg, rules = self.run_import()
        r = json.loads(reg.read_text(encoding="utf-8"))
        new = [p for p in r["parts"] if p.startswith("01.01.")
               and r["parts"][p]["ar"] == "فرع تجريبي"]
        self.assertEqual(len(new), 1)
        pid = new[0]
        self.assertIn("حقول (names more than one thing)", out)
        self.assertIn("groups (names more than one thing)", out)
        self.assertIn("قيم ذاتية", r["parts"]["01.01"]["keywords"])
        # a rule's name points to its sub-branch, not to the branch
        self.assertIn("قاعدة تجريبية خاصة", r["parts"][pid]["keywords"])
        self.assertNotIn("Product Rule", r["parts"]["01.01"]["keywords"])
        got = json.loads(rules.read_text(encoding="utf-8"))["rules"][pid]
        self.assertEqual(got[0]["evidence"], "unverified")
        self.assertEqual(sci.check_registry(r), [])
        # again: the same number, nothing doubled
        self.run_import()
        r2 = json.loads(reg.read_text(encoding="utf-8"))
        self.assertEqual([p for p in r2["parts"]
                          if r2["parts"][p]["ar"] == "فرع تجريبي"], [pid])
        self.assertEqual(r2["parts"]["01.01"]["keywords"].count("قيم ذاتية"),
                         1)

    def test_several_domains_go_to_their_branches(self):
        """A file of domains with rules on each (as the physics spec):
        each to the branch of its name, rules on the branch itself."""
        self.SPEC = '''P = {
    "a": {"ar": "البصريات", "en": "Optics", "keywords": {"مرايا"},
          "rules": [{"id": "t_snell", "name_ar": "قانون تجريبي للانكسار",
                     "name_en": "Trial Snell", "formula": "n1 = n2",
                     "math_refs": ["vec_norm"], "math_used": ["متجهات"]}]},
    "b": {"ar": "فيزياء المواد (الحالة الصلبة)", "en": "Materials",
          "rules": [{"id": "t_hooke", "name_ar": "قاعدة هوك التجريبية",
                     "formula": "s = E e"}]}}
def f():
    return 1
'''
        out, reg, rules = self.run_import("--into", "02")
        r = json.loads(reg.read_text(encoding="utf-8"))
        got = json.loads(rules.read_text(encoding="utf-8"))
        self.assertEqual(got["rules"]["02.05"][0]["math_refs"], ["vec_norm"])
        self.assertEqual(got["rules"]["02.08"][0]["id"], "t_hooke")
        self.assertIn("مرايا", r["parts"]["02.05"]["keywords"])
        self.assertFalse([p for p in r["parts"] if p.startswith("02.05.")])
        # vec_norm is not in this rules file, so the reference is named
        self.assertIn("02.05 t_snell: uses vec_norm, which is no rule here",
                      sci.check_rules(r, got))
        self.SPEC = 'P = {"a": {"ar": "لا شيء", "en": "Nothing", "rules": []}}'
        import subprocess
        import sys
        script = Path(__file__).resolve().parents[2] / "scripts" / \
            "import_domain.py"
        (Path(self.dir) / "spec.py").write_text(self.SPEC, encoding="utf-8")
        bad = subprocess.run([sys.executable, "-I", str(script),
                              str(Path(self.dir) / "spec.py"), "--into", "02",
                              "--registry", str(reg), "--rules", str(rules)],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("no single branch of 02", bad.stderr)

    def test_a_spec_is_read_not_run(self):
        self.SPEC = "import os\nos.system('echo ran > ran.txt')\nX = 1\n"
        import subprocess
        import sys
        spec = Path(self.dir) / "spec.py"
        spec.write_text(self.SPEC, encoding="utf-8")
        script = Path(__file__).resolve().parents[2] / "scripts" / \
            "import_domain.py"
        r = subprocess.run([sys.executable, "-I", str(script), str(spec),
                            "--into", "01.01", "--dry-run"],
                           capture_output=True, text=True, cwd=self.dir)
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((Path(self.dir) / "ran.txt").exists())
