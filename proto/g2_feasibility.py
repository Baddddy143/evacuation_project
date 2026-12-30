#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 W4 · 真实能力可行性核对（只读输入；不改约束/配置）。"""

from __future__ import annotations

import argparse
import copy
import sys
from pathlib import Path

import assign_proto as ap
from g2_assign import INPUT, load_input


ROOT = Path(__file__).resolve().parents[1]


def capacities(scenario: dict, T: float) -> dict:
    demand = sum(int(z["pop"]) for z in scenario["zones"])
    gate_rate = sum(float(g["capacity_persons_per_s"]) for g in scenario["gates"])
    sink_rate = sum(float(s["service_rate"]) for s in scenario["sinks"])
    return {
        "demand": demand,
        "T": T,
        "gate_rate": gate_rate,
        "sink_rate": sink_rate,
        "gate_capacity": gate_rate * T,
        "sink_capacity": sink_rate * T,
        "gate_pass": gate_rate * T >= demand,
        "sink_pass": sink_rate * T >= demand,
        "min_T_gate": demand / gate_rate,
        "min_T_sink": demand / sink_rate,
        "gate_margin": (gate_rate * T - demand) / demand,
        "sink_margin": (sink_rate * T - demand) / demand,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="G2 M3 真实能力可行性核对")
    parser.add_argument("--input", default=str(INPUT))
    parser.add_argument("--config", default=str(ROOT / "config/config.yaml"))
    args = parser.parse_args(argv)
    scenario, data, _cfg = load_input(args.input, args.config)
    print(f"[input] {data['input_id']} T={scenario['clearance_time_s']:.0f}s")
    for T in (900.0, scenario["clearance_time_s"], 3600.0, 7200.0):
        c = capacities(scenario, T)
        print(f"[capacity T={T:.0f}] demand={c['demand']} gate={c['gate_capacity']:.1f} "
              f"({c['gate_margin']:+.2%}) {'PASS' if c['gate_pass'] else 'FAIL'} "
              f"sink={c['sink_capacity']:.1f} ({c['sink_margin']:+.2%}) "
              f"{'PASS' if c['sink_pass'] else 'FAIL'}")
    c = capacities(scenario, scenario["clearance_time_s"])
    print(f"[trigger] gate T_min={c['min_T_gate']:.2f}s; sink T_min={c['min_T_sink']:.2f}s")
    print(f"[current] solve_assignment={ap.solve_assignment(scenario)['status']}")

    # 对照：严格按契约“默认门最近汇点”会落到低能力出租车/住宿。
    strict = copy.deepcopy(scenario)
    sinks = strict["sinks"]
    for zid, dp in strict["default_paths"].items():
        dg = dp["default_gate"]
        cand = [
            (strict["gate_sink_walk"][(dg, s["sink_id"])], s["sink_id"], s)
            for s in sinks
            if (dg, s["sink_id"]) in strict["gate_sink_walk"]
        ]
        best = min(cand, key=lambda x: (x[0], x[1]))
        dp["default_sink_id"] = best[1]
        dp["default_mode"] = ap.MODE_BY_TYPE[best[2]["type"]]
        dp["default_walk_time_s"] = strict["zone_gate_walk"][(zid, dg)] + best[0]
        dp["route_id"] = f"R:{zid}:{dg}:{dp['default_mode']}"
        dp["default_sink_source"] = "STRICT_CONTRACT_NEAREST"
    print(f"[strict-nearest] solve_assignment={ap.solve_assignment(strict)['status']} "
          f"(对照；不用于 G2 输入)")
    print("[conclusion] T=1800 时 Σ出口/Σ汇点均满足 10,000；但若 T<1520.90s 汇点能力不足，"
          "且严格最近汇点默认会导致 LP 不可行。这是 G3/G4 风险，不得自行放宽 C2/C3。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
