"""Report G1 data coverage. Readiness and provenance are separate counts."""

import csv
import json
from build_graph import ROOT


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def filled(records, key):
    return sum(bool(record[key].strip()) for record in records)


def valid_unreachable(row):
    if (row.get("reachable") != "false" or row["status"] != "UNREACHABLE" or row["distance_m"].strip()
            or row["walk_time_s"].strip() or not row["evidence_ref"].strip() or not row["verification_plan"].strip()):
        return False
    try:
        proof = json.loads(row["derivation_inputs"])
        visited = proof["reachable_node_ids"]
        return (proof["zone_id"] == row["zone_id"] and proof["missing_gate_id"] == row["gate_id"]
                and isinstance(visited, list) and row["zone_id"] in visited and row["gate_id"] not in visited
                and isinstance(proof["outgoing_edge_ids"], list) and bool(proof["graph_sha256"]))
    except (KeyError, TypeError, json.JSONDecodeError):
        return False


def main():
    data = ROOT / "data"
    processed = data / "processed"
    mapping = rows(data / "mapping" / "zones_mapping.csv")
    zones = rows(processed / "zones.csv")
    walks = rows(processed / "gate_walktimes.csv")
    sinks = rows(processed / "sinks.csv")
    guide = rows(processed / "guide_points.csv")
    population = {row["zone_id"]: int(row["seats"]) for row in zones}
    groups = {"vip_boxes": population.get("Z01", 0),
              "floor": sum(population.get(f"Z{i:02}", 0) for i in range(2, 5)),
              "tier_1": sum(population.get(f"Z{i:02}", 0) for i in range(5, 11)),
              "tier_2": sum(population.get(f"Z{i:02}", 0) for i in range(11, 17))}
    stats = {
        "zone_rows": len(zones),
        "zone_population": sum(population.values()),
        "zone_group_populations": groups,
        "zones_outside_400_900": [row["zone_id"] for row in zones if not 400 <= int(row["seats"]) <= 900],
        "mapping_rows": len(mapping),
        "mapping_zone_count": len({row["zone_id"] for row in mapping}),
        "mapping_raw_ids_unique": len({row["raw_id"] for row in mapping}),
        "mapping_seats": sum(int(row["seats"]) for row in mapping if row["seats"].strip()),
        "mapping_verified": sum(row["status"] == "VERIFIED" for row in mapping),
        "mapping_evidence_refs": filled(mapping, "evidence_ref"),
        "walktime_rows": len(walks),
        "walktime_pairs": len({(row["gate_id"], row["zone_id"]) for row in walks}),
        "distances_filled": filled(walks, "distance_m"),
        "walktimes_filled": filled(walks, "walk_time_s"),
        "reachable_pairs": sum(row.get("reachable") == "true" and bool(row["distance_m"].strip())
                               and bool(row["walk_time_s"].strip()) for row in walks),
        "unreachable_pairs": sum(valid_unreachable(row) for row in walks),
        "pending_reachability_pairs": sum(not row.get("reachable") for row in walks),
        "invalid_unreachable_pairs": sum((row.get("reachable") == "false" or row["status"] == "UNREACHABLE")
                                       and not valid_unreachable(row) for row in walks),
        "walktime_formula_rows": filled(walks, "derivation_formula"),
        "sink_types": sorted({row["type"] for row in sinks}),
        "sink_capacity_filled": filled(sinks, "capacity"),
        "sink_service_rate_filled": filled(sinks, "service_rate"),
        "sinks_verified": sum(row["status"] == "VERIFIED" for row in sinks),
        "guide_candidates": len(guide),
        "guide_points_verified": sum(row["status"] == "VERIFIED" for row in guide),
    }
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
