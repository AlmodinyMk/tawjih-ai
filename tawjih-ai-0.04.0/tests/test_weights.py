"""Weights for the envelope: trained with the standard library from the
registry, labeled files, the person's word and their cards; never from
what a model wrote; measured against the rules; a suggestion beside them.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import contextlib
import io
import json
import os
from pathlib import Path
from unittest import mock

from test_plus import Plus

from tawjihlib import assistant as A
from tawjihlib import sci
from tawjihlib import weights as W

DATA = Path(__file__).with_name("data")
REQ = str(DATA / "sci_requests.json")
UNSEEN = str(DATA / "sci_requests_unseen.json")
ELEM = str(DATA / "sci_elements.json")
ELEM_UNSEEN = str(DATA / "sci_elements_unseen.json")


class Weights(Plus):
    def train(self, *data):
        w = W.train(self.root, list(data))
        W.save(w, W._path(self.root))
        return W.load(self.root)


class TestTraining(Weights):
    def test_from_the_registry_alone(self):
        w = self.train()
        self.assertEqual(w["format"], W.FORMAT)
        self.assertGreater(w["examples"]["registry"], 2000)
        self.assertEqual(len(w["heads"]["disc"]["prior"]), 41)
        g = W.guess(w, "كيف يعمل المحول الكهربائي؟")
        self.assertEqual(g["parts"][0]["discipline"], "06")

    def test_a_discipline_with_more_words_does_not_pull_others(self):
        # mathematics has many more registry words since its sub-branches:
        # with an even prior, unrelated text stays where it belongs
        w = self.train()
        g = W.guess(w, "What's the weather in Riyadh tomorrow?")
        self.assertEqual(g["parts"][0]["discipline"], "04")
        self.assertTrue(w["heads"]["disc"]["uniform"])

    def test_the_same_examples_give_the_same_file(self):
        a = W.train(self.root, [REQ])
        b = W.train(self.root, [REQ])
        for w in (a, b):
            w.pop("trained_at")
        self.assertEqual(json.dumps(a, sort_keys=True),
                         json.dumps(b, sort_keys=True))

    def test_what_a_model_wrote_is_not_an_example(self):
        replies = ['{"answer": {"summary": "x", "elements": [{"text": '
                   '"مفهوم الجهد", "kind": "rule", "need": "optional"}]}}']
        bot = A.Assistant(self.root, self.runner, backend="fake",
                          ask=lambda p: replies.pop(0))
        bot.ask("ما هو قانون أوم؟")
        self.assertTrue(sci.records(self.root)[-1].get("elements"))
        w = self.train()
        self.assertEqual(w["examples"]["person"], 0)
        self.assertEqual(w["heads"]["kind"]["prior"], {})

    def test_the_persons_correction_is_an_example(self):
        replies = ['{"answer": {"idea": "x"}}']
        bot = A.Assistant(self.root, self.runner, backend="fake",
                          ask=lambda p: replies.pop(0))
        text = "كيف يعمل جهاز الطرد في المصنع؟"
        bot.ask(text)
        rid = bot.record["messages"][0]["location"]["id"]
        self.cli("sci", "fix", rid, "--part", "05", "--stage", "2")
        w = self.train()
        self.assertEqual(w["examples"]["person"], 1)
        self.assertIn("05", w["heads"]["disc"]["prior"])

    def test_cards_teach_the_kinds(self):
        self.cli("card", "new", "قانون أوم", "--part", "06",
                 "--def", "علاقة الجهد بالتيار في المقاومة")
        cid = sorted((Path(self.root) / "sci" / "cards").glob("*.json"))[
            0].stem
        self.cli("card", "add", cid, "law", "الجهد يساوي التيار ضرب "
                 "المقاومة", "--equation", "V = I*R")
        w = self.train()
        self.assertGreater(w["examples"]["cards"], 0)
        self.assertEqual(set(w["heads"]["kind"]["prior"]),
                         {"concept", "rule"})


class TestOutput(Weights):
    def test_the_styles_the_person_chose_are_examples(self):
        sci.record(self.root, {"id": "r-0000a1", "stage": [2], "primary": 2,
                               "parts": []}, "اشرح قانون أوم للطلاب",
                   style="lesson", by="person")
        sci.record(self.root, {"id": "r-0000a2", "stage": [2], "primary": 2,
                               "parts": []}, "اشرح قانون نيوتن",
                   style="structured", by="stage")       # not the person's
        w = self.train()
        self.assertEqual(w["examples"]["styles"], 1)
        self.assertEqual(set(w["heads"]["style"]["prior"]), {"lesson"})
        self.assertEqual(W.guess(w, "اشرح قانون أوم")["style"], "lesson")


class TestMeasured(Weights):
    """Measured on requests and elements not used in training. The floors
    keep what was measured from going back."""

    def test_requests(self):
        w = self.train(REQ, ELEM)
        m = W.evaluate(w, UNSEEN)
        # 0.70 with registry 1.0; registry 1.1 (the sub-branches and the
        # rules of ten disciplines) moved it between 0.675 and 0.725 as the
        # words came in. Kept honest, not tuned on these 40.
        self.assertGreaterEqual(m["weights"]["top1"], 0.65)
        self.assertGreaterEqual(m["weights"]["stage"], 0.95)
        self.assertGreaterEqual(m["both"]["top1"], m["rules"]["top1"])

    def test_elements(self):
        w = self.train(REQ, ELEM)
        e = W.evaluate(w, ELEM_UNSEEN)["elements"]
        self.assertEqual(e["count"], 16)
        self.assertGreater(e["kind"], e["kind_baseline"])
        self.assertIsNotNone(e["need_baseline"])     # said, even when worse

    def test_the_numbers_are_kept_and_go_into_the_card(self):
        code, out, err = self.cli("weights", "train", "--data", REQ,
                                  "--eval", UNSEEN)
        self.assertEqual(code, 0, err)
        self.assertIn("weights", out)
        d = Path(self.dir) / "hf"
        self.assertEqual(self.cli("weights", "export", str(d))[0], 0)
        card = (d / "README.md").read_text(encoding="utf-8")
        self.assertIn("license: cc-by-nc-sa-4.0", card)
        self.assertIn("sci_requests_unseen.json", card)
        self.assertTrue((d / "weights.json").is_file())


class TestBesideTheRules(Weights):
    def test_locate_shows_the_guess_and_keeps_the_rules_place(self):
        before = sci.locate(self.root, "ما هو قانون أوم؟")
        self.assertNotIn("model", before)
        self.train(REQ)
        loc = sci.locate(self.root, "ما هو قانون أوم؟")
        self.assertEqual(loc["model"]["by"], "weights")
        self.assertEqual([p["id"] for p in loc["parts"]],
                         [p["id"] for p in before["parts"]])
        code, out, _ = self.cli("sci", "locate", "ما هو قانون أوم؟")
        self.assertIn("اقتراح الأوزان", out)
        with mock.patch.dict(os.environ, {"TAWJIH_WEIGHTS_OFF": "1"}):
            self.assertNotIn("model", sci.locate(self.root, "ما هو قانون أوم؟"))

    def test_element(self):
        self.train(ELEM)
        code, out, _ = self.cli("weights", "element", "--json",
                                "يجب أن يعمل الجهاز على 12 فولت")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["kind"], "requirement")


class TestFoundInReview(Weights):
    def test_a_broken_file_never_stops_a_request(self):
        d = Path(self.root) / "sci"
        d.mkdir(exist_ok=True)
        (d / "weights.json").write_text("{not json", encoding="utf-8")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            loc = sci.locate(self.root, "ما هو قانون أوم؟")
        self.assertEqual(err.getvalue(), "")
        self.assertNotIn("model", loc)
        self.assertTrue(loc["parts"])
        self.assertNotEqual(self.cli("weights", "show")[0], 0)

    def test_a_correction_carried_to_a_like_request_is_not_a_label(self):
        replies = ['{"answer": {"idea": "x"}}', '{"answer": {"idea": "y"}}']
        bot = A.Assistant(self.root, self.runner, backend="fake",
                          ask=lambda p: replies.pop(0))
        bot.ask("كيف يعمل جهاز الطرد في المصنع؟")
        rid = bot.record["messages"][0]["location"]["id"]
        self.cli("sci", "fix", rid, "--part", "05", "--stage", "2")
        bot.ask("كيف يعمل جهاز الطرد في المصنع الكبير؟")
        self.assertTrue(sci.records(self.root)[-1]["confirmed"])
        w = self.train()
        self.assertEqual(w["examples"]["person"], 1)

    def test_export_keeps_the_persons_words_home(self):
        self.cli("card", "new", "قانون أوم", "--part", "06",
                 "--def", "علاقة الجهد بالتيار")
        self.train()
        d = Path(self.dir) / "hf"
        code, _, err = self.cli("weights", "export", str(d))
        self.assertNotEqual(code, 0)
        self.assertIn("--with-mine", err)
        self.assertEqual(self.cli("weights", "export", str(d),
                                  "--with-mine")[0], 0)
        out = Path(self.dir) / "public.json"
        self.assertEqual(self.cli("weights", "train", "--public", "--out",
                                  str(out))[0], 0)
        self.assertEqual(json.loads(out.read_text(
            encoding="utf-8"))["examples"]["cards"], 0)

    def test_measured_on_what_it_learned_is_said(self):
        code, out, _ = self.cli("weights", "train", "--data", REQ, "--eval",
                                REQ)
        self.assertEqual(code, 0)
        self.assertIn("تدرّبت الأوزان على هذا الملف", out)

    def test_a_changed_registry_is_said(self):
        w = self.train()
        self.assertFalse(W.guess(w, "ما هو قانون أوم؟")["registry_changed"])
        w2 = dict(w, registry="old")
        self.assertTrue(W.guess(w2, "ما هو قانون أوم؟")["registry_changed"])


class TestAPersons(Weights):
    def test_the_assistant_cannot_train_or_export(self):
        with mock.patch.dict(os.environ, {"TAWJIH_ASSISTANT": "1"}):
            self.assertNotEqual(self.cli("weights", "train")[0], 0)
            self.assertNotEqual(self.cli("weights", "export", "x")[0], 0)
        self.assertNotIn("weights", A.ALLOW)

    def test_not_weights_of_another_kind(self):
        p = Path(self.dir) / "other.json"
        p.write_text('{"format": "something-else"}', encoding="utf-8")
        self.assertNotEqual(self.cli("weights", "show", "--weights",
                                     str(p))[0], 0)
        self.assertNotEqual(self.cli("weights", "show")[0], 0)  # none yet
