# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d20: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

BME_RULES_V2 = {
 "bme_poiseuille_flow": {
  "rule_id": "bme_poiseuille_flow",
  "subtopic_ar": "التشريح ووظائف الأعضاء",
  "subtopic_en": "Anatomy and Physiology",
  "title_ar": "قانون بوازوي لتدفق الدم في الأوعية",
  "title_en": "Poiseuille's Law of Blood Flow",
  "formula": "Q = pi * r^4 * dP / (8 * mu * L)",
  "conditions_ar": [
   "جريان طبقي لمائع نيوتوني في أنبوب صلب."
  ],
  "conditions_en": [
   "Laminar flow of a Newtonian fluid in a rigid tube."
  ],
  "ai_action_guide_ar": "لاحظ أثر نصف القطر بالقوة الرابعة على التدفق والمقاومة.",
  "ai_action_guide_en": "Mind the fourth power of the radius on flow and resistance.",
  "pitfalls_ar": "الدم غير نيوتوني في الأوعية الدقيقة والأوعية مرنة.",
  "pitfalls_en": "Blood is non-Newtonian in small vessels and vessels are elastic.",
  "alternatives_ar": [
   "نموذج ويندكيسل للدورة الدموية."
  ],
  "alternatives_en": [
   "Windkessel model of circulation."
  ],
  "cross_refs": {
   "x": [
    "fluid_reynolds_number",
    "fluid_bernoulli",
    "hydro_darcy_law"
   ]
  },
  "math_refs": [
   "circle_properties"
  ],
  "keywords": [
   "بوازوي",
   "تدفق الدم",
   "poiseuille",
   "blood flow"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "r": {
    "type": "float"
   },
   "dP": {
    "type": "float"
   },
   "mu": {
    "type": "float"
   },
   "L": {
    "type": "float"
   }
  }
 },
 "bme_bmi": {
  "rule_id": "bme_bmi",
  "subtopic_ar": "التشريح ووظائف الأعضاء",
  "subtopic_en": "Anatomy and Physiology",
  "title_ar": "مؤشر كتلة الجسم",
  "title_en": "Body Mass Index (BMI)",
  "formula": "BMI = mass_kg / height_m^2",
  "conditions_ar": [
   "مؤشر سكاني تقريبي لا يقيس الدهون مباشرة."
  ],
  "conditions_en": [
   "A population screen that does not measure fat directly."
  ],
  "ai_action_guide_ar": "اعرض الفئة المعيارية مع التنبيه بحدود المؤشر.",
  "ai_action_guide_en": "Give the standard band with the index's limits.",
  "pitfalls_ar": "استعماله وحده لتشخيص فرد رياضي أو طفل.",
  "pitfalls_en": "Using it alone for an athlete or a child.",
  "alternatives_ar": [
   "محيط الخصر ونسبة الدهون."
  ],
  "alternatives_en": [
   "Waist circumference and body-fat percentage."
  ],
  "cross_refs": {
   "x": [
    "rd_meas_uncertainty"
   ]
  },
  "math_refs": [
   "exp_quotient"
  ],
  "keywords": [
   "مؤشر كتلة الجسم",
   "bmi",
   "body mass index"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "mass_kg": {
    "type": "float"
   },
   "height_m": {
    "type": "float"
   }
  }
 },
 "bme_radiation_dose": {
  "rule_id": "bme_radiation_dose",
  "subtopic_ar": "التصوير الطبي",
  "subtopic_en": "Medical Imaging",
  "title_ar": "الجرعة الإشعاعية الممتصة والمكافئة",
  "title_en": "Absorbed & Equivalent Radiation Dose",
  "formula": "D = E_abs / m ; H = w_R * D",
  "conditions_ar": [
   "D بالغراي (J/kg)، وH بالسيفرت بمعامل وزن الإشعاع."
  ],
  "conditions_en": [
   "D in gray (J/kg); H in sievert via the radiation weighting factor."
  ],
  "ai_action_guide_ar": "قارن الجرعة بالحدود المهنية وطبّق مبدأ ALARA.",
  "ai_action_guide_en": "Compare with occupational limits and apply ALARA.",
  "pitfalls_ar": "الخلط بين الغراي والسيفرت.",
  "pitfalls_en": "Confusing gray with sievert.",
  "alternatives_ar": [
   "الجرعة الفعالة بمعاملات وزن الأنسجة."
  ],
  "alternatives_en": [
   "Effective dose with tissue weighting factors."
  ],
  "cross_refs": {
   "x": [
    "nuc_radioactive_decay",
    "qual_risk_alarp"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "جرعة الإشعاع",
   "radiation dose",
   "gray",
   "sievert"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "E_abs": {
    "type": "float"
   },
   "m": {
    "type": "float"
   }
  }
 },
 "bme_pk_half_life": {
  "rule_id": "bme_pk_half_life",
  "subtopic_ar": "التشريح ووظائف الأعضاء",
  "subtopic_en": "Anatomy and Physiology",
  "title_ar": "عمر النصف للدواء (حركية الدرجة الأولى)",
  "title_en": "Drug Half-Life (First-Order Pharmacokinetics)",
  "formula": "C = C0 * exp(-k * t) ; t_half = 0.693 / k",
  "conditions_ar": [
   "إطراح من الدرجة الأولى في نموذج حجرة واحدة."
  ],
  "conditions_en": [
   "First-order elimination, one-compartment model."
  ],
  "ai_action_guide_ar": "قدّر زمن الوصول للحالة المستقرة بنحو 4–5 أعمار نصف. المعلومة تعليمية لا جرعة علاجية.",
  "ai_action_guide_en": "Steady state takes about 4-5 half-lives. Educational, not a dosing instruction.",
  "pitfalls_ar": "تطبيقها على أدوية ذات حركية مشبعة (درجة صفرية).",
  "pitfalls_en": "Applying it to drugs with saturable (zero-order) kinetics.",
  "alternatives_ar": [
   "نماذج الحجرتين أو حركية ميكايليس-منتن."
  ],
  "alternatives_en": [
   "Two-compartment or Michaelis-Menten kinetics."
  ],
  "cross_refs": {
   "x": [
    "nuc_radioactive_decay",
    "bio_michaelis_menten"
   ]
  },
  "math_refs": [
   "log_definition",
   "ode_separable"
  ],
  "keywords": [
   "عمر النصف للدواء",
   "حركية الدواء",
   "pharmacokinetics",
   "drug half-life"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "k": {
    "type": "float"
   }
  }
 }
}
