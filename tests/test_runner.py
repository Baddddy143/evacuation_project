"""W4-2 合成闭环。输出一律重定向到 pytest 的临时目录。"""

from hashlib import sha256
import json
from pathlib import Path

import pytest
from jsonschema import ValidationError, validate


GRAPH = Path(__file__).parent / "fixtures" / "mini_graph.json"


@pytest.fixture
def output_dir(monkeypatch, tmp_path, sim_cli):
    directory = tmp_path / "results" / "synthetic"
    monkeypatch.setattr(sim_cli.engine, "SYNTHETIC_DIR", directory)
    return directory


@pytest.fixture
def run(sim_cli, output_dir):
    def simulate(duration=600, group="E1", graph=GRAPH, dry=False):
        return sim_cli.engine.run_simulation(
            graph=graph, group=group, seed=1, duration=duration,
            strategy="default", assign=None, dry=dry,
        )

    return simulate


def read_trace(output):
    lines = output.with_name("trace.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_cli_to_validated_record(output_dir, capsys, sim_cli):
    assert sim_cli.run.main(["--graph", str(GRAPH), "--seed", "1", "--duration", "600"]) == 0
    output = Path(capsys.readouterr().out.strip())
    record = json.loads(output.read_text(encoding="utf-8"))
    schema = json.loads((sim_cli.engine.RESULTS / "run_record.schema.json").read_text(encoding="utf-8"))
    validate(record, schema)
    assert output == output_dir / record["run_id"] / "run_record.json"
    assert record["synthetic"] is True
    assert record["data_status"] == "synthetic"
    assert "draft_of" not in record
    assert record["strategy"] == "default"
    assert record["served_by_gate"] == {
        "G_NORTH": 50, "G_SOUTH": 30, "G_INNER_1": 20, "G_INNER_2": 0
    }
    assert record["served_by_mode"] == {"metro": 0, "bus": 70, "taxi": 0, "lodging": 0, "home": 30}
    assert record["gate_gini"] == pytest.approx(0.2)  # 三个实际出口
    assert record["guide_coverage"] == 0
    assert record["effective_compliance"] == pytest.approx(0.3)

    rows = read_trace(output)
    assert [r["time_s"] for r in rows] == list(range(0, 601, 5))
    assert any(r["edge_occupancy"]["stairs"] for r in rows)
    assert rows[-1]["absorbed"] == 100
    for row in rows:
        assert row["in_network"] == sum(row["edge_occupancy"].values())
        assert row["absorbed"] + row["in_network"] + row["queued"] == 100
    for threshold in (95, 100):
        first = next(r["time_s"] for r in rows if r["absorbed"] >= threshold)
        assert record[f"T{threshold}_s"] == first
    assert record["peak_density"] == pytest.approx(100 / (15 * 1.5))
    assert record["high_risk_duration_s"] == 5 * sum(r["peak_density"] > 4 for r in rows[:-1])

    totals = {
        key: sum(r["edge_occupancy"][key] for r in rows[:-1])
        for key in rows[0]["edge_occupancy"]
    }
    top = sorted(totals, key=lambda key: (-totals[key], key))[:3]
    assert [b["edge_id"] for b in record["bottleneck_top3"]] == top
    for item in record["bottleneck_top3"]:
        assert item["travel_time_share"] == pytest.approx(
            totals[item["edge_id"]] / sum(totals.values())
        )


def test_cutoffs_and_replay(run):
    output = run()
    snapshot = output.read_bytes()
    trace = read_trace(output)
    assert run().read_bytes() == snapshot
    assert read_trace(output) == trace
    record = json.loads(snapshot)
    assert record["T95_s"] < record["T100_s"]
    partial = json.loads(run(duration=record["T95_s"]).read_bytes())
    assert partial["T95_s"] == record["T95_s"]
    assert partial["T100_s"] is None
    assert 95 <= sum(partial["served_by_mode"].values()) < 100
    empty = json.loads(run(duration=0).read_bytes())
    assert empty["T95_s"] is empty["T100_s"] is empty["gate_gini"] is None
    assert empty["high_risk_duration_s"] is empty["bottleneck_top3"] is None
    assert output.read_bytes() == snapshot


def test_control_groups_use_identical_wide_aisle(run):
    original = GRAPH.read_bytes()
    e1, e2, b1 = [json.loads(run(group=g).read_bytes()) for g in ("E1", "E2", "B1")]
    expected = sha256((GRAPH.parents[2] / "config/config.yaml").read_bytes()).hexdigest()
    assert e1["config_hash"] == e2["config_hash"] == b1["config_hash"] == expected
    assert e1["run_fingerprint"] != e2["run_fingerprint"] == b1["run_fingerprint"]
    assert e1["T95_s"] != e2["T95_s"]
    assert e2["T95_s"] == b1["T95_s"]
    assert GRAPH.read_bytes() == original


def test_dry_run_writes_nothing(output_dir, run):
    assert run(dry=True) is None
    assert not output_dir.exists()


@pytest.mark.parametrize("issue", ["unmarked", "formal", "status", "old_gate", "population", "width", "route"])
def test_invalid_graph_does_not_publish_record(issue, output_dir, tmp_path, run):
    graph = json.loads(GRAPH.read_bytes())
    if issue == "unmarked":
        del graph["synthetic"]
    elif issue == "formal":
        graph["synthetic"] = False
    elif issue == "status":
        graph["data_status"] = "verified"
    elif issue == "old_gate":
        # 连通性保持不变，单独验证旧门 ID 会被拒绝。
        for node in graph["nodes"]:
            if node["node_id"] == "G_NORTH":
                node["node_id"] = "N"
        for edge in graph["edges"]:
            for end in ("from", "to"):
                if edge[end] == "G_NORTH":
                    edge[end] = "N"
    elif issue == "population":
        graph["zones"][0]["population"] -= 1
    elif issue == "width":
        graph["edges"][0]["width"] = 0
    else:
        graph["zones"][0]["edge_ids"] = ["aisle", "n_bus"]
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(graph), encoding="utf-8")
    with pytest.raises(ValueError):
        run(graph=path)
    assert not output_dir.exists()


def test_schema_failure_prevents_writes(output_dir, monkeypatch, run, sim_cli):
    runner = sim_cli.engine
    original = runner.compute_metrics

    def bad_metrics(state):
        return {**original(state), "peak_density": 5.5}

    monkeypatch.setattr(runner, "compute_metrics", bad_metrics)
    with pytest.raises(ValidationError, match="5.5"):
        run()
    assert not output_dir.exists()


def test_draft_filename_and_unknown_status(sim_cli):
    runner = sim_cli.engine
    assert runner.record_filename("unverified") == "run_record.draft.json"
    for status in ("synthetic", "verified"):
        assert runner.record_filename(status) == "run_record.json"
    with pytest.raises(ValueError):
        runner.record_filename("unknown")
