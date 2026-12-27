"""G2 实图与契约回归。只在 pytest 临时目录落盘。"""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

import pytest

from scripts import qa_group as qa
from sim import runner
from sim.assignment import default_paths, load_plan
from sim.config import DEFAULT_CONFIG, load_config
from sim.inputs import DATA, prepare
from sim.metrics import compute_metrics
from sim.observations import routing_edges
from sim.router import _Network

GRAPH = DATA / "graph.json"


def run(group, duration=120, seed=1):
    return runner.evaluate_graph(
        runner.load_graph(GRAPH), group=group, seed=seed, duration=duration,
        config=load_config(DEFAULT_CONFIG, duration=duration))


@pytest.mark.parametrize("group,width", [("E1", 1.5), ("E2", 5.1)])
def test_full_frozen_graph_and_qa(group, width):
    record, state = run(group, 7200)
    data, rows = state["data"], state["samples"]
    assert len(rows) == 1441 and len(state["snapshots"]) == 240
    assert record["data_status"] == "unverified" and record["run_id"].endswith("-dry")
    assert record["config_hash"] == sha256(DEFAULT_CONFIG.read_bytes()).hexdigest()
    assert 0 < record["T95_s"] <= record["T100_s"] <= 7200
    assert sum(record["served_by_mode"].values()) == 10000
    original = {e["edge_id"]: e for e in json.loads(GRAPH.read_bytes())["edges"]}
    assert data["controlled"] == 32
    for k, e in data["edges"].items():
        assert e["width"] == (width if e.get("width_controlled") else original[k]["width"])
    assert any(row["queued"] for row in rows)
    assert any(row.get("reroute", {}).get("changed", 0) for row in rows)
    qa.q1_conservation(rows, record)
    qa.q2_times(rows, record, 10000)
    qa.q3_density(rows, record, state["edges"])
    qa.q4_queues(rows, set(data["sinks"]), data["sinks"])
    qa.q5_unserved(rows, 10000)
    qa.q6_reroutes(rows)
    payload = runner.exchange(record, state)
    assert payload["synthetic"] is False and payload["source"] == "simulation"
    assert all(len(w["edges"]) == 335 for w in payload["snapshots"])


def test_replay_and_null_log(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "RESULTS", tmp_path)
    schema = Path(__file__).resolve().parents[1] / "results/run_record.schema.json"
    (tmp_path / schema.name).write_bytes(schema.read_bytes())
    args = dict(graph=GRAPH, group="E1", seed=1, duration=90, assign=None, strategy="default")
    assert runner.run_simulation(dry=True, **args) is None
    assert list(tmp_path.iterdir()) == [tmp_path / schema.name]
    path = runner.run_simulation(dry=False, **args)
    assert path.name == "run_record.draft.json" and path.parent.name.endswith("-dry")
    assert "T95_s=null" in path.with_name("run.log").read_text("utf-8")
    assert json.loads(path.read_bytes())["T100_s"] is None
    snap = path.parent / "iter_0/realized_edge_times.json"
    before = [p.read_bytes() for p in (path, snap, path.with_name("trace.jsonl"))]
    runner.run_simulation(dry=False, **args)
    assert before == [p.read_bytes() for p in (path, snap, path.with_name("trace.jsonl"))]


def test_unmeasured_does_not_become_verified(tmp_path):
    graph = json.loads(GRAPH.read_bytes())
    graph["data_status"] = "verified"
    copy = tmp_path / "graph.json"
    copy.write_text(json.dumps(graph), encoding="utf-8")
    cfg = load_config(DEFAULT_CONFIG, duration=0)
    assert prepare(runner.load_graph(copy), "E1", cfg)["status"] == "unverified"
    graph["config_sha256"] = "f"*64
    with pytest.raises(ValueError, match="config_hash"):
        prepare(graph, "E1", cfg)


@pytest.mark.parametrize("group", ["E4", "E6", "E10"])
def test_scenario_observations(group):
    record, state = run(group)
    assert record["strategy"] == "default"
    if group == "E4":
        assert len(state["data"]["closed"]) == 2
        assert all(row["edge_occupancy"][k] == 0 for row in state["samples"]
                   for k in state["data"]["closed"])
    else:
        assert state["events"][0][:2] == (60, 10)
        assert state["guidance"][-1][1] == 80 and sum(state["guidance"][-1][2].values()) > 0
        assert any(r[3] for r in state["events"])
        for time, _, newly, *_ in state["events"]:
            for window in state["snapshots"]:
                if window["time_s"] - 30 >= time:
                    assert not any(r["sample_count"] for r in window["edges"] if r["edge_id"] in newly)
    qa.q1_conservation(state["samples"], record)


def test_q4_q6_counterexamples():
    assert qa.check(qa.q4_queues, [{"time_s": 5, "queued": 2, "queue_by_sink": {"X": 2}}],
                    {"X"}, {"X": {"capacity": 1}})["status"] == "fail"
    assert qa.check(qa.q6_reroutes, [{"time_s": 30, "reroute": {"changed": 2, "eligible": 10}}])["status"] == "fail"
    assert qa.check(qa.q6_reroutes, [{"time_s": 30, "reroute": {"changed": 1, "eligible": 10}}])["status"] == "pass"


def test_metrics_thresholds_and_missing_data():
    state = dict(population=100, dt_s=5, duration_s=10, absorbed_cumulative=[0, 95, 100],
                 edges={"x": dict(occupancy=[4, 5, 0], length=1, width=1)},
                 gate_ids=["a", "b"], served_by_gate={"a": 50, "b": 50},
                 served_by_mode={"home": 100}, c0=0.3,
                 zones={"z": dict(population=100, covered_count=50)})
    metrics = compute_metrics(state)
    assert (metrics["T95_s"], metrics["T100_s"]) == (5, 10)
    assert metrics["high_risk_duration_s"] == 5 and metrics["gate_gini"] == 0
    assert metrics["effective_compliance"] == pytest.approx(0.65)
    state["edges"]["x"]["occupancy"][-1] = None
    state["zones"]["z"]["covered_count"] = None
    m = compute_metrics(state)
    assert m["peak_density"] is None and m["high_risk_duration_s"] == 5
    assert m["guide_coverage"] is m["effective_compliance"] is None
    state["edges"]["x"]["occupancy"][0] = None
    assert compute_metrics(state)["bottleneck_top3"] is None
    state["absorbed_cumulative"][1] = -1
    with pytest.raises(ValueError):
        compute_metrics(state)


def test_assignment_hash_mode_and_mass(tmp_path):
    cfg = load_config(DEFAULT_CONFIG, duration=30)
    data = prepare(runner.load_graph(GRAPH), "B2", cfg)
    net = _Network(routing_edges(data["edges"], set(), {})[0], {})
    defaults = default_paths(data, net)
    rows = []
    for z, zone in sorted(data["zones"].items()):
        gate = zone["default_gate"]
        mode = data["sinks"][defaults[z][0]]["type"]
        rows.append(dict(zone_id=z, gate_id=gate, route_id=f"R:{z}:{gate}:{mode}", mode=mode,
                         flow=zone["population"], guide_point=None, guide_count=0, compliance=0.3))
    plan = dict(synthetic=False, data_status="unverified", contract_id="IC-ASSIGN-01",
                contract_version="1.0", format_version="1.0", scenario_id="S0",
                created_at="2026-12-27T00:00:00+08:00", assign_id="ASG-S0-20261227T000000-00000000",
                config_hash=cfg.config_hash, graph_hash=data["hashes"]["graph"], total_flow=10000,
                c0=0.3, clearance_time_s=1800, detour_limit=1.2, records=rows)
    path = tmp_path / "test-only.json"

    def check(doc):
        path.write_text(json.dumps(doc), encoding="utf-8")
        return load_plan(path, deepcopy(data), "B2", cfg, net, defaults)

    assert len(check(plan)) == 16
    with pytest.raises(ValueError, match="V15"):
        check(dict(plan, audit={"assign_hash": "f"*64}))
    with pytest.raises(ValueError, match="V2"):
        check(dict(plan, total_flow=9999))
    with pytest.raises(ValueError, match="B2"):
        check(dict(plan, records=[dict(rows[0], mode="taxi", route_id="R:Z01:G_SOUTH:taxi"), *rows[1:]]))
    with pytest.raises(ValueError, match="哈希"):
        check(dict(plan, graph_hash="b"*64))
