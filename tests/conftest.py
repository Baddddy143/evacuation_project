"""用同一组小图回归用例分别检查 G1、G2，避免两代入口交叉调用。"""

from types import ModuleType
from typing import NamedTuple

import pytest

from scripts import qa_group, qa_group_g2, run_sim, run_sim_g2
from sim import runner, runner_g2


class SimCLI(NamedTuple):
    run: ModuleType
    qa: ModuleType
    engine: ModuleType
    expected_summary: dict[str, int]


@pytest.fixture(params=[
    pytest.param(SimCLI(run_sim, qa_group, runner,
                        {"pass": 5, "fail": 0, "not_implemented": 2}), id="G1"),
    pytest.param(SimCLI(run_sim_g2, qa_group_g2, runner_g2,
                        {"pass": 7, "fail": 0, "not_implemented": 0}), id="G2"),
])
def sim_cli(request):
    return request.param
