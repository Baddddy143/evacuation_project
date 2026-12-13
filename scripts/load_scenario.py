"""Apply a G1 scenario to a directed graph exported by build_graph.py."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from build_graph import ROOT, read_json, serialize


def apply_scenario(graph, scenario, outdoor_ring_m=500):
    if scenario["strategy"] != "default":
        raise ValueError("Phase A requires strategy=default")
    if scenario["status"] != "READY_FOR_GRAPH":
        raise ValueError(f"{scenario['scenario_id']}: incident center and M2 interface are pending")
    closed = set(scenario["closed_gate_ids"])
    if scenario["scenario_id"] == "S1" and closed != {"G_NORTH"}:
        raise ValueError("S1 must close the north gate")
    if outdoor_ring_m not in (500, 1000):
        raise ValueError("Outdoor ring must be 500 m or 1000 m")
    included_nodes = [node for node in graph["nodes"] if node.get("ring", 0) <= outdoor_ring_m]
    gate_ids = {node["node_id"] for node in included_nodes if node["type"] == "gate"}
    if not closed <= gate_ids:
        raise ValueError(f"Closed gates missing from graph: {sorted(closed - gate_ids)}")
    included_ids = {node["node_id"] for node in included_nodes}
    original = [edge for edge in graph["edges"] if edge.get("ring", 0) <= outdoor_ring_m
                and edge["from"] in included_ids and edge["to"] in included_ids]
    remaining = []
    removed_ids = []
    incoming_before = dict.fromkeys(sorted(closed), 0)
    for edge in original:
        if edge["to"] in closed:
            incoming_before[edge["to"]] += 1
        if edge["from"] in closed or edge["to"] in closed:
            removed_ids.append(edge["edge_id"])
        else:
            remaining.append(edge)
    if any(count == 0 for count in incoming_before.values()):
        raise ValueError("Cannot demonstrate a gate closure without incoming baseline edges")
    incoming_after = {gate: sum(edge["to"] == gate for edge in remaining) for gate in sorted(closed)}
    new_graph = {**graph, "nodes": included_nodes, "edges": remaining, "scenario_id": scenario["scenario_id"],
                 "strategy": "default", "outdoor_ring_m": outdoor_ring_m}
    summary = {"scenario": scenario["scenario_id"], "edges_before": len(original), "edges_after": len(remaining),
               "removed_edges": len(removed_ids), "removed_edge_ids": sorted(removed_ids),
               "incoming_before": incoming_before, "incoming_after": incoming_after,
               "outdoor_ring_m": outdoor_ring_m, "edges_removed_by_ring": len(graph["edges"]) - len(original)}
    return new_graph, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=("S0", "S1", "S2", "S3"))
    parser.add_argument("--graph", type=Path, default=ROOT / "data" / "processed" / "graph.json")
    parser.add_argument("--config", type=Path, default=ROOT / "config" / "config.yaml")
    parser.add_argument("--ring", type=int, choices=(500, 1000), default=500, help="Outdoor ring budget in meters")
    parser.add_argument("--output", type=Path, help="Write the scenario graph without changing the baseline")
    args = parser.parse_args()
    try:
        scenario = read_json(ROOT / "config" / "scenarios" / f"{args.scenario}.yaml")
        if scenario["scenario_id"] != args.scenario:
            raise ValueError("Scenario ID does not match filename")
        if scenario["status"] != "READY_FOR_GRAPH":
            raise ValueError(f"{args.scenario}: incident center and M2 interface are pending")
        graph = read_json(args.graph)
        current_digest = hashlib.sha256(args.config.read_bytes()).hexdigest()
        if graph["config_sha256"] != current_digest:
            raise ValueError("Config changed. Rebuild the graph before applying a scenario.")
        if args.output and args.output.resolve() == args.graph.resolve():
            raise ValueError("Choose an output path different from the input graph")
        new_graph, summary = apply_scenario(graph, scenario, args.ring)
        if args.output:
            args.output.write_text(json.dumps(new_graph, ensure_ascii=False, default=serialize) + "\n", encoding="utf-8")
        print(json.dumps(summary))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
