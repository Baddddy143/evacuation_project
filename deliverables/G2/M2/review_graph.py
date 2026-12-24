"""M2 消费方复核。直接读 PR #14 指定提交的 Git 对象，不依赖工作区换行。"""

import csv
from collections import Counter, defaultdict
from hashlib import sha256
from io import StringIO
import json
from math import isfinite
from pathlib import Path
import subprocess
import sys

import networkx as nx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from sim.engine import edge_capacity, observe_density, speed_density
from sim.queue import initial_sink, sink_absorb

REF = "edebf044710d818501236cb5fa212b396ab55be1"
M1 = "deliverables/G2/M1/"
DATA = "data/processed/"
PAIR = {
    M1 + "IC-GRAPH-01_v1.0.md": "6de28d1515faa24dae6362c8efc6447498de539d3aaa9db3117e1a9d212ef778",
    "docs/DATA_DICTIONARY_v1.1.md": "8962eec5df55295b6f63aab0ca08a1077b2a86b373d0879f4f2a43a56120a1fb",
}


def blob(path):
    return subprocess.check_output(["git", "cat-file", "blob", REF + ":" + path], cwd=ROOT)


def table(path):
    return list(csv.DictReader(StringIO(blob(path).decode("utf-8-sig"))))


def index(rows, field):
    result = {r[field]: r for r in rows}
    assert len(result) == len(rows) and all(type(k) is str and k.strip() for k in result), field
    return result


def real(v):
    return type(v) in (float, int) and isfinite(v)


def check_evidence(rows):
    for r in rows:
        assert r["status"] == "UNVERIFIED" and r["evidence_ref"] and r["verification_plan"]
        for field in ("assumed_value", "sensitivity_range"):
            cell = r[field]
            assert isinstance(json.loads(cell) if isinstance(cell, str) else cell, dict)
        if r.get("derivation_formula"):
            inputs = r["derivation_inputs"]
            assert isinstance(json.loads(inputs) if isinstance(inputs, str) else inputs, dict)


def check_baseline():
    frozen = ROOT / "frozen/G1"
    entries = (frozen / "SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines()
    for folder in (ROOT, frozen):
        for line in entries:
            expected, name = line.split("  ", 1)
            assert sha256((folder / name).read_bytes()).hexdigest() == expected, name
        print("G1 SHA-256", folder.relative_to(ROOT), len(entries), "matched")


def check_graph(graph, config):
    nodes = index(graph["nodes"], "node_id")
    edges = index(graph["edges"], "edge_id")
    assert len(nodes) == 154 and len(edges) == 335
    assert graph["stand_passage_width_variant"] == config["stand_passage_width_m"]["active"]
    assert graph["freeze_status"] == "FROZEN" and "synthetic" not in graph
    for kind, records in [("nodes", nodes), ("edges", edges)]:
        features = json.loads(blob(DATA + kind + ".geojson"))["features"]
        assert len(features) == len(records)
        for f in features:
            props = f["properties"]
            r = records[props[kind[:-1] + "_id"]]
            assert all(r[key] == value for key, value in props.items())
            assert r["coordinates"] == f["geometry"]["coordinates"]
        check_evidence(records.values())
    gates = {k for k, n in nodes.items() if n["is_exit"]}
    assert gates == {"G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2"}
    for k, n in nodes.items():
        assert n["type"] in {"zone", "gate", "stair", "corridor", "plaza", "road", "sink"}, k
        assert n["is_exit"] is (n["type"] == "gate") and isinstance(n["level"], str), k
        assert all(real(v) for v in (n["x"], n["y"])) and n["coordinates"] == [n["x"], n["y"]], k
        assert n.get("capacity") is None or type(n["capacity"]) is int and n["capacity"] >= 0
        if n["type"] == "road":
            assert real(n["network_distance_m"]) and type(n["boundary"]) is bool, k
        if n["type"] == "sink":
            assert n["location_role"] == "roadside_access_proxy", k
    net, segments = nx.MultiDiGraph(), defaultdict(list)
    for k, e in edges.items():
        assert e["type"] in config["flow_per_m_s"], k
        u, v = e["from"], e["to"]
        assert u != v and e["direction"] == "forward" and len(e["coordinates"]) >= 2, k
        assert e["coordinates"][0] == nodes[u]["coordinates"] and e["coordinates"][-1] == nodes[v]["coordinates"], k
        assert all(real(e[field]) for field in ("width", "length", "slope", "capacity")), k
        assert e["width"] > 0 and e["length"] > 0 and e["capacity"] >= 0, k
        assert type(e.get("width_controlled", False)) is bool and e["segment_id"], k
        if e["type"].startswith("stair"):
            assert e["slope"] and (e["slope"] > 0) == (e["type"] == "stair_up"), k
        assert abs(edge_capacity(e["width"], e["type"]) - e["capacity"]) <= 1e-6, k
        net.add_edge(u, v, key=k, length=e["length"])
        segments[e["segment_id"]].append(e)
    for pair in segments.values():
        assert len(pair) in (1, 2)
        if len(pair) == 2:
            a, b = pair
            assert (a["from"], a["to"], a["width"]) == (b["to"], b["from"], b["width"])
    print("nodes, directed edges, segments, paired", len(nodes), len(edges), len(segments),
          sum(len(v) == 2 for v in segments.values()))
    controlled = {k for k, r in edges.items() if r.get("width_controlled")}
    assert len(controlled) == 32 and len({edges[k]["segment_id"] for k in controlled}) == 16
    for width in config["stand_passage_width_m"]["variants"].values():
        capacities = {round(edge_capacity(width, edges[k]["type"]), 6) for k in controlled}
        assert len(capacities) == 1
        print("controlled", len(controlled), "width_m", width, "capacity_people_s", *capacities)
    return nodes, edges, gates, net


def check_tables(nodes, edges, gates, net, graph_hash, speed):
    zones = index(table(DATA + "zones.csv"), "zone_id")
    mapping = index(table("data/mapping/zones_mapping.csv"), "raw_id")
    guides = index(table(DATA + "guide_points.csv"), "point_id")
    sinks = index(table(DATA + "sinks.csv"), "sink_id")
    for collection in (zones, mapping, guides, sinks):
        check_evidence(collection.values())
    for r in guides.values():
        assert int(r["standing_staff"]) >= 0 and float(r["coverage_radius_m"]) > 0
        assert r["position_basis"] and real(float(r["x"])) and real(float(r["y"]))
    seats = Counter()
    for r in mapping.values():
        assert r["zone_id"] in zones
        seats[r["zone_id"]] += int(r["seats"])
    for k, r in zones.items():
        assert 400 <= int(r["pop"]) == int(r["seats"]) == seats[k] <= 900, k
        assert r["level"] == nodes[k]["level"] and r["default_gate"] == nodes[k]["default_gate"] in gates, k
    assert len(zones) == 16 and sum(seats.values()) == 10000
    print("zones, pop, mapping, guide points", len(zones), sum(seats.values()), len(mapping), len(guides))
    assert {r["type"] for r in sinks.values()} == {"metro", "bus", "taxi", "lodging", "walk_home"}
    for k, r in sinks.items():
        assert nodes[k]["type"] == "sink" and [float(r["x"]), float(r["y"])] == nodes[k]["coordinates"]
        state = initial_sink(r)
        print(k, state["type"], "capacity, rate, batch, headway",
              *(state[field] for field in ("capacity", "service_rate", "batch_size", "headway")))
        if state["batch_size"]:
            people = list(map(str, range(state["batch_size"])))
            before = sink_absorb(state, people, state["headway"] - 5)
            assert not before["absorbed_ids"]
            assert sink_absorb(before["next_sink"], [], 5)["absorbed_ids"] == people
    print("gate -> sink directed paths (graph only)", sum(nx.has_path(net, g, s) for g in gates for s in sinks))
    original = table(DATA + "gate_walktimes.csv")
    matrix = table(M1 + "v2/gate_walktimes_v2.csv")
    assert list(original[0]) == list(matrix[0])
    for rows in (original, matrix):
        check_evidence(rows)
        assert len(rows) == 64 and {(r["zone_id"], r["gate_id"]) for r in rows} == {
            (z, g) for z in zones for g in gates}
    for r in matrix:
        z, g = r["zone_id"], r["gate_id"]
        assert r["reachable"] == "true" and r["calculation_status"] == "DERIVED", (z, g)
        meta = json.loads(r["derivation_inputs"])
        assert meta["graph_sha256"] == graph_hash and meta["speed_m_s"] == speed
        at, length = z, 0
        for k in meta["route_edge_ids"]:
            assert edges[k]["from"] == at, k
            at = edges[k]["to"]
            length += edges[k]["length"]
        assert at == g and abs(length - nx.shortest_path_length(net, z, g, weight="length")) < 1e-6
        assert abs(length - float(r["distance_m"])) <= 0.0005
        assert abs(length / speed - float(r["walk_time_s"])) <= 0.0005
        if (z, g) == ("Z01", "G_NORTH"):
            print(z, g, "m, s", r["distance_m"], r["walk_time_s"], r["calculation_status"], r["status"])
    measured = sum(r["calculation_status"] == "MEASURED" for r in matrix)
    print("v2 directed paths checked", len(matrix), "measured", measured)


def main():
    if not __debug__:
        raise RuntimeError("请禁用 Python -O，保留断言")
    print("PR #14", REF)
    check_baseline()
    recorded = json.loads(blob(M1 + "v2/自查.json"))
    for name, expected in PAIR.items():
        actual = sha256(blob(name)).hexdigest()
        assert actual == expected == recorded[Path(name).name], name
        print(name, actual)
    raw = blob("config/config.yaml")
    graph_raw = blob(DATA + "graph.json")
    cfg, graph = json.loads(raw), json.loads(graph_raw)
    assert raw == (ROOT / "config/config.yaml").read_bytes()
    assert graph_raw == (ROOT / DATA / "graph.json").read_bytes()
    assert sha256(raw).hexdigest() == graph["config_sha256"] == recorded["config"]
    graph_hash = sha256(graph_raw).hexdigest()
    assert graph_hash == recorded["graph"]
    print("config", graph["config_sha256"])
    print("graph", graph_hash)
    speed = cfg["walking_speed_m_s"]["v0"]
    print("rho=0,5.4,5.5", [speed_density(speed, r) for r in (0, 5.4, 5.5)],
          "clips", observe_density({"a": 5.4, "b": 5.5})["density_clip_count"])
    check_tables(*check_graph(graph, cfg), graph_hash, speed)
    print("M2 checks PASS / UNVERIFIED")


if __name__ == "__main__":
    main()
