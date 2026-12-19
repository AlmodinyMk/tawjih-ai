# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d14: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

SE_RULES_V2 = {
 "se_cocomo_effort": {
  "rule_id": "se_cocomo_effort",
  "subtopic_ar": "تحليل المتطلبات",
  "subtopic_en": "Requirements Analysis",
  "title_ar": "تقدير الجهد بنموذج COCOMO الأساسي",
  "title_en": "Basic COCOMO Effort & Schedule Estimation",
  "formula": "Effort = a * KLOC^b ; Time = c * Effort^d",
  "conditions_ar": [
   "معاملات a,b,c,d حسب نمط المشروع (عضوي 2.4,1.05,2.5,0.38)."
  ],
  "conditions_en": [
   "a,b,c,d by project mode (organic 2.4, 1.05, 2.5, 0.38)."
  ],
  "ai_action_guide_ar": "قدّر الحجم بالأسطر أو النقاط الوظيفية ثم احسب الجهد بالشهر-شخص.",
  "ai_action_guide_en": "Estimate size in KLOC or function points, then effort in person-months.",
  "pitfalls_ar": "الاعتماد على تقدير حجم غير معاير أو نسيان معاملات التعديل.",
  "pitfalls_en": "Trusting an uncalibrated size estimate or skipping cost drivers.",
  "alternatives_ar": [
   "COCOMO II أو نقاط الوظائف أو تقدير الخبراء (Wideband Delphi)."
  ],
  "alternatives_en": [
   "COCOMO II, function points, or Wideband Delphi."
  ],
  "cross_refs": {
   "x": [
    "se_defect_density",
    "pm_area_cost",
    "csys_conway_law_org"
   ]
  },
  "math_refs": [
   "exp_power_of_power"
  ],
  "keywords": [
   "cocomo",
   "تقدير الجهد",
   "effort estimation",
   "kloc"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "a": {
    "type": "float"
   },
   "KLOC": {
    "type": "float"
   },
   "b": {
    "type": "float"
   }
  }
 }
}
