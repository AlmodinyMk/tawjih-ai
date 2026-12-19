# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d10: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

CIVIL_RULES_V2 = {
 "cv_beam_deflection": {
  "rule_id": "cv_beam_deflection",
  "subtopic_ar": "هندسة الإنشاءات",
  "subtopic_en": "Structural Engineering",
  "title_ar": "انحراف الكمرة البسيطة تحت حمل منتظم",
  "title_en": "Simply Supported Beam Deflection (Uniform Load)",
  "formula": "delta_max = 5 * w * L^4 / (384 * E * I)",
  "conditions_ar": [
   "كمرة بسيطة الارتكاز، حمل منتظم، مادة مرنة خطية."
  ],
  "conditions_en": [
   "Simply supported, uniform load, linear elastic material."
  ],
  "ai_action_guide_ar": "قارن الانحراف بحد الخدمة (مثل L/360) بعد حساب الإجهاد.",
  "ai_action_guide_en": "Check deflection against the serviceability limit (e.g. L/360) after stress.",
  "pitfalls_ar": "خلط الوحدات بين kN/m وN/mm أو نسيان عزم القصور الصحيح.",
  "pitfalls_en": "Mixing kN/m with N/mm, or the wrong moment of inertia.",
  "alternatives_ar": [
   "طريقة التكامل المزدوج أو جداول الانحراف لحالات الارتكاز الأخرى."
  ],
  "alternatives_en": [
   "Double integration or deflection tables for other supports."
  ],
  "cross_refs": {
   "x": [
    "me_bending_stress",
    "cv_euler_buckling",
    "mat_stress_strain"
   ]
  },
  "math_refs": [
   "integral_power_rule"
  ],
  "keywords": [
   "انحراف الكمرة",
   "ترخيم",
   "beam deflection",
   "deflection"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "w": {
    "type": "float"
   },
   "L": {
    "type": "float"
   },
   "E": {
    "type": "float"
   },
   "I": {
    "type": "float"
   }
  }
 },
 "geo_terzaghi_bearing": {
  "rule_id": "geo_terzaghi_bearing",
  "subtopic_ar": "ميكانيكا التربة",
  "subtopic_en": "Soil Mechanics",
  "title_ar": "قدرة تحمل التربة (ترزاغي) للأساس الشريطي",
  "title_en": "Terzaghi Bearing Capacity (Strip Footing)",
  "formula": "q_ult = c * N_c + gamma * D_f * N_q + 0.5 * gamma * B * N_gamma ; q_allow = q_ult / FS",
  "conditions_ar": [
   "أساس شريطي ضحل وقص عام؛ معاملات N من زاوية الاحتكاك."
  ],
  "conditions_en": [
   "Shallow strip footing, general shear; N factors from the friction angle."
  ],
  "ai_action_guide_ar": "خذ معاملات N من الجدول لزاوية الاحتكاك ثم قسّم على معامل أمان (عادة 3).",
  "ai_action_guide_en": "Take N factors for the friction angle, then divide by a safety factor (often 3).",
  "pitfalls_ar": "استعمال معاملات أساس شريطي لأساس مربع دون معاملات الشكل.",
  "pitfalls_en": "Using strip factors for a square footing without shape factors.",
  "alternatives_ar": [
   "معادلة ماير-هوف العامة بمعاملات الشكل والعمق."
  ],
  "alternatives_en": [
   "Meyerhof's general equation with shape and depth factors."
  ],
  "cross_refs": {
   "x": [
    "hydro_darcy_law",
    "mat_stress_strain_fos"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "قدرة تحمل التربة",
   "ترزاغي",
   "bearing capacity",
   "terzaghi"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "c": {
    "type": "float"
   },
   "N_c": {
    "type": "float"
   },
   "gamma": {
    "type": "float"
   },
   "D_f": {
    "type": "float"
   },
   "N_q": {
    "type": "float"
   },
   "B": {
    "type": "float"
   },
   "N_gamma": {
    "type": "float"
   },
   "FS": {
    "type": "float"
   }
  }
 }
}
