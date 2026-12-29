"""30 秒阻抗窗口。样本只记已完成通行，估算只进入路由输入。"""

from math import fsum

from .config import DT_S, V0
from .engine import observe_density
from .validation import integer, number


def snapshot(end_s, edges, raw_steps, completions, *, dt=DT_S):
    """raw_steps 按步首秒数、边 ID 给出原密度。完成事件为 (边, 进, 出, 人次)。

    返回交换快照和独立的 Q3 逐步截断计数。跨窗事件按完成时刻归属。
    """
    integer(end_s, "end_s", positive=True)
    start = end_s - 30
    if end_s % 30 or set(raw_steps) != set(range(start, end_s, dt)):
        raise ValueError("需要完整的 30 秒窗口和全部步首观测")
    steps = {}
    for t, raw in raw_steps.items():
        if raw.keys() != edges.keys():
            raise ValueError(f"{t} s 密度观测的边集不符")
        steps[t] = observe_density(raw)
    totals = dict.fromkeys(edges, 0)
    counts = dict.fromkeys(edges, 0)
    for key, enter, leave, count in completions:
        if number(enter, "enter") >= number(leave, "leave"):
            raise ValueError(f"{key} 完成时间无效")
        integer(count, "count", positive=True)
        if start < leave <= end_s:
            totals[key] += (leave - enter) * count
            counts[key] += count
    rows = []
    for key in sorted(edges):
        n = counts[key]
        rows.append({
            "edge_id": key,
            "mean_travel_time_s": totals[key] / n if n else None,
            "density": fsum(step["density"][key] / len(steps) for step in steps.values()),
            "sample_count": n,
        })
    return {"time_s": end_s, "edges": rows}, {t: s["density_clip_count"] for t, s in steps.items()}


def routing_edges(edges, closed, latest, window=None):
    """取当前窗口观测、上一有效观测或自由流秒数。封边优先，不回写快照。"""
    history = latest.copy()
    if window is not None:
        rows = window["edges"]
        if len(rows) != len(edges) or {row["edge_id"] for row in rows} != edges.keys():
            raise ValueError("阻抗快照边集合不符")
        for row in rows:
            key, mean = row["edge_id"], row["mean_travel_time_s"]
            if integer(row["sample_count"], "sample_count"):
                history[key] = number(mean, key, positive=True)
            elif mean is not None:
                raise ValueError(f"{key} 零样本必须使用 null")
    network = {}
    for key, edge in edges.items():
        blocked = key in closed or edge.get("closed", False)
        cost = history.get(key)
        if not blocked and cost is None:
            cost = number(edge["length"], key, positive=True) / V0
        network[key] = {"from": edge["from"], "to": edge["to"], "closed": blocked,
                        "travel_time_s": None if blocked else cost}
    return network, history
