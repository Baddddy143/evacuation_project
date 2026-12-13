"""核对 W2 接口及组别策略。测试不要求 G2 算法已经实现。"""

from inspect import signature
from pathlib import Path

import pytest

from sim.demand import split_by_compliance
from sim.engine import edge_capacity, speed_density
from sim.hazard import hazard_radius
from sim.metrics import compute_metrics
from sim.queue import sink_absorb
from sim.router import route
from sim.runner import resolve_strategy


@pytest.mark.parametrize(
    ("function", "parameters"),
    [
        (speed_density, ("v0", "rho")),
        (edge_capacity, ("width", "edge_type")),
        (sink_absorb, ("sink", "arrival", "dt")),
        (route, ("edge_times", "strategy")),
        (split_by_compliance, ("zone", "c_z")),
        (hazard_radius, ("t",)),
        (compute_metrics, ("state",)),
    ],
)
def test_kernel_signatures(function, parameters):
    assert tuple(signature(function).parameters) == parameters
    assert function.__doc__


@pytest.mark.parametrize("group", [f"E{i}" for i in range(1, 13)] + ["B1"])
def test_default_groups_cannot_change_strategy(group):
    assert resolve_strategy(group, None, None) == "default"
    for strategy in ("route", "route+mode"):
        with pytest.raises(ValueError):
            resolve_strategy(group, strategy, None)
    with pytest.raises(ValueError):
        resolve_strategy(group, "default", Path("unexpected.json"))


@pytest.mark.parametrize(
    ("group", "expected"),
    [("B2", "route"), ("B3", "route+mode"), ("B4", "route+mode")],
)
def test_assignment_groups_require_the_correct_strategy(group, expected):
    assign = Path(f"assign_{group}.json")
    assert resolve_strategy(group, None, assign) == expected
    assert resolve_strategy(group, expected, assign) == expected
    with pytest.raises(ValueError):
        resolve_strategy(group, "default", assign)
    with pytest.raises(ValueError):
        resolve_strategy(group, expected, None)
