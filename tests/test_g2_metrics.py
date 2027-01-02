"""冻结步长、人数上界及缺测传播。队列不占边。"""

import pytest

from sim.metrics import compute_metrics


@pytest.fixture
def state():
    return dict(population=100, dt_s=5, duration_s=10, absorbed_cumulative=[0, 95, 100],
                edges={
                    "a": dict(length=1, width=1, occupancy=[51, 3, 0]),
                    "b": dict(length=1, width=1, occupancy=[49, 2, 0]),
                },
                gate_ids=["g1", "g2"], served_by_gate={"g1": 60, "g2": 40},
                served_by_mode={"home": 100}, zones={"z": dict(population=100, covered_count=0)},
                c0=0.3)


@pytest.mark.parametrize("dt", [1, 2, 10, 30])
def test_fixed_step_even_when_sequence_lengths_match(state, dt):
    state.update(dt_s=dt, duration_s=2 * dt)
    with pytest.raises(ValueError, match="步长"):
        compute_metrics(state)


@pytest.mark.parametrize("t,count", [(0, 52), (1, 4), (1, 13), (2, 1)])
def test_population_cap_across_edges_and_absorbed(state, t, count):
    state["edges"]["a"]["occupancy"][t] = count
    with pytest.raises(ValueError, match=rf"{t * 5} s.*总人口"):
        compute_metrics(state)


def test_people_waiting_in_queues_leave_room_in_bound(state):
    state["edges"]["b"]["occupancy"][1] = 0
    metrics = compute_metrics(state)
    assert (metrics["T95_s"], metrics["T100_s"]) == (5, 10)
    assert metrics["gate_gini"] == 0.1


def test_missing_measurements_do_not_become_zeros(state):
    state["absorbed_cumulative"][1] = None
    a = compute_metrics(state)
    assert a["T95_s"] is None and a["peak_density"] == 5.4
    state["absorbed_cumulative"][1] = 95
    state["edges"]["a"]["occupancy"][1] = None
    b = compute_metrics(state)
    assert (b["T95_s"], b["T100_s"]) == (5, 10)
    assert b["peak_density"] is b["high_risk_duration_s"] is b["bottleneck_top3"] is None


@pytest.mark.parametrize("field", ["duration", "absorbed", "edge", "rollback", "overflow"])
def test_malformed_series(state, field):
    if field == "duration":
        state["duration_s"] = 11
    elif field == "absorbed":
        state["absorbed_cumulative"].pop()
    elif field == "edge":
        state["edges"]["b"]["occupancy"].pop()
    elif field == "rollback":
        state["absorbed_cumulative"] = [2, None, 1]
        state["served_by_gate"] = {"g1": 1, "g2": 0}
        state["served_by_mode"] = {"home": 1}
        state["edges"] = {}
    else:
        state["absorbed_cumulative"][-1] = 101
    with pytest.raises(ValueError):
        compute_metrics(state)
