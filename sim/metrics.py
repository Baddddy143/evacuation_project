"""单次运行的八项指标。字段及缺测规则见 docs/metrics_spec.md。"""

from collections.abc import Mapping
from typing import Any, TypedDict

from .validation import integer, number


class Bottleneck(TypedDict):
    edge_id: str
    travel_time_share: float


class Metrics(TypedDict):
    T95_s: int | None
    T100_s: int | None
    peak_density: float | None
    high_risk_duration_s: int | None
    bottleneck_top3: list[Bottleneck] | None
    gate_gini: float | None
    guide_coverage: float | None
    effective_compliance: float | None


def step_observations(state):
    """Q1–Q6 使用引擎原始轨迹，禁止拿累计吸收人数补造队列。"""
    yield from state["samples"]


def compute_metrics(state: Mapping[str, Any]) -> Metrics:
    """以汇点完成服务为准。每个指标独立判断缺测，终点不贡献区间量。"""
    n = integer(state["population"], "population")
    dt = integer(state["dt_s"], "dt_s", positive=True)
    end = integer(state["duration_s"], "duration_s")
    if end % dt or end > 7200:
        raise ValueError("截止时间非法")
    steps = end // dt
    edges, served = state["edges"], state["absorbed_cumulative"]
    if len(served) != steps + 1:
        raise ValueError("吸收序列长度不符")
    previous = 0
    for a in served:
        if a is not None:
            if not previous <= integer(a, "absorbed") <= n:
                raise ValueError("累计吸收人数回退或超总数")
            previous = a

    def first_hit(target):
        if n:
            for i, a in enumerate(served):
                if a is None:
                    return None
                if a >= target:
                    return i * dt
        return None

    # 先按边汇总，空样本与观测为零分别处理。
    peaks = [0.0] * (steps + 1)
    missing = set()
    person_steps = {}
    for key, edge in edges.items():
        area = number(edge["length"], key, positive=True) * number(edge["width"], key, positive=True)
        seq = edge["occupancy"]
        if len(seq) != steps + 1:
            raise ValueError(f"{key} 占用序列长度不符")
        total = 0
        for i, count in enumerate(seq):
            if count is None:
                missing.add(i)
            elif type(count) is not int or not 0 <= count <= n:
                raise ValueError(f"{key} 占用人数非法")
            elif count:
                peaks[i] = max(peaks[i], count / area)
                if i < steps:
                    total += count
        if total:
            person_steps[key] = total
    peak = min(5.4, max(peaks)) if edges and not missing else None
    risk = shares = None
    if steps and edges and not any(i < steps for i in missing):
        risk = dt * sum(p > 4 for p in peaks[:-1])
        total = sum(person_steps.values())
        top = sorted(person_steps, key=lambda k: (-person_steps[k], k))[:3]
        shares = [Bottleneck(edge_id=k, travel_time_share=person_steps[k]/total) for k in top]
    gates = state["gate_ids"]
    counts = [state["served_by_gate"].get(k) for k in gates]
    for values in (counts, list(state["served_by_mode"].values())):
        if any(v is not None and (type(v) is not int or v < 0) for v in values):
            raise ValueError("吸收计数非法")
        if values and None not in values and served[-1] is not None and sum(values) != served[-1]:
            raise ValueError("已吸收人数与门或汇点不符")
    gini = None
    if served[-1] and len(counts) >= 2 and None not in counts:
        gini = sum(abs(x-y) for x in counts for y in counts) / (2*len(counts)*served[-1])
    pop = covered = 0
    has_coverage = True
    for zone in state["zones"].values():
        size = integer(zone["population"], "population")
        pop += size
        value = zone["covered_count"]
        if value is None:
            if size:
                has_coverage = False
        elif integer(value, "covered_count") > size:
            raise ValueError("覆盖人数超过分区人口")
        else:
            covered += value
    if pop != n:
        raise ValueError("分区人口不守恒")
    coverage = covered/n if n and has_coverage else None
    c0 = state["c0"]
    if c0 is not None and number(c0, "c0") > 1:
        raise ValueError("c0")
    compliance = None if c0 is None or coverage is None else c0 + (1-c0)*coverage
    return Metrics(T95_s=first_hit((95*n+99)//100), T100_s=first_hit(n),
                   peak_density=peak, high_risk_duration_s=risk, bottleneck_top3=shares,
                   gate_gini=gini, guide_coverage=coverage, effective_compliance=compliance)
