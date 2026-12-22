"""Generate the synthetic 120-node, 480-edge fixture used to exercise G1 checks."""

import argparse
import json
from pathlib import Path


def feature(kind, coordinates, **properties):
    return {"type": "Feature", "geometry": {"type": kind, "coordinates": coordinates},
            "properties": {"status": "UNVERIFIED", "evidence_ref": "SYNTHETIC-FIXTURE",
                           "assumed_value": {"source": "synthetic"},
                           "sensitivity_range": {"source": "test input only"},
                           "verification_plan": "Synthetic regression fixture. No physical verification applies.",
                           **properties}}


def write_collection(path, features):
    data = {"type": "FeatureCollection", "synthetic": True,
            "fixture": "SYNTHETIC, software checks only", "features": features}
    with path.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(data, output, separators=(",", ":"))
        output.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    gates = ["G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2"]
    zones = [f"Z{index:02}" for index in range(1, 17)]
    node_ids = gates + zones + [f"N{index}" for index in range(100)]
    node_types = (["gate"] * 4 + ["zone"] * 16 + ["stair"] * 16 + ["corridor"] * 24
                  + ["plaza"] * 4 + ["sink"] * 5 + ["road"] * 51)
    points = [[index / 1_000, 0] for index in range(len(node_ids))]
    road_rings = {index: 500 if index < 94 else 1000
                  for index, kind in enumerate(node_types) if kind == "road"}
    nodes = [feature("Point", point, node_id=node_id, type=kind, level="test",
                     **({"ring": road_rings[index]} if index in road_rings else {}))
             for index, (node_id, kind, point) in enumerate(zip(node_ids, node_types, points))]
    edges = []
    for start, node_id in enumerate(node_ids):
        for offset in (-2, -1, 1, 2):
            end = (start + offset) % len(node_ids)
            controlled = min(start, end) in range(4, 20) and abs(start - end) == 1
            road_ring = {"ring": max(road_rings[start], road_rings[end])} if start in road_rings and end in road_rings else {}
            edges.append(feature("LineString", [points[start], points[end]], **{
                "edge_id": f"E{start}_{offset}", "segment_id": f"SEG-{min(start,end)}-{max(start,end)}",
                "from": node_id, "to": node_ids[end], "width": 5.1 if controlled else 1,
                "length": 100, "type": "corridor", "capacity": 6.63 if controlled else 1.3,
                "slope": 0, "direction": "forward", "width_controlled": controlled,
                "derivation_inputs": {"source": "Synthetic regression fixture"}, **road_ring,
            }))
    write_collection(args.output_dir / "nodes_synthetic_120.geojson", nodes)
    write_collection(args.output_dir / "edges_synthetic_480.geojson", edges)


if __name__ == "__main__":
    main()
