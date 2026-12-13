"""Validate the G1 GeoJSON baseline and optionally export the directed graph."""

import argparse
import hashlib
import json
import sys
from collections import defaultdict, deque
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NODE_TYPES = {"zone", "gate", "stair", "corridor", "plaza", "road", "sink"}
GATE_IDS = {"G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2"}
ZONE_IDS = {f"Z{number:02}" for number in range(1, 17)}
FLOW_TYPES = {"corridor", "door", "stair_up", "stair_down"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=Decimal)


def read_features(path):
    collection = read_json(path)
    if collection["type"] != "FeatureCollection" or not isinstance(collection["features"], list):
        raise ValueError(f"Expected a FeatureCollection in {path}")
    return collection["features"]


def numeric(value):
    return type(value) in (int, Decimal) and Decimal(value).is_finite()


def point_valid(point):
    return (isinstance(point, list) and len(point) == 2
            and all(numeric(value) for value in point)
            and -180 <= point[0] <= 180 and -90 <= point[1] <= 90)


def feature_parts(feature, geometry_type):
    geometry = feature["geometry"]
    if feature["type"] != "Feature" or geometry["type"] != geometry_type:
        raise ValueError(f"Expected a Feature with {geometry_type} geometry")
    return feature["properties"], geometry["coordinates"]


def require_text(record, *fields):
    for field in fields:
        value = record[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be nonempty text")


def check_provenance(record):
    require_text(record, "evidence_ref")
    match record["status"]:
        case "VERIFIED":
            return
        case "DERIVED":
            require_text(record, "derivation_formula")
            if not isinstance(record["derivation_inputs"], dict) or not record["derivation_inputs"]:
                raise ValueError("DERIVED requires derivation_inputs")
        case "UNVERIFIED":
            require_text(record, "verification_plan")
            for field in ("assumed_value", "sensitivity_range"):
                if not isinstance(record[field], dict) or not record[field]:
                    raise ValueError(f"UNVERIFIED requires {field}")
        case _:
            raise ValueError("Invalid provenance status")


def collect_records(features, key, parse):
    records = {}
    errors = []
    for index, feature in enumerate(features, 1):
        try:
            record = parse(feature)
            record_id = record[key]
            if record_id in records:
                raise ValueError(f"Duplicate {key} {record_id}")
            records[record_id] = record
        except (KeyError, TypeError, ValueError) as error:
            errors.append(f"{key} record {index}: {error}")
    return records, errors


def parse_node(feature):
    properties, coordinates = feature_parts(feature, "Point")
    require_text(properties, "node_id", "level")
    if properties["type"] not in NODE_TYPES or not point_valid(coordinates):
        raise ValueError("Invalid node type or coordinates")
    check_provenance(properties)
    return {**properties, "coordinates": coordinates, "x": coordinates[0], "y": coordinates[1],
            "is_exit": properties["type"] == "gate" and properties["node_id"] in GATE_IDS}


def parse_edge(feature, nodes, flow, data_width, active_width):
    properties, coordinates = feature_parts(feature, "LineString")
    require_text(properties, "edge_id", "segment_id", "from", "to")
    source = properties["from"]
    target = properties["to"]
    if source == target or source not in nodes or target not in nodes:
        raise ValueError(f"Invalid endpoints {source} -> {target}")
    if (not isinstance(coordinates, list) or len(coordinates) < 2
            or not all(point_valid(point) for point in coordinates)
            or coordinates[0] != nodes[source]["coordinates"]
            or coordinates[-1] != nodes[target]["coordinates"]):
        raise ValueError("Invalid LineString or endpoint order")
    if properties["type"] not in flow or properties["direction"] != "forward":
        raise ValueError("Invalid edge type or direction")
    if not all(numeric(properties[field]) for field in ("width", "length", "slope", "capacity")):
        raise ValueError("width, length, slope and capacity must be numeric")
    if properties["width"] <= 0 or properties["length"] <= 0:
        raise ValueError("width and length must be positive")
    controlled = properties.get("width_controlled", False)
    if type(controlled) is not bool or (controlled and properties["width"] != data_width):
        raise ValueError("Invalid width_controlled value or source width does not match data_variant")
    expected = Decimal(properties["width"]) * flow[properties["type"]]
    if properties["capacity"] != expected:
        raise ValueError(f"{properties['edge_id']} capacity {properties['capacity']} != {expected}")
    check_provenance(properties)
    edge = {**properties, "coordinates": coordinates}
    if controlled:
        edge["width"] = active_width
        edge["capacity"] = active_width * flow[properties["type"]]
    return edge


def reachable(adjacency, start):
    visited = set(start)
    pending = deque(visited)
    while pending:
        node = pending.popleft()
        for neighbor in adjacency[node] - visited:
            visited.add(neighbor)
            pending.append(neighbor)
    return visited


def graph_stats(nodes, edges):
    outgoing = defaultdict(set)
    incoming = defaultdict(set)
    for edge in edges.values():
        source, target = edge["from"], edge["to"]
        outgoing[source].add(target)
        incoming[target].add(source)
    weak_neighbors = {node: outgoing[node] | incoming[node] for node in nodes}
    gates = {node for node in nodes if nodes[node]["type"] == "gate"}
    zones = {node for node in nodes if nodes[node]["type"] == "zone"}
    sinks = {node for node in nodes if nodes[node]["type"] == "sink"}
    gates_in_component = reachable(weak_neighbors, [min(gates)]) if gates else set()
    from_zones = reachable(outgoing, zones)
    to_sinks = reachable(incoming, sinks)
    exits_connected = (gates == GATE_IDS
                       and gates <= (gates_in_component & from_zones & to_sinks)
                       and zones == ZONE_IDS and zones <= reachable(incoming, gates))
    return {"nodes": len(nodes), "edges": len(edges),
            "isolated": sum(not neighbors for neighbors in weak_neighbors.values()),
            "exits_connected": exits_connected}


def serialize(value):
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError(f"Cannot serialize {type(value).__name__}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the G1 baseline")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "processed")
    parser.add_argument("--config", type=Path, default=ROOT / "config" / "config.yaml")
    parser.add_argument("--output", type=Path, help="Write graph.json after the checks pass")
    args = parser.parse_args()
    if not args.check and not args.output:
        parser.error("Supply --check or --output")
    try:
        config_bytes = args.config.read_bytes()
        config = json.loads(config_bytes.decode("utf-8-sig"), parse_float=Decimal)
        if config["strategy"] != "default":
            raise ValueError("Phase A requires strategy=default")
        flow = config["flow_per_m_s"]
        if set(flow) != FLOW_TYPES or not all(numeric(value) and value > 0 for value in flow.values()):
            raise ValueError("Invalid flow_per_m_s configuration")
        variants = config["stand_passage_width_m"]
        active_width = variants["variants"][variants["active"]]
        data_width = variants["variants"][variants["data_variant"]]
        if not all(numeric(width) and width > 0 for width in (active_width, data_width)):
            raise ValueError("Active and source stand passage widths must be positive")
        nodes, node_errors = collect_records(read_features(args.data_dir / "nodes.geojson"),
                                             "node_id", parse_node)
        edges, edge_errors = collect_records(read_features(args.data_dir / "edges.geojson"),
                                             "edge_id", lambda feature: parse_edge(feature, nodes, flow,
                                                                                  data_width, active_width))
        stats = graph_stats(nodes, edges)
        print(json.dumps(stats))
        errors = node_errors + edge_errors
        if {node["type"] for node in nodes.values()} != NODE_TYPES:
            errors.append("All seven node types are required")
        if stats["nodes"] < 120 or stats["edges"] < 400:
            errors.append("At least 120 nodes and 400 directed edges are required")
        if stats["isolated"] or not stats["exits_connected"]:
            errors.append("Isolated nodes or incomplete directed exit connectivity")
        if not any(edge.get("width_controlled") for edge in edges.values()):
            errors.append("No stand passage edges marked for the width comparison")
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        if args.output:
            graph = {"nodes": list(nodes.values()), "edges": list(edges.values()),
                     "config_sha256": hashlib.sha256(config_bytes).hexdigest(),
                     "stand_passage_width_variant": variants["active"],
                     "freeze_status": config["freeze_status"]}
            args.output.write_text(json.dumps(graph, ensure_ascii=False, default=serialize) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
