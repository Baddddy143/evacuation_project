"""共用合成图校验。仅 G1 使用下方的固定路径、到达即吸收模型。"""

from collections import Counter
from math import ceil, isfinite
from random import Random

from .config import RunConfig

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
    routes = []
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
        routes.append((count, path, exits[0], sinks[node]["type"]))
    if total != population:
        raise ValueError("分区人口合计与初始总数不符")
    return edges, zones, gates, routes


def simulate(graph: dict, seed: int, duration: int, config: RunConfig) -> dict:
    """沿用 G1 共同入口放行规则，轨迹不合成逐汇点队列或换路观测。"""
    edges, zones, gates, routes = validate(graph)
    dt = config.dt_s
    entry = graph["entry_edge_id"]
    travel_steps = {key: ceil(edge["length"] / (config.v0 * dt)) for key, edge in edges.items()}
    observed = {
        key: {"length": edge["length"], "width": edge["width"], "occupancy": []}
        for key, edge in edges.items()
    }
    people = [(path, gate, mode) for count, path, gate, mode in routes for _ in range(count)]

    # 仅在共同通道出口限流。第 i 人须等到累计通行名额达到 i。
    Random(seed).shuffle(people)
    quota = edges[entry]["width"] * config.corridor_flow * dt
    active = [
        (travel_steps[entry] + ceil(i / quota) - 1, path, gate, mode)
        for i, (path, gate, mode) in enumerate(people, start=1)
    ]
    by_gate = dict.fromkeys(GATES, 0)
    by_mode = dict.fromkeys(MODES, 0)
    absorbed = []
    samples = []
    for step in range(duration // dt + 1):
        remaining = []
        counts = Counter()
        for due, path, gate, mode in active:
            if step == due:
                path = path[1:]
                if not path:
                    by_gate[gate] += 1
                    by_mode[mode] += 1
                    continue
                due = step + travel_steps[path[0]]
            remaining.append((due, path, gate, mode))
            counts[path[0]] += 1
        active = remaining
        for key, edge in observed.items():
            edge["occupancy"].append(counts[key])
        absorbed.append(sum(by_gate.values()))

        occupancy = {key: counts[key] for key in edges}
        density = [occupancy[k] / (e["length"] * e["width"]) for k, e in edges.items()]
        in_network = sum(occupancy.values())
        if in_network + absorbed[-1] != graph["population"]:
            raise ValueError("观测人数不守恒")
        samples.append({
            "time_s": step * dt, "absorbed": absorbed[-1], "in_network": in_network,
            "queued": 0, "edge_occupancy": occupancy, "peak_density": min(5.4, max(density)),
            "density_clip_count": sum(rho > 5.4 for rho in density),
        })

    return {
        "population": graph["population"], "dt_s": dt, "duration_s": duration,
        "zones": zones, "c0": config.c0, "edges": observed, "samples": samples,
        "absorbed_cumulative": absorbed, "gate_ids": gates,
        "served_by_gate": by_gate, "served_by_mode": by_mode,
    }
