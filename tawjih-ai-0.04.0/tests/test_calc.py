"""The rules at work: the numbers come from Tawjih's code (checked here by
hand), a step's values pass to the next, a request finds its rules (an
attached pronoun, a word kept out of the registry), the plan follows the
order of work, and the assistant reads the rules as data and is not
given the command.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0"""

import json
import unittest

from test_plus import Plus

from tawjihlib import assistant as A
from tawjihlib import calc as C
from tawjihlib import sci


class TestTheNumbers(unittest.TestCase):
    def test_iqr(self):
        # halves [10,12,13,14] and [15,16,18,95]: Q1 12.5, Q3 17
        r = C.iqr_bounds([10, 12, 13, 14, 15, 16, 18, 95])
        self.assertEqual((r["q1"], r["q3"], r["iqr"]), (12.5, 17.0, 4.5))
        self.assertEqual((r["lower"], r["upper"]), (5.75, 23.75))
        self.assertEqual(r["outliers"], [95.0])
        self.assertEqual(len(r["values"]), 7)
        with self.assertRaises(ValueError):
            C.iqr_bounds([1, 2, 3])

    def test_cochran(self):
        r = C.cochran(1.96, 0.5, 0.05)
        self.assertEqual(r["n_infinite"], 384.16)
        r = C.cochran(1.96, 0.5, 0.05, n_pop=1000)
        self.assertEqual(r["n_adjusted"], 277.74)   # 384.16 / 1.38316
        self.assertEqual(r["recommended_int"], 278)
        for bad in ((1.96, 1, 0.05), (1.96, 0.5, 0), (0, 0.5, 0.05)):
            with self.assertRaises(ValueError):
                C.cochran(*bad)

    def test_association(self):
        r = C.association(100, 40, 50, 30)
        self.assertEqual(r, {"support": 0.3, "confidence": 0.75,
                             "lift": 1.5})
        with self.assertRaises(ValueError):
            C.association(100, 40, 50, 45)          # n_ab > n_a

    def test_scaling_pearson_welch(self):
        s = C.scaling([1, 2, 3])
        self.assertEqual(s["minmax"], [0.0, 0.5, 1.0])
        self.assertEqual(s["zscore"], [-1.2247, 0.0, 1.2247])
        self.assertEqual(C.pearson([1, 2, 3], [2, 4, 6])["r"], 1.0)
        self.assertEqual(C.pearson([1, 2, 3], [3, 2, 1])["r"], -1.0)
        w = C.welch(10, 8, 2, 2, 10, 10)
        # t = 2 / sqrt(0.4 + 0.4); df = 0.64 / (2 * 0.16 / 9) = 18
        self.assertEqual(w, {"t": 2.2361, "df": 18.0})

    def test_a_number_not_text(self):
        with self.assertRaises(ValueError):
            C.cochran("1.96", 0.5, 0.05)
        with self.assertRaises(ValueError):
            C.value("abc")
        self.assertEqual(C.value("1,2, 3"), [1.0, 2.0, 3.0])

    def test_run_checks_its_inputs(self):
        with self.assertRaises(ValueError) as e:
            C.run("ds_sample_size_cochran", {"z": 1.96, "q": 1})
        self.assertIn("unknown: q", str(e.exception))
        self.assertIn("missing: p, e", str(e.exception))
        with self.assertRaises(ValueError):
            C.run("mech_newton_2", {})               # no code for it
        r = C.run("ds_sample_size_cochran", {"z": 1.96, "p": 0.5,
                                             "e": 0.05})
        self.assertEqual(r["by"], "tawjih (code)")

    def test_clean_then_scale(self):
        out = C.chain([("ds_iqr_outlier_detection",
                        {"values": [10, 12, 13, 14, 15, 16, 18, 95]}),
                       ("ds_scaling_minmax_zscore", {})])
        self.assertEqual(out[1]["inputs"]["values"][-1], 18.0)
        self.assertEqual(out[1]["result"]["minmax"][-1], 1.0)

    def test_every_executor_has_its_rule(self):
        idx = sci.rule_index()
        for rid in C.EXECUTORS:
            self.assertIn(rid, idx)


class TestFinding(unittest.TestCase):
    def test_clean_then_scale_in_order(self):
        found = C.plan(C.match("البيانات عندي فيها ارقام غريبة اريد "
                               "تنظيفها ثم تطبيعها للتحليل"))
        self.assertEqual([r["id"] for _, r, _ in found],
                         ["ds_iqr_outlier_detection",
                          "ds_scaling_minmax_zscore"])

    def test_english_and_other_disciplines(self):
        found = C.match("I have outliers, then z-score scaling and "
                        "pearson correlation")
        self.assertIn("ds_pearson_correlation",
                      [r["id"] for _, r, _ in found])
        self.assertEqual(C.match("اشرح معادلة نيرنست")[0][1]["id"],
                         "echem_nernst")

    def test_nothing_outside_the_registry(self):
        self.assertEqual(C.match("مرحبا يا صديقي كيف حالك"), [])

    def test_the_brief_is_data(self):
        pid, r, _ = C.match("ارقام غريبة في البيانات")[0]
        b = C.brief(pid, r, True, can_run=False)
        self.assertIn("evidence: unverified", b)
        self.assertIn("the person runs: tawjih calc run "
                      "ds_iqr_outlier_detection values=...", b)


class TestCommand(Plus):
    def test_run_and_plan(self):
        code, out, err = self.cli("calc", "run", "ds_iqr_outlier_detection",
                                  "values=10,12,13,14,15,16,18,95",
                                  "--then", "ds_scaling_minmax_zscore",
                                  "--json")
        self.assertEqual(code, 0, err)
        steps = json.loads(out)
        self.assertEqual(steps[0]["result"]["outliers"], [95.0])
        code, out, _ = self.cli("calc", "plan", "ارقام غريبة ثم تطبيعها")
        self.assertIn("ds_iqr_outlier_detection", out)
        code, _, err = self.cli("calc", "run", "ds_sample_size_cochran",
                                "z=1.96")
        self.assertNotEqual(code, 0)
        self.assertIn("missing", err)


class TestInTheAssistant(Plus):
    def test_rules_reach_the_prompt_as_data(self):
        prompts = []
        replies = [json.dumps({"answer": {"idea": "IQR"}})]

        def ask(p):
            prompts.append(p)
            return replies.pop(0)
        bot = A.Assistant(self.root, self.runner, backend="fake", ask=ask)
        bot.ask("كيف أكشف الارقام الغريبة في تنظيف البيانات؟")
        self.assertIn("Rules the person gave", prompts[0])
        self.assertIn("ds_iqr_outlier_detection", prompts[0])
        self.assertIn("evidence: unverified", prompts[0])

    def test_the_assistant_computes_by_calc(self):
        # the person allowed it (2026-12-18): every profile reads and
        # computes; nothing is written
        code, out = self.tool("calc", "run", "ds_sample_size_cochran",
                              "z=1.96", "p=0.5", "e=0.05", "n_pop=1000")
        self.assertEqual(code, 0, out)
        self.assertIn("recommended_int: 278", out)
        code, out = self.tool("calc", "run", "ds_iqr_outlier_detection",
                              "values=10,12,13,14,15,16,18,95", "--then",
                              "ds_scaling_minmax_zscore", profile="reader")
        self.assertEqual(code, 0, out)
        self.assertIn("minmax", out)
        self.assertEqual(self.tool("calc", "erase")[0], 2)
        self.assertEqual(self.tool("calc", "run", "x", "--out", "f")[0], 2)

    def test_the_prompt_says_the_assistant_runs_it(self):
        prompts = []
        replies = [json.dumps({"tawjih": ["calc", "run",
                                          "ds_iqr_outlier_detection",
                                          "values=10,12,13,14,15,16,18,95"]}),
                   json.dumps({"answer": {"idea": "95"}})]

        def ask(p):
            prompts.append(p)
            return replies.pop(0)
        bot = A.Assistant(self.root, self.runner, backend="fake", ask=ask)
        bot.ask("عندي القيم 10,12,13,14,15,16,18,95 فيها ارقام غريبة في "
                "تنظيف البيانات")
        self.assertIn("Tawjih computes it: tawjih calc run "
                      "ds_iqr_outlier_detection", prompts[0])
        self.assertIn("outliers: [95.0]", prompts[1])
