"""用首包原始观测和冻结图独立复核 R7.3 报表，无需 M3 工作树。"""

from collections import Counter, defaultdict
import csv
from decimal import Decimal
from itertools import product
import json
from math import isclose
from pathlib import Path
import runpy
from zipfile import ZipFile

import networkx as nx
import pytest

ROOT = Path(__file__).resolve().parents[1]
M2 = ROOT / "deliverables/G2/M2"
AUDIT = M2 / "R7.3"


def table(name):
    with (AUDIT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def source():
    with ZipFile(M2 / "evidence/r2/B3-UNVERIFIED.zip") as archive:
        entry, = [s for s in archive.namelist() if s.endswith("/realized_edge_times.json")]
        windows = json.loads(archive.read(entry), parse_float=Decimal)["snapshots"]
    graph = json.loads((ROOT / "data/processed/graph.json").read_bytes(), parse_float=Decimal)
    speed = json.loads((ROOT / "config/config.yaml").read_bytes(), parse_float=Decimal)["walking_speed_m_s"]["v0"]
    totals, counts = defaultdict(Decimal), Counter()
    for win in windows:
        for row in win["edges"]:
            if row["sample_count"]:
                key = row["edge_id"]
                counts[key] += row["sample_count"]
                totals[key] += row["sample_count"] * row["mean_travel_time_s"]
    edges = {e["edge_id"]: e for e in graph["edges"]}
    free = {k: e["length"] / speed for k, e in edges.items()}
    costs = {k: totals[k] / counts[k] if counts[k] else free[k] for k in edges}
    return graph["nodes"], edges, counts, free, costs


def test_edge_table_from_raw_snapshots(source):
    _, edges, counts, free, costs = source
    rows = table("B3_edges_UNVERIFIED.csv")
    assert [row["edge_id"] for row in rows] == sorted(edges)
    for row in rows:
        k = row["edge_id"]
        assert (row["起点"], row["终点"]) == (edges[k]["from"], edges[k]["to"])
        assert int(row["完成人次"]) == counts[k]
        assert row["取值依据"] == ("按人次加权" if counts[k] else "首轮自由流回退")
        assert isclose(float(row["首轮复核秒"]), float(costs[k]), rel_tol=1e-12)
        assert isclose(float(row["自由流秒"]), float(free[k]), rel_tol=1e-12)


@pytest.mark.parametrize("section,start,end", [("F4", "zone", "gate"), ("F5", "gate", "sink")])
def test_all_directed_costs_and_fallbacks(source, section, start, end):
    nodes, edges, counts, free, costs = source
    graph = nx.MultiDiGraph()
    for k, e in edges.items():
        graph.add_edge(e["from"], e["to"], key=k, observed=costs[k], baseline=free[k])
    rows = [r for r in table("B3_segments_UNVERIFIED.csv") if r["分段"] == section]
    src, dst = (sorted(n["node_id"] for n in nodes if n["type"] == kind) for kind in (start, end))
    assert [(r["起点"], r["终点"]) for r in rows] == list(product(src, dst))
    for row in rows:
        u, v = row["起点"], row["终点"]
        node = u
        path = row["有向边序列"].split()
        for k in path:
            assert edges[k]["from"] == node
            node = edges[k]["to"]
        assert node == v and int(row["总边数"]) == len(path)
        missing = [k for k in path if not counts[k]]
        assert missing == row["其中回退边"].split() and len(missing) == int(row["回退边数"])
        assert isclose(float(row["其中回退秒"]), float(sum(free[k] for k in missing)), rel_tol=1e-12)
        total = sum(costs[k] for k in path)
        assert isclose(float(row["首轮复核最短秒"]), float(total), rel_tol=1e-12)
        for attr, col in (("observed", "首轮复核最短秒"), ("baseline", "图上自由流最短秒")):
            expected = nx.bellman_ford_path_length(graph, u, v, weight=attr)
            assert isclose(float(row[col]), float(expected), rel_tol=1e-12)


def test_direction_closure_and_parallel_tie():
    routes = runpy.run_path(str(AUDIT / "audit_costs.py"))["routes"]
    edges = {k: {"from": "u", "to": "v", "closed": k == "closed"} for k in ("b", "a", "closed")}
    shortest = routes(edges, {"a": 3, "b": 3, "closed": 1})
    assert shortest("u", "v") == (3, ("a",))
    with pytest.raises(ValueError, match="不可达"):
        shortest("v", "u")
