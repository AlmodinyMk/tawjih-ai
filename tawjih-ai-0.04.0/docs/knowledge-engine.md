# The scientific and technical knowledge engine: goals and where they stand · محرك المعرفة العلمية والتقنية: الأهداف وحالتها

The goals set for the engine (the executive worksheet, the list of 9
sections and 40 disciplines (56 today), the 24-field concept card, the five engines,
and the later requests), each with what holds it today. Keep this list
current: change a goal's state when its work is merged.

الأهداف التي وُضعت للمحرك (ورقة العمل التنفيذية، وقائمة الأقسام التسعة والتخصصات الأربعين،
وبطاقة المفهوم ذات الحقول الأربعة والعشرين، والمحركات الخمسة، وما طُلب بعدها)، ومع كل هدف ما
يحققه اليوم. حدّث هذه القائمة: غيّر حالة الهدف حين يُدمج عمله.

## The goals · الأهداف

| # | Goal · الهدف | State · الحالة | Where · أين |
|---|---|---|---|
| 1 | A request knows its place in the wrapping: its stage (framing, grounding, doing) · يعرف الطلب محله من مراحل التغليف | done · تم | `sci`, PR #8 |
| 2 | …and its parts: the 9 sections, 40 disciplines, 357 branches, with fixed numbers and links · وأجزاءه من السجل وروابطها | done · تم | `sci_registry.json`, PR #8 |
| 3 | The output in the template the person chooses, among the ten; else the one for the stage · المخرج بالقالب المختار من العشرة، وإلا قالب المرحلة | done · تم | `styles.pick_style_by`, PR #8 |
| 4 | The request's elements: kind (concept, fundamental, requirement, clause, rule), need (mandatory, optional, alternative), stage, links · عناصر الطلب: النوع والإلزام والمحل والارتباط | done · تم | `sci.check_elements`, PR #9 |
| 5 | Control and development, independent of the stages and working on them · التحكم والتطوير، مستقل عن المراحل ويعمل عليها | done · تم | `track`, PR #10 |
| 6 | The concept card · بطاقة المفهوم | in part (16 of 24 fields) · جزئياً (16 من 24) | `cards`, PR #11 — see below |
| 7 | The template's sections filled from the card's fields (lesson: idea ← definition …) · ملء أقسام القالب من حقول البطاقة | done · تم | `cards.FILL`, `cards.merge`, PR #12 |
| 8 | Prerequisite Knowledge Engine · محرك المتطلبات السابقة | done · تم | `card order`, registry `requires` |
| 9 | Knowledge Gap Engine · محرك الفجوات | done · تم | `card gaps`, `sci.missing` |
| 10 | Evidence Confidence Engine · محرك موثوقية الأدلة | done · تم | `cards` levels, raised only by rules |
| 11 | Multidisciplinary Mapping Engine · محرك الربط بين التخصصات | in part · جزئياً | several parts per request, `shared` and `applied_in` links; no deeper mapping yet |
| 12 | Scientific Contradiction Engine (a real contradiction told from different assumptions) · محرك التعارض | not yet · لم يُبنَ | needs cards with recorded assumptions first |
| 13 | Learning by doing: worked cases, a case built to fail, lessons; drafts read from any text · التعلم بالتطبيق، ومسودات من أي نص | done · تم | `card case`, `card check`, `card draft` (by rules, or a model in windows), PR #11, #13 |
| 14 | Training data only from what was verified and approved · بيانات تدريب مما تحقق ووُوفق عليه فقط | done · تم | `dataset --source cards`, PR #13 |
| 15 | Arabic and English throughout · اللغتان في كل شيء | done · تم | |
| 16 | A0 Lite places requests too · أن يحدد A0 Lite محل الطلب أيضاً | waiting for the person · ينتظر قرارك | it widens what the assistant may do |
| 17 | Measured with a real model on the person's computer · القياس بنموذج حقيقي على جهاز صاحب المشروع | waiting for the person · ينتظر تشغيلك | `bench/real_eval.py`, 12 tasks |
| 18 | The labeled requests reviewed by the person · مراجعة الطلبات المصنفة | waiting for the person · ينتظر مراجعتك | `tests/data/` |
| 19 | Web search across engines (Exa; a chain within the policy; stop, next or local on a failure; merged; full text), each result unverified · البحث عبر عدة محركات، وكل نتيجة غير موثقة | done · تم | `research`, PR #12 |
| 20 | The envelope's weighted input and output system: input (stage, discipline, branch; element kind and need) and output (the answer's style), trained from verified examples, measured against the rules · نظام الإدخال والإخراج في التغليف بالأوزان | done, growing with the person's corrections · تم، ويكبر بتصحيحاتك | `weights`; the paper `docs/weights-paper.md` (`_ar`), `bench/weights_cv.py` |
| 21 | A measured judge that tests Tawjih AI: verdicts unverified, the judge measured against the person's labels (agreement, kappa, position, length, its own model) · مُقيِّم مقاس يختبر توجيه الذكي | done · تم | `judge` |
| — | The path language · لغة المسارات | postponed by the person · أجّلتها | |

## The 24 fields of the card · حقول البطاقة الأربعة والعشرون

| Field · الحقل | State · الحالة |
|---|---|
| Concept ID, Domain, Discipline, Parent Concept, Definition, Version | held (the six a card cannot lack) · موجودة (الستة الإلزامية) |
| Laws, Equations, Assumptions, Limitations, Applications, References, Evidence (per claim), Verification (worked cases), Dependencies (prerequisites) | held · موجودة |
| Relations | in part: the registry's links and prerequisites · جزئياً |
| Subconcepts, Attributes, Types, Principles, Theories, Models, Methods, Requirements | to come · لم تُبنَ |

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny ·
CC-BY-NC-SA-4.0
