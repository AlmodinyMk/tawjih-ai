# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d40: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

INNOV_RULES_V2 = {
 "innov_originality": {
  "rule_id": "innov_originality",
  "subtopic_ar": "الأصالة",
  "subtopic_en": "Originality",
  "title_ar": "الأصالة: نسبة الإسهام الجديد",
  "title_en": "Originality: Share of New Contribution",
  "formula": "originality = new_elements / total_elements",
  "conditions_ar": [
   "العنصر جديد إذا لم يظهر في أي عمل سابق مذكور في البحث المسبق."
  ],
  "conditions_en": [
   "An element is new if no cited prior work shows it."
  ],
  "ai_action_guide_ar": "فكّك الفكرة إلى عناصر وصنّف كل عنصر جديداً أو معروفاً مع مصدره.",
  "ai_action_guide_en": "Split the idea into elements; mark each new or known, with its source.",
  "pitfalls_ar": "عدّ إعادة الصياغة إسهاماً جديداً.",
  "pitfalls_en": "Counting a rewording as a new contribution.",
  "alternatives_ar": [
   "تقييم الخطوة الابتكارية."
  ],
  "alternatives_en": [
   "Inventive-step assessment."
  ],
  "cross_refs": {
   "x": [
    "rd_inn_novelty_eval",
    "rd_inn_ip"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "الأصالة",
   "originality",
   "new contribution"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "new_elements": {
    "type": "float"
   },
   "total_elements": {
    "type": "float"
   }
  }
 },
 "innov_differentiation": {
  "rule_id": "innov_differentiation",
  "subtopic_ar": "الاختلاف عن الحلول الموجودة",
  "subtopic_en": "Difference from Existing Solutions",
  "title_ar": "الفرق عن أفضل حل موجود",
  "title_en": "Improvement over the Best Existing Solution",
  "formula": "improvement = (metric_new - metric_best) / metric_best",
  "conditions_ar": [
   "المقارنة على المقياس نفسه وظروف القياس نفسها."
  ],
  "conditions_en": [
   "Compare on the same metric under the same conditions."
  ],
  "ai_action_guide_ar": "حدّد أفضل حل منشور، وقِس الفرق مع عدم اليقين.",
  "ai_action_guide_en": "Name the best published solution and measure the difference with its uncertainty.",
  "pitfalls_ar": "المقارنة بحل ضعيف بدل الأفضل.",
  "pitfalls_en": "Comparing with a weak baseline instead of the best.",
  "alternatives_ar": [
   "مصفوفة مقارنة متعددة المعايير."
  ],
  "alternatives_en": [
   "A multi-criteria comparison matrix."
  ],
  "cross_refs": {
   "x": [
    "rd_inn_novelty_eval",
    "or_mcda_wsm",
    "ds_ttest_confidence_interval"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "الاختلاف عن الحلول",
   "differentiation",
   "improvement over baseline",
   "benchmark"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "metric_new": {
    "type": "float"
   },
   "metric_best": {
    "type": "float"
   }
  }
 },
 "innov_technical_value": {
  "rule_id": "innov_technical_value",
  "subtopic_ar": "القيمة التقنية",
  "subtopic_en": "Technical Value",
  "title_ar": "القيمة التقنية الموزونة",
  "title_en": "Weighted Technical Value",
  "formula": "value = sum(w_i * s_i)",
  "conditions_ar": [
   "الأوزان مجموعها 1، والدرجات على مقياس واحد."
  ],
  "conditions_en": [
   "Weights sum to 1; scores on one scale."
  ],
  "ai_action_guide_ar": "قيّم الأداء والموثوقية والكلفة وسهولة التكامل بأوزان معلنة.",
  "ai_action_guide_en": "Score performance, reliability, cost and integration with stated weights.",
  "pitfalls_ar": "تعديل الأوزان بعد رؤية النتيجة.",
  "pitfalls_en": "Changing weights after seeing the result.",
  "alternatives_ar": [
   "التحليل الهرمي AHP."
  ],
  "alternatives_en": [
   "AHP."
  ],
  "cross_refs": {
   "x": [
    "or_mcda_wsm",
    "econ_npv_roi",
    "feas_expected_performance"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "القيمة التقنية",
   "technical value"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified"
 },
 "innov_scientific_value": {
  "rule_id": "innov_scientific_value",
  "subtopic_ar": "القيمة العلمية",
  "subtopic_en": "Scientific Value",
  "title_ar": "القيمة العلمية: قابلية الاختبار وحجم الأثر",
  "title_en": "Scientific Value: Testability & Effect Size",
  "formula": "d = (mean_1 - mean_2) / s_pooled",
  "conditions_ar": [
   "الإسهام العلمي يُقاس بفرضية قابلة للدحض وحجم أثر قابل للتكرار."
  ],
  "conditions_en": [
   "Scientific value rests on a falsifiable hypothesis and a reproducible effect size."
  ],
  "ai_action_guide_ar": "اربط الإسهام بفرضية وحجم أثر (Cohen's d) وبتكرار مستقل.",
  "ai_action_guide_en": "Tie the claim to a hypothesis, an effect size (Cohen's d) and an independent replication.",
  "pitfalls_ar": "ادعاء قيمة علمية من نتيجة واحدة غير مكررة.",
  "pitfalls_en": "Claiming value from a single unreplicated result.",
  "alternatives_ar": [
   "التحليل البعدي لعدة دراسات."
  ],
  "alternatives_en": [
   "Meta-analysis of several studies."
  ],
  "cross_refs": {
   "x": [
    "rd_phil_hypothesis",
    "rd_method_analyze_results",
    "xdisc_scientific_reproducibility"
   ]
  },
  "math_refs": [
   "prob_expectation_variance"
  ],
  "keywords": [
   "القيمة العلمية",
   "scientific value",
   "effect size",
   "cohen"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "mean_1": {
    "type": "float"
   },
   "mean_2": {
    "type": "float"
   },
   "s_pooled": {
    "type": "float"
   }
  }
 },
 "innov_applicability": {
  "rule_id": "innov_applicability",
  "subtopic_ar": "قابلية التطبيق",
  "subtopic_en": "Applicability",
  "title_ar": "قابلية التطبيق: الجاهزية والملاءمة",
  "title_en": "Applicability: Readiness & Fit",
  "formula": "applicability = TRL / 9 * fit",
  "conditions_ar": [
   "fit بين 0 و1: ملاءمة الحل لحاجة مستخدم محدد."
  ],
  "conditions_en": [
   "fit between 0 and 1: how well it meets a named user's need."
  ],
  "ai_action_guide_ar": "اجمع مستوى الجاهزية التقنية مع ملاءمة الحاجة قبل نقل التقنية.",
  "ai_action_guide_en": "Combine technology readiness with need fit before transfer.",
  "pitfalls_ar": "حل جاهز تقنياً بلا مستخدم يحتاجه.",
  "pitfalls_en": "A ready solution with no user who needs it.",
  "alternatives_ar": [
   "التحقق من الفكرة مع المستخدمين."
  ],
  "alternatives_en": [
   "Idea validation with users."
  ],
  "cross_refs": {
   "x": [
    "rd_inn_trl",
    "rd_inn_tech_transfer",
    "pm_stage_gate"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "قابلية التطبيق",
   "applicability",
   "readiness fit"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "TRL": {
    "type": "float"
   },
   "fit": {
    "type": "float"
   }
  }
 },
 "innov_limits": {
  "rule_id": "innov_limits",
  "subtopic_ar": "حدود الابتكار",
  "subtopic_en": "Limits of Innovation",
  "title_ar": "حدود الابتكار: الشروط ونطاق الصلاحية",
  "title_en": "Limits of Innovation: Conditions & Validity Range",
  "formula": "valid if x_min <= x <= x_max",
  "conditions_ar": [
   "لكل ابتكار نطاق شروط اختُبر فيه؛ خارجه غير مثبت."
  ],
  "conditions_en": [
   "Every innovation has a tested range of conditions; outside it is unproven."
  ],
  "ai_action_guide_ar": "اذكر نطاق الصلاحية وما لم يُختبر صراحة.",
  "ai_action_guide_en": "State the validity range and what was not tested.",
  "pitfalls_ar": "تعميم نتيجة مختبرية على ظروف تشغيل لم تُختبر.",
  "pitfalls_en": "Generalising a lab result to untested operating conditions.",
  "alternatives_ar": [
   "اختبارات الإجهاد والحدود."
  ],
  "alternatives_en": [
   "Stress and boundary testing."
  ],
  "cross_refs": {
   "x": [
    "int_stress_endurance_testing",
    "rd_method_conclusion",
    "feas_engineering_constraints"
   ]
  },
  "math_refs": [
   "logic_implication_equivalence"
  ],
  "keywords": [
   "حدود الابتكار",
   "limits of innovation",
   "validity range"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified"
 },
 "innov_experimental_evidence": {
  "rule_id": "innov_experimental_evidence",
  "subtopic_ar": "الأدلة التجريبية",
  "subtopic_en": "Experimental Evidence",
  "title_ar": "قوة الأدلة التجريبية",
  "title_en": "Strength of Experimental Evidence",
  "formula": "posterior_odds = prior_odds * likelihood_ratio",
  "conditions_ar": [
   "الدليل يقوى بالتكرار والتحكم والعيّنة الكافية."
  ],
  "conditions_en": [
   "Evidence grows with replication, controls and an adequate sample."
  ],
  "ai_action_guide_ar": "حدّث الثقة بالادعاء بنسبة الاحتمال لكل تجربة.",
  "ai_action_guide_en": "Update confidence in the claim by each experiment's likelihood ratio.",
  "pitfalls_ar": "الاعتماد على تجربة غير مضبوطة.",
  "pitfalls_en": "Relying on an uncontrolled experiment.",
  "alternatives_ar": [
   "تصميم تجريبي عاملي وتجارب معشاة."
  ],
  "alternatives_en": [
   "Factorial designs and randomized trials."
  ],
  "cross_refs": {
   "x": [
    "rd_method_experimental_design",
    "xdisc_bayesian_inference",
    "ds_sample_size_cochran"
   ]
  },
  "math_refs": [
   "prob_bayes_theorem"
  ],
  "keywords": [
   "الأدلة التجريبية",
   "experimental evidence",
   "evidence strength"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "prior_odds": {
    "type": "float"
   },
   "likelihood_ratio": {
    "type": "float"
   }
  }
 }
}
