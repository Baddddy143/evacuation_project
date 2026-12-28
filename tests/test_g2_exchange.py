"""发送前检查。用两条有向边区分零样本与零密度，不依赖 M3 工作树。"""

from copy import deepcopy
import json

import pytest

from sim import runner_g2 as runner


@pytest.fixture
def record():
    return dict(data_status="unverified", run_id="S0_B3_s1_t60_0123456789ab-dry",
                iterations=1, config_hash="a" * 64, assign_hash="b" * 64)


def observations(duration=60):
    rows = [
        dict(edge_id="a", density=5.4, mean_travel_time_s=30, sample_count=2),
        dict(edge_id="b", density=0.5, mean_travel_time_s=None, sample_count=0),
    ]
    return dict(duration_s=duration, edges={"b": {}, "a": {}}, snapshots=[
        dict(time_s=t, edges=deepcopy(rows)) for t in range(30, duration + 1, 30)
    ])


@pytest.mark.parametrize("duration", [0, 5, 25, 30, 35, 60, 7200])
def test_complete_windows_only(record, duration):
    state = observations(duration)
    expected = deepcopy(state)
    result = runner.exchange(record, state)
    assert state == expected
    assert result["duration_s"] == duration
    assert result["iteration"] == 1 and result["synthetic"] is False
    assert result["source"] == "simulation" and result["format_version"] == "1.0"
    assert result["snapshots"] == expected["snapshots"]
    assert len(result["snapshots"]) == duration // 30
    json.dumps(result, allow_nan=False)


def test_cross_window_sample_and_zero_density(record):
    state = observations()
    state["snapshots"][1]["edges"][0].update(mean_travel_time_s=55.0, density=0)
    assert runner.exchange(record, state)["snapshots"][1]["edges"][0]["mean_travel_time_s"] == 55


@pytest.mark.parametrize("field,value", [
    ("density", True), ("density", False), ("density", "1"), ("density", None),
    ("density", -0.1), ("density", 5.4001), ("density", float("nan")), ("density", float("inf")),
    ("mean_travel_time_s", True), ("mean_travel_time_s", False), ("mean_travel_time_s", "5"),
    ("mean_travel_time_s", None), ("mean_travel_time_s", 0), ("mean_travel_time_s", -1),
    ("mean_travel_time_s", 35), ("mean_travel_time_s", float("inf")),
    ("mean_travel_time_s", float("nan")), ("sample_count", -1), ("sample_count", 0),
    ("sample_count", True), ("sample_count", 2.0), ("sample_count", "2"),
    ("edge_id", ""), ("edge_id", 1), ("edge_id", "unknown"), ("extra", 3),
])
def test_reject_bad_row(record, field, value):
    state = observations()
    state["snapshots"][0]["edges"][0][field] = value
    with pytest.raises(ValueError):
        runner.exchange(record, state)


@pytest.mark.parametrize("value", [0, 1.2, True, "5"])
def test_zero_samples_require_null(record, value):
    state = observations()
    state["snapshots"][0]["edges"][1]["mean_travel_time_s"] = value
    with pytest.raises(ValueError):
        runner.exchange(record, state)


@pytest.mark.parametrize("field", ["density", "sample_count", "mean_travel_time_s", "edge_id"])
def test_missing_edge_field(record, field):
    state = observations()
    del state["snapshots"][0]["edges"][0][field]
    with pytest.raises(ValueError):
        runner.exchange(record, state)


@pytest.mark.parametrize("change", [
    lambda s: s.pop(), lambda s: s.reverse(), lambda s: s.append(s[1]),
    lambda s: s[0].update(extra=1), lambda s: s[0].pop("edges"), lambda s: s[0].pop("time_s"),
    lambda s: s[0].update(time_s=30.0), lambda s: s[0].update(time_s=True),
    lambda s: s[0].update(time_s=0), lambda s: s[0].update(edges=None),
    lambda s: s[0]["edges"].reverse(), lambda s: s[0]["edges"].pop(),
    lambda s: s[0]["edges"].append(s[0]["edges"][0]),
    lambda s: s[0]["edges"][1].update(edge_id="a"),
    lambda s: s[0]["edges"].__setitem__(0, None),
])
def test_invalid_windows_and_edges(record, change):
    state = observations()
    change(state["snapshots"])
    with pytest.raises(ValueError):
        runner.exchange(record, state)


@pytest.mark.parametrize("duration", [True, -5, 1, 31, 60.0, "60", 7205])
def test_invalid_duration(record, duration):
    state = observations(0)
    state["duration_s"] = duration
    with pytest.raises(ValueError):
        runner.exchange(record, state)


@pytest.mark.parametrize("field,value", [
    ("iterations", True), ("iterations", 1.0), ("iterations", 0), ("iterations", 6),
    ("run_id", " "), ("config_hash", "bad"), ("assign_hash", "B" * 64),
    ("assign_hash", None), ("data_status", "unknown"), ("synthetic", True),
])
def test_bad_identity(record, field, value):
    record[field] = value
    with pytest.raises(ValueError):
        runner.exchange(record, observations())


def test_invalid_payload_is_not_published(record, tmp_path, monkeypatch):
    state = observations()
    state["snapshots"][1]["edges"][1].update(density=True)
    monkeypatch.setattr(runner, "RESULTS", tmp_path)
    monkeypatch.setattr(runner, "load_graph", lambda _: {})
    monkeypatch.setattr(runner, "evaluate_graph", lambda *a, **kw: (record, state))
    with pytest.raises(ValueError, match=r"60.*b.*density"):
        runner.run_simulation(graph=None, group="B3", seed=1, duration=60,
                              strategy="route+mode", assign=None, dry=False)
    assert not list(tmp_path.iterdir())
