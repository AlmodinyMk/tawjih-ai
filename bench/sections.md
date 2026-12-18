## 6. Finding a request's rules · إيجاد قواعد الطلب

`python bench/calc_match.py` on `tests/data/calc_requests.json`: 116
requests written by hand, Arabic and English, half with a rule (typos,
another word order, attached pronouns, everyday wording), half naming no
rule though they use a registry word (طلب, قراءة, انكسار, power, cell,
resistance). The gate is chosen on the tune half only (`--tune`).

| | tune: top1 | wrong on no-rule | held out: top1 | wrong on no-rule |
|---|---|---|---|---|
| by place and phrases (before) | 25/30 | 9/30 | 18/28 | 5/28 |
| hybrid with the gate | 28/30 | 0/30 | 27/28 | 0/28 |

The held-out half was measured clean once at 24/28 (3 wrong); its
mistakes were then looked at, and a third path in the gate was added for
an older case (Nernst), its threshold chosen on the tune half: 27/28
since, a held-out half no longer untouched. A review then found that a
rule's single words (جودة, quality) counted outside the request's
discipline, against a rule set earlier: put back, the wrong ones went to
0/30 and 0/28 and the gate, chosen again on the tune half, stayed the
same. 58 requests each way are few: a difference of two is not
significant.

على 116 طلباً كتبتها باليد بالعربية والإنجليزية، نصفها له قاعدة ونصفها لا قاعدة له مع
أنه يستعمل كلمة من السجل. البوابة تُختار على نصف الضبط وحده. على النصف المحجوز صارت
الإصابة الأولى 27 من 28 بعد 18، والخطأ على ما لا قاعدة له 0 من 28 بعد 5 (كان 3 قبل أن
تكشف المراجعة أن الكلمة المفردة للقاعدة، مثل «جودة»، كانت تُحسب خارج تخصص الطلب خلافاً
لقاعدة وُضعت من قبل؛ وبعد إعادتها لم تتغير البوابة عند إعادة ضبطها على نصف الضبط). وكان أول قياس
نظيف له 24 من 28، ثم نُظر في أخطائه وأضيف طريق ثالث للبوابة لحالة قديمة (نيرنست) اختيرت
عتبته على نصف الضبط: فلم يعد النصف المحجوز بكراً تماماً. والطلبات قليلة: فرق طلبين ليس دالاً.

## 7. Tawjih's assistant on the rule questions, with a real model · مساعد توجيه على أسئلة القواعد بنموذج حقيقي

The first run with a real model, on 2026-12-18: `judge run --tawjih` on
`bench/judge_questions_rules.json` (Arabic, r01-r30) and
`bench/judge_questions_rules_en.json` (the same thirty in English,
e01-e30). The assistant: qwen3:4b-instruct through Ollama, on a laptop's
CPU (Intel Iris graphics, no GPU used). The judge: a Gemini model. Both
runs were stopped early: Gemini was overloaded, then the key's daily
quota ran out (HTTP 429). So this is a first look, not a measure.

| | Answered | Judged by Gemini | Pass | Fail |
|---|---|---|---|---|
| Arabic (`rules`) | 2 | 2 | 0 | 2 |
| English (`rules_en`) | 8 | 3 | 2 | 1 |

Answers took 52 to 130 s each on the CPU; the judge 14 to 464 s. The
answers left without a verdict are kept, for `--resume`.

What the answers showed: Tawjih placed every one at the right branch and
gave the right rule to the model, but the model gave the number only on
short sums (e02, e04, e06, e08). Where the working was longer (the
interquartile range, OEE, Cp and Cpk, Ohm's law) it wrote a lesson with
no number, in the style chosen for the stage; e07 named the command that
computes the rule instead of its result. Two English answers were written
in Arabic under English headings, and the line above an answer joined
its English parts with an Arabic comma.

What changed after it (pull request #27): Tawjih computes the request's
own numbers before the model writes (`calc.solved`), writes the computed
line under the answer itself, gives a request with numbers and a question
the style *Worked problem*, tells the model the request's language, and
keeps each language apart. Tawjih's part of that, measured with a reader
that copies each number right (`python bench/calc_solved.py`): 16 of the
30 English questions are computed, each equal to its reference; 14
without Pint, which reads `200 GPa` and `1 MHz`. Of the other 14: 5 ask
for no number, 6 find no rule (e07, e11, e19, e21, e27, e30), one finds
the wrong rule (e10), and two have formulas Tawjih does not read (F1 by
other names, Amdahl). Whether the small model copies the numbers right is
not measured yet: that is the next run, `rules2` and `rules_en2`.

أول تشغيل بنموذج حقيقي في 2026-12-18: `judge run --tawjih` على الأسئلة الثلاثين بالعربية
وبالإنجليزية. المساعد qwen3:4b-instruct عبر Ollama على معالج حاسوب محمول (كرت Intel
Iris، بلا كرت شاشة مستعمل)، والمُقيِّم نموذج من Gemini. وأُوقف التشغيلان مبكراً: ازدحم
Gemini ثم نفدت حصة المفتاح اليومية (HTTP 429). فهذه نظرة أولى لا قياس.

| | أُجيب | حكم عليه Gemini | نجح | فشل |
|---|---|---|---|---|
| بالعربية (`rules`) | 2 | 2 | 0 | 2 |
| بالإنجليزية (`rules_en`) | 8 | 3 | 2 | 1 |

أخذت الإجابة 52 إلى 130 ثانية على المعالج، والمُقيِّم 14 إلى 464 ثانية، والإجابات التي
بلا حكم محفوظة لـ`--resume`.

وما أظهرته الإجابات: عيّن توجيه الفرع الصحيح في كل سؤال وأعطى النموذج القاعدة الصحيحة،
لكن النموذج لم يعطِ الرقم إلا في الحسابات القصيرة (e02 وe04 وe06 وe08). وحيث طال الحساب
(المدى الربيعي، وOEE، وCp وCpk، وقانون أوم) كتب شرحاً بلا رقم بالقالب الذي اختير للمرحلة،
وفي e07 ذكر أمر الحساب بدل ناتجه. وكُتبت إجابتان إنجليزيتان بالعربية تحت عناوين
إنجليزية، وجُمعت أجزاء سطر المحل الإنجليزي بفاصلة عربية.

وما تغيّر بعده (طلب الدمج 27): يحسب توجيه أرقام الطلب قبل أن يكتب النموذج، ويكتب سطر
الحساب تحت الجواب بنفسه، ويعطي الطلب الذي فيه أرقام وسؤال قالب «حل مسألة»، ويخبر النموذج
بلغة الطلب، ويفصل كل لغة عن الأخرى. ونصيب توجيه من ذلك، بقارئ ينسخ كل رقم صحيحاً
(`python bench/calc_solved.py`): 16 من الأسئلة الإنجليزية الثلاثين تُحسب، وكل ناتج يساوي
مرجعه؛ و14 بلا Pint الذي يقرأ `200 GPa` و`1 MHz`. ومن الأربعة عشر الباقية: 5 لا تسأل عن
رقم، و6 لا يجد لها قاعدة (e07 وe11 وe19 وe21 وe27 وe30)، وواحد يجد له قاعدة خاطئة (e10)،
واثنان صيغتهما لا يقرؤها توجيه (F1 بأسماء أخرى، وأمدال). أما هل ينسخ النموذج الصغير الأرقام
صحيحة فلم يُقس بعد: ذلك التشغيل التالي، `rules2` و`rules_en2`.
