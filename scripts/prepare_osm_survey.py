"""Build the G1 outdoor survey layer from a saved OpenStreetMap XML extract."""

import argparse
import csv
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter
from decimal import Decimal
from pathlib import Path


STADIUM_ID = "692771164"
SOURCE_ID = "OSM-OUTDOOR-20261213"
SOURCE_URL = "https://www.openstreetmap.org/copyright"
SNAPSHOT_SHA256 = "49d99eff8eeca1ec6333fcd3294ae7a66958e83c87dde0fc8205698fe8992100"
FOOTWAYS = {"footway", "path", "pedestrian"}
PEDESTRIAN_ACCESS = {"yes", "designated", "permissive"}
ASSUMED_WIDTH = Decimal("2.0")
CORRIDOR_FLOW = Decimal("1.3")


def tags(element):
    return {tag.attrib["k"]: tag.attrib["v"] for tag in element.findall("tag")}


def coordinates(node):
    return [float(node.get("lon")), float(node.get("lat"))]


def distance_m(a, b):
    lon_a, lat_a = map(math.radians, a)
    lon_b, lat_b = map(math.radians, b)
    square = math.sin((lat_b - lat_a) / 2) ** 2
    square += math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    return 2 * 6_371_008.8 * math.asin(min(1, math.sqrt(square)))


def footway(way_tags):
    if way_tags.get("area") == "yes" or way_tags.get("indoor") in {"yes", "corridor"}:
        return False
    access = way_tags.get("foot", way_tags.get("access"))
    if access in {"no", "private", "customers", "destination", "use_sidepath"}:
        return False
    return (way_tags.get("highway") in FOOTWAYS
            or (way_tags.get("highway") == "cycleway" and access in PEDESTRIAN_ACCESS))


def split_at_junctions(refs, junctions):
    start = 0
    for end in range(1, len(refs)):
        if refs[end] in junctions or end == len(refs) - 1:
            segment = refs[start:end + 1]
            if segment[0] != segment[-1]:
                yield segment
            start = end


def feature(geometry_type, points, properties):
    return {"type": "Feature", "geometry": {"type": geometry_type, "coordinates": points},
            "properties": properties}


def osm_record(kind, item):
    return {"evidence_ref": f"{SOURCE_ID};{kind}/{item.get('id')}", "status": "UNVERIFIED",
            "osm_version": item.get("version"), "osm_timestamp": item.get("timestamp")}


def build_features(nodes, ways):
    refs_count = Counter(ref for _, refs, _ in ways for ref in refs)
    junctions = {ref for ref, count in refs_count.items() if count > 1}
    junctions.update(ref for _, refs, _ in ways for ref in (refs[0], refs[-1]))
    edge_features = []
    connected = set()
    for way, refs, way_tags in ways:
        way_id = way.get("id")
        raw_width = way_tags.get("width", "")
        width_tag = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(?:\s*m)?", raw_width)
        tagged_width = Decimal(width_tag[1]) if width_tag else 0
        width = tagged_width or ASSUMED_WIDTH
        assumed_width = None if tagged_width else float(width)
        direction = way_tags.get("oneway:foot")
        for index, segment in enumerate(split_at_junctions(refs, junctions), 1):
            connected.update((segment[0], segment[-1]))
            points = [coordinates(nodes[ref]) for ref in segment]
            length = sum(distance_m(a, b) for a, b in zip(points, points[1:]))
            if length <= 0:
                raise ValueError(f"Zero-length OSM way segment {way_id}/{index}")
            segment_id = f"OSM_W{way_id}_{index}"
            directions = [("F", segment, points), ("R", segment[::-1], points[::-1])]
            if direction in {"yes", "1", "true"}:
                directions = directions[:1]
            elif direction == "-1":
                directions = directions[1:]
            for suffix, ordered_refs, ordered_points in directions:
                edge_features.append(feature("LineString", ordered_points, {
                    **osm_record("way", way),
                    "edge_id": f"{segment_id}_{suffix}", "segment_id": segment_id,
                    "from": f"OSM_N{ordered_refs[0]}", "to": f"OSM_N{ordered_refs[-1]}",
                    "type": "corridor", "width": float(width), "length": round(length, 2),
                    "slope": 0, "direction": "forward", "capacity": float(width * CORRIDOR_FLOW),
                    "derivation_formula": "Haversine sum along OSM geometry; capacity = width × 1.3",
                    "derivation_inputs": {"osm_way_id": way_id, "osm_node_ids": ordered_refs,
                                          "width_source": "OSM width tag" if tagged_width else "draft 2 m sensitivity case",
                                          "flow_per_m_s": 1.3},
                    "assumed_value": {"width_m": assumed_width, "slope": 0, "bidirectional": len(directions) == 2},
                    "sensitivity_range": {"width_m": [1, 4] if assumed_width else "以最窄净宽复测为准",
                                          "slope": "以现场纵坡和高差复测为准"},
                    "verification_plan": "现场核对行人开放方向、活动管控、最窄净宽、坡度及路口能否连续通行。",
                }))
    node_features = [feature("Point", coordinates(nodes[ref]), {
        **osm_record("node", nodes[ref]), "node_id": f"OSM_N{ref}", "type": "road", "level": "outdoor",
        "assumed_value": {"position": "OSM mapped position"},
        "sensitivity_range": {"position": "地图标点与实测坐标误差待核"},
        "verification_plan": "核对节点位置、连接关系、活动日期开放状态和无障碍连续性。",
    }) for ref in sorted(connected, key=int)]
    return node_features, edge_features


def candidate_rows(nodes, center, extracted_nodes):
    refs = {f["properties"]["node_id"].removeprefix("OSM_N") for f in extracted_nodes}
    stops = {ref for ref, node in nodes.items() if tags(node).get("highway") == "bus_stop"}
    ranked = sorted(refs | stops, key=lambda ref: (ref not in stops, distance_m(center, coordinates(nodes[ref])), int(ref)))
    selected = []
    for ref in ranked:
        point = coordinates(nodes[ref])
        attributes = tags(nodes[ref])
        if attributes.get("highway") == "crossing" or distance_m(center, point) > 1_000:
            continue
        if any(distance_m(previous, point) < 25 for previous, _ in selected):
            continue
        selected.append((point, ref))
        if len(selected) == 20:
            break
    for index, (point, ref) in enumerate(selected, 1):
        node = nodes[ref]
        yield {"point_id": f"SURVEY_OSM_{index:02}", "x": point[0], "y": point[1],
               "standing_staff": 2, "coverage_radius_m": 30, **osm_record("node", node),
               "position_basis": "公交站定位线索" if ref in stops else "室外步行路段端点或连接点",
               "assumed_value": json.dumps({"standing_staff": 2, "coverage_radius_m": 30}),
               "sensitivity_range": json.dumps({"standing_staff": [0, 2], "coverage_radius_m": [0, 30]}),
               "verification_plan": "以该地图位置为踏勘参考，在不占用通行空间的侧边核对可站人数、视线及可布设性。"}


def write_features(path, features):
    collection = {"type": "FeatureCollection", "attribution": f"© OpenStreetMap contributors, ODbL 1.0, {SOURCE_URL}",
                  "features": features}
    path.write_text(json.dumps(collection, ensure_ascii=False, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.read_bytes()
    if hashlib.sha256(source).hexdigest() != SNAPSHOT_SHA256:
        parser.error("This command requires the archived OSM-OUTDOOR-20261213 snapshot")
    root = ET.fromstring(source)
    nodes = {node.get("id"): node for node in root.findall("node")}
    stadium = root.find(f"way[@id='{STADIUM_ID}']")
    ring = [coordinates(nodes[nd.get("ref")]) for nd in stadium.findall("nd")][:-1]
    center = [sum(p[axis] for p in ring) / len(ring) for axis in range(2)]
    ways = []
    for way in root.findall("way"):
        way_tags = tags(way)
        refs = [nd.get("ref") for nd in way.findall("nd")]
        if (footway(way_tags) and len(refs) >= 2 and all(ref in nodes for ref in refs)
                and any(distance_m(center, coordinates(nodes[ref])) <= 1_250 for ref in refs)):
            ways.append((way, refs, way_tags))
    nodes_out, edges_out = build_features(nodes, ways)
    candidates = list(candidate_rows(nodes, center, nodes_out))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_features(args.output_dir / "nodes.geojson", nodes_out)
    write_features(args.output_dir / "edges.geojson", edges_out)
    with (args.output_dir / "guide_points.csv").open("w", newline="", encoding="utf-8") as output:
        fields = ["point_id", "x", "y", "standing_staff", "coverage_radius_m", "evidence_ref", "status",
                  "osm_version", "osm_timestamp", "position_basis", "assumed_value", "sensitivity_range", "verification_plan"]
        writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(candidates)
    print(json.dumps({"outdoor_nodes": len(nodes_out), "outdoor_edges": len(edges_out),
                      "survey_candidate_points": len(candidates)}))


if __name__ == "__main__":
    main()
