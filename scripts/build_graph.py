"""Validate the G1 GeoJSON baseline and optionally export the directed graph."""

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict, deque
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NODE_TYPES = {"zone", "gate", "stair", "corridor", "plaza", "road", "sink"}
GATE_IDS = {"G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2"}
ZONE_IDS = {f"Z{number:02}" for number in range(1, 17)}
FLOW_TYPES = {"corridor", "door", "stair_up", "stair_down"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=Decimal)


def read_collection(path):
    collection = read_json(path)
    if collection["type"] != "FeatureCollection" or not isinstance(collection["features"], list):
        raise ValueError(f"Expected a FeatureCollection in {path}")
    return collection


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
    if controlled and (properties.get("ring") is not None or not isinstance(properties.get("derivation_inputs"), dict)
                       or not properties["derivation_inputs"]):
        raise ValueError("A width-controlled passage requires indoor source inputs")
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
    type_counts = Counter(node["type"] for node in nodes.values())
    road_edges = [edge for edge in edges.values()
                  if nodes[edge["from"]]["type"] == nodes[edge["to"]]["type"] == "road"]
    indoor_segments = {edge["segment_id"] for edge in edges.values()
                       if (nodes[edge["from"]]["type"] != "road" or nodes[edge["to"]]["type"] != "road")
                       and isinstance(edge.get("derivation_inputs"), dict) and edge["derivation_inputs"]}
    controlled = [edge for edge in edges.values() if edge.get("width_controlled")]
    controlled_zones = {edge["from"] for edge in controlled if edge["from"] in ZONE_IDS}
    return {"nodes": len(nodes), "edges": len(edges),
            "isolated": sum(not neighbors for neighbors in weak_neighbors.values()),
            "exits_connected": exits_connected,
            "node_types": {kind: type_counts[kind] for kind in sorted(NODE_TYPES)},
            "outdoor_edges_500m": sum(edge.get("ring") == 500 for edge in road_edges),
            "outdoor_edges_1000m": sum(edge.get("ring") in (500, 1000) for edge in road_edges),
            "indoor_physical_segments": len(indoor_segments), "width_controlled_edges": len(controlled),
            "zones_without_width_controlled_edge": sorted(ZONE_IDS - controlled_zones)}


def check_g1_thresholds(stats):
    counts = stats["node_types"]
    requirements = (
        (all(counts.values()), "All seven node types are required"),
        (stats["nodes"] >= 120 and stats["edges"] >= 330, "D022 requires at least 120 nodes and 330 directed edges"),
        (stats["isolated"] == 0 and stats["exits_connected"], "Isolated nodes or incomplete directed exit connectivity"),
        (counts["stair"] >= 16 and counts["corridor"] >= 24 and counts["plaza"] == 4 and counts["sink"] == 5,
         "Expected at least 16 stair and 24 corridor nodes, four plazas, and five sinks"),
        (stats["outdoor_edges_500m"] >= 90, "D022 requires at least 90 outdoor edges in the 500 m main ring"),
        (stats["outdoor_edges_1000m"] >= 150, "D022 requires at least 150 outdoor edges in the 1000 m full ring"),
        (stats["indoor_physical_segments"] >= 90, "D022 requires at least 90 source-backed indoor or venue access segments"),
        (stats["width_controlled_edges"] >= 16, "D022 requires at least 16 width-controlled edges"),
        (not stats["zones_without_width_controlled_edge"], "Every zone needs an outgoing width-controlled passage"),
    )
    return [message for passed, message in requirements if not passed]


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
        node_collection = read_collection(args.data_dir / "nodes.geojson")
        edge_collection = read_collection(args.data_dir / "edges.geojson")
        synthetic = node_collection.get("synthetic", False)
        if type(synthetic) is not bool or edge_collection.get("synthetic", False) is not synthetic:
            raise ValueError("Node and edge collections must agree on the synthetic marker")
        baseline = ROOT / "data" / "processed"
        if synthetic and (args.data_dir.resolve() == baseline.resolve()
                          or (args.output and args.output.resolve() == (baseline / "graph.json").resolve())):
            raise ValueError("Keep synthetic graphs outside the baseline data paths")
        nodes, node_errors = collect_records(node_collection["features"], "node_id", parse_node)
        edges, edge_errors = collect_records(edge_collection["features"],
                                             "edge_id", lambda feature: parse_edge(feature, nodes, flow,
                                                                                  data_width, active_width))
        stats = graph_stats(nodes, edges)
        stats["synthetic"] = synthetic
        print(json.dumps(stats))
        errors = node_errors + edge_errors + check_g1_thresholds(stats)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        if args.output:
            graph = {"nodes": list(nodes.values()), "edges": list(edges.values()),
                     "config_sha256": hashlib.sha256(config_bytes).hexdigest(),
                     "stand_passage_width_variant": variants["active"],
                     "freeze_status": config["freeze_status"]}
            if synthetic:
                graph["synthetic"] = True
            args.output.write_text(json.dumps(graph, ensure_ascii=False, default=serialize) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
