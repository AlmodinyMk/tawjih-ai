# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d38: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

ECON_RULES_V2 = {
 "econ_irr": {
  "rule_id": "econ_irr",
  "subtopic_ar": "معدل العائد الداخلي",
  "subtopic_en": "Internal Rate of Return",
  "title_ar": "معدل العائد الداخلي IRR",
  "title_en": "Internal Rate of Return (IRR)",
  "formula": "0 = sum CF_t / (1 + IRR)^t",
  "conditions_ar": [
   "التدفقات تبدأ باستثمار سالب ثم عوائد؛ تغيّر الإشارة مرة واحدة لضمان حل وحيد."
  ],
  "conditions_en": [
   "Flows start with a negative investment; one sign change gives a single root."
  ],
  "ai_action_guide_ar": "قارن IRR بتكلفة رأس المال (MARR): يُقبل المشروع إذا IRR > MARR.",
  "ai_action_guide_en": "Compare IRR with the cost of capital (MARR): accept when IRR > MARR.",
  "pitfalls_ar": "المفاضلة بين مشاريع متنافية بـ IRR وحده بدل NPV.",
  "pitfalls_en": "Ranking mutually exclusive projects by IRR alone instead of NPV.",
  "alternatives_ar": [
   "MIRR أو NPV عند تعدد تغيّر الإشارة."
  ],
  "alternatives_en": [
   "MIRR or NPV when signs change more than once."
  ],
  "cross_refs": {
   "x": [
    "econ_npv_roi",
    "econ_payback",
    "econ_time_value_money",
    "econ_sensitivity_risk"
   ]
  },
  "math_refs": [
   "num_bisection",
   "seq_geometric"
  ],
  "keywords": [
   "معدل العائد الداخلي",
   "irr",
   "internal rate of return",
   "marr"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified"
 }
}
