#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 M3 · E6/E10 封边后的区→门→汇点分段可达性复核（只读 UNVERIFIED 图）。

封边事件取自 M2 PR #18 的 E6_s1.txt / E10_s1.txt（记录在
deliverables/G2/M3/evidence/closure_events_E6_E10.json）；本脚本只做图上的
BFS 可达性，不复跑仿真，不把结果写成现场实测。
"""

from __future__ import annotations

import argparse
import csv
import heapq
import json
from collections import deque
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT / "deliverables/G2/M3/evidence/closure_events_E6_E10.json"
GRAPH = ROOT / "data/processed/graph.json"
ZONES = ROOT / "data/processed/zones.csv"
SINKS = ROOT / "data/processed/sinks.csv"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def reachable(adj: dict, src: str, targets: set, closed: set) -> set:
    seen = {src}
    q = deque([src])
    while q:
        u = q.popleft()
        for v, eid in adj.get(u, []):
            if eid in closed or v in seen:
                continue
            seen.add(v)
            q.append(v)
    return {t for t in targets if t in seen}


def derive_default_paths(g: dict, zones: list) -> dict:
    """按 M3 G2-M3-01 独立重建默认汇点（仅取键，供可达性复核）。"""
    gates = [n["node_id"] for n in g["nodes"] if n.get("type") == "gate"]
    sink_nodes = {n["node_id"] for n in g["nodes"] if n.get("type") == "sink"}
    with SINKS.open("r", encoding="utf-8-sig", newline="") as f:
        sinks = {r["sink_id"]: r for r in csv.DictReader(f)}
    graph_adj = {}
    for e in g["edges"]:
        graph_adj.setdefault(e["from"], []).append((e["to"], float(e["length"])))
    dist = {}
    for gate in gates:
        best = {gate: 0.0}
        q = [(0.0, gate)]
        while q:
            d, u = heapq.heappop(q)
            if d != best.get(u):
                continue
            for v, length in graph_adj.get(u, []):
                nd = d + length / 1.34
                if nd < best.get(v, float("inf")):
                    best[v] = nd
                    heapq.heappush(q, (nd, v))
        dist[gate] = best
    out = {}
    for z in zones:
        dg = z["default_gate"]
        candidates = []
        for sid in sorted(sink_nodes):
            if sid not in dist[dg]:
                continue
            service_rate = float(sinks[sid]["service_rate"])
            if service_rate * 1800.0 >= 1000.0:
                candidates.append((dist[dg][sid], sid))
        if not candidates:
            candidates = [(dist[dg][sid], sid) for sid in sorted(sink_nodes) if sid in dist[dg]]
        walk, sid = min(candidates)
        out[z["zone_id"]] = {
            "default_gate": dg,
            "default_sink_id": sid,
            "default_sink_source": "G2-M3-01-independent",
            "walk_time_s": walk,
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="G2 M3 E6/E10 reachability check")
    parser.add_argument("--events", default=str(EVENTS))
    parser.add_argument("--input", default=None,
                        help="可选：M3 assign_inputs_S0.json；缺省时按 G2-M3-01 独立重建默认键")
    parser.add_argument("--out", default=str(EVENTS.with_name("e6_e10_reachability.json")))
    args = parser.parse_args()

    g = load_json(GRAPH)
    ev = load_json(Path(args.events))
    with ZONES.open("r", encoding="utf-8-sig", newline="") as f:
        zones = list(csv.DictReader(f))
    gates = [n["node_id"] for n in g["nodes"] if n.get("type") == "gate"]
    sinks = [n["node_id"] for n in g["nodes"] if n.get("type") == "sink"]
    gate_set, sink_set = set(gates), set(sinks)
    zone_set = {z["zone_id"] for z in zones}
    adj = {}
    for e in g["edges"]:
        adj.setdefault(e["from"], []).append((e["to"], e["edge_id"]))
    if args.input:
        inp = load_json(Path(args.input))
        default = {r["zone_id"]: r for r in inp["default_paths"]}
        default_source = str(args.input)
    else:
        default = derive_default_paths(g, zones)
        default_source = "derived G2-M3-01 from frozen graph/sinks (T=1800)"

    def analyze(name: str) -> dict:
        out = {}
        for t in sorted(int(x) for x in ev["events"][name]):
            closed = set()
            for k, es in ev["events"][name].items():
                if int(k) <= t:
                    closed.update(es)
            zone_gates = {z["zone_id"]: reachable(adj, z["zone_id"], gate_set, closed) for z in zones}
            gate_sinks = {gate: reachable(adj, gate, sink_set, closed) for gate in gates}
            no_gate = [z["zone_id"] for z in zones if not zone_gates[z["zone_id"]]]
            default_gate_un = [
                z["zone_id"] for z in zones if z["default_gate"] not in zone_gates[z["zone_id"]]
            ]
            default_path_un = []
            alt_to_default_sink = {}
            for z in zones:
                zid = z["zone_id"]
                dp = default[zid]
                dg, ds = dp["default_gate"], dp["default_sink_id"]
                ok = dg in zone_gates[zid] and ds in gate_sinks[dg]
                if not ok:
                    default_path_un.append(zid)
                    alternatives = [
                        g for g in sorted(zone_gates[zid]) if ds in gate_sinks[g]
                    ]
                    alt_to_default_sink[zid] = alternatives
            pop = lambda ids: sum(int(z["pop"]) for z in zones if z["zone_id"] in set(ids))
            f4_ok = sum(
                1 for zid in zone_set for gid in gates
                if gid in zone_gates[zid]
            )
            f5_ok = sum(1 for gid in gates for sid in sinks if sid in gate_sinks[gid])
            out[str(t)] = {
                "closed_edges": len(closed),
                "zones_no_gate": no_gate,
                "pop_no_gate": pop(no_gate),
                "default_gate_unreachable": default_gate_un,
                "pop_default_gate_unreachable": pop(default_gate_un),
                "default_path_unreachable": default_path_un,
                "pop_default_path_unreachable": pop(default_path_un),
                "f4_reachable_pairs": f4_ok,
                "f5_reachable_pairs": f5_ok,
                "gates_to_sinks": {g: sorted(s) for g, s in gate_sinks.items()},
                "alternative_gates_to_default_sink": alt_to_default_sink,
                "zone_gates": {z["zone_id"]: sorted(zone_gates[z["zone_id"]]) for z in zones},
            }
        return out

    result = {
        "source_events": {
            "commit": ev["source_commit"],
            "branch": ev["source_branch"],
            "files": ev["files"],
        },
        "method": "BFS on frozen UNVERIFIED graph with cumulative closed edges; no simulation",
        "default_source": default_source,
        "E6": analyze("E6"),
        "E10": analyze("E10"),
    }
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[events] {ev['source_branch']} @ {ev['source_commit']}")
    for name, times in [("E6", ["60", "65", "70", "75", "95"]), ("E10", ["60", "95", "105", "110"])]:
        print(f"[{name}]")
        for t in times:
            d = result[name][t]
            print(
                f"  t={t}s closed={d['closed_edges']} no_gate={len(d['zones_no_gate'])}"
                f" pop={d['pop_no_gate']} default_gate_un={len(d['default_gate_unreachable'])}"
                f" pop={d['pop_default_gate_unreachable']} default_path_un={len(d['default_path_unreachable'])}"
                f" pop={d['pop_default_path_unreachable']} F4={d['f4_reachable_pairs']}/64"
                f" F5={d['f5_reachable_pairs']}/20"
            )
            if t in ("60", "105"):
                for zid, alts in d["alternative_gates_to_default_sink"].items():
                    print(f"    {zid} default path cut; alt gates to default sink: {alts}")
    print(f"[out] {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
