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


class TestTheProductionNumbers(unittest.TestCase):
    """From the author's hybrid engine: OEE, Cpk, EOQ and ROP, KV cache."""

    def test_oee(self):
        r = C.oee(0.78, 0.92, 0.96)          # 0.688896
        self.assertEqual((r["oee"], r["weakest"]), (0.6889, "availability"))
        self.assertEqual(r["gap_to_85_pct"], 16.11)
        with self.assertRaises(ValueError):
            C.oee(1.2, 0.9, 0.9)

    def test_cpk(self):
        r = C.cpk(10, 5, 7, 0.5)             # min(3/1.5, 2/1.5)
        self.assertEqual((r["cp"], r["cpk"], r["status"]),
                         (1.667, 1.333, "capable"))
        self.assertEqual(C.cpk(10, 5, 7.5, 0.4)["status"], "six sigma")
        self.assertEqual(C.cpk(10, 5, 9.5, 0.5)["status"], "not capable")
        with self.assertRaises(ValueError):
            C.cpk(5, 10, 7, 0.5)

    def test_eoq_and_rop(self):
        self.assertEqual(C.eoq_rop(avg_daily_demand=120, lead_time_days=4,
                                   safety_stock=100),
                         {"rop": 580.0, "rop_int": 580})
        r = C.eoq_rop(annual_demand=1000, order_cost=50, holding_cost=2)
        self.assertEqual(r["eoq"], 223.61)   # sqrt(2*1000*50/2)
        with self.assertRaises(ValueError):
            C.eoq_rop()

    def test_kv_cache(self):
        # 32 layers, 8 KV heads of 128, 8192 tokens, FP16: 1 GiB
        r = C.kv_cache(32, 8, 128, 8192)
        self.assertEqual((r["bytes"], r["gib"]), (1073741824, 1.0))

    def test_their_ids_are_aliases(self):
        r = C.run("ind_oee", {"availability": 1, "performance": 1,
                              "quality": 0.5})
        self.assertEqual(r["rule"], "ctrl_industrial_oee")
        self.assertEqual(C.run("ind_reorder_point", {
            "avg_daily_demand": 10, "lead_time_days": 2})["result"]["rop"],
            20.0)

    def test_one_failing_does_not_stop_the_others(self):
        out = C.compute_all([("ind_oee", {"availability": 2,
                                          "performance": 1, "quality": 1}),
                             ("ind_reorder_point",
                              {"avg_daily_demand": 1, "lead_time_days": 1})])
        self.assertEqual(out["ctrl_industrial_oee"]["status"], "error")
        self.assertEqual(out["ind_eoq_model"]["status"], "ok")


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

    def test_a_rule_of_another_discipline_by_its_words(self):
        found = C.match("كم ذاكرة KV cache يحتاج نموذج محلي على ollama")
        self.assertEqual(found[0][1]["id"], "ai_llm_kv_cache_perplexity")

    def test_the_order_a_person_gave(self):
        found = C.plan(C.match("في خط الانتاج هناك توقفات وخوف من نفاد "
                               "المخزون", top=5))
        ids = [r["id"] for _, r, _ in found]
        self.assertLess(ids.index("ctrl_industrial_oee"),
                        ids.index("ind_eoq_model"))

    def test_a_common_word_is_not_a_place(self):
        reg = sci.load_registry()[0]
        for w in ("طلب", "قراءة", "شاذ"):
            self.assertFalse([p for p, v in reg["parts"].items()
                              if w in v.get("keywords", [])], w)
        self.assertEqual(sci.locate(None, "أريد أن أقدم طلب إجازة",
                                    reg)["parts"], [])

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
        code, out, err = self.cli(
            "calc", "plan", "توقفات في خط الانتاج", "--with", "ind_oee",
            "availability=0.78", "performance=0.92", "quality=0.96",
            "--with", "ind_reorder_point", "avg_daily_demand=x", "--json")
        self.assertNotEqual(code, 0)       # x is not a number
        self.assertIn("a number", err)
        code, out, err = self.cli(
            "calc", "plan", "توقفات في خط الانتاج", "--with", "ind_oee",
            "availability=0.78", "performance=0.92", "quality=0.96",
            "--with", "ind_reorder_point", "avg_daily_demand=120", "--json")
        self.assertEqual(code, 0, err)
        got = json.loads(out)
        self.assertEqual(got["computed"]["ctrl_industrial_oee"]["result"][
            "oee"], 0.6889)
        self.assertEqual(got["computed"]["ind_eoq_model"]["status"],
                         "error")            # no lead time: said, not fatal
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
        code, out = self.tool("calc", "plan", "توقفات", "--with", "ind_oee",
                              "availability=0.5", "performance=1",
                              "quality=1")
        self.assertEqual(code, 0, out)
        self.assertIn("oee 0.5", out)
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
