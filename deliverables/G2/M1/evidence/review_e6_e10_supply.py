"""Independently check the pinned G2 graph, source records, and degraded input.

Run from the repository root. The two PR commits must be available locally.
This script reads files and Git objects and writes only to stdout.
"""

import ast
import csv
import hashlib
import heapq
import io
import json
import re
import subprocess
from collections import defaultdict, deque
from itertools import pairwise, product
from math import ceil, cos, hypot, isclose, radians
from pathlib import Path


M2 = "6222d5082e313b7d5a171b259e672dbb15d3de08"
M3 = "3759647bfd9b127c1d8d167a81dc068d75f0e4e2"
BASE = "36b4129bb286d074057f329c33c1521ab629cd7f"
SOURCE = Path("data/processed")
GRAPH = (SOURCE / "graph.json").as_posix()
CONFIG = "config/config.yaml"
M3_INPUT = "deliverables/G2/M3/inputs/assign_inputs_S0.json"
EVIDENCE = "deliverables/G2/M2/evidence/r2"


def git_bytes(revision, path):
    return subprocess.check_output(["git", "show", f"{revision}:{path}"])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_frozen(path):
    data = Path(path).read_bytes()
    assert data == git_bytes(BASE, path) == git_bytes(M2, path), path
    return data


def csv_rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def planar_distance(center, line):
    """Minimum point-to-segment distance in the local XY projection, metres."""
    lon, lat = center
    points = [
        (6371000 * radians(x - lon) * cos(radians(lat)), 6371000 * radians(y - lat))
        for x, y in line
    ]
    distances = []
    for (ax, ay), (bx, by) in pairwise(points):
        dx, dy = bx - ax, by - ay
        length_squared = dx * dx + dy * dy
        fraction = -(ax * dx + ay * dy) / length_squared if length_squared else 0
        fraction = min(1, max(0, fraction))
        distances.append(hypot(ax + fraction * dx, ay + fraction * dy))
    return min(distances)


def reachable(start, outgoing, closed):
    seen, queue = {start}, deque([start])
    while queue:
        for edge in outgoing[queue.popleft()]:
            end = edge["to"]
            if edge["edge_id"] not in closed and end not in seen:
                seen.add(end)
                queue.append(end)
    return seen


def shortest_distances(start, outgoing):
    distances, queue = {start: 0.0}, [(0.0, start)]
    while queue:
        length, node = heapq.heappop(queue)
        if length != distances[node]:
            continue
        for edge in outgoing[node]:
            end, candidate = edge["to"], length + edge["length"]
            if end not in distances or candidate < distances[end]:
                distances[end] = candidate
                heapq.heappush(queue, (candidate, end))
    return distances


def compare_closures(config, group, scenario_id, nodes, edges, outgoing, zones, gates):
    scenario_raw = load_frozen(f"config/scenarios/{scenario_id}.yaml")
    incident = json.loads(scenario_raw)["incident"]
    center_id = incident["center_node_id"]
    center = nodes[center_id]["coordinates"]
    distances = {e: planar_distance(center, row["coordinates"]) for e, row in edges.items()}
    print(f"\n{group}/{scenario_id} center={center_id} status={incident['status']} "
          f"scenario_sha256={sha(scenario_raw)}")

    log_raw = git_bytes(M2, f"{EVIDENCE}/{group}_s1.txt")
    log = log_raw.decode("utf-8")
    print(f"M2_log_sha256={sha(log_raw)}")
    assert "静态删边 []" in log
    for label, digest in [("config_hash=", sha(load_frozen(CONFIG))), ("graph SHA-256 ", sha(load_frozen(GRAPH))),
                          ("scenario SHA-256 ", sha(scenario_raw))]:
        assert label + digest in log
    events = {}
    for line in log.splitlines():
        match = re.fullmatch(
            r"(\d+) s 半径 ([\d.]+) m 新封 (\d+) 条 中止 \d+ 退回重定向 \d+ 提前改道 \d+ (\[.*\])",
            line,
        )
        if match:
            t, radius, count, edge_ids = match.groups()
            ids = ast.literal_eval(edge_ids)
            assert int(t) not in events and len(set(ids)) == len(ids) == int(count)
            events[int(t)] = float(radius), set(ids)

    hazard = config["incident"]
    start, initial, growth, maximum = (
        hazard[k] for k in ("start_s", "initial_radius_m", "spread_m_s", "max_radius_m")
    )
    step = config["dt_s"]
    closed, predicted, first_close = set(), {}, {}
    saturation_tick = step * ceil((start + (maximum - initial) / growth) / step)
    for t in range(0, saturation_tick + step, step):
        radius = min(maximum, initial + growth * (t - start)) if t >= start else 0.0
        newly = {e for e, d in distances.items() if radius and d <= radius} - closed
        if newly:
            predicted[t] = radius, newly
            first_close.update(dict.fromkeys(newly, t))
            closed.update(newly)
    assert predicted == events, (group, sorted(predicted), sorted(events))
    print(f"geometry/log closure sets match at all {len(events)} nonempty ticks; "
          f"{len(closed)} ever-closed directed edges")
    for e in sorted(predicted[start][1]):
        row = edges[e]
        endpoints = [nodes[row[k]] for k in ("from", "to")]
        levels = "->".join(n["level"] for n in endpoints)
        heights = "->".join(str(n["assumed_value"].get("elevation_m")) for n in endpoints)
        print(f"{start}s {e} {row['from']}->{row['to']} {levels} z_assumed={heights} "
              f"XY_distance_m={distances[e]:.3f} {row['status']}")

    lost = sum(int(z["pop"]) for z in zones.values()
               if not reachable(z["zone_id"], outgoing, closed) & gates)
    held = dict((e, int(n)) for e, n in re.findall(r"(?m)^截止在网 (\S+) (\d+) 人$", log))
    metrics = json.loads(git_bytes(M2, f"{EVIDENCE}/{group}_s1.draft.json"))
    qa = json.loads(git_bytes(M2, f"{EVIDENCE}/qa_{group}.json"))
    assert metrics["T95_s"] is None and metrics["T100_s"] is None
    assert metrics["data_status"] == qa["data_status"] == "unverified"
    assert sum(held.values()) == lost and f"在网 {lost} 排队 0" in log
    assert sum(metrics["served_by_mode"].values()) + lost == 10000
    closure_summary = git_bytes(M2, f"{EVIDENCE}/closures.txt").decode("utf-8")
    summary_rows = re.findall(
        rf"(?m)^{group} (Z\d+) outdegree=1 (\S+) closed_s (\d+) held (\d+)$",
        closure_summary,
    )
    assert len(summary_rows) == len(held)
    assert set(summary_rows) == {(edges[e]["from"], e, str(first_close[e]), str(n)) for e, n in held.items()}
    assert qa["checks"]["Q2"]["status"] == qa["checks"]["Q5"]["status"] == "fail"
    if group == "E6":
        assert qa["checks"]["Q6"]["status"] == "fail" and "60 s 换路 4000/10000" in qa["checks"]["Q6"]["detail"]
    else:
        assert qa["checks"]["Q6"]["status"] == "pass"
    for e, count in sorted(held.items()):
        row = edges[e]
        zone = row["from"]
        t = first_close[e]
        earlier = {k for k, when in first_close.items() if when < t}
        current = {k for k, when in first_close.items() if when <= t}
        assert len(outgoing[zone]) == 1 and int(zones[zone]["pop"]) == count
        assert not reachable(zone, outgoing, current) & gates
        prior_gates = sorted(reachable(zone, outgoing, earlier) & gates)
        first_disconnected = next(
            when for when in sorted(predicted)
            if not reachable(zone, outgoing, {k for k, ts in first_close.items() if ts <= when}) & gates
        )
        print(f"{zone} {nodes[zone]['level']} {e} to={row['to']} "
              f"distance_m={distances[e]:.3f} close_s={t} "
              f"outdegree=1->0 first_no_gate_path_s={first_disconnected} "
              f"prior_reachable_gates={','.join(prior_gates) or 'none'} "
              f"held={count} {row['status']}")
    print(f"held={lost}; Q2={qa['checks']['Q2']['status']}; "
          f"Q5={qa['checks']['Q5']['status']}; Q6={qa['checks']['Q6']['status']} "
          f"{qa['checks']['Q6']['detail']}")


def check_supply(graph, config, nodes, edges, outgoing, zones, gates):
    m3_raw = git_bytes(M3, M3_INPUT)
    m3 = json.loads(m3_raw)
    print(f"\nM3 input SHA-256 {sha(m3_raw)}")
    assert m3["graph_hash"] == sha(graph) and m3["config_hash"] == sha(load_frozen(CONFIG))
    assert m3["data_status"] == "unverified" and m3["synthetic"] is False
    doors = {e["from"]: e for e in edges.values() if e["type"] == "door" and e["from"] in gates}
    assert len(doors) == len(gates) == len({e["segment_id"] for e in doors.values()}) == 4
    assert len(m3["gates"]) == 4 and {r["gate_id"] for r in m3["gates"]} == gates
    flow = config["flow_per_m_s"]["door"]
    for row in m3["gates"]:
        gate = row["gate_id"]
        e = doors[gate]
        lo, hi = e["sensitivity_range"]["width_m"]
        assert e["derivation_inputs"]["specific_flow_people_per_m_s"] == flow
        assert isclose(e["capacity"], e["width"] * flow)
        assert row["source_edge_id"] == e["edge_id"] and row["status"] == e["status"] == "UNVERIFIED"
        assert (row["width_m"], row["flow_per_m_s"], row["capacity_persons_per_s"]) == (
            e["width"], flow, e["capacity"]
        )
        print(f"F2 {gate} {e['edge_id']} seg={e['segment_id']} to={e['to']} "
              f"UNVERIFIED {e['width']}m x {flow} = {e['capacity']} persons/s "
              f"range_m=[{lo},{hi}] range_persons_s=[{lo * flow:.2f},{hi * flow:.2f}]")

    sinks = {node_id for node_id, n in nodes.items() if n["type"] == "sink"}
    c4_path = Path("docs/evidence/C4/C4_F5_门到汇点交接预检_20261214.csv")
    c4 = csv_rows(c4_path.read_bytes())
    assert len(c4) == 20 and {(r["gate_id"], r["sink_id"]) for r in c4} == set(product(gates, sinks))
    assert all(r["status"] == "UNVERIFIED" and not any(
        r[field] for field in ("reachable", "distance_m", "walk_time_s")
    ) for r in c4)
    print("F5 C4 field precheck 20/20 keys, reachability/time/distance all blank (pending)")
    f5 = {(r["gate_id"], r["sink_id"]): r for r in m3["gate_sink_walktimes"]}
    assert len(m3["gate_sink_walktimes"]) == len(f5) == 20 and set(f5) == set(product(gates, sinks))
    v0 = config["walking_speed_m_s"]["v0"]
    for gate in sorted(gates):
        shortest = shortest_distances(gate, outgoing)
        for sink in sinks:
            row = f5[gate, sink]
            assert row["status"] == "UNVERIFIED" and row["reachable"] is True
            assert row["degraded"] is True and row["degradation_code"] == "DEGRADED_F5_G2"
            length, node = 0.0, gate
            for edge_id in row["route_edge_ids"]:
                edge = edges[edge_id]
                assert edge["from"] == node, edge_id
                node, length = edge["to"], length + edge["length"]
            assert node == sink and isclose(length, shortest[sink], abs_tol=1e-6)
            assert isclose(length, row["distance_m"], abs_tol=1e-6)
            assert isclose(length / v0, row["walk_time_s"], abs_tol=1e-6)
    print("F5 20/20 M3 directed paths replayed and checked as shortest; all UNVERIFIED/DEGRADED_F5_G2")

    f4 = {(r["zone_id"], r["gate_id"]): r for r in csv_rows(load_frozen((SOURCE / "gate_walktimes.csv").as_posix()))}
    defaults = m3["default_paths"]
    assert len(defaults) == len(zones) == 16 and {r["zone_id"] for r in defaults} == set(zones)
    for r in defaults:
        zone, gate, sink = r["zone_id"], r["default_gate"], r["default_sink_id"]
        assert gate == zones[zone]["default_gate"]
        assert r["status"] == "UNVERIFIED" and r["degraded"] is True
        assert r["default_sink_source"] == "G2-M3-01" and r["degradation_code"] == "DEGRADED_F6_G2_M3_01"
        assert isclose(r["default_walk_time_s"],
                       float(f4[zone, gate]["walk_time_s"]) + f5[gate, sink]["walk_time_s"], abs_tol=1e-6)
    print("F6 16/16 sums F4+F5 match; all UNVERIFIED/DEGRADED_F6_G2_M3_01")
    for name in ("gate_capacity.csv", "gate_sink_walktimes.csv", "default_paths.csv"):
        assert not (SOURCE / name).exists(), name
    print("F2/F5/F6 formal inputs absent from data/processed")


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    graph, config_raw = load_frozen(GRAPH), load_frozen(CONFIG)
    g, config = json.loads(graph), json.loads(config_raw)
    print(f"L0 base {BASE}\nM2 PR #18 {M2}\nM3 PR #15 {M3}")
    print(f"graph_sha256={sha(graph)}\nconfig_sha256={sha(config_raw)}")
    assert g["config_sha256"] == sha(config_raw)
    nodes, edges = ({row[key]: row for row in g[table]}
                    for table, key in (("nodes", "node_id"), ("edges", "edge_id")))
    assert (len(nodes), len(edges)) == (154, 335)
    outgoing = defaultdict(list)
    for e in edges.values():
        outgoing[e["from"]].append(e)
    zones = {r["zone_id"]: r for r in csv_rows(load_frozen((SOURCE / "zones.csv").as_posix()))}
    gates = {node_id for node_id, node in nodes.items() if node["type"] == "gate"}
    assert sum(int(z["pop"]) for z in zones.values()) == 10000 and len(zones) == 16
    assert all(reachable(zone, outgoing, set()) & gates for zone in zones)
    for group, scenario in [("E6", "S2"), ("E10", "S3")]:
        compare_closures(config, group, scenario, nodes, edges, outgoing, zones, gates)
    check_supply(graph, config, nodes, edges, outgoing, zones, gates)


if __name__ == "__main__":
    main()
