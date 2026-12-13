"""Fill all 64 zone-to-gate walking estimates from one directed baseline graph."""

import argparse
import csv
import hashlib
import heapq
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from build_graph import GATE_IDS, ROOT, ZONE_IDS, numeric, read_json, serialize


SLOW_SPEED = Decimal("1.14")
FAST_SPEED = Decimal("1.54")
EXPECTED_PAIRS = {(gate, zone) for gate in GATE_IDS for zone in ZONE_IDS}


def graph_index(graph):
    nodes = {node["node_id"]: node for node in graph["nodes"]}
    gates = {node_id for node_id, node in nodes.items() if node["type"] == "gate"}
    zones = {node_id for node_id, node in nodes.items() if node["type"] == "zone"}
    if len(nodes) != len(graph["nodes"]) or zones != ZONE_IDS or gates != GATE_IDS:
        raise ValueError("Expected 16 zone nodes and the four D015 gate nodes, with unique IDs")
    adjacency = defaultdict(list)
    edge_ids = set()
    for edge in graph["edges"]:
        if (edge["from"] not in nodes or edge["to"] not in nodes or edge["direction"] != "forward"
                or not numeric(edge["length"]) or edge["length"] <= 0):
            raise ValueError(f"Invalid directed edge {edge['edge_id']}")
        if edge["edge_id"] in edge_ids:
            raise ValueError(f"Duplicate edge {edge['edge_id']}")
        edge_ids.add(edge["edge_id"])
        adjacency[edge["from"]].append(edge)
    for edges in adjacency.values():
        edges.sort(key=lambda edge: edge["edge_id"])
    return nodes, adjacency


def shortest_paths(adjacency, start):
    distances = {start: Decimal(0)}
    previous = {}
    queue = [(Decimal(0), start)]
    remaining = set(GATE_IDS)
    while queue and remaining:
        distance, node = heapq.heappop(queue)
        if distance != distances[node]:
            continue
        remaining.discard(node)
        for edge in adjacency[node]:
            next_node = edge["to"]
            candidate = distance + edge["length"]
            if next_node not in distances or candidate < distances[next_node]:
                distances[next_node] = candidate
                previous[next_node] = edge
                heapq.heappush(queue, (candidate, next_node))
    if remaining:
        raise ValueError(f"{start} has no directed route to {', '.join(sorted(remaining))}")
    return distances, previous


def path_edges(start, target, previous):
    edges = []
    while target != start:
        edge = previous[target]
        edges.append(edge)
        target = edge["from"]
    return list(reversed(edges))


def update_row(row, nodes, paths, metadata, speed):
    zone, gate = row["zone_id"], row["gate_id"]
    distances, previous = paths[zone]
    edges = path_edges(zone, gate, previous)
    route_nodes = [nodes[zone], *(nodes[edge["to"]] for edge in edges)]
    records = route_nodes + edges
    status = "UNVERIFIED" if any(record["status"] == "UNVERIFIED" for record in records) else "DERIVED"
    distance = distances[gate]
    walk_time = (distance / speed).quantize(Decimal("0.001"))
    bounds = [(distance / FAST_SPEED).quantize(Decimal("0.001")),
              (distance / SLOW_SPEED).quantize(Decimal("0.001"))]
    refs = sorted({record["evidence_ref"] for record in records})
    return {**row, "distance_m": format(distance, "f"), "walk_time_s": format(walk_time, "f"),
            "status": status, "calculation_status": "DERIVED",
            "evidence_ref": ";".join(["PROJECT-G1", *refs]),
            "distance_basis": "Directed shortest path by graph length",
            "derivation_formula": f"walk_time_s = directed shortest path length / {speed} m/s",
            "derivation_inputs": json.dumps({**metadata, "speed_m_s": speed,
                                             "route_edge_ids": [edge["edge_id"] for edge in edges],
                                             "path_evidence_status": status}, default=serialize),
            "assumed_value": json.dumps({"distance_m": distance, "walk_time_s": walk_time}, default=serialize),
            "sensitivity_range": json.dumps({"walk_time_s": bounds}, default=serialize)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "config" / "config.yaml")
    parser.add_argument("--template", type=Path, default=ROOT / "data" / "processed" / "gate_walktimes.csv")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        graph = read_json(args.graph)
        config = read_json(args.config)
        digest = hashlib.sha256(args.config.read_bytes()).hexdigest()
        if graph["config_sha256"] != digest or graph.get("scenario_id", "S0") != "S0":
            raise ValueError("Supply an S0 or unmodified graph exported with this config")
        speed = config["walking_speed_m_s"]["v0"]
        if speed != Decimal("1.34"):
            raise ValueError("Expected the G1 free-flow speed of 1.34 m/s")
        with args.template.open(encoding="utf-8-sig", newline="") as data:
            reader = csv.DictReader(data)
            rows = list(reader)
            columns = list(reader.fieldnames or [])
        if len(rows) != len(EXPECTED_PAIRS) or {(r["gate_id"], r["zone_id"]) for r in rows} != EXPECTED_PAIRS:
            raise ValueError("Walk-time template must contain exactly the 64 unique gate/zone pairs")
        nodes, adjacency = graph_index(graph)
        paths = {zone: shortest_paths(adjacency, zone) for zone in sorted(ZONE_IDS)}
        metadata = {"graph": args.graph.name, "graph_sha256": hashlib.sha256(args.graph.read_bytes()).hexdigest(),
                    "nodes": len(nodes), "edges": len(graph["edges"]), "config_sha256_prefix": digest[:12]}
        result = [update_row(row, nodes, paths, metadata, speed) for row in rows]
        fields = list(dict.fromkeys(columns + list(result[0])))
        with args.output.open("x", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(result)
        print(json.dumps({"walktime_pairs": len(result), "distances_filled": len(result),
                          "walktimes_filled": len(result), "graph_sha256": metadata["graph_sha256"]}))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
