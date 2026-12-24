"""预检一 W3，单独核对路由、阻抗窗口和情景图，未生成正式仿真记录。"""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import pytest

from sim.demand import split_by_compliance
from sim.hazard import hazard_radius, incident_response
from sim.observations import routing_edges, snapshot
from sim.router import refresh_routes, route

ROOT = Path(__file__).resolve().parents[1]


def edge(u, v, cost=1):
    return {"from": u, "to": v, "closed": False, "travel_time_s": cost, "length": cost * 1.34}


@pytest.fixture
def request_data():
    edges = {"z": edge("O", "A", 2), "a": edge("O", "I"), "b": edge("I", "A"),
             "c": edge("O", "B", 1), "p": edge("O", "I")}
    sinks = {"A": {"node_id": "A", "type": "bus"}, "B": {"node_id": "B", "type": "metro"}}
    return dict(origin_id="O", default_sink_id="A", compliant=True, assignment=None,
                group="E1", edges=edges, sinks=sinks)


def test_directed_shortest_and_closures(request_data):
    q = request_data
    before = deepcopy(q)
    assert route(q, "default") == dict(status="ok", sink_id="A", edge_ids=["a", "b"], walk_time_s=2)
    assert q == before
    q["edges"]["b"].update(closed=True, travel_time_s=None)
    assert route(q, "default")["edge_ids"] == ["z"]
    q["edges"]["z"]["closed"] = True
    for origin in ["O", "B"]:
        assert route(dict(q, origin_id=origin), "default") == dict(
            status="unreachable", sink_id="A", edge_ids=[], walk_time_s=None)
    assert route(dict(q, origin_id="A"), "default")["walk_time_s"] == 0


def test_missing_cost_is_not_a_closure(request_data):
    request_data["edges"]["a"]["travel_time_s"] = None
    with pytest.raises(TypeError):
        route(request_data, "default")
    del request_data["edges"]["a"]["travel_time_s"]
    with pytest.raises(KeyError):
        route(request_data, "default")


def test_group_compliance_and_replanning(request_data):
    q = request_data
    with pytest.raises(ValueError):
        route(q, "route")
    q["assignment"] = dict(sink_id="B", edge_ids=["c"])
    with pytest.raises(ValueError):
        route(q, "default")
    q["group"] = "B2"
    with pytest.raises(ValueError):
        route(q, "route")
    assert route(dict(q, compliant=False), "route")["sink_id"] == "A"
    q["group"] = "B3"
    assert route(q, "route+mode")["edge_ids"] == ["c"]
    q["edges"]["c"]["closed"] = True
    assert route(q, "route+mode") == dict(status="replan_required", sink_id="B",
                                         edge_ids=[], walk_time_s=None)
    for plan in [None, dict(sink_id="A", edge_ids=["b"]), dict(sink_id="A", edge_ids=["a"])]:
        with pytest.raises(ValueError):
            route(dict(q, assignment=plan), "route+mode")
    with pytest.raises(KeyError):
        route(dict(q, assignment=dict(sink_id="A", edge_ids=["unknown"])), "route+mode")


@pytest.mark.parametrize("cost", [0, -1, float("inf"), float("nan")])
def test_bad_open_cost(request_data, cost):
    request_data["edges"]["a"]["travel_time_s"] = cost
    with pytest.raises(ValueError):
        route(request_data, "default")


def test_window_boundaries_and_fallback(request_data):
    edges = request_data["edges"]
    raw = {t: dict.fromkeys(edges, 0) for t in range(0, 30, 5)}
    raw[25]["a"] = 12
    events = [("b", 25, 30, 3), ("b", 20, 30, 1), ("a", 25, 35, 1)]
    win, clips = snapshot(30, edges, raw, events)
    assert clips[25] == sum(clips.values()) == 1
    assert [r["edge_id"] for r in win["edges"]] == sorted(edges)
    a, b = win["edges"][:2]
    assert a == dict(edge_id="a", density=pytest.approx(0.9), sample_count=0, mean_travel_time_s=None)
    assert b == dict(edge_id="b", density=0, sample_count=4, mean_travel_time_s=6.25)
    net, history = routing_edges(edges, set(), {}, win)
    assert net["a"]["travel_time_s"] == 1 and a["mean_travel_time_s"] is None
    second, _ = snapshot(60, edges, {k+30: v for k, v in raw.items()}, events)
    assert second["edges"][0]["mean_travel_time_s"] == 10
    assert second["edges"][1]["sample_count"] == 0
    net, _ = routing_edges(edges, {"a"}, history, second)
    assert net["b"]["travel_time_s"] == 6.25 and net["a"]["travel_time_s"] is None
    with pytest.raises(ValueError):
        snapshot(30, edges, {0: {}}, [])
    with pytest.raises(ValueError):
        snapshot(30, edges, {**raw, 0: {}}, [])
    with pytest.raises(ValueError):
        routing_edges(edges, set(), history, {"edges": win["edges"][:-1]})


def test_30s_loop_preserves_assignment_and_counts_changes(request_data):
    q = request_data
    edges, sinks = q.pop("edges"), q.pop("sinks")
    zone = dict(zone_id="Z01", population=2, person_ids=["x", "y"], draws={"x": 0, "y": 0.4})
    grouped = split_by_compliance(zone, 0.3)
    q.update(group="B2", assignment=dict(sink_id="A", edge_ids=["a", "b"]))
    people = {k: dict(q, compliant=k in grouped["compliant_ids"]) for k in zone["person_ids"]}
    net, history = routing_edges(edges, set(), {})
    first = refresh_routes(0, net, sinks, people, "route", {})
    old = {k: r["edge_ids"] for k, r in first["decisions"].items()}
    assert old == {"x": ["a", "b"], "y": ["a", "b"]}
    assert refresh_routes(25, net, sinks, people, "route", old) is None
    raw = {t: dict.fromkeys(edges, 0) for t in range(0, 30, 5)}
    window, _ = snapshot(30, edges, raw, [("b", 0, 30, 1)])
    net, history = routing_edges(edges, set(), history, window)
    nxt = refresh_routes(30, net, sinks, people, "route", old)
    assert nxt["decisions"]["x"]["edge_ids"] == ["a", "b"]
    assert nxt["decisions"]["y"]["edge_ids"] == ["z"]
    assert nxt["reroute"] == {"eligible": 2, "changed": 1}
    net, _ = routing_edges(edges, {"b"}, history)
    emergency = refresh_routes(35, net, sinks, people, "route", old, incident=True)
    assert emergency["decisions"]["x"]["status"] == "replan_required"
    assert "reroute" not in emergency
    blocked = refresh_routes(60, net, sinks, people, "route", old)
    assert blocked["reroute"] == {"eligible": 2, "changed": 1}
    # 沿原路到下一节点，已经走完的前缀不能被计成一次换路。
    here = dict(q, origin_id="I", assignment=dict(sink_id="A", edge_ids=["b"]))
    same = refresh_routes(60, edges, sinks, {"x": here}, "route", {"x": ["b"]})
    assert same["reroute"] == {"eligible": 1, "changed": 0}


def test_hazard_curve_and_segment_intersection():
    assert [hazard_radius(t) for t in (0, 59, 60, 65, 106, 107, 7200)] == [0, 0, 10, 17.5, 79, 80, 80]
    for bad in [-1, float("nan"), float("inf")]:
        with pytest.raises(ValueError):
            hazard_radius(bad)
    g = {"incident": {"center_coordinates": [0, 0]}, "edges": [
        {"edge_id": "through", "coordinates": [[-0.001, 0], [0.001, 0]]},
        {"edge_id": "near", "coordinates": [[0, 0.0002], [0.001, 0.001]]},
        {"edge_id": "far", "coordinates": [[0.0005, 0], [0.001, 0.001]]}]}
    positions = {"in": [0, 0], "out": [0.002, 0]}
    obs = incident_response(g, 60, positions)
    assert obs["closed_edge_ids"] == {"through"}
    assert obs["redirects"] == {"in": "near"}
    assert incident_response(g, 120, positions)["redirects"] == {"in": None}


@pytest.mark.parametrize("scenario", ["S0", "S1", "S2", "S3"])
def test_frozen_scenarios(tmp_path, scenario):
    target = tmp_path / "scenario.json"
    subprocess.run([sys.executable, "-B", "-X", "utf8", "scripts/load_scenario.py", scenario,
                    "--ring", "500", "--output", str(target)], cwd=ROOT, check=True,
                   capture_output=True)
    graph = json.loads(target.read_bytes())
    edges = {r["edge_id"]: r for r in graph["edges"]}
    assert graph["strategy"] == "default"
    if scenario == "S1":
        assert all("G_NORTH" not in (e["from"], e["to"]) for e in edges.values())
    if scenario in ("S0", "S1"):
        assert incident_response(graph, 120, {})["closed_edge_ids"] == set()
        print(scenario, "edges", len(edges))
        return
    pos = {"probe": graph["incident"]["center_coordinates"]}
    assert not incident_response(graph, 55, pos)["closed_edge_ids"]
    obs = incident_response(graph, 60, pos)
    closed = obs["closed_edge_ids"]
    assert closed and closed <= incident_response(graph, 120, pos)["closed_edge_ids"]
    assert obs["redirects"]["probe"] in edges.keys() - closed
    net, _ = routing_edges(edges, closed, {})
    for key in closed:
        assert net[key]["closed"] and net[key]["travel_time_s"] is None
    origin = graph["incident"]["center_node_id"]
    result = route(dict(group="E1", edges=net, origin_id=origin, default_sink_id="M",
                        sinks={"M": {"node_id": "PENDING_METRO", "type": "metro"}},
                        compliant=False, assignment=None), "default")
    assert result["status"] == "unreachable"
    print(scenario, "t=60", "closed", len(closed), "target", obs["redirects"]["probe"])
