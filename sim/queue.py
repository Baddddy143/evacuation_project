"""汇点状态与一步吸收结果。"""

from decimal import Decimal
from math import isclose
from typing import TypedDict

from .validation import identifier, identifiers, integer, number

SINK_TYPES = {"metro", "bus", "taxi", "lodging", "home"}


class SinkState(TypedDict):
    sink_id: str
    type: str
    time_s: int
    queue: list[str]
    capacity: int
    service_rate: float | None
    service_credit: float
    batch_size: int | None
    headway: int | None
    next_batch_s: int | None


class Absorption(TypedDict):
    absorbed_ids: list[str]
    blocked_ids: list[str]
    next_sink: SinkState


def sink_absorb(sink: SinkState, arrival: list[str], dt: int) -> Absorption:
    """按到达顺序推进 dt 秒，返回本步已吸收者、受阻者和新状态。

    纯函数。受阻者仍在网络内。重复 ID 或服务参数冲突应抛出 ValueError。
    """
    identifier(sink["sink_id"])
    kind = sink["type"]
    if kind not in SINK_TYPES:
        raise ValueError("汇点类型")
    t = integer(sink["time_s"], "time_s")
    end = t + integer(dt, "dt", positive=True)
    capacity = integer(sink["capacity"], "capacity")
    queue = sink["queue"]
    if identifiers(queue) & identifiers(arrival) or len(queue) > capacity:
        raise ValueError("旧队列超容量或 ID 重复")
    free = capacity - len(queue)
    waiting = queue + arrival[:free]
    updated = {**sink, "time_s": end}
    credit = number(sink["service_credit"], "service_credit")
    rate = sink["service_rate"]
    batch, interval, due = sink["batch_size"], sink["headway"], sink["next_batch_s"]
    if kind in ("metro", "bus"):
        if rate is not None or credit or None in (batch, interval, due):
            raise ValueError("批次参数缺失或重复计算连续服务")
        integer(batch, "batch_size", positive=True)
        integer(interval, "headway", positive=True)
        if integer(due, "next_batch_s") <= t:
            raise ValueError("下一班必须晚于当前时刻")
        count = max(0, (end - due) // interval + 1)
        slots = count * batch
        updated["next_batch_s"] = due + count * interval
    else:
        if rate is None or credit >= 1 or any(v is not None for v in (batch, interval, due)):
            raise ValueError("连续服务参数冲突")
        number(rate, "service_rate")
        # 如 0.025 人/s × 5 s。只结转小数，空闲时的整数名额作废。
        total = Decimal(str(credit)) + Decimal(str(rate)) * dt
        slots = int(total)
        updated["service_credit"] = float(total - slots)
    updated["queue"] = waiting[slots:]
    return {"absorbed_ids": waiting[:slots], "blocked_ids": arrival[free:], "next_sink": updated}


def initial_sink(row: dict[str, str]) -> SinkState:
    """按 IC-GRAPH-01 从 sinks.csv 建立零时刻队列。首班取一个完整班距。"""
    key = identifier(row["sink_id"])
    kind = "home" if row["type"] == "walk_home" else row["type"]
    capacity = integer(int(row["capacity"]), "capacity")
    rate = number(float(row["service_rate"]), "service_rate")
    size, gap = row["batch_size"], row["headway"]
    batch = interval = None
    if kind not in SINK_TYPES:
        raise ValueError(f"{key} 汇点类型")
    if kind in ("metro", "bus", "taxi"):
        seats = number(float(size), "batch_size", positive=True)
        seconds = number(float(gap), "headway", positive=True)
        if not isclose(seats / seconds, rate, abs_tol=1e-8):
            raise ValueError(f"{key} 等效服务率与基线班次不符")
        if kind != "taxi":
            if not seats.is_integer() or not seconds.is_integer():
                raise ValueError(f"{key} 人数和班距须为整数")
            batch, interval, rate = int(seats), int(seconds), None
    elif size or gap:
        raise ValueError(f"{key} 连续服务不应有批次")
    return SinkState(sink_id=key, type=kind, time_s=0, queue=[], capacity=capacity,
                     service_rate=rate, service_credit=0.0, batch_size=batch,
                     headway=interval, next_batch_s=interval)
