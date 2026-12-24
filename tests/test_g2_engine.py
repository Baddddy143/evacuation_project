"""预检一 W1、W2。"""

from copy import deepcopy
import csv
from math import exp
from pathlib import Path

import pytest

from sim.demand import split_by_compliance
from sim.engine import edge_capacity, observe_density, speed_density
from sim.queue import initial_sink, sink_absorb


def test_weidmann_boundaries_and_q3():
    assert speed_density(1.34, 0) == 1.34
    assert speed_density(1.34, 1) == pytest.approx(1.34 * (1 - exp(-1.913 * (1 - 1 / 5.4))))
    assert speed_density(1.34, 5.4) == speed_density(1.34, 6) == 0.1
    assert speed_density(0.05, 6) == 0.05
    speeds = [speed_density(1.34, i / 100) for i in range(600)]
    assert speeds == sorted(speeds, reverse=True)
    step = observe_density({"a": 5.4, "b": 5.41, "c": 7})
    assert step == {"density": {"a": 5.4, "b": 5.4, "c": 5.4}, "density_clip_count": 2}


@pytest.mark.parametrize("bad", [-1, float("nan"), float("inf")])
def test_invalid_numbers(bad):
    with pytest.raises(ValueError):
        speed_density(1, bad)
    with pytest.raises(ValueError):
        speed_density(bad, 0)
    with pytest.raises(ValueError):
        edge_capacity(bad, "gate")


@pytest.mark.parametrize("kind,flow", [("corridor", 1.3), ("door", 1.2), ("gate", 1.2),
                                        ("stair_up", 1), ("stair_down", 0.9)])
def test_edge_capacity(kind, flow):
    assert edge_capacity(1.5, kind) == pytest.approx(1.5 * flow)
    assert edge_capacity(5.1, kind) == pytest.approx(5.1 * flow)


def test_width_speed_and_type_errors():
    with pytest.raises(ValueError):
        edge_capacity(0, "gate")
    with pytest.raises(ValueError):
        edge_capacity(2, "stair")
    with pytest.raises(ValueError):
        speed_density(0, 0)
    with pytest.raises(TypeError):
        speed_density(1, True)
    with pytest.raises(TypeError):
        edge_capacity(False, "door")


@pytest.fixture
def sinks():
    path = Path(__file__).resolve().parents[1] / "data/processed/sinks.csv"
    with path.open(encoding="utf-8-sig", newline="") as source:
        return {r["type"]: initial_sink(r) for r in csv.DictReader(source)}


def advance(state, arrivals, dt):
    before = deepcopy(state)
    result = sink_absorb(state, arrivals, dt)
    assert state == before
    queued = result["next_sink"]["queue"]
    assert 0 <= len(queued) <= state["capacity"]
    assert result["absorbed_ids"] + queued + result["blocked_ids"] == state["queue"] + arrivals
    return result


@pytest.mark.parametrize("kind,size", [("metro", 1200), ("bus", 40)])
def test_batch_boundary_real_inputs(sinks, kind, size):
    state = sinks[kind]
    assert state["service_rate"] is None
    people = list(map(str, range(state["capacity"] + 1)))
    early = advance(state, people, 295)
    assert early["absorbed_ids"] == [] and early["blocked_ids"] == people[-1:]
    due = advance(early["next_sink"], [], 5)
    assert due["absorbed_ids"] == people[:size]
    assert due["next_sink"]["next_batch_s"] == 600
    assert advance(due["next_sink"], people[-1:], 5)["absorbed_ids"] == []
    two = advance(state, people, 600)
    assert two["absorbed_ids"] == people[:-1]
    assert two["next_sink"]["next_batch_s"] == 900


def test_continuous_credit_blocking_and_unused_slots(sinks):
    state = sinks["taxi"]
    assert state["batch_size"] is None and state["service_rate"] == 0.025
    first = advance(state, list("abcd"), 60)
    assert first["absorbed_ids"] == ["a"] and first["blocked_ids"] == ["d"]
    assert first["next_sink"]["service_credit"] == 0.5
    assert advance(first["next_sink"], ["d"], 60)["absorbed_ids"] == ["b", "c"]
    home = sinks["walk_home"]
    assert home["type"] == "home"
    assert advance(home, [], 5)["next_sink"]["service_credit"] == 0
    assert advance(dict(home, capacity=0), ["x"], 5)["blocked_ids"] == ["x"]
    assert advance(dict(home, service_rate=0), ["x"], 5)["next_sink"]["queue"] == ["x"]
    state = dict(sinks["lodging"], service_rate=0.1, queue=["a"])
    for _ in range(10):
        result = advance(state, [], 1)
        state = result["next_sink"]
    assert result["absorbed_ids"] == ["a"]


@pytest.mark.parametrize("changes", [{"batch_size": 0}, {"headway": -1}, {"next_batch_s": 0},
                                     {"service_rate": 4}, {"service_credit": 1}, {"headway": None}])
def test_reject_bad_batch(sinks, changes):
    with pytest.raises(ValueError):
        sink_absorb({**sinks["metro"], **changes}, [], 5)


def test_reject_bad_queue(sinks):
    state = dict(sinks["taxi"], queue=["x"])
    for changes, arrivals, dt in [({}, ["x"], 5), ({}, ["a", "a"], 5), ({}, [], 0),
                                  ({"capacity": 0}, [], 5), ({"headway": 60}, [], 5),
                                  ({"service_rate": -1}, [], 5), ({"service_credit": 1}, [], 5)]:
        with pytest.raises(ValueError):
            sink_absorb({**state, **changes}, arrivals, dt)


def test_do_not_treat_unknown_or_inapplicable_values_as_zero():
    row = dict(sink_id="X", type="bus", capacity="40", batch_size="40",
               headway="300", service_rate="0.13333333")
    for patch in [{"headway": ""}, {"batch_size": ""}, {"service_rate": "0.5"},
                  {"type": "walk_home", "batch_size": "0", "headway": "0"},
                  {"headway": "0"}, {"capacity": "-1"}]:
        with pytest.raises(ValueError):
            initial_sink({**row, **patch})
    with pytest.raises(KeyError):
        initial_sink({key: val for key, val in row.items() if key != "batch_size"})


def test_split_once_in_draw_order():
    zone = dict(zone_id="Z01", population=3, person_ids=["b", "a", "c"],
                draws={"a": 0.3, "b": 0, "c": 0.29})
    assert split_by_compliance(zone, 0)["noncompliant_ids"] == zone["person_ids"]
    assert split_by_compliance(zone, 1)["compliant_ids"] == zone["person_ids"]
    assert split_by_compliance(zone, 0.3) == {"compliant_ids": ["b", "c"], "noncompliant_ids": ["a"]}
    for changes in [{"population": 1}, {"draws": {}}, {"person_ids": ["a", "a", "b"]},
                    {"draws": {"a": 1, "b": 0, "c": 0.1}}]:
        with pytest.raises(ValueError):
            split_by_compliance({**zone, **changes}, 0.3)
    with pytest.raises(ValueError):
        split_by_compliance(zone, 1.1)
    empty = dict(zone_id="empty", population=0, person_ids=[], draws={})
    assert split_by_compliance(empty, 0.3) == {"compliant_ids": [], "noncompliant_ids": []}
