#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 W2 · 真实冻结图上的静态分配 LP。

输入：deliverables/G2/M3/inputs/assign_inputs_S0.json（由 g2_build_inputs.py 构造）
输出：deliverables/G2/M3/assign_S0.json（IC-ASSIGN-01 v1.0 格式；不改字段）

主路径是 OR-Tools GLOP；本机缺 OR-Tools 时沿用 assign_proto 的同模型后备单纯形，
并在报告中如实记录。G2 只做静态 1 轮 LP，不做 5 轮 MSA。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Tuple

import assign_proto as ap


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "deliverables/G2/M3/inputs/assign_inputs_S0.json"
OUT = ROOT / "deliverables/G2/M3/assign_S0.json"


def load_input(path: str = str(INPUT), config_path: str = str(ROOT / "config/config.yaml")):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg_info = ap.load_config(config_path)
    if data["config_hash"] != cfg_info["hash"]:
        raise ValueError(f"E_CONFIG_HASH: input={data['config_hash']} config={cfg_info['hash']}")
    scenario = {
        "scenario_id": data["scenario_id"],
        "synthetic": bool(data["synthetic"]),
        "data_status": data["data_status"],
        "clearance_time_s": float(data["clearance_time_s"]),
        "detour_limit": float(data["detour_limit"]),
        "c0": float(data["c0"]),
        "zones": data["zones"],
        "gates": data["gates"],
        "sinks": data["sinks"],
        "zone_gate_walk": {
            (r["zone_id"], r["gate_id"]): float(r["walk_time_s"])
            for r in data["zone_gate_walktimes"]
            if r.get("reachable") is True and r.get("walk_time_s") is not None
        },
        "gate_sink_walk": {
            (r["gate_id"], r["sink_id"]): float(r["walk_time_s"])
            for r in data["gate_sink_walktimes"]
            if r.get("reachable") is True and r.get("walk_time_s") is not None
        },
        "default_paths": {r["zone_id"]: r for r in data["default_paths"]},
        "coverage": {r["zone_id"]: r for r in data["coverage"]},
        "guide_point_budget": 20,
        "coverage_radius_m": 30.0,
        "graph_hash": data["graph_hash"],
    }
    ap.apply_config(scenario, cfg_info)
    return scenario, data, cfg_info


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="G2 M3 真实图静态 LP")
    parser.add_argument("--input", default=str(INPUT))
    parser.add_argument("--out", default=str(OUT))
    parser.add_argument("--config", default=str(ROOT / "config/config.yaml"))
    parser.add_argument("--rounds", type=int, default=1,
                        help="G2 静态联调默认 1 轮；闭环另由 W3 执行")
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args(argv)

    scenario, data, cfg_info = load_input(args.input, args.config)
    print(f"[input] id={data['input_id']} zones={len(data['zones'])} gates={len(data['gates'])} "
          f"sinks={len(data['sinks'])} F4={len(data['zone_gate_walktimes'])} "
          f"F5={len(data['gate_sink_walktimes'])}")
    print(f"[input] config_hash={data['config_hash']} graph_hash={data['graph_hash']}")
    print(f"[input] synthetic={data['synthetic']} data_status={data['data_status']} "
          f"T={data['clearance_time_s']:.0f}s detour_limit={data['detour_limit']}")
    print(f"[solver] backend={'ortools-glop' if ap.HAS_ORTOOLS else 'builtin-simplex (OR-Tools 未安装)'}")
    t0 = time.perf_counter()
    msa = ap.run_msa(scenario, max_rounds=args.rounds)
    elapsed = (time.perf_counter() - t0) * 1000.0
    if msa["status"] != "OPTIMAL":
        print(f"[solver] status={msa['status']} elapsed_ms={elapsed:.1f}")
        print("[result] INFEASIBLE/NOT_OPTIMAL; 不写 assign")
        return 2
    x = msa["x"]
    checks = ap.check_solution(x, scenario, msa.get("meta"))
    ap.print_checks(checks)
    print(f"[solver] status=OPTIMAL backend={msa['backend']} elapsed_ms={elapsed:.1f}")
    print(f"[objective] total_person_seconds={msa['objective']:.3f} "
          f"walk={msa['walk_obj']:.3f} queue={msa['queue_obj']:.3f}")
    x_int, rinfo = ap.round_solution(x, scenario, msa["meta"] or ap.build_lp(scenario)[1])
    if x_int is None:
        print(f"[rounding] FAIL {rinfo}")
        return 5
    checks_int = ap.check_solution({k: float(v) for k, v in x_int.items()}, scenario, msa["meta"])
    print(f"[rounding] integer total={sum(x_int.values())} all_pass={checks_int['all_pass']}")
    if not checks_int["all_pass"]:
        print("[result] INTEGER_CHECK_FAIL; 不写 assign")
        return 5
    assign = ap.build_assign(scenario, x_int, checks_int, msa)
    # G1 的 build_assign 固定 synthetic/data_status 并计算合成图摘要；G2 真实图
    # 的信封在新增脚本内覆盖，不改冻结的 G1 文件。
    assign["synthetic"] = False
    assign["data_status"] = "unverified"
    assign["graph_hash"] = scenario["graph_hash"]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(assign, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[assign] {out} records={len(assign['records'])} total={assign['total_flow']} "
          f"assign_id={assign['assign_id']} assign_hash={assign['audit']['assign_hash']}")
    print("[result] PASS")
    if args.json_out:
        summary = {
            "input_id": data["input_id"],
            "config_hash": data["config_hash"],
            "graph_hash": data["graph_hash"],
            "solver_status": msa["status"],
            "backend": msa["backend"],
            "variables_total": 320,
            "allowed_ods": checks["variables_allowed"],
            "total_flow": checks["total_flow"],
            "objective_person_seconds": msa["objective"],
            "checks": checks,
            "elapsed_ms": elapsed,
            "assign_id": assign["assign_id"],
            "assign_hash": assign["audit"]["assign_hash"],
        }
        Path(args.json_out).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
