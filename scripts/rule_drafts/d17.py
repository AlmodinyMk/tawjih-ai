# Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
# SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""d17: rules drafted by Claude for what the registry lacked (calc audit,
bench/core_laws.py), each with its links to the rules already there.
Data for scripts/import_domain.py, read with ast, never run; every rule
unverified until the person checks it."""

NET_RULES_V2 = {
 "net_cidr_subnetting": {
  "rule_id": "net_cidr_subnetting",
  "subtopic_ar": "التوجيه والتحويل",
  "subtopic_en": "Routing and Switching",
  "title_ar": "تقسيم الشبكات الفرعية CIDR",
  "title_en": "CIDR Subnetting & Usable Hosts",
  "formula": "hosts = 2^(32 - prefix) - 2 ; subnets = 2^(new_prefix - prefix)",
  "conditions_ar": [
   "IPv4؛ يُطرح عنوان الشبكة والبث من المضيفين."
  ],
  "conditions_en": [
   "IPv4; the network and broadcast addresses are not hosts."
  ],
  "ai_action_guide_ar": "اختر أصغر بادئة تكفي عدد المضيفين المطلوب مع هامش للنمو.",
  "ai_action_guide_en": "Pick the smallest prefix that fits the hosts, with room to grow.",
  "pitfalls_ar": "نسيان طرح العنوانين أو تداخل الشبكات الفرعية.",
  "pitfalls_en": "Forgetting the two reserved addresses or overlapping subnets.",
  "alternatives_ar": [
   "VLSM لتقسيم بأحجام مختلفة، وIPv6 /64 للشبكات الكبيرة."
  ],
  "alternatives_en": [
   "VLSM for unequal subnets; IPv6 /64 for large networks."
  ],
  "cross_refs": {
   "x": [
    "net_tcp_throughput_mathis",
    "comm_network_security_tls"
   ]
  },
  "math_refs": [
   "exp_product"
  ],
  "keywords": [
   "cidr",
   "subnetting",
   "تقسيم الشبكات الفرعية",
   "subnet mask",
   "قناع الشبكة"
  ],
  "source": "drafted by Claude (2026-12-19) for the person to review; unverified",
  "inputs_schema": {
   "prefix": {
    "type": "float"
   }
  }
 }
}
