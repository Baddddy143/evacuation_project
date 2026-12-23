"""路径决策接口。输入含有向图、去向、阻抗和本人的分配信息。"""

from collections.abc import Mapping
from heapq import heappop, heappush
from typing import Literal, TypedDict

from .config import GROUP_STRATEGIES
from .queue import SINK_TYPES
from .validation import identifier, integer, number


class RouteResult(TypedDict):
    status: Literal["ok", "unreachable", "replan_required"]
    sink_id: str
    edge_ids: list[str]
    walk_time_s: float | None


def route(edge_times: Mapping[str, object], strategy: str) -> RouteResult:
    """返回路径与步行秒数。目标不可达时保留汇点 ID，耗时为 None。

    纯函数。组别与策略冲突或可用边耗时无效时应抛出 ValueError。
    """
    return _Network(edge_times["edges"], edge_times["sinks"]).decide(edge_times, strategy)


class _Network:
    """同一决策时刻共用有向邻接表，缓存重复的起终点查询。"""

    def __init__(self, edges, sinks):
        self.edges, self.sinks = edges, sinks
        self.adj = {}
        self.cache = {}
        for key, edge in edges.items():
            identifier(key)
            u, v = identifier(edge["from"]), identifier(edge["to"])
            closed, cost = edge["closed"], edge["travel_time_s"]
            if type(closed) is not bool:
                raise TypeError("closed")
            self.adj.setdefault(u, [])
            self.adj.setdefault(v, [])
            if not closed:
                self.adj[u].append((key, v, number(cost, key, positive=True)))
        for key, sink in sinks.items():
            identifier(key)
            if sink["type"] not in SINK_TYPES:
                raise ValueError("汇点类型")
            self.adj.setdefault(identifier(sink["node_id"]), [])

    def shortest(self, origin, target):
        # 同成本以整条边 ID 序列排序，包括平行边。
        heap = [(0.0, (), origin)]
        visited = set()
        while heap:
            cost, path, u = heappop(heap)
            if u in visited:
                continue
            if u == target:
                return cost, path
            visited.add(u)
            for key, v, dt in self.adj[u]:
                if v not in visited:
                    heappush(heap, (cost + dt, path + (key,), v))
        return None, ()

    def decide(self, request, strategy):
        group = request["group"]
        if group not in GROUP_STRATEGIES or strategy != GROUP_STRATEGIES[group]:
            raise ValueError(f"{group} 策略不匹配")
        origin = identifier(request["origin_id"])
        if origin not in self.adj:
            raise KeyError(origin)
        default = identifier(request["default_sink_id"])
        sink = self.sinks[default]
        compliant, plan = request["compliant"], request["assignment"]
        if type(compliant) is not bool:
            raise TypeError("compliant")
        if strategy == "default" and plan is not None:
            raise ValueError("default 不接受分配")
        if not compliant or strategy == "default":
            pair = (origin, sink["node_id"])
            if pair not in self.cache:
                self.cache[pair] = self.shortest(*pair)
            cost, path = self.cache[pair]
            return RouteResult(status="unreachable" if cost is None else "ok",
                               sink_id=default, edge_ids=list(path), walk_time_s=cost)

        if plan is None:
            raise ValueError("服从者缺少分配")
        key = identifier(plan["sink_id"])
        target = self.sinks[key]
        if strategy == "route" and target["type"] != sink["type"]:
            raise ValueError("B2 不可改变方式")
        ids = plan["edge_ids"]
        if not isinstance(ids, list):
            raise TypeError("edge_ids")
        node, cost, blocked = origin, 0.0, False
        for edge_id in ids:
            edge = self.edges[identifier(edge_id)]
            if edge["from"] != node:
                raise ValueError("分配路径断裂或方向相反")
            node = edge["to"]
            if edge["closed"]:
                blocked = True
            else:
                cost += edge["travel_time_s"]
        if node != target["node_id"]:
            raise ValueError("分配路径未抵达目标")
        if blocked:
            return RouteResult(status="replan_required", sink_id=key, edge_ids=[], walk_time_s=None)
        return RouteResult(status="ok", sink_id=key, edge_ids=ids.copy(), walk_time_s=cost)


def refresh_routes(time_s, edges, sinks, people, strategy, remaining, *, incident=False):
    """出发及每 30 s 重算。突发封边立即响应，不冒充一个完整的 Q6 窗口。

    people 按人员 ID 索引当前决策请求，沿用初始服从标志。remaining 为该位置
    尚未走完的旧边序列，调用方只传仍有决策资格的人员，排除正常走完的前缀。
    """
    integer(time_s, "time_s")
    if time_s % 30 and not incident:
        return None
    network = _Network(edges, sinks)
    decisions = {person: network.decide(req, strategy) for person, req in people.items()}
    result = {"time_s": time_s, "decisions": decisions}
    if time_s and time_s % 30 == 0:
        eligible = decisions.keys() & remaining.keys()
        # 暂时无路和请求重规划都没有选定新路。
        changed = sum(decisions[p]["status"] == "ok" and decisions[p]["edge_ids"] != remaining[p]
                      for p in eligible)
        result["reroute"] = {"eligible": len(eligible), "changed": changed}
    return result
