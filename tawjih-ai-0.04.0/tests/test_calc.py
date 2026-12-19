"""The rules at work: the numbers come from Tawjih's code (checked here by
hand), a step's values pass to the next, a request finds its rules (an
attached pronoun, a word kept out of the registry), the plan follows the
order of work, and the assistant reads the rules as data and is not
given the command.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0"""

import json
import unittest
from pathlib import Path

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


class TestFormulas(unittest.TestCase):
    """Any rule's plain formula, read by study's reader and solved; each
    answer here checked by hand."""

    def rule(self, rid):
        return sci.rule_index()[rid][1]

    def test_read_as_written(self):
        r = C.run("em_ohm_kirchhoff", {"I": 2, "R": 5})
        self.assertEqual((r["result"], r["by"]), ({"V": 10.0},
                                                 "tawjih (formula)"))
        r = C.run("mech_newton_2", {"m": 2, "a": 3})
        self.assertEqual(r["result"]["F"], 6.0)
        # 3000 ln 2
        r = C.run("aero_tsiolkovsky_rocket", {"v_e": 3000, "m_0": 100,
                                              "m_f": 50})
        self.assertAlmostEqual(r["result"]["Delta_v"], 2079.4415, 3)

    def test_solved_for_the_missing_name(self):
        # P V = n R T for T: 101325 * 0.0224 / 8.314
        r = C.run("thermo_ideal_gas", {"P": 101325, "V": 0.0224, "n": 1,
                                       "R": 8.314})
        self.assertAlmostEqual(r["result"]["T"], 272.99495, 4)
        self.assertTrue(r["steps"][0]["how"].startswith("solved"))
        # Snell: sin(theta2) = sin(0.5236) / 1.5
        r = C.run("opt_snells_law", {"n1": 1, "n2": 1.5, "theta1": 0.5236},
                  "theta2")
        self.assertAlmostEqual(r["result"]["theta2"], 0.33984, 4)
        # sine repeats: pi - theta2 solves it too, said, never chosen; the
        # negative roots are not shown
        self.assertAlmostEqual(r["steps"][0]["others"][0], 3.14159 - 0.33984,
                               4)
        self.assertTrue(all(x > 0 for x in r["steps"][0]["others"]))

    def test_kelvin_and_units(self):
        # 27 and 227 C are 300.15 and 500.15 K
        r = C.run("thermo_carnot_efficiency", {"T_C": "27C", "T_H": "227C"})
        self.assertAlmostEqual(r["result"]["eta_max"], 1 - 300.15 / 500.15)
        with self.assertRaises(ValueError) as e:
            C.run("thermo_carnot_efficiency", {"T_C": -300, "T_H": 500})
        self.assertIn("T_C > 0 K", str(e.exception))

    def test_e_is_a_name_unless_raised(self):
        # R_min = V^2 / (127 (e + f_s)): e is superelevation, not Euler's
        with self.assertRaises(ValueError):
            C.run("cv_horizontal_curve_superelevation", {"V": 100,
                                                         "f_s": 0.12})
        r = C.run("cv_horizontal_curve_superelevation", {
            "V": 100, "e": 0.08, "f_s": 0.12})
        self.assertAlmostEqual(r["result"]["R_min"], 10000 / (127 * 0.2), 6)

    def test_a_condition_that_fails_is_refused(self):
        rule = {"id": "t", "formula": "y = a / b", "conditions": ["b > 0"]}
        self.assertEqual(C.solve(rule, {"a": 4, "b": 2})["values"],
                         {"y": 2.0})
        with self.assertRaises(ValueError) as e:
            C.solve(rule, {"a": 4, "b": -2})
        self.assertIn("b > 0", str(e.exception))
        rule["conditions"] = ["0 < p < 1, n >= 1"]
        rule["formula"] = "y = p * n"
        out = C.solve(rule, {"p": 0.5, "n": 2})["conditions"]
        self.assertEqual(out, [("0 < p < 1", True), ("n >= 1", True)])

    def test_a_condition_on_a_long_name_is_checked(self):
        # a name of four letters or more is not a sentence (review)
        rule = {"id": "t", "formula": "y = theta1 * MTBF",
                "conditions": ["theta1 < 1.57", "MTBF > 0"]}
        self.assertEqual(C.check_conditions(rule, {"theta1": 3.0,
                                                   "MTBF": -1}),
                         [("theta1 < 1.57", False), ("MTBF > 0", False)])
        with self.assertRaises(ValueError):
            C.solve(rule, {"theta1": 3.0, "MTBF": 2})

    def test_what_is_not_plain_algebra_is_not_read(self):
        def eqs(f):
            return [q["text"] for q in C.equations({"id": "t",
                                                    "formula": f})]
        self.assertEqual(eqs("CFSE = (-0.4 * n_t2g + 0.6 * n_eg) * D"), [])
        self.assertEqual(eqs("Σ = X_c^T * X_c ; Σ * v = λ * v"), [])
        self.assertEqual(eqs("J = ∫ F dt = Δp"), ["J = Δp"])  # ∫ left out
        self.assertEqual(eqs("dy/dx = g(x) * h(y)"), [])
        self.assertEqual(eqs("a^0 = 1"), [])
        self.assertEqual(eqs("BW (Bytes/s) = R * W / 8"),
                         ["BW (Bytes/s) = R * W / 8"])
        self.assertEqual(C.variables({"id": "t",
                                      "formula": "BW (Bytes/s) = R * W / 8"}),
                         ["BW", "R", "W"])

    def test_every_formula_runs_without_a_crash(self):
        import random
        rnd = random.Random(1)
        n = 0
        for pid, rs in sci.load_rules()["rules"].items():
            for r in rs:
                vs = C.variables(r)
                if not vs:
                    continue
                drop = rnd.choice(vs)
                try:
                    C.solve(r, {v: rnd.uniform(0.1, 5) for v in vs
                                if v != drop})
                    n += 1
                except ValueError:
                    pass
        self.assertGreater(n, 120)


class TestWithLibraries(unittest.TestCase):
    """SymPy and Pint when installed (through study.lib), the same answers
    without them, each run twice: with the library and turned off."""

    def run_off(self, off, *a, **k):
        from unittest import mock
        with mock.patch.dict("os.environ", {"TAWJIH_STUDY_OFF": off}):
            return C.run(*a, **k)

    def test_the_same_numbers_with_and_without_sympy(self):
        args = ("thermo_ideal_gas", {"P": 101325, "V": 0.0224, "n": 1,
                                     "R": 8.314})
        a, b = self.run_off("", *args), self.run_off("sympy", *args)
        self.assertAlmostEqual(a["result"]["T"], b["result"]["T"], 6)
        self.assertEqual(b["steps"][0]["how"], "solved")

    @unittest.skipUnless(__import__("importlib").util.find_spec("sympy"),
                         "SymPy is not installed")
    def test_sympy_gives_the_formula_solved(self):
        r = self.run_off("", "thermo_ideal_gas", {"P": 101325, "V": 0.0224,
                                                  "n": 1, "R": 8.314})
        self.assertIn("T = P*V/(R*n)", r["steps"][0]["how"])
        r = self.run_off("", "opt_snells_law", {"n1": 1, "n2": 1.5,
                                                "theta1": 0.5236}, "theta2")
        self.assertAlmostEqual(r["result"]["theta2"], 0.33984, 4)
        self.assertIn("asin", r["steps"][0]["how"])

    def test_a_unit_without_pint_is_said(self):
        with self.assertRaises(ValueError) as e:
            self.run_off("pint", "fluid_reynolds_number", {
                "rho": 1000, "v": "7.2km/h", "L": 0.05, "mu": 0.001})
        self.assertIn("Pint", str(e.exception))

    @unittest.skipUnless(__import__("importlib").util.find_spec("pint"),
                         "Pint is not installed")
    def test_pint_turns_units_into_si(self):
        r = self.run_off("", "fluid_reynolds_number", {
            "rho": 1000, "v": "7.2km/h", "L": "5cm", "mu": 0.001})
        self.assertAlmostEqual(r["result"]["Re"], 100000.0, 6)  # 2 m/s, 0.05 m
        self.assertIn("7.2km/h = 2.0 m / s", r["units"])
        r = self.run_off("", "em_ohm_kirchhoff", {"I": "20mA",
                                                  "R": "1kohm"})
        self.assertAlmostEqual(r["result"]["V"], 20.0, 9)
        with self.assertRaises(ValueError) as e:  # the rule uses km/h
            self.run_off("", "cv_horizontal_curve_superelevation", {
                "V": "100km/h", "e": 0.08, "f_s": 0.12})
        self.assertIn("names its own units", str(e.exception))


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
        # the short "اشرح معادلة نيرنست" is a known miss: its words are
        # below the gate (bench/calc_match.py); the rule's fuller name finds it
        self.assertEqual(C.match("اشرح معادلة نيرنست لجهد الخلية")[0][1][
            "id"], "echem_nernst")
        self.assertEqual(C.match("nernst equation")[0][1]["id"],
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

    def test_word_order_pronouns_and_typos(self):
        self.assertEqual(C.match("معادلة أويلر للانبعاج في الأعمدة")[0][1][
            "id"], "cv_euler_buckling")
        self.assertEqual(C.match("معادلة نيرنيست لجهد الخليه")[0][1]["id"],
                         "echem_nernst")
        self.assertEqual(C.match("critical buckling load of a slender "
                                 "column")[0][1]["id"], "cv_euler_buckling")

    def test_a_single_word_counts_only_where_the_request_sits(self):
        # جودة is a word of the Cpk rule; the food's quality is not Cpk
        self.assertEqual(C.match("جودة الطعام في المطعم ممتازة"), [])
        self.assertEqual(C.match("مؤشر مقدرة العملية cpk للجودة")[0][1][
            "id"], "ind_process_capability_cpk")

    def test_the_index_follows_the_rules_it_was_built_for(self):
        # held by reference, not by id: another rules dict gets its own
        reg = sci.load_registry()[0]
        mine = {"rules": {"02.03": [{"id": "only_here", "ar": "قاعدة الزرافة "
                                     "الطائرة", "en": "Flying giraffe rule",
                                     "formula": "g = r * f"}]}}
        self.assertEqual([r["id"] for _, r, _ in C.match(
            "flying giraffe rule", reg=reg, rules=mine)], ["only_here"])
        self.assertNotIn("only_here", [r["id"] for _, r, _ in C.match(
            "flying giraffe rule", reg=reg)])

    def test_a_place_alone_is_no_rule(self):
        # انكسار puts it in optics; Snell's law it is not
        for q in ("انكسار القلب بعد الفراق", "مثلث برمودا وأسراره",
                  "the bermuda triangle and its secrets"):
            self.assertEqual(C.match(q), [], q)

    def test_measured_on_the_held_out_half(self):
        # floors: tune 28/30 and 0 wrong of 30, held out 27/28 and 0 of 28
        # (bench/calc_match.py); these keep them from going back
        D = json.loads((Path(__file__).parent / "data" /
                        "calc_requests.json").read_text(
                            encoding="utf-8"))["requests"]
        held = [d for i, d in enumerate(D) if (i // 4) % 2 == 1]
        got = {d["text"]: [r["id"] for _, r, _ in C.match(d["text"])]
               for d in held}
        top1 = sum(1 for d in held if d["want"] and got[d["text"]][:1] and
                   got[d["text"]][0] in d["want"])
        wrong = sum(1 for d in held if not d["want"] and got[d["text"]])
        self.assertGreaterEqual(top1, 25)
        self.assertLessEqual(wrong, 2)

    def test_nothing_outside_the_registry(self):
        self.assertEqual(C.match("مرحبا يا صديقي كيف حالك"), [])

    def test_the_brief_is_data(self):
        pid, r, _ = C.match("ارقام غريبة في البيانات")[0]
        b = C.brief(pid, r, True, can_run=False)
        self.assertIn("evidence: unverified", b)
        self.assertIn("the person runs: tawjih calc run "
                      "ds_iqr_outlier_detection values=...", b)


class TestFromTheRequest(unittest.TestCase):
    """The request's own numbers computed by Tawjih (calc.solved): read by
    Tawjih where it can, by a model for the rest, and every value a model
    gives kept only if the request states it."""

    def reader(self, values, calls=None):
        def ask(prompt, schema):
            if calls is not None:
                calls.append(prompt)
            return json.dumps({k: values.get(k) for k in schema["properties"]})
        return ask

    def test_the_numbers_a_request_states(self):
        self.assertEqual(C.numbers_in("بين 27 و227 درجة، و٣٫٥"),
                         [27.0, 227.0, 3.5])
        self.assertIn(1, C.numbers_in("One mole of gas at 2 Pa"))
        nums = C.numbers_in("5% margin, 200 GPa, at 27 °C, x2 = 9")
        self.assertNotIn(2.0, nums)             # x2 is a name
        for ok in (0.05, 2e11, 300.15, 5, 9):
            self.assertTrue(C.stated(ok, nums), ok)
        for bad in (7, 0.5, True, "5", [5, 7], []):
            self.assertFalse(C.stated(bad, nums), bad)

    def test_tawjih_reads_lists_and_names_itself(self):
        iqr = sci.rule_index()["ds_iqr_outlier_detection"][1]
        self.assertEqual(C.read_pairs("القيم 10,12,13،14 و95", iqr),
                         {"values": [10.0, 12.0, 13.0, 14.0, 95.0]})
        self.assertEqual(C.read_pairs("10, 12, and 95; also 1, 2, 3", iqr),
                         {})                    # two lists: not guessed
        self.assertEqual(C.read_pairs("values 10, 12, 13, 14", iqr),
                         {"values": [10.0, 12.0, 13.0, 14.0]})
        pear = sci.rule_index()["ds_pearson_correlation"][1]
        self.assertEqual(C.read_pairs("x = 1,2,3 وy = 2,4,5", pear),
                         {"x": [1.0, 2.0, 3.0], "y": [2.0, 4.0, 5.0]})
        coch = sci.rule_index()["ds_sample_size_cochran"][1]
        self.assertEqual(C.read_pairs("(Z = 1.96) and e = 5%", coch),
                         {"z": 1.96, "e": 0.05})

    def test_without_a_model_only_what_tawjih_reads(self):
        found = C.solved("I have the values 10, 12, 13, 14, 15, 16, 18, 95. "
                         "Which are outliers by the IQR method?")
        self.assertEqual(found[0]["rule"]["id"], "ds_iqr_outlier_detection")
        self.assertEqual(found[0]["result"]["result"]["outliers"], [95.0])
        self.assertEqual(found[0]["read"], ["values"])
        self.assertEqual(C.solved("خط إنتاج توافريته 0.78 وأداؤه 0.92 "
                                  "وجودته 0.96. ما الفعالية الكلية OEE؟"), [])

    def test_a_model_reads_the_rest(self):
        calls = []
        found = C.solved(
            "خط إنتاج توافريته 0.78 وأداؤه 0.92 وجودته 0.96. ما الفعالية "
            "الكلية للمعدات OEE وما أضعف عامل؟", ask=self.reader(
                {"availability": 0.78, "performance": 0.92,
                 "quality": 0.96}, calls))
        self.assertEqual(found[0]["result"]["result"]["oee_pct"], 68.89)
        self.assertEqual(found[0]["result"]["result"]["weakest"],
                         "availability")
        self.assertEqual(len(calls), 1)
        self.assertIn("do not compute", calls[0])

    def test_a_value_the_request_does_not_state_is_dropped(self):
        t = ("خط إنتاج توافريته 0.78 وأداؤه 0.92 وجودته 0.96. ما الفعالية "
             "الكلية للمعدات OEE؟")
        self.assertEqual(C.solved(t, ask=self.reader(
            {"availability": 0.78, "performance": 0.92, "quality": 0.9})),
            [])
        for bad in ("not json", "[1, 2]", RuntimeError("down")):
            def ask(p, s, bad=bad):
                if isinstance(bad, Exception):
                    raise bad
                return bad
            self.assertEqual(C.solved(t, ask=ask), [])

    def test_units_are_read_by_tawjih(self):
        for t, given in (
                ("What is the maximum efficiency of a Carnot engine working "
                 "between 27 and 227 degrees Celsius?",
                 {"T_C": "27 °C", "T_H": "227 °C"}),
                ("ما أقصى كفاءة لمحرك كارنو يعمل بين 27 و227 درجة مئوية؟",
                 {"T_C": "27 C", "T_H": "227 C"})):
            found = C.solved(t, ask=self.reader(given))
            self.assertAlmostEqual(
                found[0]["result"]["result"]["eta_max"], 0.39988, 5)
        # a percent the model writes is a fraction; code takes no units
        coch = sci.rule_index()["ds_sample_size_cochran"][1]
        oee = sci.rule_index()["ctrl_industrial_oee"][1]
        self.assertEqual(C._quantity("5%", coch), 0.05)
        self.assertIsNone(C._quantity("0.78 parts", oee))
        self.assertIsNone(C._quantity("high", oee))

    def test_two_reads_at_most(self):
        calls = []
        C.solved("Group A: mean 10, sd 2, 10 people; a scaling of 3 values "
                 "and an IQR and a Welch t-test and OEE 0.5 0.5 0.5?",
                 ask=self.reader({}, calls), top=5)
        self.assertLessEqual(len(calls), 2)

    def test_a_request_that_asks_for_a_number(self):
        self.assertTrue(C.asks_number("A current of 2 A in a 5 ohm "
                                      "resistor. What is the voltage?"))
        self.assertTrue(C.asks_number("احسب الجهد لتيار 2 أمبير و5 أوم"))
        self.assertFalse(C.asks_number("What is the bias-variance "
                                       "tradeoff?"))
        self.assertFalse(C.asks_number("Explain Ohm's law for 2 cases."))

    def test_a_function_named_with_a_digit_is_called(self):
        r = C.run("elx_shannon_hartley", {"B": 1e6, "S": 15, "N": 1})
        self.assertEqual(r["result"]["C"], 4e6)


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
        code, out, err = self.cli("calc", "run", "thermo_carnot_efficiency",
                                  "T_C=27C", "T_H=227C")
        self.assertEqual(code, 0, err)
        self.assertIn("eta_max: 0.3998", out)
        code, out, err = self.cli("calc", "run", "opt_snells_law", "n1=1",
                                  "n2=1.5", "theta1=0.5236", "--for",
                                  "theta2", "--json")
        self.assertEqual(code, 0, err)
        self.assertAlmostEqual(json.loads(out)["result"]["theta2"], 0.33984,
                               4)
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

    def test_tawjih_computes_and_the_answer_shows_it(self):
        prompts, reads = [], []
        bot = A.Assistant(
            self.root, self.runner, backend="fake",
            ask=lambda p: prompts.append(p) or json.dumps({"answer": {
                "given": ["0.78, 0.92, 0.96"], "law": "OEE = A*P*Q",
                "steps": ["0.78*0.92*0.96"], "result": "68.89%",
                "meaning": "availability is weakest"}}),
            extract=lambda p, s: reads.append(p) or json.dumps(
                {"availability": 0.78, "performance": 0.92,
                 "quality": 0.96}))
        out = bot.ask("A production line has availability 0.78, performance "
                      "0.92 and quality 0.96. What is its overall equipment "
                      "effectiveness (OEE)?")
        self.assertEqual(len(reads), 1)
        self.assertIn("Tawjih has computed this", prompts[0])
        self.assertIn("oee_pct = 68.89", prompts[0])
        self.assertIn("The person wrote in English: write every part in "
                      "English", prompts[0])
        self.assertIn("style: Worked problem (for a problem to compute)",
                      out)
        self.assertIn("Computed by Tawjih: ctrl_industrial_oee", out)
        entry = bot.record["messages"][-1]
        self.assertEqual(entry["style"], "solve")
        self.assertEqual(entry["computed"][0]["result"]["oee"], 0.6889)

    def test_no_computing_without_a_reader_and_arabic_stays_arabic(self):
        prompts = []
        bot = A.Assistant(self.root, self.runner, backend="fake",
                          ask=lambda p: prompts.append(p) or json.dumps(
                              {"answer": {"result": "x"}}))
        self.assertIsNone(bot.extract)
        out = bot.ask("خط إنتاج توافريته 0.78 وأداؤه 0.92 وجودته 0.96. ما "
                      "الفعالية الكلية للمعدات OEE؟")
        self.assertNotIn("Tawjih has computed this", prompts[0])
        self.assertNotIn("محسوب بتوجيه", out)
        self.assertIn("القالب: حل مسألة", out)
        self.assertIn("The person wrote in Arabic: write every part in "
                      "Arabic", prompts[0])


class TestRelated(Plus):
    """calc.related: the rules the person linked to the ones found."""

    RULES = {"rules": {
        "01.01": [{"id": "a", "ar": "أ", "en": "A",
                   "related_refs": ["b"], "math_refs": ["m"]},
                  {"id": "m", "ar": "رياضيات", "en": "Maths"}],
        "02.01": [{"id": "b", "ar": "ب", "en": "B", "related_refs": ["c"]},
                  {"id": "c", "ar": "ج", "en": "C"},
                  {"id": "d", "ar": "د", "en": "D", "math_refs": ["a"]}]}}

    def test_nearest_first_with_its_path(self):
        self.assertEqual([x["rule"]["id"] for x in C.related(
            ["a"], self.RULES)], ["b"])       # the default: the first one
        got = C.related(["a"], self.RULES, hops=2, top=3)
        # named as related, then what it uses, then what uses it; a
        # second hop only when the first has room left
        self.assertEqual([x["rule"]["id"] for x in got], ["b", "m", "d"])
        self.assertEqual(got[0]["path"], ["a", "b"])
        self.assertEqual(got[0]["how"], ["related"])
        two = C.related(["a"], self.RULES, hops=2, top=4)
        self.assertEqual(two[-1]["path"], ["a", "b", "c"])
        self.assertEqual(C.related(["a"], self.RULES, hops=1, top=9)[-1][
            "rule"]["id"], "d")
        # what names it as related comes after what it names and uses
        back = {"rules": {"01.01": [{"id": "p"}, {"id": "q",
                                                  "related_refs": ["p"]},
                                    {"id": "u", "math_refs": ["v"]},
                                    {"id": "v"}]}}
        back["rules"]["01.01"][0]["math_refs"] = ["v"]
        self.assertEqual([x["how"][0] for x in C.related(
            ["p"], back, top=3)], ["uses", "related_by"])

    def test_nothing_without_a_rule(self):
        self.assertEqual(C.related([], self.RULES), [])
        self.assertEqual(C.related(["no_such_rule"], self.RULES), [])
        self.assertEqual(C.related_line([]), "")
        code, out, err = self.cli("calc", "related",
                                  "What's the weather in Riyadh tomorrow?")
        self.assertEqual(code, 0, err)
        self.assertIn("no rule here", out)

    def test_each_language_apart(self):
        got = C.related(["a"], self.RULES, top=1)
        ar, en = C.related_line(got, True), C.related_line(got, False)
        self.assertIn("قواعد متصلة (غير متحقَّق منها): b (02.01) ب ← a", ar)
        self.assertEqual(en, "Related rules (unverified): b (02.01) B <- a")

    def test_the_registry_and_the_command(self):
        got = C.related(["mat_fatigue_basquin"], top=3)
        self.assertIn("rel_weibull_analysis",
                      [x["rule"]["id"] for x in got])
        code, out, err = self.cli("calc", "related", "energy_pv_sizing",
                                  "--json")
        self.assertEqual(code, 0, err)
        d = json.loads(out)
        self.assertEqual(d["from"], ["energy_pv_sizing"])
        self.assertEqual(d["related"][0]["rule"], "econ_npv_roi")

    def test_under_the_answer_written_by_tawjih(self):
        prompts = []
        bot = A.Assistant(
            self.root, self.runner, backend="fake",
            ask=lambda p: prompts.append(p) or json.dumps(
                {"answer": {"idea": "Weibull"}}))
        out = bot.ask("fatigue life of a shaft with Basquin's equation")
        self.assertIn("Rules the person linked to these", prompts[0])
        self.assertIn("rel_weibull_analysis", prompts[0])
        self.assertIn("Related rules (unverified):", out)
        self.assertNotIn("قواعد متصلة", out)
        rec = bot.record["messages"][-1]
        self.assertEqual(rec["related"][0]["path"][0], "mat_fatigue_basquin")


class TestTheOrderOfWork(Plus):
    """calc.related_plan: the agent plan, written by Tawjih."""

    def test_the_plan_of_a_request(self):
        start = ["mat_fatigue_basquin"]
        linked = C.related(start, hops=2, top=3)
        plan = C.related_plan(start, linked, [], False)
        self.assertEqual(plan["primary"], "mat_fatigue_basquin")
        self.assertEqual(plan["disciplines"][0], "47")
        self.assertIn("36", plan["disciplines"])
        self.assertTrue(plan["steps"][-1].startswith("One answer"))
        ar = C.related_plan(start, linked, [], True)
        self.assertTrue(ar["steps"][0].startswith("القاعدة الأولى"))
        self.assertIsNone(C.related_plan([], [], []))

    def test_what_a_linked_rule_still_needs(self):
        start = ["energy_pv_sizing"]
        linked = C.related(start)
        plan = C.related_plan(start, linked, [], True)
        self.assertIn("econ_npv_roi", plan["needs"])
        self.assertIn("كلها عدا المطلوب", "\n".join(plan["steps"]))

    def test_in_the_prompt_and_the_record(self):
        prompts = []
        bot = A.Assistant(
            self.root, self.runner, backend="fake",
            ask=lambda p: prompts.append(p) or json.dumps(
                {"answer": {"idea": "Weibull"}}))
        bot.ask("fatigue life of a shaft with Basquin's equation")
        self.assertIn("Tawjih's order of work", prompts[0])
        self.assertIn("1. First rule: mat_fatigue_basquin", prompts[0])
        self.assertEqual(bot.record["messages"][-1]["plan"]["primary"],
                         "mat_fatigue_basquin")

    def test_each_language_in_a_rule(self):
        r = {"id": "x", "ar": "س", "en": "X", "formula": "y = 2*x",
             "pitfalls": "خطأ", "pitfalls_en": "a mistake"}
        self.assertIn("pitfalls: a mistake", C.brief("01.01", r, False))
        self.assertIn("pitfalls: خطأ", C.brief("01.01", r, True))


class TestIRR(unittest.TestCase):
    def test_the_rate_where_npv_is_zero(self):
        got = C.irr([-1000, 300, 400, 500])
        self.assertAlmostEqual(got["irr"], 0.088963, places=5)
        self.assertEqual(got["payback_year"], 3)
        npv = sum(c / (1 + got["irr"]) ** t
                  for t, c in enumerate([-1000, 300, 400, 500]))
        self.assertAlmostEqual(npv, 0, places=2)   # irr rounded to 6
        with self.assertRaises(ValueError):
            C.irr([100, 200])               # no investment
        self.assertAlmostEqual(C.run("econ_irr", {"cash_flows": [
            -100, 110]})["result"]["irr"], 0.1, places=5)
