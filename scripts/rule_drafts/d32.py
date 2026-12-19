# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d32: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

RPM_RULES_V2 = {
 "rpm_team_management": {
  "rule_id": "rpm_team_management",
  "subtopic_ar": "إدارة فرق البحث",
  "subtopic_en": "Research Team Management",
  "title_ar": "حجم فريق البحث وقنوات الاتصال",
  "title_en": "Research Team Size & Communication Channels",
  "formula": "channels = n * (n - 1) / 2",
  "conditions_ar": [
   "قنوات الاتصال تنمو تربيعياً مع عدد الأعضاء."
  ],
  "conditions_en": [
   "Communication channels grow quadratically with members."
  ],
  "ai_action_guide_ar": "قسّم الفرق الكبيرة إلى فرق صغيرة بقائد ومسؤوليات واضحة (CRediT).",
  "ai_action_guide_en": "Split large teams into small ones with a lead and clear CRediT roles.",
  "pitfalls_ar": "إضافة باحثين متأخرين لتسريع مشروع متأخر (قانون بروكس).",
  "pitfalls_en": "Adding researchers late to speed a late project (Brooks's law).",
  "alternatives_ar": [
   "الفرق المتمحورة حول المهمة مع اجتماعات قصيرة دورية."
  ],
  "alternatives_en": [
   "Mission-centred squads with short regular stand-ups."
  ],
  "cross_refs": {
   "x": [
    "csys_conway_law_org",
    "csys_interface_scaling",
    "rpm_collaboration_authorship"
   ]
  },
  "math_refs": [
   "comb_combinations"
  ],
  "keywords": [
   "فريق البحث",
   "إدارة الفريق",
   "research team",
   "team size",
   "brooks law"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "n": {
    "type": "float"
   }
  }
 }
}
