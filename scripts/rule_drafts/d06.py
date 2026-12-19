# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d06: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

EE_RULES_V2 = {
 "ee_three_phase_power": {
  "rule_id": "ee_three_phase_power",
  "subtopic_ar": "التيار المتردد والمستمر",
  "subtopic_en": "AC and DC",
  "title_ar": "القدرة في الأنظمة ثلاثية الطور",
  "title_en": "Three-Phase Power (Balanced)",
  "formula": "P = sqrt(3) * V_L * I_L * PF ; S = sqrt(3) * V_L * I_L",
  "conditions_ar": [
   "النظام متوازن، وV_L جهد الخط وI_L تيار الخط."
  ],
  "conditions_en": [
   "Balanced load; V_L is line voltage and I_L line current."
  ],
  "ai_action_guide_ar": "حوّل بين جهد الطور والخط (V_L = √3 V_ph في توصيلة النجمة) قبل التعويض.",
  "ai_action_guide_en": "Convert phase and line values (V_L = √3 V_ph in star) before substituting.",
  "pitfalls_ar": "الخلط بين قيم الطور وقيم الخط.",
  "pitfalls_en": "Mixing phase and line quantities.",
  "alternatives_ar": [
   "طريقة الواطميترين للأحمال غير المتوازنة."
  ],
  "alternatives_en": [
   "Two-wattmeter method for unbalanced loads."
  ],
  "cross_refs": {
   "x": [
    "ee_ac_power_triangle",
    "energy_power_factor",
    "ee_short_circuit_fault"
   ]
  },
  "math_refs": [
   "radical_exp_conversion"
  ],
  "keywords": [
   "ثلاثية الطور",
   "القدرة ثلاثية الطور",
   "three-phase power",
   "three phase"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "V_L": {
    "type": "float"
   },
   "I_L": {
    "type": "float"
   },
   "PF": {
    "type": "float"
   }
  }
 }
}
