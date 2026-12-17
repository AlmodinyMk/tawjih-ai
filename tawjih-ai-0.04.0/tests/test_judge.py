"""The measured judge: verdicts unverified, the judge measured against the
person's labels (agreement, kappa), position swapped, length and its own
answers watched, and the report shown.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
from pathlib import Path

from test_tawjih import Base

from tawjihlib import assistant as A
from tawjihlib import evaluate as E
from tawjihlib import judge as J


def graded(n, human="pass", answer="V = I R", by=None):
    return [{"id": "g%d" % i, "question": "ما قانون أوم؟", "answer": answer,
             "human": human, **({"answer_by": by} if by else {})}
            for i in range(n)]


class Judge(Base):
    def items(self, rows, name="items.json"):
        p = Path(self.dir) / name
        p.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        return str(p)

    def run_cli(self, rows, *extra):
        f = self.items(rows)
        return self.cli("judge", "run", f, "--judge", "m1", "--judge-backend",
                        "fake", "--name", "t", *extra)


class TestItems(Judge):
    def test_graded_and_compared_and_refusals(self):
        f = self.items([{"question": "q", "answer": "x", "human": "PASS"},
                        {"question": "q", "a": "x", "b": "y"}])
        it = J.read_items(f)
        self.assertEqual([i["mode"] for i in it], ["graded", "compared"])
        self.assertEqual(it[0]["human"], "pass")
        bad = self.items([{"question": "q", "answer": "x", "human": "maybe"}],
                         "bad.json")
        self.assertNotEqual(self.cli("judge", "run", bad, "--judge", "m",
                                     "--judge-backend", "fake")[0], 0)
        self.assertNotEqual(self.cli("judge", "run", f)[0], 0)  # no --judge


class TestPosition(Judge):
    def test_a_judge_that_follows_the_order_gives_no_verdict(self):
        it = J.read_items(self.items([{"question": "q", "a": "x", "b": "y",
                                       "human": "a"}]))[0]
        always_first = iter(["A\nfirst", "A\nfirst"])
        r = J.judge_item(it, lambda p: next(always_first))
        self.assertEqual(r["verdict"], "inconsistent")
        steady = iter(["A\nx is right", "B\nx is right"])   # same answer
        self.assertEqual(J.judge_item(it, lambda p: next(steady))["verdict"],
                         "a")

    def test_the_share_that_changed_is_reported(self):
        rows = [{"question": "q", "a": "short", "b": "a much longer answer",
                 "human": "a"}] * 2
        self.replies = ["A\n.", "A\n.", "B\n.", "A\n."]
        code, out, err = self.run_cli(rows)
        self.assertEqual(code, 0, err)
        m = json.loads(self.cli("judge", "show", "t", "--json")[1])
        self.assertEqual(m["compared"]["position"]["inconsistent"], 1)
        self.assertIn("changed its mind", out)


class TestMeasured(Judge):
    def test_agreement_kappa_and_trust(self):
        rows = graded(20, "pass") + graded(20, "fail", "خطأ")
        for i, r in enumerate(rows):
            r["id"] = "x%d" % i
        self.replies = ["PASS\nok"] * 20 + ["FAIL\nno"] * 18 + \
            ["PASS\nlooks fine"] * 2
        code, out, err = self.run_cli(rows)
        self.assertEqual(code, 0, err)
        m = json.loads(self.cli("judge", "show", "t", "--json")[1])["graded"]
        self.assertEqual((m["agree"], m["labeled"]), (38, 40))
        self.assertAlmostEqual(m["kappa"], 0.9, places=3)
        self.assertEqual(m["trust"], "measured")
        self.assertIn("where it disagreed with you (2)", out)

    def test_few_labels_never_earn_trust(self):
        self.replies = ["PASS\nok"] * 5
        self.run_cli(graded(5))
        m = json.loads(self.cli("judge", "show", "t", "--json")[1])["graded"]
        self.assertEqual(m["accuracy"], 1.0)
        self.assertEqual(m["trust"], "not established")

    def test_kappa(self):
        self.assertEqual(J.kappa([("a", "a"), ("b", "b")]), 1.0)
        self.assertEqual(J.kappa([("a", "b"), ("b", "a")]), -1.0)
        self.assertEqual(J.kappa([("p", "p")] * 3), 1.0)

    def test_its_own_answers_apart(self):
        rows = graded(2, by="m1") + graded(2, "fail", "x", by="other")
        for i, r in enumerate(rows):
            r["id"] = "o%d" % i
        self.replies = ["PASS\n."] * 4
        self.run_cli(rows)
        m = json.loads(self.cli("judge", "show", "t", "--json")[1])["graded"]
        self.assertEqual(m["own_model"], {"items": 2, "agreement": 1.0,
                                          "others": 0.0})

    def test_length_leniency(self):
        rows = graded(2, "fail", "x" * 400) + graded(2, "fail", "x")
        for i, r in enumerate(rows):
            r["id"] = "l%d" % i
        self.replies = ["PASS\n.", "PASS\n.", "FAIL\n.", "FAIL\n."]
        self.run_cli(rows)
        ln = json.loads(self.cli("judge", "show", "t", "--json")[1])[
            "graded"]["length"]
        self.assertEqual(ln, {"passes_failed_long": 1.0,
                              "passes_failed_short": 0.0})


class TestShown(Judge):
    def test_text_arabic_and_html(self):
        self.replies = ["PASS\nok", "FAIL\nno"]
        self.run_cli(graded(2))
        code, out, _ = self.cli("judge", "show", "t", "--arabic")
        self.assertIn("الاتفاق مع تصنيفك: 1 من 2", out)
        self.assertIn("غير موثق", out)
        page = Path(self.dir) / "r.html"
        self.assertEqual(self.cli("judge", "show", "t", "--html",
                                  str(page))[0], 0)
        h = page.read_text(encoding="utf-8")
        self.assertTrue(h.startswith("<!DOCTYPE html>"))
        self.assertIn("unverified", h)
        self.assertNotIn("<script", h)
        self.assertIn("t", self.cli("judge", "list")[1])


class TestTawjihItself(Judge):
    def test_the_assistant_answers_and_the_judge_grades(self):
        rows = [{"id": "q1", "question": "ما قانون أوم؟",
                 "reference": "V = I R"}]
        self.replies = ['{"answer": {"summary": "الجهد = التيار × المقاومة"}}',
                        "PASS\nmatches the reference"]
        code, out, err = self.run_cli(rows, "--tawjih", "--backend", "fake",
                                      "--model", "small")
        self.assertEqual(code, 0, err)
        self.assertIn("الجهد = التيار", self.prompts[-1])   # judged its answer
        r = J.load_run(self.dir, "t")
        row = r["rows"][0]
        self.assertTrue(r["tawjih"])
        self.assertEqual(row["verdict"], "pass")
        self.assertEqual(row["answer_by"], "tawjih:fake/small")
        self.assertIn("الجهد = التيار", row["answer"])
        self.assertIn("to label (1)", out)
        todo = out.split("to label (1)")[1]
        self.assertIn("الجهد = التيار", todo)
        self.assertNotIn("المحل:", todo)        # the answer, not the place

    def test_a_judge_grading_its_own_model_is_marked(self):
        rows = [{"id": "q1", "question": "ما قانون أوم؟"}]
        self.replies = ['{"answer": {"summary": "x"}}', "PASS\n."]
        code, out, _ = self.cli(
            "judge", "run", self.items(rows), "--judge", "m1",
            "--judge-backend", "fake", "--name", "t", "--tawjih",
            "--backend", "fake", "--model", "m1")
        self.assertIn("the judge is the model that answered", out)
        self.assertTrue(J.load_run(self.dir, "t")["rows"][0]["own_model"])

    def test_the_person_labels_and_the_judge_is_measured_again(self):
        self.replies = ["PASS\n.", "PASS\n."]
        rows = [{"id": "a", "question": "q", "answer": "x"},
                {"id": "b", "question": "q", "answer": "y"}]
        self.run_cli(rows)
        self.assertEqual(J.load_run(self.dir, "t")["measures"]["graded"][
            "labeled"], 0)
        code, out, err = self.cli("judge", "label", "t", "a=pass", "b=fail")
        self.assertEqual(code, 0, err)
        m = J.load_run(self.dir, "t")["measures"]["graded"]
        self.assertEqual((m["agree"], m["labeled"]), (1, 2))
        self.assertNotEqual(self.cli("judge", "label", "t", "a=maybe")[0], 0)
        self.assertNotEqual(self.cli("judge", "label", "t", "zz=pass")[0], 0)
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"TAWJIH_ASSISTANT": "1"}):
            self.assertNotEqual(self.cli("judge", "label", "t",
                                         "a=fail")[0], 0)


class TestProgress(Judge):
    def test_each_item_its_number_time_and_durations(self):
        items = J.read_items(self.items([
            {"id": "q1", "question": "a?"}, {"id": "q2", "question": "b?"}]),
            asked=True)
        clock = iter([0, 0, 30, 30, 32, 32, 32, 92, 92, 95, 95, 95])
        lines, kept = [], []
        rows = J.run(items, lambda p: "PASS\n.", "j",
                     answer=lambda q: "x", by="tawjih:local/m",
                     progress=lines.append, after=lambda r: kept.append(
                         len(r)), now=lambda: next(clock))
        self.assertEqual(kept, [1, 2])          # kept after each item
        self.assertEqual((rows[0]["answer_seconds"], rows[0]["judge_seconds"],
                          rows[0]["seconds"]), (30, 2, 32))
        self.assertEqual(rows[1]["answer_seconds"], 60)
        self.assertRegex(lines[0], r"^\[\d\d:\d\d:\d\d\] 1/2 q1 · answering")
        self.assertIn("2/2 q2 · answered in 60 s · judge pass (3 s)",
                      lines[3])
        self.assertIn("done: 2 items in 1:35", lines[-1])
        m = J.measure(rows)["time"]
        self.assertEqual((m["slowest"], m["answer_avg"]), ("q2", 45.0))

    def test_a_busy_judge_leaves_no_verdict_and_the_run_goes_on(self):
        rows = [{"id": "a", "question": "q", "answer": "x"},
                {"id": "b", "question": "q", "answer": "y"},
                {"id": "c", "question": "q", "answer": "z"}]
        import tawjih
        from tawjihlib.providers import ProviderError
        calls, state = [], {"up": False}

        def busy(prompt, model=""):         # busy for b, every retry
            calls.append(prompt)
            if "\ny" in prompt and not state["up"]:
                raise ProviderError("HTTP 503: high demand")
            return "PASS\n."
        tawjih.BACKENDS["fake"] = busy
        code, out, err = self.run_cli(rows)
        self.assertEqual(code, 0, err)
        r = J.load_run(self.dir, "t")
        self.assertEqual([x["verdict"] for x in r["rows"]],
                         ["pass", None, "pass"])
        self.assertIn("the judge failed", r["rows"][1]["why"])
        self.assertIn("--resume", out)
        # the same name again is refused without --resume
        self.assertNotEqual(self.run_cli(rows)[0], 0)
        state["up"] = True
        before = len(calls)
        code, out, _ = self.run_cli(rows, "--resume")
        self.assertEqual(code, 0)
        self.assertIn("resuming t: 2 of 3", out)
        self.assertEqual(len(calls) - before, 1)    # only b judged again
        r = J.load_run(self.dir, "t")
        self.assertEqual([x["verdict"] for x in r["rows"]],
                         ["pass", "pass", "pass"])

    def test_resume_judges_again_without_a_new_answer(self):
        rows = [{"id": "q1", "question": "ما قانون أوم؟"}]
        import tawjih
        from tawjihlib.providers import ProviderError
        state = {"judge_up": False, "answers": 0}

        def fake(prompt, model=""):
            if "PASS or FAIL" in prompt:
                if not state["judge_up"]:
                    raise ProviderError("HTTP 503")
                return "PASS\n."
            state["answers"] += 1
            return '{"answer": {"summary": "V = I R"}}'
        tawjih.BACKENDS["fake"] = fake
        f = self.items(rows)
        args = ("judge", "run", f, "--judge", "m1", "--judge-backend", "fake",
                "--name", "t", "--tawjih", "--backend", "fake", "--model",
                "small")
        self.assertEqual(self.cli(*args)[0], 0)
        self.assertEqual(state["answers"], 1)
        self.assertIsNone(J.load_run(self.dir, "t")["rows"][0]["verdict"])
        state["judge_up"] = True
        self.assertEqual(self.cli(*args, "--resume")[0], 0)
        self.assertEqual(state["answers"], 1)       # not answered twice
        row = J.load_run(self.dir, "t")["rows"][0]
        self.assertEqual(row["verdict"], "pass")
        self.assertIn("V = I R", row["answer"])

    def test_a_failed_answer_is_not_judged(self):
        items = J.read_items(self.items([{"id": "q1", "question": "a?"}]),
                             asked=True)
        judged = []

        def down(q):
            raise SystemExit("Ollama is not running")
        rows = J.run(items, lambda p: judged.append(p) or "PASS", "j",
                     answer=down)
        self.assertEqual(judged, [])
        self.assertIsNone(rows[0]["verdict"])
        self.assertIn("the answer failed", rows[0]["why"])


class TestUnverified(Judge):
    def test_verdicts_feed_nothing(self):
        self.replies = ["PASS\nok"]
        self.run_cli(graded(1))
        r = J.load_run(self.dir, "t")
        self.assertEqual({x["evidence"] for x in r["rows"]}, {"unverified"})
        self.assertNotIn("judge", E.DATASET_SOURCES)
        self.assertNotIn("judge", A.ALLOW)
        self.assertNotEqual(self.cli("judge", "show", "../x")[0], 0)
