"""Concept cards for the questions Tawjih answered wrong, to measure what
cards do: the same questions asked again, the cards now beside them.

    python bench/judge_cards.py PROJECT        make the four cards
    python tawjih.py -p PROJECT judge run ../bench/judge_questions_cards.json \
        --tawjih ... --name cards                     ask the four again

In the first run with qwen3:4b-instruct (2026-12-17) these four failed:
q01 Ohm's law, q05 Newton's second law, q06 the transformer, q07 the first
law of thermodynamics. Each card holds the definition, the law with its
equation, a worked case (which raises the law to computed), and the
limits the answers got wrong. Cards already in the project (by name) are
left as they are. Four questions are an example, not a measure: read the
change as a hint until more are asked.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAWJIH = HERE.parent / "tawjih-ai-0.04.0" / "tawjih.py"

CARDS = [
    {"ar": "قانون أوم", "en": "Ohm's law", "part": "06.01",
     "def": "الجهد بين طرفي موصل يساوي التيار المار فيه مضروباً في مقاومته.",
     "def_en": "The voltage across a conductor equals the current through "
               "it times its resistance.",
     "law": ("الجهد يساوي التيار مضروباً في المقاومة", "V = I*R"),
     "assumptions": ["الموصل أومي ودرجة حرارته ثابتة"],
     "limitations": ["لا ينطبق على العناصر غير الأومية مثل الثنائي"],
     "case": ("I=2,R=5", "10")},
    {"ar": "قانون نيوتن الثاني", "en": "Newton's second law",
     "part": "02.01",
     "def": "القوة المحصلة المؤثرة في جسم تساوي كتلته مضروبة في تسارعه، "
            "والتسارع في اتجاه القوة المحصلة.",
     "def_en": "The net force on a body equals its mass times its "
               "acceleration, in the direction of the net force.",
     "law": ("القوة المحصلة تساوي الكتلة مضروبة في التسارع", "F = m*a"),
     "assumptions": ["الكتلة ثابتة، والسرعة أقل كثيراً من سرعة الضوء"],
     "limitations": ["الكتلة لا تتغير بتغير التسارع: لكتلة ثابتة يزداد "
                     "التسارع بزيادة القوة المحصلة"],
     "case": ("m=2,a=3", "6")},
    {"ar": "المحول الكهربائي", "en": "electrical transformer",
     "part": "06.06",
     "def": "جهاز يرفع الجهد المتردد أو يخفضه بالحث الكهرومغناطيسي بين "
            "ملفين على قلب حديدي.",
     "def_en": "A device that steps an alternating voltage up or down by "
               "electromagnetic induction between two coils on an iron core.",
     "law": ("نسبة جهد الثانوي إلى الابتدائي تساوي نسبة عدد لفاتهما",
             "Vs = Vp*Ns/Np"),
     "assumptions": ["محول مثالي بلا فقد"],
     "limitations": ["لا يعمل على التيار المستمر",
                     "لا يغيّر التردد: تردد الخرج يساوي تردد الدخل"],
     "case": ("Vp=220,Ns=50,Np=500", "22")},
    {"ar": "القانون الأول للديناميكا الحرارية",
     "en": "first law of thermodynamics", "part": "02.04",
     "def": "الطاقة لا تفنى ولا تُستحدث: التغير في الطاقة الداخلية لنظام "
            "يساوي الحرارة المضافة إليه ناقص الشغل الذي يبذله.",
     "def_en": "Energy is conserved: the change in a system's internal "
               "energy equals the heat added to it minus the work it does.",
     "law": ("التغير في الطاقة الداخلية يساوي الحرارة ناقص الشغل",
             "dU = Q - W"),
     "assumptions": ["W هو الشغل الذي يبذله النظام على محيطه"],
     "limitations": ["الطاقة الكلية ثابتة في النظام المعزول فقط؛ النظام "
                     "المغلق يتبادل الطاقة مع محيطه حرارةً وشغلاً"],
     "case": ("Q=100,W=40", "60")},
]


def tawjih(project, *args):
    r = subprocess.run([sys.executable, str(TAWJIH), "-p", project] +
                       list(args), capture_output=True, text=True,
                       encoding="utf-8")
    if r.returncode:
        sys.exit("tawjih %s: %s" % (" ".join(args[:2]),
                                    (r.stderr or r.stdout).strip()))
    return r.stdout


def main():
    if len(sys.argv) != 2:
        sys.exit("python bench/judge_cards.py PROJECT")
    project = sys.argv[1]
    have = tawjih(project, "card", "list")
    for c in CARDS:
        if c["ar"] in have:
            print("already there: %s" % c["ar"])
            continue
        out = tawjih(project, "card", "new", c["ar"], "--en", c["en"],
                     "--part", c["part"], "--def", c["def"],
                     "--def-en", c["def_en"])
        m = re.search(r"card (\w+):", out)
        if not m:
            sys.exit("no card id in: %s" % out)
        cid = m.group(1)
        text, eq = c["law"]
        tawjih(project, "card", "add", cid, "law", text, "--equation", eq)
        for a in c["assumptions"]:
            tawjih(project, "card", "add", cid, "assumption", a)
        for x in c["limitations"]:
            tawjih(project, "card", "add", cid, "limitation", x)
        inputs, expect = c["case"]
        tawjih(project, "card", "case", cid, "--law", "L1", "--inputs",
               inputs, "--expect", expect)
        print(tawjih(project, "card", "check", cid).strip())
        print("made %s: %s" % (cid, c["ar"]))


if __name__ == "__main__":
    main()
