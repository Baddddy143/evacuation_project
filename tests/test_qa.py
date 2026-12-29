"""W5 的三态和反向用例。所有变异样本只保存在内存或临时目录。"""

import json

import pytest

from scripts import qa_group


@pytest.fixture
def qa(sim_cli):
    return sim_cli.qa


@pytest.fixture
def saved(monkeypatch, tmp_path, qa, sim_cli):
    runner = sim_cli.engine
    monkeypatch.setattr(runner, "SYNTHETIC_DIR", tmp_path)
    return runner.run_simulation(
        graph=qa.MINI_GRAPH, group="E1", strategy="default",
        seed=1, duration=600, assign=None, dry=False,
    )


def test_pair_matches_archived_run_without_writing(saved, capsys, qa, sim_cli):
    trace = saved.with_name("trace.jsonl")
    before = saved.read_bytes(), trace.read_bytes()
    assert qa.main(["--record", str(saved)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["input"] == "record"
    assert report["data_status"] == "synthetic"
    assert report["schema_errors"] == []
    assert report["summary"] == sim_cli.expected_summary
    assert list(report["checks"]) == [f"Q{i}" for i in range(1, 8)]
    for name in ("Q4", "Q6"):
        expected = "not_implemented" if qa is qa_group else "pass"
        assert report["checks"][name]["status"] == expected
    paired = report["width_comparison"]
    assert [paired[g]["width_m"] for g in ("E1", "E2")] == [1.5, 5.1]
    assert paired["E1"]["T95_s"] == json.loads(saved.read_bytes())["T95_s"]
    assert paired["E1"]["T95_s"] != paired["E2"]["T95_s"]
    assert qa.main(["--group", "E1", "--seed", "1", "--duration", "600"]) == 0
    fresh = json.loads(capsys.readouterr().out)
    assert fresh == {**report, "input": "in_memory"}
    assert before == (saved.read_bytes(), trace.read_bytes())
    assert len(list(saved.parent.parent.iterdir())) == 1


def test_formal_population_threshold(qa):
    row = {"time_s": 0, "absorbed": 0, "in_network": 10000, "queued": 0,
           "edge_occupancy": {"edge": 10000}}
    record = {"served_by_gate": {"G_NORTH": 0}, "served_by_mode": {"bus": 0}}
    assert qa.check(qa.q1_conservation, [row], record)["status"] == "pass"
    row["in_network"] -= 1
    assert qa.check(qa.q1_conservation, [row], record)["status"] == "fail"


@pytest.mark.parametrize(
    ("field", "value", "check"),
    [
        ("in_network", 1, "Q1"),
        ("peak_density", 5.41, "Q3"),
        ("density_clip_count", 1, "Q3"),
        ("density_clip_count", None, "Q3"),
        ("queued", -1, "Q4"),
        ("absorbed", 99, "Q5"),
    ],
)
def test_bad_trace_fails_without_suppressing_other_checks(saved, capsys, field, value, check, qa):
    trace = saved.with_name("trace.jsonl")
    rows = [json.loads(line) for line in trace.read_bytes().splitlines()]
    if value is None:
        del rows[-1][field]
    else:
        rows[-1][field] = value
    trace.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    assert qa.main(["--record", str(saved)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["checks"][check]["status"] == "fail"
    assert report["checks"]["Q7"]["status"] == "pass"


def test_time_reversal_is_caught_beyond_schema(saved, capsys, qa):
    record = json.loads(saved.read_bytes())
    record["T95_s"] = record["T100_s"] + 5
    saved.write_text(json.dumps(record), encoding="utf-8")
    assert qa.main(["--record", str(saved)]) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["schema_errors"] == []
    assert result["checks"]["Q2"]["status"] == "fail"


def test_unfinished_run_does_not_pass(capsys, qa):
    assert qa.main(["--duration", "5"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert {q for q, r in report["checks"].items() if r["status"] == "fail"} == {
        "Q2", "Q5", "Q7",
    }


def test_density_cap_strict_boundary(qa):
    edges = {"a": {"length": 5, "width": 1}}
    row = {"time_s": 0, "edge_occupancy": {"a": 27}, "peak_density": 5.4,
           "density_clip_count": 0}
    args = [row], {"peak_density": 5.4}, edges
    assert qa.check(qa.q3_density, *args)["status"] == "pass"
    row["edge_occupancy"]["a"] = 28
    assert qa.check(qa.q3_density, *args)["status"] == "fail"
    row["density_clip_count"] = 1
    assert qa.check(qa.q3_density, *args)["status"] == "pass"


def test_total_queue_cannot_hide_negative_sink(qa):
    row = {"time_s": 5, "queued": 1, "queue_by_sink": {"bus": 1, "home": 0}}
    assert qa.check(qa.q4_queues, [row], {"bus", "home"})["status"] == "pass"
    row["queue_by_sink"] = {"bus": 2, "home": -1}
    assert qa.check(qa.q4_queues, [row], {"bus", "home"})["status"] == "fail"


@pytest.mark.parametrize(
    ("eligible", "changed", "status"),
    [(100, 19, "pass"), (100, 20, "fail"), (10, 3, "fail"),
     (0, 0, "not_implemented"), (0, 1, "fail")],
)
def test_reroutes_use_strict_threshold(eligible, changed, status, qa):
    rows = [{"time_s": 30, "reroute": {"eligible": eligible, "changed": changed}}]
    assert qa.check(qa.q6_reroutes, rows)["status"] == status


def test_reroutes_check_each_window_instead_of_average(qa):
    rows = [
        {"time_s": 30, "reroute": {"eligible": 100, "changed": 0}},
        {"time_s": 60, "reroute": {"eligible": 5, "changed": 1}},
    ]
    assert qa.check(qa.q6_reroutes, rows)["status"] == "fail"
    del rows[1]["reroute"]
    assert qa.check(qa.q6_reroutes, rows)["status"] == "not_implemented"


def test_width_rejects_identical_times(qa):
    result = qa.check(qa.q7_width, {"E1": 1.5, "E2": 5.1}, {"E1": 90, "E2": 90})
    assert result["status"] == "fail"


@pytest.mark.parametrize("issue", ["foreign_record", "different_graph", "missing_step", "old_record", "verified"])
def test_mismatched_evidence_is_an_input_error(saved, issue, qa):
    record = json.loads(saved.read_bytes())
    if issue == "foreign_record":
        record["synthetic"] = False
    elif issue == "old_record":
        del record["data_status"]
    elif issue == "verified":
        record["data_status"] = "verified"
    elif issue == "different_graph":
        record["config_hash"] = "f" * 64
    else:
        trace = saved.with_name("trace.jsonl")
        trace.write_bytes(trace.read_bytes().split(b"\n", 1)[1])
    saved.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        qa.main(["--record", str(saved)])
    assert error.value.code == 2
