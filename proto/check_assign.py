#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 · assign JSON 的 V1–V15 与四约束独立检查（只读输入/assign）。

用法：
  python -B proto/check_assign.py --input deliverables/G2/M3/inputs/assign_inputs_S0.json \
      --assign deliverables/G2/M3/assign_S0.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import assign_proto as ap
from g2_assign import INPUT, load_input


ROOT = Path(__file__).resolve().parents[1]


def validate(assign: dict, scenario: dict, data: dict) -> Tuple[dict, List[Tuple[str, bool, str]]]:
    rows: List[Tuple[str, bool, str]] = []

    def add(code: str, ok: bool, detail: str) -> None:
        rows.append((code, bool(ok), detail))

    add("V1", assign.get("format_version") == "1.0" and assign.get("contract_id") == "IC-ASSIGN-01"
        and assign.get("contract_version") == "1.0",
        f"format={assign.get('format_version')} contract={assign.get('contract_id')} v={assign.get('contract_version')}")
    records = assign.get("records") or []
    pop_sum = sum(int(z["pop"]) for z in data["zones"])
    flow_sum = sum(int(r.get("flow", 0)) for r in records if not isinstance(r.get("flow"), bool))
    add("V2", flow_sum == int(assign.get("total_flow", -1)) == pop_sum,
        f"sum_records={flow_sum} total_flow={assign.get('total_flow')} sum_pop={pop_sum}")

    zone_sum: Dict[str, int] = {}
    for r in records:
        zone_sum[r["zone_id"]] = zone_sum.get(r["zone_id"], 0) + int(r.get("flow", 0))
    v3 = all(zone_sum.get(z["zone_id"], 0) == int(z["pop"]) for z in data["zones"])
    add("V3", v3, f"zone_sums={sorted(zone_sum.items())}")

    v4 = all(r.get("route_id") == f"R:{r['zone_id']}:{r['gate_id']}:{r['mode']}" for r in records)
    add("V4", v4, "route_id == R:{zone}:{gate}:{mode}")
    mode_ok = {ap.MODE_BY_TYPE[s["type"]] for s in data["sinks"]}
    sink_for_mode = {ap.MODE_BY_TYPE[s["type"]]: s["sink_id"] for s in data["sinks"]}
    v5 = all(r.get("mode") in mode_ok for r in records) and len(sink_for_mode) == 5
    add("V5", v5, f"modes={sorted({r.get('mode') for r in records})}")
    keys = [(r["zone_id"], r["gate_id"], r["mode"]) for r in records]
    add("V6", len(keys) == len(set(keys)), f"records={len(keys)} unique={len(set(keys))}")
    v7 = all(isinstance(r.get("flow"), int) and not isinstance(r.get("flow"), bool) and r["flow"] > 0
             for r in records)
    add("V7", v7, "flow integer > 0")
    v8 = all(
        isinstance(r.get("guide_count"), int) and not isinstance(r.get("guide_count"), bool)
        and 0 <= r["guide_count"] <= r["flow"]
        and (r.get("guide_point") is not None or r["guide_count"] == 0)
        for r in records
    )
    add("V8", v8, "guide_count <= flow; null guide_point => 0")
    by_zone: Dict[str, set] = {}
    for r in records:
        by_zone.setdefault(r["zone_id"], set()).add(r.get("compliance"))
    v9 = all(len(v) == 1 and 0.0 <= next(iter(v)) <= 1.0 for v in by_zone.values())
    add("V9", v9, "per-zone compliance identical in [0,1]")

    # 四约束：用 records 的正流量映射到 (zone,gate,sink)。
    x = {
        (r["zone_id"], r["gate_id"], sink_for_mode[r["mode"]]): float(r["flow"])
        for r in records
    }
    checks = ap.check_solution(x, scenario)
    add("V10/C4", checks["C4"]["pass"], f"max_ratio={checks['C4']['max_ratio']:.6f} violations={len(checks['C4']['violations'])}")
    add("V11/C2", checks["C2"]["pass"], f"max_util={checks['C2']['max_util']:.6f}")
    add("V12/C3", checks["C3"]["pass"], f"max_util={checks['C3']['max_util']:.6f}")
    add("V3/C1", checks["C1"]["pass"], f"max_abs_error={checks['C1']['max_abs_error']:.9f}")
    guide_ids = {r.get("guide_point") for r in records if r.get("guide_point") is not None}
    add("V13", len(guide_ids) <= 20, f"distinct_guide_points={len(guide_ids)}")
    finite = True
    def walk(obj):
        nonlocal finite
        if isinstance(obj, bool) or obj is None or isinstance(obj, str):
            return
        if isinstance(obj, (int, float)):
            if not math.isfinite(float(obj)):
                finite = False
        elif isinstance(obj, dict):
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)
    walk(records)
    add("V14", finite, "records contain no NaN/Infinity/numeric strings")
    canonical = json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    got = (assign.get("audit") or {}).get("assign_hash")
    add("V15", got == expected, f"got={got} expected={expected}")
    return checks, rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="G2 assign V1–V15 / 四约束检查")
    parser.add_argument("--input", default=str(INPUT))
    parser.add_argument("--assign", default=str(ROOT / "deliverables/G2/M3/assign_S0.json"))
    parser.add_argument("--config", default=str(ROOT / "config/config.yaml"))
    args = parser.parse_args(argv)
    scenario, data, _cfg = load_input(args.input, args.config)
    assign = json.loads(Path(args.assign).read_text(encoding="utf-8"))
    checks, rows = validate(assign, scenario, data)
    print(f"[check] input={data['input_id']} assign={args.assign}")
    for code, ok, detail in rows:
        print(f"[{code}] {'PASS' if ok else 'FAIL'} {detail}")
    print(f"[check] C1-C4 all_pass={checks['all_pass']} "
          f"variables_total={checks['variables_total']} allowed={checks['variables_allowed']} "
          f"total_flow={checks['total_flow']}")
    ok = all(ok for _, ok, _ in rows) and checks["all_pass"]
    print(f"[check] {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
