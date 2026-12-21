"""Cut the OSM survey graph to provisional gate-to-road walking budgets."""

from bisect import bisect_right
from collections import defaultdict
from heapq import heapify, heappop, heappush
from itertools import accumulate, pairwise
from math import inf, isclose, isfinite


RINGS = (500, 1000)
TOLERANCE_M = 1e-6
GATE_IDS = {"G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2"}


def shortest_paths(adjacency, origins):
    distances = dict(origins)
    queue = [(distance, node) for node, distance in origins.items()]
    heapify(queue)
    while queue:
        distance, node = heappop(queue)
        if distance > distances[node] or distance > RINGS[-1]:
            continue
        for neighbor, length in adjacency[node]:
            candidate = distance + length
            if candidate < distances.get(neighbor, inf) and candidate <= RINGS[-1]:
                distances[neighbor] = candidate
                heappush(queue, (candidate, neighbor))
    return distances


def threshold_cuts(length, start_distance, end_distance):
    """The distance at offset x is min(start + x, end + length - x)."""
    cuts = {0: None, length: None}
    for budget in RINGS:
        for offset in (budget - start_distance, length + end_distance - budget):
            if TOLERANCE_M < offset < length - TOLERANCE_M and isclose(
                min(start_distance + offset, end_distance + length - offset), budget,
                rel_tol=0, abs_tol=TOLERANCE_M,
            ) and all(abs(offset - previous) > TOLERANCE_M for previous in cuts):
                cuts[offset] = budget
    return sorted(cuts.items())


def point_at(points, measures, offset):
    if offset == measures[-1]:
        return points[-1]
    index = bisect_right(measures, offset) - 1
    fraction = (offset - measures[index]) / (measures[index + 1] - measures[index])
    return [a + (b - a) * fraction for a, b in zip(points[index], points[index + 1])]


def ring_for(distance):
    return next((ring for ring in RINGS if distance <= ring + TOLERANCE_M), None)


def mark_parallel_arcs(edges):
    seen = {}
    for edge in edges:
        row = edge["properties"]
        endpoints = (row["from"], row["to"])
        first_id = seen.setdefault(endpoints, row["edge_id"])
        if first_id != row["edge_id"]:
            row["parallel_of"] = first_id


def validate_origins(anchor_data, nodes):
    anchors = anchor_data["anchors"]
    if set(anchors) != GATE_IDS:
        raise ValueError("The approaches must include all four D015 gate IDs")
    origins = {}
    approaches = {}
    for gate, record in anchors.items():
        node_id = record["road_node_id"]
        cost = record["assumed_value"]["connector_length_m"]
        if node_id not in nodes or not isfinite(cost) or cost < 0 or cost > RINGS[-1]:
            raise ValueError(f"Invalid OSM approach anchor for {gate}")
        origins[node_id] = min(cost, origins.get(node_id, inf))
        approaches[gate] = {**record, "coordinates": nodes[node_id]["geometry"]["coordinates"],
                            "verification_plan": anchor_data["verification_plan"]}
    return origins, approaches


def clip_walkshed(node_features, edge_features, anchor_data, distance_m):
    nodes = {feature["properties"]["node_id"]: feature for feature in node_features}
    segments = defaultdict(list)
    adjacency = defaultdict(list)
    lengths = {}
    for edge in edge_features:
        properties = edge["properties"]
        segment = properties["segment_id"]
        points = edge["geometry"]["coordinates"]
        if segment not in lengths:
            lengths[segment] = sum(distance_m(a, b) for a, b in pairwise(points))
        adjacency[properties["from"]].append((properties["to"], lengths[segment]))
        segments[segment].append(edge)

    origins, approaches = validate_origins(anchor_data, nodes)
    distances = shortest_paths(adjacency, origins)
    edges = []
    boundary_nodes = {}
    kept_ways = set()
    removed_ways = set()
    for segment_id, segment_edges in segments.items():
        first = segment_edges[0]
        row = first["properties"]
        head, tail = row["from"], row["to"]
        points = first["geometry"]["coordinates"]
        measures = list(accumulate((distance_m(a, b) for a, b in pairwise(points)), initial=0))
        length = measures[-1]
        start_distance = distances.get(head, inf)
        end_distance = distances.get(tail, inf) if len(segment_edges) == 2 else inf
        cuts = threshold_cuts(length, start_distance, end_distance)
        for index, ((start, start_limit), (end, end_limit)) in enumerate(pairwise(cuts), 1):
            mid = (start + end) / 2
            ring = ring_for(min(start_distance + mid, end_distance + length - mid))
            source_way = row["derivation_inputs"]["osm_way_id"]
            if ring is None:
                removed_ways.add(source_way)
                continue
            kept_ways.add(source_way)
            endpoints = []
            for offset, limit, local_index in ((start, start_limit, index - 1), (end, end_limit, index)):
                if limit is None:
                    endpoints.append(head if offset == 0 else tail)
                    continue
                node_id = f"{segment_id}_CUT{local_index}"
                endpoints.append(node_id)
                if node_id not in boundary_nodes:
                    boundary_nodes[node_id] = {
                        "type": "Feature", "geometry": {"type": "Point", "coordinates": point_at(points, measures, offset)},
                        "properties": {
                            "node_id": node_id, "type": "road", "level": "outdoor", "ring": limit,
                            "network_distance_m": limit, "boundary": limit == RINGS[-1], "ring_boundary_m": limit,
                            "status": "UNVERIFIED", "evidence_ref": row["evidence_ref"],
                            "assumed_value": {"position": "OSM 线内插值的等时圈边界"},
                            "sensitivity_range": {"position": "更换出发点或剔除不可步行边后重算"},
                            "verification_plan": "G2 前核对四门接入路径与活动日开放道路，复算截断位置。",
                            "derivation_inputs": {"osm_way_id": source_way, "parent_segment_id": segment_id,
                                                  "offset_m": round(offset, 6), "network_budget_m": limit},
                        },
                    }
            coordinates = [point_at(points, measures, start)]
            coordinates.extend(point for point, offset in zip(points, measures) if start < offset < end)
            coordinates.append(point_at(points, measures, end))
            piece_id = segment_id if len(cuts) == 2 else f"{segment_id}_P{index}"
            for edge in segment_edges:
                old = edge["properties"]
                forwards = old["from"] == head
                source, target = endpoints if forwards else endpoints[::-1]
                arc_points = coordinates if forwards else coordinates[::-1]
                distance_interval = [start, end] if forwards else [length - end, length - start]
                edges.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": arc_points},
                              "properties": {**old, "edge_id": f"{piece_id}_{old['edge_id'].rsplit('_', 1)[-1]}",
                                             "segment_id": piece_id, "from": source, "to": target, "ring": ring,
                                             "length": round(end - start, 6),
                                             "derivation_inputs": {**old["derivation_inputs"],
                                                                   "parent_segment_id": segment_id,
                                                                   "parent_edge_id": old["edge_id"],
                                                                   "offset_interval_m": [round(m, 6) for m in distance_interval]}}})

    node_ids = {f["properties"][key] for f in edges for key in ("from", "to")}
    kept_nodes = []
    for node_id in sorted(node_ids):
        if node_id in boundary_nodes:
            kept_nodes.append(boundary_nodes[node_id])
        else:
            distance = distances[node_id]
            node = nodes[node_id]
            kept_nodes.append({**node, "properties": {**node["properties"], "ring": ring_for(distance),
                                                      "network_distance_m": round(distance, 6),
                                                      "boundary": isclose(distance, RINGS[-1], rel_tol=0,
                                                                          abs_tol=TOLERANCE_M)}})
    mark_parallel_arcs(edges)
    derivation_inputs = {
        "algorithm": "multi-source directed Dijkstra and within-segment Haversine linear interpolation",
        "ring_budgets_m": RINGS, "approaches": approaches, "approach_basis": anchor_data["basis"],
        "source_road_node_count": len(node_features), "source_directed_edge_count": len(edge_features),
        "excluded_osm_way_ids": sorted(removed_ways - kept_ways, key=int),
        "partially_clipped_osm_way_ids": sorted(removed_ways & kept_ways, key=int),
    }
    return kept_nodes, edges, derivation_inputs
