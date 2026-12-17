"""Concept cards: six fields a card cannot lack, claims with evidence
levels raised only by rules, worked cases checked by the safe evaluator
(a case built to break a limit included), gaps, prerequisites, and the
assistant reading the cards a message names.

The heat case is the one a submitted trainer got wrong: its passing case
never ran (a quote in the assertion broke the script), its overheat case
counted as a failure, and two passes made a law "proven"."""

import json
import os
from unittest import mock

from test_plus import Plus

from tawjihlib import assistant as A
from tawjihlib import cards as K


class Cards(Plus):
    def card(self, *args):
        code, out, err = self.cli("card", *args)
        self.assertEqual(code, 0, err)
        return out

    def heat(self):
        out = self.card("new", "انتقال الحرارة بالحمل", "--en",
                        "Convective heat transfer", "--part", "05.05",
                        "--def", "معدل انتقال الحرارة من سطح إلى مائع",
                        "--def-en", "Rate of heat from a surface to a fluid")
        cid = out.split()[1].rstrip(":")
        self.card("add", cid, "law", "Q = h A (Ts - Ta)", "--equation",
                  "Q = h*A*(Ts - Ta)")
        self.card("add", cid, "assumption", "معامل الحمل h ثابت")
        self.card("add", cid, "limitation", "Ts <= 130")
        return cid


class TestTheCard(Cards):
    def test_six_fields_it_cannot_lack(self):
        cid = self.heat()
        c = K.load(self.root, cid)
        self.assertRegex(c["id"], r"^[0-9a-f]{6}$")
        self.assertEqual((c["part"], c["discipline"], c["section"]),
                         ("05.05", "05", "S2"))
        self.assertIsNone(c["parent"])
        self.assertEqual(c["definition"]["evidence"], "unverified")
        self.assertEqual(c["version"], 4)
        self.assertEqual(c["laws"][0]["equation"]["python"],
                         "h * A * (Ts - Ta)")
        self.assertEqual(c["limitations"][0]["condition"],
                         ["Ts", "<=", "130"])
        self.assertNotEqual(self.cli("card", "new", "x", "--part",
                                     "99.99", "--def", "y")[0], 0)
        self.assertNotEqual(self.cli("card", "new", "x", "--part",
                                     "05.05")[0], 0)        # no definition

    def test_show_list(self):
        cid = self.heat()
        out = self.card("show", cid)
        self.assertIn("انتقال الحرارة", out)
        self.assertIn("غير موثق", out)
        self.assertIn(cid, self.card("list"))
        self.assertIn(cid, self.card("list", "--part", "05"))
        self.assertNotIn(cid, self.card("list", "--part", "06"))
        self.assertIn("Convective", self.card("show", cid, "--lang", "en"))


class TestWorkedCases(Cards):
    def test_a_case_that_agrees_makes_it_computed(self):
        cid = self.heat()
        self.card("case", cid, "--law", "L1", "--inputs",
                  "h=45,A=0.35,Ts=110,Ta=35", "--expect", "1181.25",
                  "--tol", "0.01")
        out = self.card("check", cid)
        self.assertIn("✓ C1 L1  Q = 1181.25, as expected", out)
        law = K.load(self.root, cid)["laws"][0]
        self.assertEqual(law["evidence"], "computed")      # not proven

    def test_a_case_built_to_break_a_limit(self):
        cid = self.heat()
        self.card("case", cid, "--law", "L1", "--inputs",
                  "h=45,A=0.35,Ts=145,Ta=35", "--expect", "violates")
        out = self.card("check", cid)
        self.assertIn("breaks M1, as expected", out)

    def test_a_case_that_disagrees_takes_it_back(self):
        cid = self.heat()
        self.card("case", cid, "--law", "L1", "--inputs",
                  "h=45,A=0.35,Ts=110,Ta=35", "--expect", "1181.25",
                  "--tol", "0.01")
        self.card("check", cid)
        self.card("case", cid, "--law", "L1", "--inputs",
                  "h=45,A=0.35,Ts=120,Ta=35", "--expect", "9999")
        code, out, _ = self.cli("card", "check", cid)
        self.assertEqual(code, 1)
        self.assertIn("not 9999", out)
        self.assertEqual(K.load(self.root, cid)["laws"][0]["evidence"],
                         "unverified")

    def test_inside_the_limit_or_not(self):
        cid = self.heat()
        self.card("case", cid, "--law", "L1", "--inputs",
                  "h=45,A=0.35,Ts=145,Ta=35", "--expect", "1732.5")
        out = self.cli("card", "check", cid)[1]
        self.assertIn("breaks M1", out)             # a number, but out
        self.assertNotEqual(self.cli("card", "case", cid, "--law", "L1",
                                     "--inputs", "h=1", "--expect",
                                     "1")[0], 0)    # needs A, Ts, Ta
        self.assertNotEqual(self.cli("card", "case", cid, "--law", "L9",
                                     "--inputs", "h=1", "--expect",
                                     "1")[0], 0)

    def test_no_code_is_run(self):
        cid = self.heat()
        self.assertNotEqual(self.cli(
            "card", "add", cid, "law", "x", "--equation",
            "Q = __import__('os').system('true')")[0], 0)


class TestEvidence(Cards):
    def test_the_rules(self):
        cid = self.heat()
        self.card("evidence", cid, "A1", "hypothesis")
        self.assertNotEqual(self.cli("card", "evidence", cid, "L1",
                                     "proven")[0], 0)        # no source
        self.assertNotEqual(self.cli("card", "evidence", cid, "L1",
                                     "computed")[0], 0)      # check's
        self.card("evidence", cid, "L1", "proven", "--source",
                  "Incropera, Fundamentals of Heat and Mass Transfer")
        c = K.load(self.root, cid)
        self.assertEqual(c["assumptions"][0]["evidence"], "hypothesis")
        self.assertEqual(c["laws"][0]["evidence"], "proven")
        self.card("evidence", cid, "D", "empirical", "--source", "lab 3")
        self.assertEqual(K.load(self.root, cid)["definition"]["evidence"],
                         "empirical")

    def test_only_a_person(self):
        cid = self.heat()
        with mock.patch.dict(os.environ, {"TAWJIH_ASSISTANT": "builtin"}):
            code, _, err = self.cli("card", "evidence", cid, "L1",
                                    "proven", "--source", "x")
            self.assertNotEqual(code, 0)
            self.assertIn("person", err)
            self.assertEqual(self.cli("card", "show", cid)[0], 0)
        self.assertEqual(self.tool("card", "show", cid)[0], 2)  # not ALLOW


class TestGapsAndOrder(Cards):
    def test_gaps(self):
        cid = self.heat()
        out = self.card("gaps", cid, "--lang", "en")
        self.assertIn("L1 has no worked case", out)
        self.assertIn("no references", out)
        self.assertIn("no source: D, L1, A1, M1", out)

    def test_prerequisites_in_order(self):
        def mk(name, part):
            return self.card("new", name, "--part", part, "--def",
                             name).split()[1].rstrip(":")
        energy = mk("حفظ الطاقة", "02.04")
        heat = mk("انتقال الحرارة", "05.05")
        motor = mk("تبريد المحرك", "06.04")
        self.card("add", heat, "prerequisite", energy)
        self.card("add", motor, "prerequisite", heat)
        out = self.card("order", motor)
        self.assertLess(out.index(energy), out.index(heat))
        self.assertLess(out.index(heat), out.index(motor))
        code, _, err = self.cli("card", "add", energy, "prerequisite",
                                motor)
        self.assertNotEqual(code, 0)
        self.assertIn("go round", err)


class TestInTheAssistant(Cards):
    def test_the_cards_a_message_names(self):
        self.card("new", "قانون أوم", "--en", "Ohm's law", "--part",
                  "06.01", "--def", "الجهد يساوي التيار في المقاومة")
        prompts = []
        replies = [json.dumps({"answer": {"idea": "V = I R"}})]

        def ask(p):
            prompts.append(p)
            return replies.pop(0)
        bot = A.Assistant(self.root, self.runner, backend="fake", ask=ask)
        out = bot.ask("ما هو قانون أوم؟")
        self.assertIn("concept cards", prompts[0])
        self.assertIn("الجهد يساوي التيار في المقاومة (غير موثق)",
                      prompts[0])
        self.assertIn("البطاقات:", out)
        self.assertEqual(len(bot.record["messages"][0]["cards"]), 1)

    def test_a_card_from_an_element(self):
        replies = [json.dumps({"answer": {"summary": "s", "elements": [
            {"id": "a", "text": "قدرة شحن 7 kW", "kind": "requirement",
             "need": "mandatory", "part": "06.07"}]}}, ensure_ascii=False)]
        bot = A.Assistant(self.root, self.runner, backend="fake",
                          ask=lambda p: replies.pop(0))
        bot.ask("أريد تصميم محطة شحن شمسية لسيارة كهربائية")
        rid = bot.record["messages"][0]["location"]["id"]
        out = self.card("from", rid, "E1")
        cid = out.split()[1]
        c = K.load(self.root, cid)
        self.assertEqual(c["part"], "06.07")
        self.assertEqual(c["definition"]["evidence"], "unverified")


class TestTheStyleFromTheCard(Cards):
    def ask(self, message, reply, **kw):
        prompts = []
        replies = [json.dumps({"answer": reply}, ensure_ascii=False)]

        def ask(p):
            prompts.append(p)
            return replies.pop(0)
        bot = A.Assistant(self.root, self.runner, backend="fake", ask=ask,
                          **kw)
        return bot, bot.ask(message), prompts[0]

    def worked(self):
        cid = self.heat()
        self.card("case", cid, "--law", "L1", "--inputs",
                  "h=45,A=0.35,Ts=110,Ta=35", "--expect", "1181.25",
                  "--tol", "0.01")
        self.card("check", cid)
        return cid

    def test_a_lesson_from_the_card(self):
        cid = self.worked()
        bot, out, prompt = self.ask("اشرح انتقال الحرارة بالحمل", {
            "explanation": ["الحرارة تنتقل من الأسخن"],
            "exercise": "احسب Q عند Ts=100"})
        self.assertIn("already written these parts from card %s: example, "
                      "explanation, idea, summary" % cid, prompt)
        self.assertIn("الفكرة\nمعدل انتقال الحرارة من سطح إلى مائع "
                      "(غير موثق)", out)
        self.assertIn("Q = h A (Ts - Ta) (محسوب)", out)
        self.assertIn("الحرارة تنتقل من الأسخن (من النموذج، غير موثق)",
                      out)
        self.assertIn("✓ C1: h=45, A=0.35, Ts=110, Ta=35 — Q = 1181.25، "
                      "كما هو متوقع", out)
        self.assertIn("من البطاقة: الفكرة، الشرح، مثال، للتذكر · من "
                      "النموذج: الشرح، تمرين · لم يُكتب: رسم توضيحي", out)
        self.assertNotIn("لم يُغطَّ: المفاهيم", out)    # the card covers
        e = bot.record["messages"][0]
        self.assertEqual(e["from_card"], ["example", "explanation", "idea",
                                          "summary"])

    def test_a_table_keeps_the_model_rows_apart(self):
        self.worked()
        _, out, _ = self.ask("انتقال الحرارة بالحمل على شكل جدول", {
            "summary": "s", "table": [["a", "b"], ["تجربة", "x"]]})
        self.assertRegex(out, r"قانون\s+Q = h A \(Ts - Ta\)\s+محسوب")
        self.assertRegex(out, r"تجربة\s+x\s+من النموذج، غير موثق")
        self.assertIn("من البطاقة: الجدول ·", out)

    def test_the_persons_style_still_comes_first(self):
        self.worked()
        bot, out, _ = self.ask("انتقال الحرارة بالحمل على شكل مختصر", {
            "answer": ""})
        self.assertEqual(bot.record["messages"][0]["style"], "brief")
        self.assertIn("معدل انتقال الحرارة من سطح إلى مائع (غير موثق)", out)

    def test_no_card_no_filling(self):
        _, out, prompt = self.ask("اشرح انتقال الحرارة بالحمل", {
            "idea": "x"})
        self.assertNotIn("already written", prompt)
        self.assertNotIn("من البطاقة", out)


TEXT = ("يُعرَّف التسارع بأنه معدل تغير السرعة، ويرمز له a.\n\n"
        "ينص قانون نيوتن الثاني على أن القوة تساوي الكتلة مضروبة في "
        "التسارع: $F = m a$ حيث F القوة و m الكتلة و a التسارع.\n")


class TestDrafts(Cards):
    def test_from_text_staged_and_unverified(self):
        out = self.card("draft", "--text", TEXT)
        self.assertIn("2 draft(s) staged", out)
        ds = K.load_drafts(self.root)
        self.assertTrue(str(K._drafts_file(self.root)).startswith(
            str(self.root / "stage")))
        law = next(d for d in ds if d["equation"])
        self.assertEqual(law["equation"], "F = m * a")
        self.assertTrue(all(d["evidence"] == "unverified" and
                            d["state"] == "staged" for d in ds))
        self.assertIn("text given", law["source"])
        self.assertEqual(K.all_cards(self.root), [])   # nothing made yet
        self.assertIn("0 draft(s)", self.card("draft", "--text", TEXT))

    def test_from_any_source(self):
        self.fill("1", reading=TEXT)
        self.assertIn("2 draft(s)", self.card("draft", "--file", "1"))
        doc = self.root / "paper.md"
        doc.write_text(TEXT.replace("نيوتن", "نيوتن للحركة"),
                       encoding="utf-8")
        self.assertIn("draft(s) staged", self.card("draft", "--doc",
                                                   str(doc)))
        self.assertNotEqual(self.cli("card", "draft")[0], 0)  # one source

    def test_accept_into_a_card_or_reject(self):
        self.card("draft", "--text", TEXT)
        ds = K.load_drafts(self.root)
        law = next(d for d in ds if d["equation"])
        dfn = next(d for d in ds if not d["equation"])
        out = self.card("accept", law["id"], "--part", "02.01")
        cid = out.split("card ")[1].split()[0]
        c = K.load(self.root, cid)
        self.assertEqual(c["laws"][0]["equation"]["python"], "m * a")
        self.assertEqual(c["laws"][0]["evidence"], "unverified")
        self.assertIn("text given", c["definition"]["source"])
        self.card("reject", dfn["id"])
        self.assertEqual({d["state"] for d in K.load_drafts(self.root)},
                         {"accepted", "rejected"})
        self.assertNotEqual(self.cli("card", "accept", law["id"])[0], 0)
        with mock.patch.dict(os.environ, {"TAWJIH_ASSISTANT": "builtin"}):
            self.assertNotEqual(self.cli("card", "reject", "D0000")[0], 0)

    def test_by_a_model_in_windows(self):
        self.assertEqual(len(K.windows("a. " * 2000, 1000, 100)), 7)
        self.assertNotEqual(self.cli("card", "draft", "--text", TEXT,
                                     "--ai", "--window", "100")[0], 0)
        seen = []

        def fake(st, src):
            seen.append(src["text"])
            return [{"id": "L1", "kind": "law", "name": "", "text":
                     "القوة تساوي الكتلة في التسارع F = m*a", "where": "",
                     "equation": {"left": "F", "python": "m * a",
                                  "formula": "F = m*a"},
                     "defines": ["F"], "conditions": []}], 0
        with mock.patch.object(K, "laws_by_model", fake):
            out = self.card("draft", "--text", "x. " * 900, "--ai",
                            "--window", "1000", "--overlap", "100")
        self.assertGreater(len(seen), 2)
        self.assertIn("1 draft(s) staged", out)      # one, not one a window
        self.assertEqual(K.load_drafts(self.root)[0]["by"], "model")


class TestDataset(Cards):
    def test_only_what_is_checked(self):
        cid = self.heat()
        self.card("case", cid, "--law", "L1", "--inputs",
                  "h=45,A=0.35,Ts=110,Ta=35", "--expect", "1181.25",
                  "--tol", "0.01")
        self.card("case", cid, "--law", "L1", "--inputs",
                  "h=45,A=0.35,Ts=145,Ta=35", "--expect", "violates")
        out = self.root / "d.jsonl"
        code, text, _ = self.cli("dataset", "--source", "cards", "-o",
                                 str(out))
        self.assertEqual(code, 0)
        self.assertIn("0 example(s)", text)          # nothing checked yet
        self.assertIn("never taught", text)
        self.card("check", cid)
        text = self.cli("dataset", "--source", "cards", "-o", str(out),
                        "--meta")[1]
        rows = [json.loads(x) for x in out.read_text(
            encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 3)               # the law and 2 cases
        qs = " ".join(r["messages"][0]["content"] for r in rows)
        ans = " ".join(r["messages"][1]["content"] for r in rows)
        self.assertIn("احسب Q", qs)
        self.assertIn("Q = 1181.25", ans)
        self.assertIn("ضمن الحدود", qs)
        self.assertNotIn("معدل انتقال الحرارة", ans)  # definition unverified
        self.assertTrue(all(r["meta"]["evidence"] == "computed"
                            for r in rows))
        man = json.loads((self.root / "d.jsonl.manifest.json").read_text(
            encoding="utf-8"))
        self.assertEqual(man["source"], "cards")
        self.assertIn("card " + cid, man["from"])
        # a higher bar leaves the computed out
        self.cli("dataset", "--source", "cards", "-o", str(out),
                 "--min-level", "proven")
        self.assertEqual(out.read_text(encoding="utf-8"), "")
        self.card("evidence", cid, "D", "proven", "--source", "Incropera")
        self.cli("dataset", "--source", "cards", "-o", str(out),
                 "--min-level", "proven")
        self.assertIn("معدل انتقال الحرارة", out.read_text(encoding="utf-8"))
