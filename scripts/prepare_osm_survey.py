"""Build the G1 outdoor survey layer from a saved OpenStreetMap XML extract."""

import argparse
import csv
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from clip_osm_walkshed import clip_walkshed


ROOT = Path(__file__).resolve().parents[1]
STADIUM_ID = "692771164"
SOURCE_ID = "OSM-OUTDOOR-20261213"
SOURCE_URL = "https://www.openstreetmap.org/copyright"
SNAPSHOT_SHA256 = "49d99eff8eeca1ec6333fcd3294ae7a66958e83c87dde0fc8205698fe8992100"
FOOTWAYS = {"footway", "path", "pedestrian", "steps", "living_street"}
ASSUMED_SIDEWALKS = {"residential", "service", "unclassified", "tertiary", "tertiary_link"}
CONDITIONAL_WAYS = {"cycleway", "primary", "primary_link", "secondary", "secondary_link"}
FOOT_ACCESS = {"yes", "designated"}
SIDEWALK_TAGS = {"yes", "left", "right", "both"}
DEFAULT_WIDTHS = {"footway": Decimal("1.75"), "steps": Decimal("1.5"), "service": Decimal("2.5"),
                  "residential": Decimal("3.0"), "tertiary": Decimal("3.5"), "tertiary_link": Decimal("3.5")}
ASSUMED_WIDTH = Decimal("2.0")
WIDTH_SENSITIVITY = Decimal("0.5")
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


def walk_class(way_tags):
    if way_tags.get("area") == "yes" or way_tags.get("indoor") in {"yes", "corridor"}:
        return None
    access = way_tags.get("foot", way_tags.get("access"))
    if access in {"no", "private", "customers", "destination", "use_sidepath"}:
        return None
    highway = way_tags.get("highway")
    if highway in FOOTWAYS:
        return "A"
    foot_or_sidewalk = way_tags.get("foot") in FOOT_ACCESS or way_tags.get("sidewalk") in SIDEWALK_TAGS
    if highway in ASSUMED_SIDEWALKS:
        if way_tags.get("sidewalk") == "no" and not foot_or_sidewalk:
            return None
        return "B"
    if highway in CONDITIONAL_WAYS and foot_or_sidewalk:
        return "C"
    return None


def usable_width(way_tags):
    highway = way_tags["highway"]
    width_key = "width" if highway in FOOTWAYS - {"living_street"} else "sidewalk:width"
    width_tag = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(?:\s*m)?", way_tags.get(width_key, ""))
    if width_tag and Decimal(width_tag[1]) > 0:
        return Decimal(width_tag[1]), f"OSM {width_key}"
    return DEFAULT_WIDTHS.get(highway, ASSUMED_WIDTH), "G1 draft road-type default"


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


def build_features(nodes, ways, anchor_refs=()):
    refs_count = Counter(ref for _, refs, _ in ways for ref in refs)
    junctions = {ref for ref, count in refs_count.items() if count > 1}
    junctions.update(ref for ref in refs_count if tags(nodes[ref]).get("highway") == "crossing")
    junctions.update(ref for _, refs, _ in ways for ref in (refs[0], refs[-1]))
    junctions.update(anchor_refs)
    edge_features = []
    connected = set()
    for way, refs, way_tags in ways:
        way_id = way.get("id")
        road_class = walk_class(way_tags)
        width, width_source = usable_width(way_tags)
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
                    "osm_highway": way_tags["highway"], "osm_walk_class": road_class,
                    "derivation_formula": "Haversine sum along OSM geometry; capacity = width × 1.3",
                    "derivation_inputs": {"osm_way_id": way_id, "osm_node_ids": ordered_refs,
                                          "width_source": width_source,
                                          "foot_tag": way_tags.get("foot"), "sidewalk_tag": way_tags.get("sidewalk"),
                                          "flow_per_m_s": 1.3},
                    "assumed_value": {"width_m": float(width), "slope": 0, "bidirectional": len(directions) == 2,
                                      "walk_access": "假定有人行道且可步行" if road_class == "B" else "按 OSM 行人通行标记估计"},
                    "sensitivity_range": {"width_m": [float(max(Decimal("0.1"), width - WIDTH_SENSITIVITY)),
                                                       float(width + WIDTH_SENSITIVITY)],
                                          "slope": "以现场纵坡和高差复测为准",
                                          "walk_access": "若不可步行则剔除两向边，重算连通性、最短路及等时圈"},
                    "verification_plan": "G2 前现场卷尺实测最窄净宽，核对行人开放方向、活动管控、坡度及路口连续性。",
                }))
    node_features = [feature("Point", coordinates(nodes[ref]), {
        **osm_record("node", nodes[ref]), "node_id": f"OSM_N{ref}", "type": "road", "level": "outdoor",
        "assumed_value": {"position": "OSM mapped position"},
        "sensitivity_range": {"position": "地图标点与实测坐标误差待核"},
        "verification_plan": "G2 前核对节点位置、连接关系、活动日期开放状态和无障碍连续性。",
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


def write_features(path, features, derivation_inputs):
    collection = {"type": "FeatureCollection", "attribution": f"© OpenStreetMap contributors, ODbL 1.0, {SOURCE_URL}",
                  "derivation_inputs": derivation_inputs, "features": features}
    path.write_text(json.dumps(collection, ensure_ascii=False, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def write_audit_sample(path, source_edges, clipped_edges):
    retained_parts = defaultdict(set)
    for feature in clipped_edges:
        inputs = feature["properties"]["derivation_inputs"]
        refs = inputs["osm_node_ids"]
        retained_parts[inputs["osm_way_id"]].update(zip(refs, refs[1:]))
    retained = set()
    strata = defaultdict(lambda: defaultdict(list))
    for feature in source_edges:
        row = feature["properties"]
        if row["osm_walk_class"] == "B":
            strata[row["osm_highway"]][row["segment_id"]].append(row)
            inputs = row["derivation_inputs"]
            refs = inputs["osm_node_ids"]
            if any(part in retained_parts[inputs["osm_way_id"]] for part in zip(refs, refs[1:])):
                retained.add(row["edge_id"])
    with path.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("edge_id", "osm_way_id", "highway", "抽样理由", "抽核方式(街景/卫星/实地)", "状态"))
        for highway, segments in sorted(strata.items()):
            minimum = math.ceil(sum(map(len, segments.values())) * 0.30)
            ordered = sorted(segments.values(), key=lambda rows: (
                not any(row["edge_id"] in retained for row in rows),
                hashlib.sha256(rows[0]["segment_id"].encode()).hexdigest(),
            ))
            count = 0
            for rows in ordered:
                for row in rows:
                    reason = "裁剪后保留段优先" if row["edge_id"] in retained else "裁剪前基线补足分层比例"
                    writer.writerow((row["edge_id"], row["derivation_inputs"]["osm_way_id"], highway,
                                     f"{reason}；同一物理段合并踏勘方向",
                                     "街景核对人行道与过街连续性；缺影像或通行有疑问转实地", "UNVERIFIED"))
                count += len(rows)
                if count >= minimum:
                    break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--anchors", type=Path, default=ROOT / "data" / "mapping" / "gate_approach_anchors.json")
    parser.add_argument("--audit-sample", type=Path, help="Write the stratified B-road review list for PR #4")
    parser.add_argument("--generate-guide-points", action="store_true", help="Also generate an optional survey candidate list")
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
        if (walk_class(way_tags) and len(refs) >= 2 and all(ref in nodes for ref in refs)
                and any(distance_m(center, coordinates(nodes[ref])) <= 1_250 for ref in refs)):
            ways.append((way, refs, way_tags))
    anchor_data = json.loads(args.anchors.read_text(encoding="utf-8"))
    anchor_refs = {item["road_node_id"].removeprefix("OSM_N") for item in anchor_data["anchors"].values()}
    source_nodes, source_edges = build_features(nodes, ways, anchor_refs)
    nodes_out, edges_out, derivation_inputs = clip_walkshed(source_nodes, source_edges, anchor_data, distance_m)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_features(args.output_dir / "nodes.geojson", nodes_out, derivation_inputs)
    write_features(args.output_dir / "edges.geojson", edges_out, derivation_inputs)
    if args.audit_sample:
        _, previous_edges = build_features(nodes, ways)
        write_audit_sample(args.audit_sample, previous_edges, edges_out)
    if args.generate_guide_points:
        with (args.output_dir / "guide_points.csv").open("x", newline="", encoding="utf-8") as output:
            fields = ["point_id", "x", "y", "standing_staff", "coverage_radius_m", "evidence_ref", "status",
                      "osm_version", "osm_timestamp", "position_basis", "assumed_value", "sensitivity_range", "verification_plan"]
            writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(candidate_rows(nodes, center, nodes_out))
    physical = {edge["properties"]["segment_id"] for edge in edges_out}
    print(json.dumps({"outdoor_nodes": len(nodes_out), "outdoor_edges": len(edges_out),
                      "physical_segments": len(physical),
                      "primary_nodes": sum(f["properties"]["ring"] == 500 for f in nodes_out),
                      "primary_edges": sum(f["properties"]["ring"] == 500 for f in edges_out),
                      "expansion_boundary_nodes": sum(f["properties"]["boundary"] for f in nodes_out)}))


if __name__ == "__main__":
    main()
