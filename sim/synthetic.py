"""隔离的合成夹具校验，推进使用共同引擎。"""

from math import isfinite

GATES = ("G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2")
MODES = ("metro", "bus", "taxi", "lodging", "home")


def _index(rows, key):
    result = {row[key]: row for row in rows}
    if not result or len(result) != len(rows) or not all(
        isinstance(name, str) and name.strip() for name in result
    ):
        raise ValueError(f"{key} 必须非空且唯一")
    return result


def validate(graph):
    """检查夹具几何、门与预设路径。"""
    if graph.get("synthetic") is not True or graph.get("data_status", "synthetic") != "synthetic":
        raise ValueError("夹具只接收 synthetic=true 的合成图")
    population = graph["population"]
    if type(population) is not int or not 0 < population <= 10000:
        raise ValueError("合成人口必须为 1 至 10000 的整数")
    nodes = _index(graph["nodes"], "node_id")
    edges = _index(graph["edges"], "edge_id")
    sinks = _index(graph["sinks"], "sink_id")
    zones = _index(graph["zones"], "zone_id")
    gates = [key for key, node in nodes.items() if node.get("is_exit") is True]
    if not gates or not set(gates).issubset(GATES):
        raise ValueError("出口必须属于 N、S、G1、G2")
    for key, sink in sinks.items():
        if nodes[key]["type"] != "sink" or sink["type"] not in MODES:
            raise ValueError(f"汇点类型错误 {key}")

    for key, edge in edges.items():
        length, width = edge["length"], edge["width"]
        if not all(type(x) in (int, float) and isfinite(x) and x > 0 for x in (length, width)):
            raise ValueError(f"边长和净宽必须为正的有限数 {key}")
        if edge["from"] not in nodes or edge["to"] not in nodes:
            raise ValueError(f"边引用未知节点 {key}")

    entry = graph["entry_edge_id"]
    if edges[entry]["type"] != "corridor":
        raise ValueError("合成图入口必须是走廊")
    total = 0
    for zone in zones.values():
        count, covered = zone["population"], zone["covered_count"]
        if type(count) is not int or type(covered) is not int or not 0 <= covered <= count:
            raise ValueError("分区人口或覆盖人数错误")
        if total + count > population:
            raise ValueError("分区人口超过初始总数")
        path = tuple(zone["edge_ids"])
        if not path or path[0] != entry:
            raise ValueError("合成路径须从共同入口出发")
        node = edges[entry]["from"]
        exits = []
        for key in path:
            if edges[key]["from"] != node or node in sinks:
                raise ValueError(f"路径不连续或越过汇点 {key}")
            node = edges[key]["to"]
            if node in gates:
                exits.append(node)
        if len(exits) != 1 or node not in sinks:
            raise ValueError("每条合成路径须经过一扇门并终止于汇点")
        total += count
    if total != population:
        raise ValueError("分区人口合计与初始总数不符")
