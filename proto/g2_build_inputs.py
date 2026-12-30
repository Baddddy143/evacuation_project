#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 W1 · 从冻结数据构造分配器真实输入（只读 data/config，不修改它们）。

输出：deliverables/G2/M3/inputs/assign_inputs_S0.json
原则：
  - 区人口/默认门/汇点/门能力/区→门时间来自 M1 冻结文件；
  - 正式 F5/R5 未供，按 G2 联调降级：M3 从冻结图最短路派生，reachable=true + UNVERIFIED/DEGRADED，
    不是正式数据，M1 的 R5 仍待补；
  - 默认汇点按 G2-M3-01 假设（最近且 service_rate*T≥1000 的汇点），因为严格按
    契约最近汇点会落到出租车/住宿等低能力汇点并导致 LP 不可行；
  - 1.3× 直线距离不用于本文件；F5 只用冻结图的边长度/v0。
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import heapq
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import assign_proto as ap
import coverage as covmod


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed"
CONFIG = ROOT / "config" / "config.yaml"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> List[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def dijkstra(g: dict, src: str, v0: float) -> Tuple[Dict[str, float], Dict[str, List[str]]]:
    adj: Dict[str, List[Tuple[str, float, str]]] = {}
    for e in g["edges"]:
        adj.setdefault(e["from"], []).append((e["to"], float(e["length"]), e["edge_id"]))
    dist = {src: 0.0}
    prev: Dict[str, Tuple[str, str]] = {}
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d != dist.get(u):
            continue
        for v, length, edge_id in adj.get(u, []):
            nd = d + length / v0
            if nd < dist.get(v, float("inf")) - 1e-12:
                dist[v] = nd
                prev[v] = (u, edge_id)
                heapq.heappush(pq, (nd, v))
    paths: Dict[str, List[str]] = {}
    for target in dist:
        edges: List[str] = []
        cur = target
        while cur != src and cur in prev:
            u, eid = prev[cur]
            edges.append(eid)
            cur = u
        edges.reverse()
        paths[target] = edges
    return dist, paths


def build(clearance_time_s: float, default_cap_threshold: float) -> dict:
    cfg_info = ap.load_config(str(CONFIG))
    cfg = cfg_info["data"]
    v0 = float(cfg["walking_speed_m_s"]["v0"])
    c0 = float(cfg["guidance"]["c0"])
    detour_limit = 1.0 + float(cfg["max_detour_fraction"])

    graph = json.loads((SRC / "graph.json").read_text(encoding="utf-8"))
    nodes = {n["node_id"]: n for n in graph["nodes"]}
    gates_n = [n["node_id"] for n in graph["nodes"] if n.get("type") == "gate"]
    sinks_n = [n["node_id"] for n in graph["nodes"] if n.get("type") == "sink"]

    zones_csv = read_csv(SRC / "zones.csv")
    sinks_csv = read_csv(SRC / "sinks.csv")
    gate_walk_csv = read_csv(SRC / "gate_walktimes.csv")
    guide_csv = read_csv(SRC / "guide_points.csv")
    if not (len(zones_csv) == 16 and len(sinks_csv) == 5 and len(gate_walk_csv) == 64
            and len(guide_csv) == 20):
        raise ValueError("冻结数据行数不符：期望 16/5/64/20")

    zones = []
    for r in zones_csv:
        zones.append(
            {
                "zone_id": r["zone_id"],
                "pop": int(r["pop"]),
                "default_gate": r["default_gate"],
                "level": r["level"],
                "status": r["status"],
                "evidence_ref": r.get("evidence_ref", ""),
            }
        )
    if sum(z["pop"] for z in zones) != 10000:
        raise ValueError("zones pop 合计不是 10000")

    sinks = []
    for r in sinks_csv:
        sinks.append(
            {
                "sink_id": r["sink_id"],
                "type": r["type"],
                "capacity": int(float(r["capacity"])),
                "service_rate": float(r["service_rate"]),
                "batch_size": float(r["batch_size"]) if r.get("batch_size") else None,
                "headway": float(r["headway"]) if r.get("headway") else None,
                "status": r["status"],
                "evidence_ref": r.get("evidence_ref", ""),
            }
        )

    # 门能力：冻结图 type=door 且 from 为门的边；4 门各一条。
    gates = []
    for gate in gates_n:
        door_edges = [e for e in graph["edges"] if e.get("type") == "door" and e.get("from") == gate]
        if len(door_edges) != 1:
            raise ValueError(f"门 {gate} 的 door 边数量为 {len(door_edges)}，期望 1")
        e = door_edges[0]
        gates.append(
            {
                "gate_id": gate,
                "capacity_persons_per_s": float(e["capacity"]),
                "width_m": float(e["width"]),
                "flow_per_m_s": 1.2,
                "status": e["status"],
                "evidence_ref": e.get("evidence_ref", ""),
                "source_edge_id": e["edge_id"],
            }
        )

    # F4：直接取 M1 的冻结 64 格；reachable=true 的才入输入。
    f4: Dict[Tuple[str, str], dict] = {}
    for r in gate_walk_csv:
        reachable = str(r.get("reachable", "")).strip().lower() == "true"
        if not reachable:
            continue
        time_s = float(r["walk_time_s"])
        dist_m = float(r["distance_m"])
        if not (time_s > 0 and dist_m > 0):
            raise ValueError(f"F4 非法时间/距离：{r['zone_id']} {r['gate_id']}")
        f4[(r["zone_id"], r["gate_id"])] = {
            "zone_id": r["zone_id"],
            "gate_id": r["gate_id"],
            "walk_time_s": time_s,
            "distance_m": dist_m,
            "reachable": True,
            "status": r["status"],
            "calculation_status": r.get("calculation_status", ""),
            "evidence_ref": r.get("evidence_ref", ""),
            "source_file": "data/processed/gate_walktimes.csv",
        }
    if len(f4) != 64:
        raise ValueError(f"F4 reachable 行数 {len(f4)}，期望 64")

    # F5/R5：M1 正式表缺失；仅作 G2 联调派生，明标 UNVERIFIED/DEGRADED。
    f5: Dict[Tuple[str, str], dict] = {}
    for gate in gates_n:
        dist, paths = dijkstra(graph, gate, v0)
        for sink in sinks_n:
            if sink not in dist:
                f5[(gate, sink)] = {
                    "gate_id": gate,
                    "sink_id": sink,
                    "walk_time_s": None,
                    "distance_m": None,
                    "reachable": False,
                    "status": "UNREACHABLE",
                    "calculation_status": "DERIVED_F5_G2",
                    "degraded": True,
                    "degradation_code": "DEGRADED_F5_G2",
                    "degradation": "IC-ASSIGN-01 F5/R5 gate_sink_walktimes.csv formal missing; M3 G2 derived only; not IC-GRAPH freeze",
                    "route_edge_ids": [],
                    "evidence_ref": f"graph.json:{sha256_file(SRC / 'graph.json')[:12]};G2_M3_F5_DERIVED",
                    "source_file": "M3 G2 derived from data/processed/graph.json",
                }
                continue
            # 距离为最短路长度；time = length/v0；图边长度单位 m。
            time_s = dist[sink]
            distance_m = 0.0
            edge_by_id = {e["edge_id"]: e for e in graph["edges"]}
            for eid in paths[sink]:
                distance_m += float(edge_by_id[eid]["length"])
            f5[(gate, sink)] = {
                "gate_id": gate,
                "sink_id": sink,
                "walk_time_s": time_s,
                "distance_m": distance_m,
                "reachable": True,
                "status": "UNVERIFIED",
                "calculation_status": "DERIVED_F5_G2",
                "degraded": True,
                "degradation_code": "DEGRADED_F5_G2",
                "degradation": "IC-ASSIGN-01 F5/R5 gate_sink_walktimes.csv formal missing; M3 G2 derived only; not IC-GRAPH freeze",
                "route_edge_ids": paths[sink],
                "evidence_ref": (
                    f"graph.json:{sha256_file(SRC / 'graph.json')[:12]};"
                    f"M3_G2_F5_DERIVED;M1_F5_FORMAL_PENDING"
                ),
                "source_file": "M3 G2 derived from data/processed/graph.json",
            }
    if len(f5) != 20:
        raise ValueError(f"F5 行数 {len(f5)}，期望 20")

    # 覆盖率：M1 20 个候选点 + 区质心；所有 UNVERIFIED；不将候选当保证覆盖。
    cov_zones = [
        {
            "zone_id": z["zone_id"],
            "pop": z["pop"],
            "x": float(nodes[z["zone_id"]]["x"]),
            "y": float(nodes[z["zone_id"]]["y"]),
        }
        for z in zones
    ]
    pts = [
        {
            "point_id": r["point_id"],
            "x": float(r["x"]),
            "y": float(r["y"]),
            "radius_m": float(r.get("coverage_radius_m") or 30),
            "standing_staff": int(float(r.get("standing_staff") or 0)),
        }
        for r in guide_csv
    ]
    cov_rows = covmod.coverage_for_zones(cov_zones, pts, c0=c0, crs="wgs84")
    coverage = {}
    for row in cov_rows:
        coverage[row["zone_id"]] = {
            "covered_pop": row["covered_pop"],
            "cov_z": row["cov_z"],
            "c_z": row["c_z"],
            "c0": c0,
            "guide_point_id": row["guide_point_id"],
            "status": "UNVERIFIED",
            "source": "M3 coverage.py on data/processed/guide_points.csv",
        }

    # 默认路径：默认门取 zones；默认汇点用 G2-M3-01 假设。
    sink_by_id = {s["sink_id"]: s for s in sinks}
    default_paths = {}
    for z in zones:
        dg = z["default_gate"]
        candidates = []
        for s in sinks:
            row = f5.get((dg, s["sink_id"]))
            if row and row["reachable"] and row["walk_time_s"] is not None:
                candidates.append((row["walk_time_s"], s["sink_id"], s))
        if not candidates:
            raise ValueError(f"默认门 {dg} 没有可达汇点")
        # G2-M3-01：最近且 service_rate*T >= 阈值；若无满足者退回最近。
        eligible = [
            c for c in candidates
            if c[2]["service_rate"] * clearance_time_s >= default_cap_threshold
        ]
        pool = eligible or candidates
        best = min(pool, key=lambda x: (x[0], x[1]))
        f4_row = f4[(z["zone_id"], dg)]
        d_walk = f4_row["walk_time_s"] + best[0]
        mode = ap.MODE_BY_TYPE[best[2]["type"]]
        default_paths[z["zone_id"]] = {
            "zone_id": z["zone_id"],
            "default_gate": dg,
            "default_sink_id": best[1],
            "default_mode": mode,
            "default_walk_time_s": d_walk,
            "route_id": f"R:{z['zone_id']}:{dg}:{mode}",
            "status": "UNVERIFIED",
            "default_sink_source": "G2-M3-01",
            "degraded": True,
            "degradation_code": "DEGRADED_F6_G2_M3_01",
            "degradation": "IC-ASSIGN-01 F6/R6 default_paths.csv missing; G2-M3-01 default sink assumption only; not IC-GRAPH freeze",
            "default_sink_rule": (
                f"从默认门出发，取 F5 最近且 service_rate*T≥{default_cap_threshold:g} 的汇点；"
                "仅 G2 联调假设，F6/R6 正式缺省"
            ),
        }

    # 构造与 assign_proto 相同的 scenario 以使用其配置/指纹函数。
    scenario = {
        "scenario_id": "S0",
        "synthetic": False,
        "data_status": "unverified",
        "clearance_time_s": float(clearance_time_s),
        "detour_limit": detour_limit,
        "c0": c0,
        "zones": zones,
        "gates": gates,
        "sinks": sinks,
        "zone_gate_walk": {(k[0], k[1]): v["walk_time_s"] for k, v in f4.items()},
        "gate_sink_walk": {
            k: v["walk_time_s"] for k, v in f5.items() if v["walk_time_s"] is not None
        },
        "default_paths": default_paths,
        "coverage": coverage,
        "guide_point_budget": 20,
        "coverage_radius_m": float(cfg["guidance"]["coverage_radius_m"]),
        "graph_hash": sha256_file(SRC / "graph.json"),
    }
    ap.apply_config(scenario, cfg_info)

    # 写出的输入 JSON（字段都能指到供方/路径）。
    out = {
        "format_version": "g2-assign-input-1.0",
        "input_id": f"G2-M3-S0-{scenario['graph_hash'][:8]}",
        "scenario_id": "S0",
        "synthetic": False,
        "data_status": "unverified",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "config_hash": scenario["config_hash"],
        "graph_hash": scenario["graph_hash"],
        "clearance_time_s": float(clearance_time_s),
        "detour_limit": detour_limit,
        "c0": c0,
        "zones": zones,
        "gates": gates,
        "sinks": sinks,
        "zone_gate_walktimes": [f4[k] for k in sorted(f4)],
        "gate_sink_walktimes": [f5[k] for k in sorted(f5)],
        "default_paths": [default_paths[k] for k in sorted(default_paths)],
        "coverage": [{"zone_id": k, **coverage[k]} for k in sorted(coverage)],
        "sources": {
            "graph.json": {"sha256": sha256_file(SRC / "graph.json"), "nodes": len(graph["nodes"]),
                           "edges": len(graph["edges"])},
            "zones.csv": {"sha256": sha256_file(SRC / "zones.csv"), "rows": len(zones_csv)},
            "sinks.csv": {"sha256": sha256_file(SRC / "sinks.csv"), "rows": len(sinks_csv)},
            "gate_walktimes.csv": {"sha256": sha256_file(SRC / "gate_walktimes.csv"),
                                    "rows": len(gate_walk_csv)},
            "guide_points.csv": {"sha256": sha256_file(SRC / "guide_points.csv"),
                                 "rows": len(guide_csv)},
            "config/config.yaml": {"sha256": cfg_info["hash"]},
            "gate_sink_walktimes": {"status": "M3_DERIVED_G2_UNVERIFIED_DEGRADED", "rows": len(f5),
                                     "contract": "IC-ASSIGN-01 F5/R5",
                                     "reason": "M1 正式 F5/R5 gate_sink_walktimes.csv 未供；按 G2 联调从冻结图派生"},
            "default_paths": {"status": "M3_G2_ASSUMPTION_UNVERIFIED_DEGRADED", "rule": "G2-M3-01",
                              "contract": "IC-ASSIGN-01 F6/R6",
                              "reason": "M1 F6/R6 default_paths.csv 未供；G2-M3-01 默认汇点待核"},
        },
        "assumptions": [
            {"code": "G2-M3-01", "field": "default_paths.default_sink_id",
             "contract": "IC-ASSIGN-01 F6/R6 default_paths.csv",
             "status": "UNVERIFIED", "value": f"最近且 service_rate*T≥{default_cap_threshold:g} 的汇点",
             "impact": "默认路径分母；严格按契约最近汇点会落入低能力出租车/住宿并导致 LP 不可行"},
            {"code": "G2-M3-02", "field": "gate_sink_walktimes",
             "contract": "IC-ASSIGN-01 F5/R5 gate_sink_walktimes.csv",
             "status": "UNVERIFIED", "value": "冻结图最短路 length/1.34",
             "impact": "M1 正式 F5 待补；本表仅 G2 联调"},
            {"code": "G2-M3-03", "field": "clearance_time_s",
             "status": "UNVERIFIED", "value": float(clearance_time_s),
             "impact": "G2 联调采用 1800 s；若按 900 s，Σ汇点能力不足，LP 不可行"},
            {"code": "G2-M3-04", "field": "coverage",
             "status": "UNVERIFIED", "value": "20 个候选点 30 m 覆盖",
             "impact": "当前真实数据下 16 区质心均未被 30 m 覆盖，cov_z=0、c_z=0.3"},
        ],
        "contract_scope": {
            "IC-GRAPH-01": "v1.0 (PR #14 / edebf04) 只定义图/节点/边/zones/zones_mapping/sinks/F4 gate_walktimes/guide_points；不含 gate_sink_walktimes 与 default_paths",
            "F5_R5": "IC-ASSIGN-01 v1.0 的字段定义已冻结；R5 gate_sink_walktimes.csv 数据供给/取证未关闭",
            "F6_R6": "IC-ASSIGN-01 v1.0 的字段定义已冻结；R6 default_paths.csv 数据供给/取证未关闭",
            "L0_boundary": "2026-12-27 L0 确认：G2 派生 F5/默认汇点不纳入 IC-GRAPH-01 冻结范围；保留 UNVERIFIED/DEGRADED，单独登记",
        },
        "degradations": [
            {"code": "DEGRADED_F5_G2", "field": "gate_sink_walktimes",
             "contract": "IC-ASSIGN-01 F5/R5", "rows": 20, "status": "UNVERIFIED_DEGRADED",
             "source": "M3 derived from frozen graph.json (shortest path length/1.34)",
             "scope": "G2 联调 only; not IC-GRAPH-01 freeze",
             "replacement": "M1 formal gate_sink_walktimes.csv (F5/R5)"},
            {"code": "DEGRADED_F6_G2_M3_01", "field": "default_paths",
             "contract": "IC-ASSIGN-01 F6/R6", "rows": 16, "status": "UNVERIFIED_DEGRADED",
             "source": "M3 G2-M3-01 default sink assumption",
             "scope": "G2 联调 only; not IC-GRAPH-01 freeze",
             "replacement": "M1 formal default_paths.csv (F6/R6)"},
        ],
        "warnings": [
            "F5/R5 正式表 gate_sink_walktimes.csv 缺失；M3 G2 派生值标 UNVERIFIED/DEGRADED",
            "F6/R6 默认路径 default_paths.csv 未供；default_sink 使用 G2-M3-01 假设并标 UNVERIFIED/DEGRADED",
            "所有 M1 数据行保持 UNVERIFIED；不将派生值升级为 VERIFIED",
            "clearance_time_s=1800 s 为 G2 联调假设；非 L0 冻结参数",
        ],
    }
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="G2 M3 真实输入构造")
    parser.add_argument("--out", default=str(ROOT / "deliverables/G2/M3/inputs/assign_inputs_S0.json"))
    parser.add_argument("--clearance", type=float, default=1800.0)
    parser.add_argument("--default-cap-threshold", type=float, default=1000.0)
    args = parser.parse_args()
    out = build(args.clearance, args.default_cap_threshold)
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[input] {path}")
    print(f"[input] id={out['input_id']} zones={len(out['zones'])} gates={len(out['gates'])} "
          f"sinks={len(out['sinks'])} F4={len(out['zone_gate_walktimes'])} "
          f"F5={len(out['gate_sink_walktimes'])}")
    print(f"[input] config_hash={out['config_hash']}")
    print(f"[input] graph_hash={out['graph_hash']}")
    print(f"[input] defaults: " + ", ".join(
        f"{r['zone_id']}->{r['default_sink_id']}" for r in out["default_paths"][:4]
    ) + " ...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
