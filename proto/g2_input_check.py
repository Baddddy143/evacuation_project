#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 W1 · 输入与 M1 冻结文件的 5 条抽样核对。"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed"


def rows(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=str(ROOT / "deliverables/G2/M3/inputs/assign_inputs_S0.json"))
    args = parser.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    zones = {r["zone_id"]: r for r in rows(SRC / "zones.csv")}
    sinks = {r["sink_id"]: r for r in rows(SRC / "sinks.csv")}
    gate_walk = {(r["zone_id"], r["gate_id"]): r for r in rows(SRC / "gate_walktimes.csv")}
    graph = json.loads((SRC / "graph.json").read_text(encoding="utf-8"))
    input_zones = {r["zone_id"]: r for r in data["zones"]}
    input_sinks = {r["sink_id"]: r for r in data["sinks"]}
    input_gates = {r["gate_id"]: r for r in data["gates"]}
    input_f4 = {(r["zone_id"], r["gate_id"]): r for r in data["zone_gate_walktimes"]}
    input_f5 = {(r["gate_id"], r["sink_id"]): r for r in data["gate_sink_walktimes"]}
    input_defaults = {r["zone_id"]: r for r in data["default_paths"]}
    checks = []

    # 1. zone
    z = input_zones["Z01"]
    checks.append(("Z01 zone", z["pop"] == int(zones["Z01"]["pop"]) == 400
                   and z["default_gate"] == zones["Z01"]["default_gate"] == "G_SOUTH",
                   f"pop={z['pop']} default_gate={z['default_gate']}"))
    # 2. sink
    s = input_sinks["PENDING_METRO"]
    src = sinks["PENDING_METRO"]
    checks.append(("PENDING_METRO sink",
                   s["service_rate"] == float(src["service_rate"]) == 4.0
                   and s["capacity"] == int(src["capacity"]) == 1200
                   and s["batch_size"] == float(src["batch_size"]) == 1200.0
                   and s["headway"] == float(src["headway"]) == 300.0,
                   f"rate={s['service_rate']} cap={s['capacity']} batch={s['batch_size']} headway={s['headway']}"))
    # 3. gate capacity
    door = [e for e in graph["edges"] if e.get("type") == "door" and e.get("from") == "G_NORTH"][0]
    g = input_gates["G_NORTH"]
    checks.append(("G_NORTH gate", g["capacity_persons_per_s"] == float(door["capacity"]) == 3.6
                   and g["source_edge_id"] == door["edge_id"],
                   f"cap={g['capacity_persons_per_s']} source_edge={g['source_edge_id']}"))
    # 4. F4
    src4 = gate_walk[("Z01", "G_NORTH")]
    r4 = input_f4[("Z01", "G_NORTH")]
    checks.append(("Z01->G_NORTH F4",
                   abs(r4["walk_time_s"] - float(src4["walk_time_s"])) < 1e-9
                   and abs(r4["distance_m"] - float(src4["distance_m"])) < 1e-9
                   and r4["reachable"] is True and r4["status"] == "UNVERIFIED",
                   f"time={r4['walk_time_s']} dist={r4['distance_m']} status={r4['status']}"))
    # 5. default path + F5
    dp = input_defaults["Z01"]
    r5 = input_f5[("G_SOUTH", dp["default_sink_id"])]
    src4_default = gate_walk[("Z01", "G_SOUTH")]
    expected_d = float(src4_default["walk_time_s"]) + (r5["walk_time_s"] or 0.0)
    checks.append(("Z01 default path (F4+F5)",
                   dp["default_gate"] == "G_SOUTH" and dp["default_sink_id"] == "PENDING_METRO"
                   and dp["default_mode"] == "metro" and dp["default_sink_source"] == "G2-M3-01"
                   and abs(dp["default_walk_time_s"] - expected_d) < 1e-9,
                   f"gate={dp['default_gate']} sink={dp['default_sink_id']} "
                   f"D={dp['default_walk_time_s']:.3f} F4={float(src4_default['walk_time_s']):.3f} "
                   f"F5={r5['walk_time_s']:.3f}"))
    print(f"[input] {data['input_id']} source_samples")
    for i, (name, ok, detail) in enumerate(checks, 1):
        print(f"[sample {i}/5] {'PASS' if ok else 'FAIL'} {name}: {detail}")
    ok = all(c[1] for c in checks)
    print(f"[sample] {'PASS' if ok else 'FAIL'} 5/5")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
