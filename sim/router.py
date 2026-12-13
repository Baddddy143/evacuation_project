"""路径决策接口。输入含有向图、去向、阻抗和本人的分配信息。"""

from collections.abc import Mapping
from typing import Literal, TypedDict


class RouteResult(TypedDict):
    status: Literal["ok", "unreachable", "replan_required"]
    sink_id: str
    edge_ids: list[str]
    walk_time_s: float | None


def route(edge_times: Mapping[str, object], strategy: str) -> RouteResult:
    """返回路径与步行秒数。目标不可达时保留汇点 ID，耗时为 None。

    纯函数。组别与策略冲突或可用边耗时无效时应抛出 ValueError。
    """
    # TODO(G2): 接入每 30 秒的路径决策与封边后重新分配。
    raise NotImplementedError("G1 stub: route")
