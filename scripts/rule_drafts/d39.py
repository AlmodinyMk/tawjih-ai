# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d39: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

FEAS_RULES_V2 = {
 "feas_tech_availability": {
  "rule_id": "feas_tech_availability",
  "subtopic_ar": "توفر التقنيات",
  "subtopic_en": "Technology Availability",
  "title_ar": "توفر التقنيات والمكونات",
  "title_en": "Technology & Component Availability",
  "formula": "availability_score = available_components / required_components",
  "conditions_ar": [
   "المكوّن متوفر إذا أمكن شراؤه أو بناؤه ضمن الجدول والميزانية."
  ],
  "conditions_en": [
   "A component is available if it can be bought or built within schedule and budget."
  ],
  "ai_action_guide_ar": "اسرد كل مكوّن حرج وحالته (متوفر/مورد واحد/غير متوفر).",
  "ai_action_guide_en": "List each critical component and its status (available, single source, none).",
  "pitfalls_ar": "الاعتماد على مكوّن من مورد وحيد دون بديل.",
  "pitfalls_en": "Depending on a single-source part with no alternative.",
  "alternatives_ar": [
   "تقييم قرار الصنع أو الشراء."
  ],
  "alternatives_en": [
   "Make-or-buy analysis."
  ],
  "cross_refs": {
   "x": [
    "scl_supplier_risk",
    "pm_area_procurement",
    "rd_inn_trl"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "توفر التقنيات",
   "technology availability",
   "components availability"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "available_components": {
    "type": "float"
   },
   "required_components": {
    "type": "float"
   }
  }
 },
 "feas_engineering_constraints": {
  "rule_id": "feas_engineering_constraints",
  "subtopic_ar": "القيود الهندسية",
  "subtopic_en": "Engineering Constraints",
  "title_ar": "التحقق من القيود الهندسية وهامش التصميم",
  "title_en": "Engineering Constraints & Design Margin",
  "formula": "margin = (limit - demand) / limit",
  "conditions_ar": [
   "كل قيد له حد معلن (وزن، قدرة، حرارة، كلفة) وهامش موجب مطلوب."
  ],
  "conditions_en": [
   "Each constraint has a stated limit (mass, power, heat, cost) and needs a positive margin."
  ],
  "ai_action_guide_ar": "اجمع القيود في جدول بهامش كل منها واعتبر الأصغر هامشاً حاكماً.",
  "ai_action_guide_en": "Tabulate constraints with their margins; the smallest governs.",
  "pitfalls_ar": "إخفاء قيود متعارضة حتى مرحلة التكامل.",
  "pitfalls_en": "Hiding conflicting constraints until integration.",
  "alternatives_ar": [
   "تحليل المقايضات وجبهة باريتو."
  ],
  "alternatives_en": [
   "Trade-off analysis and the Pareto front."
  ],
  "cross_refs": {
   "x": [
    "req_conflict_analysis",
    "arch_tradeoff_analysis",
    "mat_stress_strain_fos"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "القيود الهندسية",
   "هامش التصميم",
   "engineering constraints",
   "design margin"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "limit": {
    "type": "float"
   },
   "demand": {
    "type": "float"
   }
  }
 },
 "feas_required_resources": {
  "rule_id": "feas_required_resources",
  "subtopic_ar": "الموارد المطلوبة",
  "subtopic_en": "Required Resources",
  "title_ar": "تقدير الموارد المطلوبة وفجوتها",
  "title_en": "Required Resources & Resource Gap",
  "formula": "gap = required - available",
  "conditions_ar": [
   "الموارد: أشخاص، معدات، تمويل، زمن؛ كلٌ بوحدته."
  ],
  "conditions_en": [
   "Resources: people, equipment, funding, time, each in its unit."
  ],
  "ai_action_guide_ar": "احسب الفجوة لكل مورد واقترح سد الأكبر أولاً.",
  "ai_action_guide_en": "Compute each gap and close the largest first.",
  "pitfalls_ar": "جمع موارد بوحدات مختلفة في رقم واحد.",
  "pitfalls_en": "Adding resources of different units into one number.",
  "alternatives_ar": [
   "التخطيط الموزون للموارد (Resource Levelling)."
  ],
  "alternatives_en": [
   "Resource levelling."
  ],
  "cross_refs": {
   "x": [
    "pm_area_cost",
    "rpm_grant_management",
    "se_cocomo_effort"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "الموارد المطلوبة",
   "required resources",
   "resource gap"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "required": {
    "type": "float"
   },
   "available": {
    "type": "float"
   }
  }
 },
 "feas_scalability": {
  "rule_id": "feas_scalability",
  "subtopic_ar": "قابلية التوسع",
  "subtopic_en": "Scalability",
  "title_ar": "قابلية التوسع وكفاءة التوسع",
  "title_en": "Scalability & Scaling Efficiency",
  "formula": "scaling_efficiency = throughput_N / (N * throughput_1)",
  "conditions_ar": [
   "كفاءة قريبة من 1 تعني توسعاً خطياً؛ الأقل يدل على جزء تسلسلي أو اختناق."
  ],
  "conditions_en": [
   "Near 1 means linear scaling; lower shows a serial part or bottleneck."
  ],
  "ai_action_guide_ar": "قِس الإنتاجية عند 1 و N وحدة، ثم فسّر الفاقد بقانون أمدال.",
  "ai_action_guide_en": "Measure throughput at 1 and N units, then explain the loss with Amdahl's law.",
  "pitfalls_ar": "افتراض توسع خطي دون قياس.",
  "pitfalls_en": "Assuming linear scaling without measuring.",
  "alternatives_ar": [
   "قانون غوستافسون للأحمال المتنامية."
  ],
  "alternatives_en": [
   "Gustafson's law for growing workloads."
  ],
  "cross_refs": {
   "x": [
    "swe_amdahl_law",
    "data_little_law_queue",
    "csys_interface_scaling"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "قابلية التوسع",
   "scalability",
   "scaling efficiency"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "throughput_N": {
    "type": "float"
   },
   "N": {
    "type": "float"
   },
   "throughput_1": {
    "type": "float"
   }
  }
 },
 "feas_maintainability": {
  "rule_id": "feas_maintainability",
  "subtopic_ar": "قابلية الصيانة",
  "subtopic_en": "Maintainability",
  "title_ar": "قابلية الصيانة ومتوسط زمن الإصلاح",
  "title_en": "Maintainability & Mean Time to Repair",
  "formula": "M(t) = 1 - exp(-t / MTTR)",
  "conditions_ar": [
   "نموذج أُسّي لزمن الإصلاح؛ MTTR من سجل الأعطال."
  ],
  "conditions_en": [
   "Exponential repair time; MTTR from the failure log."
  ],
  "ai_action_guide_ar": "احسب احتمال الإصلاح خلال زمن مستهدف وقارنه بالمتطلب.",
  "ai_action_guide_en": "Compute the probability of repair within a target time against the requirement.",
  "pitfalls_ar": "تجاهل زمن انتظار القطع في MTTR.",
  "pitfalls_en": "Leaving spare-part waiting out of MTTR.",
  "alternatives_ar": [
   "تحليل RCM وتخطيط قطع الغيار."
  ],
  "alternatives_en": [
   "RCM analysis and spare-part planning."
  ],
  "cross_refs": {
   "x": [
    "qual_ram_availability",
    "rel_corrective_maintenance",
    "rel_spare_parts_rop"
   ]
  },
  "math_refs": [
   "log_definition"
  ],
  "keywords": [
   "قابلية الصيانة",
   "maintainability",
   "mttr"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "t": {
    "type": "float"
   },
   "MTTR": {
    "type": "float"
   }
  }
 },
 "feas_expected_performance": {
  "rule_id": "feas_expected_performance",
  "subtopic_ar": "الأداء المتوقع",
  "subtopic_en": "Expected Performance",
  "title_ar": "الأداء المتوقع مقابل المتطلب مع عدم اليقين",
  "title_en": "Expected Performance vs Requirement with Uncertainty",
  "formula": "z = (predicted - required) / sigma",
  "conditions_ar": [
   "التنبؤ له انحراف معياري sigma من النموذج أو التجربة."
  ],
  "conditions_en": [
   "The prediction has a standard deviation sigma from model or test."
  ],
  "ai_action_guide_ar": "احسب احتمال تحقيق المتطلب من z بالتوزيع الطبيعي.",
  "ai_action_guide_en": "Turn z into the probability of meeting the requirement with the normal distribution.",
  "pitfalls_ar": "تقديم رقم واحد للأداء دون مجال عدم يقين.",
  "pitfalls_en": "Giving one performance number with no uncertainty.",
  "alternatives_ar": [
   "محاكاة مونت كارلو."
  ],
  "alternatives_en": [
   "Monte Carlo simulation."
  ],
  "cross_refs": {
   "x": [
    "req_non_functional",
    "int_performance_testing",
    "rd_meas_uncertainty",
    "or_monte_carlo_sim"
   ]
  },
  "math_refs": [
   "prob_normal_dist"
  ],
  "keywords": [
   "الأداء المتوقع",
   "expected performance",
   "performance prediction"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "predicted": {
    "type": "float"
   },
   "required": {
    "type": "float"
   },
   "sigma": {
    "type": "float"
   }
  }
 }
}
