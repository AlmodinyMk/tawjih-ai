#!/usr/bin/env python3
"""What Tawjih computes from the rule questions' own numbers (calc.solved),
when the model that copies the numbers copies them right: a stand-in
reader gives the values written below by hand from each question. Each
result is compared with the question's reference by hand in BENCHMARKS.md;
this script lists them. It measures Tawjih's part only, never a model's.

    python bench/calc_solved.py

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tawjih-ai-0.04.0"))

from tawjihlib import calc  # noqa: E402

# the values a careful reader copies from each English question
READ = {
    "e02": {"z": 1.96, "p": 0.5, "e": "5%", "n_pop": 1000},
    "e03": {"availability": 0.78, "performance": 0.92, "quality": 0.96},
    "e04": {"avg_daily_demand": 120, "lead_time_days": 4,
            "safety_stock": 100},
    "e05": {"usl": 10, "lsl": 5, "mean": 7, "std": 0.5},
    "e06": {"n_layers": 32, "n_kv_heads": 8, "d_head": 128,
            "seq_len": 8192, "batch_size": 1, "bytes_per_elem": 2},
    "e08": {"P": 101325, "V": 0.0224, "n": 1, "R": 8.314},
    "e09": {"T_C": "27 °C", "T_H": "227 °C"},
    "e12": {"rho": 1000, "v": 2, "L": 0.05, "mu": 0.001},
    "e14": {"V": 100, "e": 0.08, "f_s": 0.12},
    "e16": {"mean1": 10, "mean2": 8, "s1": 2, "s2": 2, "n1": 10, "n2": 10},
    "e17": {"n_total": 100, "n_a": 40, "n_b": 50, "n_ab": 30},
    "e18": {"annual_demand": 1000, "order_cost": 50, "holding_cost": 2},
    "e24": {"Precision": 0.8, "Recall": 0.6},
    "e26": {"B": "1 MHz", "S": 15, "N": 1},
}


def main():
    items = json.loads((HERE / "judge_questions_rules_en.json").read_text(
        encoding="utf-8"))["items"]
    done = 0
    for it in items:
        given = READ.get(it["id"], {})

        def reader(prompt, schema, given=given):
            return json.dumps({k: given.get(k) for k in schema["properties"]})
        found = calc.solved(it["question"], ask=reader)
        asks = calc.asks_number(it["question"])
        if found:
            done += 1
            s = found[0]
            print("%s  %-34s %s" % (it["id"], s["rule"]["id"], ", ".join(
                "%s = %s" % (k, calc._short(v))
                for k, v in s["result"]["result"].items())))
        else:
            print("%s  %s" % (it["id"], "(asks a number; not computed)"
                              if asks else "(no number asked)"))
    print("computed: %d of %d" % (done, len(items)))


if __name__ == "__main__":
    main()
