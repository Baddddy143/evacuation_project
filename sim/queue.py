"""汇点状态与一步吸收结果。"""

from typing import TypedDict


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
    # TODO(G2): 实现连续及批量服务，核对旧队列和新增人员的守恒。
    raise NotImplementedError("G1 stub: sink_absorb")
