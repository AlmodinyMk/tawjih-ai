# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d34: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

PMM_RULES_V2 = {
 "pm_meth_iterative": {
  "rule_id": "pm_meth_iterative",
  "subtopic_ar": "التطوير التكراري",
  "subtopic_en": "Iterative Development",
  "title_ar": "التطوير التكراري وتقليل عدم اليقين بالدورات",
  "title_en": "Iterative Development & Uncertainty Reduction",
  "formula": "iterations = ceil(scope / velocity)",
  "conditions_ar": [
   "كل دورة تعيد العمل على المنتج كله بعمق أكبر."
  ],
  "conditions_en": [
   "Each cycle reworks the whole product in more depth."
  ],
  "ai_action_guide_ar": "حدّد طول الدورة ثابتاً وقِس السرعة الفعلية قبل التنبؤ بالدورات المتبقية.",
  "ai_action_guide_en": "Fix the cycle length and measure real velocity before forecasting.",
  "pitfalls_ar": "دورات بلا مخرج قابل للاختبار.",
  "pitfalls_en": "Cycles with no testable output.",
  "alternatives_ar": [
   "التطوير التزايدي أو الحلزوني (Boehm)."
  ],
  "alternatives_en": [
   "Incremental or the spiral model (Boehm)."
  ],
  "cross_refs": {
   "x": [
    "pm_meth_agile",
    "pm_meth_hybrid",
    "pm_area_cost"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "التطوير التكراري",
   "iterative development",
   "iteration",
   "velocity"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "scope": {
    "type": "float"
   },
   "velocity": {
    "type": "float"
   }
  }
 },
 "pm_meth_incremental": {
  "rule_id": "pm_meth_incremental",
  "subtopic_ar": "التطوير التزايدي",
  "subtopic_en": "Incremental Development",
  "title_ar": "التسليم التزايدي بأجزاء وظيفية متتالية",
  "title_en": "Incremental Delivery of Working Slices",
  "formula": "value_delivered(k) = sum of value of increments 1..k",
  "conditions_ar": [
   "كل زيادة تضيف جزءاً عاملاً فوق السابق دون إعادته."
  ],
  "conditions_en": [
   "Each increment adds a working slice on top of the last."
  ],
  "ai_action_guide_ar": "رتّب الزيادات بالقيمة والمخاطرة: الأعلى قيمة والأخطر أولاً.",
  "ai_action_guide_en": "Order increments by value and risk: highest first.",
  "pitfalls_ar": "زيادات تعتمد على معمارية لم تُثبّت بعد.",
  "pitfalls_en": "Increments that rely on an unsettled architecture.",
  "alternatives_ar": [
   "الإصدار الأدنى القابل للحياة (MVP)."
  ],
  "alternatives_en": [
   "Minimum viable product (MVP)."
  ],
  "cross_refs": {
   "x": [
    "pm_meth_agile",
    "pm_meth_iterative",
    "int_component_integration"
   ]
  },
  "math_refs": [
   "seq_arithmetic"
  ],
  "keywords": [
   "التطوير التزايدي",
   "incremental development",
   "increment",
   "mvp"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified"
 },
 "pm_stage_gate": {
  "rule_id": "pm_stage_gate",
  "subtopic_ar": "بوابات المراحل",
  "subtopic_en": "Stage Gates",
  "title_ar": "نموذج بوابات المراحل وقرار المتابعة",
  "title_en": "Stage-Gate Go/Kill Decision",
  "formula": "Go if score >= threshold ; score = sum(w_i * s_i)",
  "conditions_ar": [
   "كل بوابة تقرّر: متابعة، إيقاف، تعليق، أو إعادة عمل، بمعايير معلنة مسبقاً."
  ],
  "conditions_en": [
   "Each gate decides go, kill, hold or recycle on criteria set in advance."
  ],
  "ai_action_guide_ar": "ثبّت المعايير والأوزان قبل البوابة واربطها بالجدوى والمخاطر.",
  "ai_action_guide_en": "Fix criteria and weights before the gate; tie them to feasibility and risk.",
  "pitfalls_ar": "بوابات شكلية لا توقف أي مشروع.",
  "pitfalls_en": "Gates that never kill anything.",
  "alternatives_ar": [
   "البوابات المرنة (Agile-Stage-Gate)."
  ],
  "alternatives_en": [
   "Agile-Stage-Gate hybrids."
  ],
  "cross_refs": {
   "x": [
    "or_mcda_wsm",
    "econ_npv_roi",
    "rd_inn_trl",
    "pm_fund_lifecycle"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "بوابات المراحل",
   "stage gate",
   "go kill",
   "gate review"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified"
 }
}
