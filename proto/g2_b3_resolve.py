#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 M3 · 使用首轮 B3 阻抗进行第二次静态求解（单轮、仅目标成本更新）。

输入：
  - 首份分配输入（约束基准不变）：deliverables/G2/M3/inputs/assign_inputs_S0.json
  - 首轮 B3 阻抗：deliverables/G2/M2/evidence/r2/B3-UNVERIFIED.zip

输出：
  - deliverables/G2/M3/B3_resolve_20270101/assign_S0.json（候选方案）
  - 同目录候选输入（原字节复制）、F4/F5 新成本、边权表、求解日志与摘要

边界：
  - 只把 B3 阻抗用于 LP 目标成本；C1–C4、允许 OD 和默认路径分母继续使用
    基线输入，避免把阻抗更新与约束变更混在一起；
  - 队列等待成本在本次目标中为 0（首轮 M3 静态 x 也是 W=0 求解，queue 只是审计
    代理）；不据此宣称 MSA 收敛。
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import heapq
import json
import math
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import assign_proto as ap
from g2_assign import INPUT, load_input


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/config.yaml"
B3_ZIP = ROOT / "deliverables/G2/M2/evidence/r2/B3-UNVERIFIED.zip"
GRAPH = ROOT / "data/processed/graph.json"
OUT_DIR = ROOT / "deliverables/G2/M3/B3_resolve_20270101"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_b3(zip_path: Path) -> tuple[dict, dict, str]:
    import zipfile

    z = zipfile.ZipFile(zip_path)
    rec_name = next(n for n in z.namelist() if n.endswith("/run_record.draft.json"))
    imp_name = next(n for n in z.namelist() if n.endswith("/iter_1/realized_edge_times.json"))
    imp_bytes = z.read(imp_name)
    return json.loads(z.read(rec_name)), json.loads(imp_bytes), hashlib.sha256(imp_bytes).hexdigest()


def aggregate_edges(graph: dict, impedance: dict, v0: float) -> tuple[dict, dict]:
    sums = {e["edge_id"]: [0, 0.0] for e in graph["edges"]}
    for snap in impedance["snapshots"]:
        for row in snap["edges"]:
            eid = row["edge_id"]
            sc = row["sample_count"]
            mean = row["mean_travel_time_s"]
            if eid not in sums:
                raise ValueError(f"E_B3_EDGE_UNKNOWN {eid}")
            if sc > 0:
                if mean is None or not math.isfinite(float(mean)):
                    raise ValueError(f"E_B3_MEAN {eid}")
                sums[eid][0] += int(sc)
                sums[eid][1] += float(sc) * float(mean)
    weights = {}
    meta = {}
    for e in graph["edges"]:
        eid = e["edge_id"]
        count, total = sums[eid]
        if count > 0:
            weight = total / count
            fallback = False
        else:
            weight = float(e["length"]) / v0
            fallback = True
        if not (math.isfinite(weight) and weight > 0):
            raise ValueError(f"E_EDGE_WEIGHT {eid} {weight}")
        weights[eid] = weight
        meta[eid] = {
            "edge_id": eid,
            "from": e["from"],
            "to": e["to"],
            "length_m": float(e["length"]),
            "sample_count_total": count,
            "mean_travel_time_s": weight,
            "fallback_free_flow": fallback,
            "free_flow_s": float(e["length"]) / v0,
        }
    return weights, meta


def shortest(adj: dict, src: str, weights: dict) -> tuple[dict, dict]:
    dist = {src: 0.0}
    prev = {}
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d != dist.get(u):
            continue
        for v, eid in adj.get(u, []):
            nd = d + weights[eid]
            if nd < dist.get(v, float("inf")) - 1e-12:
                dist[v] = nd
                prev[v] = (u, eid)
                heapq.heappush(pq, (nd, v))
    return dist, prev


def path_edges(prev: dict, src: str, dst: str) -> list:
    out = []
    cur = dst
    while cur != src:
        u, eid = prev[cur]
        out.append(eid)
        cur = u
    out.reverse()
    return out


def repair_integer(x_int: dict, scenario: dict, meta: dict) -> tuple[dict, list]:
    """G1 rounding can leave one unit over a fractional sink cap; repair by
    moving same-zone units to an allowed OD with spare gate/sink capacity."""
    allowed = list(meta["allowed"])
    by_zone = defaultdict(list)
    for key in allowed:
        by_zone[key[0]].append(key)
    gate_caps = meta["gate_caps"]
    sink_caps = meta["sink_caps"]
    repairs = []
    for _ in range(100):
        gate_load = defaultdict(int)
        sink_load = defaultdict(int)
        for (z, g, s), v in x_int.items():
            gate_load[g] += int(v)
            sink_load[s] += int(v)
        bad_sink = next((s for s, v in sink_load.items() if v > sink_caps[s] + 1e-9), None)
        bad_gate = next((g for g, v in gate_load.items() if v > gate_caps[g] + 1e-9), None)
        if bad_sink is None and bad_gate is None:
            return x_int, repairs
        moved = False
        # Prefer repairing the sink overload; each move keeps the zone total.
        if bad_sink is not None:
            for z, keys in by_zone.items():
                srcs = [k for k in keys if k[2] == bad_sink and x_int.get(k, 0) > 0]
                for src in srcs:
                    for dst in keys:
                        if dst[2] == bad_sink or dst == src:
                            continue
                        _, g, s = dst
                        if (gate_load[g] + 1 <= gate_caps[g] + 1e-9
                                and sink_load[s] + 1 <= sink_caps[s] + 1e-9):
                            x_int[src] -= 1
                            x_int[dst] += 1
                            repairs.append({
                                "zone_id": z, "from": list(src), "to": list(dst),
                                "reason": "C2/C3 integer-cap repair",
                            })
                            moved = True
                            break
                    if moved:
                        break
                if moved:
                    break
        if not moved and bad_gate is not None:
            # Symmetric gate overload repair (not expected in current S0).
            for z, keys in by_zone.items():
                srcs = [k for k in keys if k[1] == bad_gate and x_int.get(k, 0) > 0]
                for src in srcs:
                    for dst in keys:
                        if dst[1] == bad_gate or dst == src:
                            continue
                        _, g, s = dst
                        if (gate_load[g] + 1 <= gate_caps[g] + 1e-9
                                and sink_load[s] + 1 <= sink_caps[s] + 1e-9):
                            x_int[src] -= 1
                            x_int[dst] += 1
                            repairs.append({
                                "zone_id": z, "from": list(src), "to": list(dst),
                                "reason": "C2 integer-cap repair",
                            })
                            moved = True
                            break
                    if moved:
                        break
                if moved:
                    break
        if not moved:
            raise SystemExit("E_INTEGER_REPAIR_FAILED")
    raise SystemExit("E_INTEGER_REPAIR_LIMIT")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="G2 M3 B3 impedance re-solve")
    parser.add_argument("--input", default=str(INPUT))
    parser.add_argument("--zip", default=str(B3_ZIP))
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    if out_dir.exists():
        raise SystemExit(f"E_OUT_EXISTS {out_dir}")
    out_dir.mkdir(parents=True)
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    v0 = float(config["walking_speed_m_s"]["v0"])
    graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    record, impedance, impedance_sha = load_b3(Path(args.zip))
    if (record.get("group"), record.get("strategy"), record.get("iterations"),
            record.get("converged"), impedance.get("iteration")) != ("B3", "route+mode", 1, False, 1):
        raise SystemExit("E_B3_IDENTITY: 首轮 B3 身份/单轮标记不符")
    if impedance.get("source") != "simulation" or impedance.get("synthetic") is not False:
        raise SystemExit("E_B3_SOURCE: 阻抗来源/合成标记不符")
    if len(impedance["snapshots"]) != 240:
        raise SystemExit(f"E_B3_SNAPSHOTS {len(impedance['snapshots'])}")

    weights, edge_meta = aggregate_edges(graph, impedance, v0)
    adjacency = {}
    for e in graph["edges"]:
        adjacency.setdefault(e["from"], []).append((e["to"], e["edge_id"]))
    gates = [n["node_id"] for n in graph["nodes"] if n.get("type") == "gate"]
    sinks = [n["node_id"] for n in graph["nodes"] if n.get("type") == "sink"]
    zones = [z["zone_id"] for z in json.loads(Path(args.input).read_text(encoding="utf-8"))["zones"]]

    # F4/F5 objective costs from the realized edge weights; all paths are open in S0.
    f4, f5 = {}, {}
    f4_paths, f5_paths = {}, {}
    for z in zones:
        dist, prev = shortest(adjacency, z, weights)
        for g in gates:
            if g not in dist:
                raise SystemExit(f"E_F4_UNREACHABLE {z}->{g}")
            edges = path_edges(prev, z, g)
            f4[(z, g)] = dist[g]
            f4_paths[(z, g)] = edges
    for g in gates:
        dist, prev = shortest(adjacency, g, weights)
        for s in sinks:
            if s not in dist:
                raise SystemExit(f"E_F5_UNREACHABLE {g}->{s}")
            edges = path_edges(prev, g, s)
            f5[(g, s)] = dist[s]
            f5_paths[(g, s)] = edges

    scenario, data, cfg_info = load_input(args.input, str(CONFIG))
    # Build baseline constraints (including C4/allow-list) then replace only the
    # objective vector with B3 realized segment costs.
    model, meta = ap.build_lp(scenario, queue_wait={})
    for i, key in enumerate(model.keys):
        if key[0] == "x":
            _, z, g, s = key
            model.costs[i] = f4[(z, g)] + f5[(g, s)]
    raw = ap.solve_lp(model)
    if raw["status"] != "OPTIMAL":
        raise SystemExit(f"E_SOLVER {raw['status']}")
    x = ap.x_dict(model, raw["values"])
    checks = ap.check_solution(x, scenario, meta)
    if not checks["all_pass"]:
        raise SystemExit("E_BASELINE_CONSTRAINTS_FAIL")
    x_int, rinfo = ap.round_solution(x, scenario, meta)
    if x_int is None:
        raise SystemExit(f"E_ROUNDING {rinfo}")
    checks_int = ap.check_solution({k: float(v) for k, v in x_int.items()}, scenario, meta)
    repairs = []
    if not checks_int["all_pass"]:
        x_int, repairs = repair_integer(x_int, scenario, meta)
        checks_int = ap.check_solution({k: float(v) for k, v in x_int.items()}, scenario, meta)
    if not checks_int["all_pass"]:
        raise SystemExit(
            "E_INTEGER_CONSTRAINTS_FAIL "
            + json.dumps({k: checks_int[k]["pass"] for k in ("C1", "C2", "C3", "C4")})
        )
    new_obj = sum(
        model.costs[i] * raw["values"][i]
        for i, key in enumerate(model.keys) if key[0] == "x"
    )
    msa = {
        "objective": new_obj,
        "walk_obj": new_obj,
        "queue_obj": 0.0,
        "rounds": 1,
        "converged": False,
        "T95_hat": 0.0,
    }
    assign = ap.build_assign(scenario, x_int, checks_int, msa)
    assign["synthetic"] = False
    assign["data_status"] = "unverified"
    assign["graph_hash"] = scenario["graph_hash"]

    # Preserve the candidate input bytes; it remains the constraint basis.
    shutil.copyfile(args.input, out_dir / "assign_inputs_S0.json")
    (out_dir / "assign_S0.json").write_text(
        json.dumps(assign, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    edge_rows = [edge_meta[eid] for eid in sorted(edge_meta)]
    with (out_dir / "b3_edge_weights.csv").open("w", encoding="utf-8", newline="") as f:
        fields = ["edge_id", "from", "to", "length_m", "sample_count_total",
                  "mean_travel_time_s", "fallback_free_flow", "free_flow_s"]
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        for row in edge_rows:
            writer.writerow(row)
    seg_rows = []
    for kind, table, paths, costs in (
        ("F4", "zone_gate", f4_paths, f4),
        ("F5", "gate_sink", f5_paths, f5),
    ):
        for key in sorted(paths):
            edges = paths[key]
            fallback_edges = [e for e in edges if edge_meta[e]["fallback_free_flow"]]
            fallback_seconds = sum(edge_meta[e]["free_flow_s"] for e in fallback_edges)
            seg_rows.append(
                {
                    "kind": kind,
                    "table": table,
                    "start": key[0],
                    "end": key[1],
                    "cost_s": costs[key],
                    "edge_count": len(edges),
                    "fallback_edge_count": len(fallback_edges),
                    "fallback_seconds": fallback_seconds,
                    "path_edge_ids": edges,
                }
            )
    with (out_dir / "b3_segment_costs.json").open("w", encoding="utf-8") as f:
        json.dump(
            {
                "format_version": "g2-m3-b3-resolve-1.0",
                "source": {
                    "run_id": record["run_id"],
                    "assign_hash": record["assign_hash"],
                    "impedance_sha256": impedance_sha,
                    "b3_zip_sha256": sha256_file(Path(args.zip)),
                    "input_sha256": sha256_file(Path(args.input)),
                    "graph_sha256": sha256_file(GRAPH),
                    "config_sha256": sha256_file(CONFIG),
                },
                "aggregation": "sum(sample_count*mean_travel_time_s)/sum(sample_count); zero samples -> length/1.34",
                "edge_count_with_samples": sum(1 for x in edge_meta.values() if x["sample_count_total"] > 0),
                "edge_count_fallback": sum(1 for x in edge_meta.values() if x["fallback_free_flow"]),
                "f4": [r for r in seg_rows if r["kind"] == "F4"],
                "f5": [r for r in seg_rows if r["kind"] == "F5"],
            },
            f, ensure_ascii=False, indent=2,
        )
    summary = {
        "candidate_assign_id": assign["assign_id"],
        "candidate_assign_hash": assign["audit"]["assign_hash"],
        "candidate_file_sha256": sha256_file(out_dir / "assign_S0.json"),
        "candidate_input_sha256": sha256_file(out_dir / "assign_inputs_S0.json"),
        "first_assign_hash": record["assign_hash"],
        "same_records_as_first": assign["audit"]["assign_hash"] == record["assign_hash"],
        "solver_backend": raw["backend"],
        "solver_status": raw["status"],
        "solver_objective": new_obj,
        "constraints": "baseline input F4/F5/default paths; C1-C4 unchanged",
        "queue_cost": 0.0,
        "integer_repairs": repairs,
        "impedance_iteration": 1,
        "m2_replay_required": True,
    }
    (out_dir / "resolve_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[B3-resolve] candidate={assign['assign_id']} hash={assign['audit']['assign_hash']}")
    print(f"[B3-resolve] same_records={summary['same_records_as_first']} "
          f"objective={new_obj:.3f} backend={raw['backend']}")
    print(f"[B3-resolve] edge samples={sum(1 for x in edge_meta.values() if x['sample_count_total']>0)} "
          f"fallback={sum(1 for x in edge_meta.values() if x['fallback_free_flow'])}")
    print(f"[B3-resolve] out={out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
