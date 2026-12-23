"""单次运行的八项指标。字段及缺测规则见 docs/metrics_spec.md。"""

from collections.abc import Mapping
from typing import Any, TypedDict

from .engine import observe_density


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
    """按 W1 逐时刻提取在网人数、峰值密度和当步超限边数。"""
    for k, served in enumerate(state["absorbed_cumulative"]):
        occupancy = {key: e["occupancy"][k] for key, e in state["edges"].items()}
        observed = observe_density({
            key: occupancy[key] / (edge["length"] * edge["width"])
            for key, edge in state["edges"].items()
        })
        yield {
            "time_s": k * state["dt_s"],
            "absorbed": served,
            "in_network": sum(occupancy.values()),
            "queued": 0,  # G1 stub 到达即吸收，无独立汇点队列。
            "edge_occupancy": occupancy,
            "peak_density": max(observed["density"].values()),
            "density_clip_count": observed["density_clip_count"],
        }


def compute_metrics(state: Mapping[str, Any]) -> Metrics:
    """G1 stub 仅处理完整的合成观测。未达到的时间指标保留为 None。"""
    # TODO(G2): 接入正式队列、缺测处理和完整内核观测。
    n, dt = state["population"], state["dt_s"]
    steps = state["duration_s"] // dt
    edges = state["edges"]
    served = state["absorbed_cumulative"]
    if len(served) != steps + 1 or any(len(e["occupancy"]) != steps + 1 for e in edges.values()):
        raise ValueError("观测序列长度不符")
    if any(a > b for a, b in zip(served, served[1:])):
        raise ValueError("累计吸收人数回退")
    samples = list(step_observations(state))
    for row in samples:
        if row["absorbed"] + row["in_network"] + row["queued"] != n:
            raise ValueError("观测人数不守恒")

    def first_hit(target):
        return next((i * dt for i, count in enumerate(served) if count >= target), None)

    # 终点参与峰值和吸收统计，不再计入区间的人时和高危时长。
    person_seconds = {
        key: sum(edge["occupancy"][:-1]) * dt for key, edge in edges.items()
    }
    total = sum(person_seconds.values())
    ranking = sorted(
        (key for key, value in person_seconds.items() if value),
        key=lambda key: (-person_seconds[key], key),
    )
    shares = [
        Bottleneck(edge_id=key, travel_time_share=person_seconds[key] / total)
        for key in ranking[:3]
    ]

    counts = [state["served_by_gate"][gate] for gate in state["gate_ids"]]
    if sum(counts) != served[-1] or sum(state["served_by_mode"].values()) != served[-1]:
        raise ValueError("已吸收人数与出口或汇点统计不符")
    gini = None
    if served[-1] and len(counts) >= 2:
        difference = sum(abs(x - y) for x in counts for y in counts)
        gini = difference / (2 * len(counts) * served[-1])

    coverage = sum(z["covered_count"] for z in state["zones"].values()) / n
    c0 = state["c0"]
    return Metrics(
        T95_s=first_hit((95 * n + 99) // 100),
        T100_s=first_hit(n),
        peak_density=max(row["peak_density"] for row in samples),
        high_risk_duration_s=dt * sum(row["peak_density"] > 4 for row in samples[:-1]) if steps else None,
        bottleneck_top3=shares if steps else None,
        gate_gini=gini,
        guide_coverage=coverage,
        effective_compliance=c0 + (1 - c0) * coverage,
    )
