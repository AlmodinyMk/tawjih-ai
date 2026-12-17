"""The control and development layer (track): independent of the stages,
it works on a placed request and its elements. Only a person changes it;
its report is written from the records, never by the model."""

import json
import os
from unittest import mock

from test_plus import Plus

from tawjihlib import assistant as A
from tawjihlib import sci
from tawjihlib import track as T

PLAN = json.dumps({"answer": {
    "summary": "محطة شحن شمسية.",
    "elements": [
        {"id": "a", "text": "قدرة شحن 7 kW", "kind": "requirement",
         "need": "mandatory", "stage": 1, "part": "06.07"},
        {"id": "b", "text": "قانون أوم", "kind": "fundamental",
         "need": "mandatory", "stage": 2, "part": "06.01"},
        {"id": "c", "text": "ربط بالشبكة", "kind": "clause",
         "need": "mandatory", "stage": 3},
        {"id": "d", "text": "بطارية تخزين", "kind": "clause",
         "need": "alternative", "alternative_to": "c", "stage": 3}]}},
    ensure_ascii=False)
REQ = "أريد تصميم محطة شحن شمسية لسيارة كهربائية"


class Track(Plus):
    def setUp(self):
        super().setUp()
        self.prompts = []
        replies = [PLAN]

        def ask(p):
            self.prompts.append(p)
            return replies.pop(0)
        bot = A.Assistant(self.root, self.runner, backend="fake", ask=ask)
        bot.ask(REQ)
        self.rid = bot.record["messages"][0]["location"]["id"]

    def t(self):
        return T.load(self.root, self.rid)

    def track(self, *args):
        return self.cli("track", self.rid, *args)


class TestRecord(Track):
    def test_made_from_the_placed_request(self):
        t = self.t()
        self.assertEqual(list(t["elements"]), ["E1", "E2", "E3", "E4"])
        self.assertTrue(all(e["status"] == "planned"
                            for e in t["elements"].values()))
        self.assertIsNone(T.load(self.root, "r-000000"))
        self.assertNotEqual(self.cli("track", "r-000000")[0], 0)

    def test_the_report_says_what_is_not_measured(self):
        code, out, _ = self.track()
        self.assertEqual(code, 0)
        self.assertIn("تقرير المتابعة", out)
        self.assertIn("لم يُقَس شيء بعد", out)
        self.assertIn("الضروري المنجز: 0 من 3", out)
        self.assertIn("لا نقاط تحكم", out)


class TestStatusAndGates(Track):
    def test_status(self):
        self.track("--status", "E1=done", "E2=جاري")
        t = self.t()
        self.assertEqual(t["elements"]["E1"]["status"], "done")
        self.assertEqual(t["elements"]["E2"]["status"], "active")
        self.assertEqual(t["elements"]["E1"]["history"][0]["status"],
                         "planned")
        self.assertNotEqual(self.track("--status", "E1=finished")[0], 0)
        self.assertNotEqual(self.track("--status", "E9=done")[0], 0)

    def test_a_gate_holds_the_later_stages(self):
        self.track("--gate", "مراجعة التصميم", "--criterion",
                   "المتطلبات معتمدة", "--stage", "1")
        code, _, err = self.track("--status", "E3=active")   # stage 3
        self.assertNotEqual(code, 0)
        self.assertIn("G1", err)
        self.assertEqual(self.track("--status", "E1=done")[0], 0)  # stage 1
        self.track("--gate", "G1", "--result", "pass")
        self.assertEqual(self.track("--status", "E3=active")[0], 0)
        self.assertNotEqual(self.track("--gate", "x")[0], 0)  # no criterion

    def test_a_gate_passed_in_the_same_call_frees_the_status(self):
        self.track("--gate", "مراجعة", "--criterion", "c", "--stage", "1")
        code, _, err = self.track("--gate", "G1", "--result", "pass",
                                  "--status", "E3=active")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.t()["elements"]["E3"]["status"], "active")

    def test_a_failed_gate_proposes_rework(self):
        self.track("--gate", "مراجعة", "--criterion", "c", "--result",
                   "fail")
        props = T.proposals(self.t())
        self.assertTrue(any("أعد العمل على المرحلة 1" in p["what"]
                            for p in props.values()))


class TestIndicators(Track):
    def test_deviation_by_tawjih(self):
        self.track("--indicator", "زمن الشحن", "--target", "4", "--unit",
                   "h")
        out = self.track("--indicator", "زمن الشحن", "--actual", "5")[1]
        self.assertIn("+25%", out)
        ind = self.t()["indicators"][0]
        self.assertEqual(ind["id"], "I1")
        self.assertEqual(len(ind["history"]), 1)
        self.assertTrue(any("راجع زمن الشحن" in p["what"]
                            for p in T.proposals(self.t()).values()))
        self.assertNotEqual(self.track("--indicator", "new")[0], 0)

    def test_not_a_number_is_no_deviation(self):
        self.assertIsNone(T.deviation({"target": "high", "actual": "1"}))
        self.assertIsNone(T.deviation({"target": "0", "actual": "1"}))


class TestChanges(Track):
    def test_approved_gives_a_new_version(self):
        self.track("--change", "E1", "--what", "قدرة شحن 11 kW", "--why",
                   "سيارات أكبر")
        e = self.t()["elements"]["E1"]
        self.assertEqual(e["text"], "قدرة شحن 7 kW")     # not yet
        self.track("--decide", "C1", "approve")
        e = self.t()["elements"]["E1"]
        self.assertEqual((e["text"], e["version"]), ("قدرة شحن 11 kW", 2))
        self.assertEqual(e["history"][-1]["text"], "قدرة شحن 7 kW")
        self.assertNotEqual(self.track("--decide", "C1", "reject")[0], 0)

    def test_rejected_changes_nothing(self):
        self.track("--change", "E2", "--what", "x", "--why", "y")
        self.track("--decide", "C1", "reject")
        self.assertEqual(self.t()["elements"]["E2"]["version"], 1)
        self.assertNotEqual(self.track("--change", "E2")[0], 0)  # no why


class TestDevelopment(Track):
    def test_blocked_turns_to_its_alternative(self):
        self.track("--status", "E3=blocked")
        props = T.proposals(self.t())
        did, p = next((k, v) for k, v in props.items()
                      if v["source"] == "blocked:E3")
        self.assertIn("فعّل البديل E4", p["what"])
        self.track("--improve", "accept", did)
        t = self.t()
        new = t["improvements"][did]["request"]
        rec = next(r for r in sci.records(self.root) if r["id"] == new)
        self.assertEqual(rec["parent"], self.rid)
        self.assertNotIn(did, [k for k in T.proposals(t)
                               if k not in t["improvements"]])
        self.assertNotEqual(self.track("--improve", "accept", did)[0], 0)
        self.assertNotEqual(self.track("--improve", "accept", "D0000")[0], 0)


class TestOnlyAPerson(Track):
    def test_the_assistant_cannot_change_it(self):
        with mock.patch.dict(os.environ, {"TAWJIH_ASSISTANT": "builtin"}):
            code, _, err = self.track("--status", "E1=done")
        self.assertNotEqual(code, 0)
        self.assertIn("person", err)
        code, _ = self.tool("track", self.rid)
        self.assertEqual(code, 2)                   # not in ALLOW

    def test_the_assistant_reads_the_report(self):
        self.track("--indicator", "زمن الشحن", "--target", "4",
                   "--actual", "6", "--unit", "h")
        prompts = []
        replies = ['{"answer": {"summary": "الانحراف كبير."}}']

        def ask(p):
            prompts.append(p)
            return replies.pop(0)
        bot = A.Assistant(self.root, self.runner, backend="fake", ask=ask)
        out = bot.ask("ما حالة %s؟" % self.rid)
        self.assertIn("تقرير المتابعة — %s" % self.rid, out)
        self.assertIn("+50%", out)
        self.assertIn("الانحراف كبير.", out)
        self.assertIn("do not change their numbers", prompts[0])
        self.assertTrue(bot.record["messages"][0]["control"])

    def test_the_ids_latin_letters_do_not_decide_the_language(self):
        # «ما حالة» has fewer letters than r-abcdef: still Arabic
        self.assertIn("تقرير المتابعة", T.reports_for(
            self.root, "ما حالة %s؟" % self.rid)[0])
        self.assertIn("Control report", T.reports_for(
            self.root, "what is the state of %s?" % self.rid)[0])


class TestReport(Track):
    def test_english_md_json(self):
        out = self.track("--lang", "en", "--format", "md")[1]
        self.assertIn("# Control report", out)
        self.assertIn("| E1 | قدرة شحن 7 kW", out)
        obj = json.loads(self.track("--json")[1])
        self.assertEqual(obj["rid"], self.rid)
        self.assertIn("proposals", obj)
