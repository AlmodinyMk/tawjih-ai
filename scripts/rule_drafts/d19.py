# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d19: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

BIOTECH_RULES_V2 = {
 "biotech_monod_growth": {
  "rule_id": "biotech_monod_growth",
  "subtopic_ar": "التقنيات الحيوية الصناعية",
  "subtopic_en": "Industrial Biotechnology",
  "title_ar": "معادلة مونود لمعدل نمو الكائنات الدقيقة",
  "title_en": "Monod Growth Kinetics",
  "formula": "mu = mu_max * S / (K_s + S)",
  "conditions_ar": [
   "مادة أساس واحدة محدِّدة، ونمو أُسّي في المرحلة اللوغاريتمية."
  ],
  "conditions_en": [
   "One limiting substrate; exponential phase growth."
  ],
  "ai_action_guide_ar": "استعملها لتحديد تركيز المادة الأساس في المفاعل الحيوي ثم زمن المضاعفة.",
  "ai_action_guide_en": "Use it to set substrate in a bioreactor, then the doubling time.",
  "pitfalls_ar": "تطبيقها مع تثبيط المادة الأساس عند التراكيز العالية.",
  "pitfalls_en": "Applying it where high substrate inhibits growth.",
  "alternatives_ar": [
   "نموذج أندروز (Haldane) للتثبيط."
  ],
  "alternatives_en": [
   "Andrews (Haldane) model for inhibition."
  ],
  "cross_refs": {
   "x": [
    "bio_michaelis_menten",
    "biotech_industrial_enzyme_kinetics",
    "env_logistic_growth"
   ]
  },
  "math_refs": [
   "eq_linear"
  ],
  "keywords": [
   "مونود",
   "معدل النمو",
   "monod",
   "growth rate",
   "bioreactor"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "mu_max": {
    "type": "float"
   },
   "S": {
    "type": "float"
   },
   "K_s": {
    "type": "float"
   }
  }
 }
}
