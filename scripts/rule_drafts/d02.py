# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d02: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

PHYS_RULES_V2 = {
 "phys_work_energy": {
  "rule_id": "phys_work_energy",
  "subtopic_ar": "الديناميكا",
  "subtopic_en": "Dynamics",
  "title_ar": "مبرهنة الشغل والطاقة الحركية",
  "title_en": "Work-Energy Theorem & Kinetic Energy",
  "formula": "W = F * d * cos(theta) ; KE = 0.5 * m * v^2 ; W_net = KE_2 - KE_1",
  "conditions_ar": [
   "الشغل الصافي يساوي تغيّر الطاقة الحركية في غياب فقد غير محسوب."
  ],
  "conditions_en": [
   "Net work equals the change in kinetic energy when no loss is left out."
  ],
  "ai_action_guide_ar": "احسب الطاقة الحركية قبل وبعد ثم اربطها بالشغل المبذول.",
  "ai_action_guide_en": "Compute kinetic energy before and after, then tie it to the work done.",
  "pitfalls_ar": "نسيان زاوية القوة مع الإزاحة أو الشغل السالب للاحتكاك.",
  "pitfalls_en": "Forgetting the force-displacement angle or friction's negative work.",
  "alternatives_ar": [
   "حفظ الطاقة الميكانيكية مع الطاقة الكامنة."
  ],
  "alternatives_en": [
   "Mechanical energy conservation with potential energy."
  ],
  "cross_refs": {
   "x": [
    "mech_newton_2",
    "dyn_impulse_momentum"
   ]
  },
  "math_refs": [
   "vec_dot_product"
  ],
  "keywords": [
   "الطاقة الحركية",
   "الشغل والطاقة",
   "kinetic energy",
   "work-energy theorem",
   "work energy"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified"
 }
}
