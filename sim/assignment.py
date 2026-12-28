"""G2-M3-01 暂定去向，IC-ASSIGN-01 校验与人员级方案解析。"""

from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import json
from random import Random
import re

from .config import SIGMA
from .demand import split_by_compliance
from .observations import routing_edges
from .router import _Network
from .validation import integer, number

WINDOW = 1800
FIELDS = {"zone_id", "gate_id", "route_id", "mode", "flow", "guide_point", "guide_count", "compliance"}


def default_paths(data, net):
    """先取区默认门。S1 用剩余最近可达门。按 M3 的容量筛选确定默认汇点。"""
    candidates = [k for k, s in data["sinks"].items()
                  if (s["service_rate"] or s["batch_size"] / s["headway"]) * WINDOW >= 1000]
    gates = {e["from"] for e in data["edges"].values() if e["type"] == "door" and not e["closed"]}
    paths = {}
    for z, zone in data["zones"].items():
        gate = zone["default_gate"]
        if gate not in gates:
            gate = min((d, g) for g in gates if (d := net.shortest(z, g)[0]) is not None)[1]
        inbound = net.shortest(z, gate)[0]
        choices = [(d, k) for k in candidates if (d := net.shortest(gate, k)[0]) is not None]
        if inbound is None or not choices:
            raise ValueError(f"{z} 默认路径不可达")
        duration, dest = min(choices)
        paths[z] = (dest, inbound + duration)
    return paths


def load_plan(path, data, group, config, net, defaults):
    """拒绝不兼容的方案，不改写 mode、分配流量或判定收敛。"""
    plan = json.loads(path.read_text("utf-8"))
    if (not re.fullmatch(r"ASG-S[0-3]-[0-9]{8}T[0-9]{6}-[0-9a-fA-F]{8}", plan["assign_id"])
            or not plan["assign_id"].startswith("ASG-" + data["name"] + "-")
            or datetime.fromisoformat(plan["created_at"]).tzinfo is None):
        raise ValueError("分配编号或时区无效")
    if (plan["contract_id"] != "IC-ASSIGN-01" or plan["format_version"] != "1.0"
            or plan["contract_version"] != "1.0" or plan["synthetic"] is not False
            or plan["scenario_id"] != data["name"] or plan["data_status"] != data["status"]):
        raise ValueError("V1 方案版本、证据状态或情景不匹配")
    if plan["config_hash"] != config.config_hash or plan["graph_hash"] != data["hashes"]["graph"]:
        raise ValueError(f"配置或图哈希冲突 {plan['graph_hash']} / {data['hashes']['graph']}")
    if plan["detour_limit"] != 1.2 or plan["c0"] != config.c0 or plan["clearance_time_s"] != WINDOW:
        raise ValueError("分配参数与 G2-M3-01 联调假设不符")
    records = plan["records"]
    canonical = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = sha256(canonical.encode()).hexdigest()
    audit = plan.get("audit", {})
    if audit.get("assign_hash", digest) != digest:
        raise ValueError("V15 assign_hash 不匹配")
    rounds = integer(audit.get("msa_rounds", 1), "msa_rounds", positive=True)
    converged = audit.get("converged", False)
    if rounds > 5 or type(converged) is not bool:
        raise ValueError("轮次或收敛标记无效")
    # G2 的 B3 只验证一次分配，不能根据上游声明认定 MSA 已收敛。
    if group == "B3" and (rounds != 1 or converged):
        raise ValueError("G2 B3 单轮验证要求 audit.msa_rounds=1 且 audit.converged=false")
    by_zone = defaultdict(list)
    gates, modes, points = Counter(), Counter(), set()
    mode_map = {s["type"]: k for k,s in data["sinks"].items()}
    limits = {r["from"]: r["capacity"] for r in data["edges"].values() if r["type"] == "door"}
    prev = None
    for rec in records:
        if rec.keys() != FIELDS:
            raise ValueError("assign 必须恰含八字段")
        z, gate, mode = key = rec["zone_id"], rec["gate_id"], rec["mode"]
        if z not in defaults or gate not in limits or mode not in mode_map:
            raise ValueError(f"V5 未知 OD {key}")
        if rec["route_id"] != f"R:{z}:{gate}:{mode}" or (prev is not None and key <= prev):
            raise ValueError(f"V4/V6 路径键、排序或唯一性错误 {key}")
        prev = key
        size = integer(rec["flow"], "flow", positive=True)
        count = integer(rec["guide_count"], "guide_count")
        point = rec["guide_point"]
        if count > size or (point is None and count) or (point is not None and point not in data["guides"]):
            raise ValueError(f"V8 引导信息错误 {key}")
        if point is not None:
            points.add(point)
        dest = mode_map[mode]
        default, limit = defaults[z]
        if group == "B2" and default != dest:
            raise ValueError(f"B2 不得更改方式，冲突 {key}，跨方式方案须按 B3 验证")
        left, start = net.shortest(z, gate)
        right, finish = net.shortest(gate, dest)
        if left is None or right is None or left + right > 1.2 * limit + 1e-9:
            raise ValueError(f"V10 不可达或超过绕行上限 {key}")
        gates[gate] += size
        modes[dest] += size
        by_zone[z].append((rec, dest, start + finish))
    if len(points) > 20 or sum(gates.values()) != integer(plan["total_flow"], "total_flow"):
        raise ValueError("V2/V13 流量或点位数错误")
    for gate, total in gates.items():
        if total > limits[gate] * WINDOW:
            raise ValueError(f"V11 门能力不足 {gate}")
    for key, total in modes.items():
        s = data["sinks"][key]
        rate = s["service_rate"] if s["service_rate"] is not None else s["batch_size"] / s["headway"]
        if total > rate * WINDOW + 1e-6:
            raise ValueError(f"V12 汇点能力不足 {key}")
    for z, zone in data["zones"].items():
        rows = [r for r, _, _ in by_zone[z]]
        if sum(r["flow"] for r in rows) != zone["population"]:
            raise ValueError(f"V3 人口不符 {z}")
        zone["covered_count"] = sum(r["guide_count"] for r in rows)
        c = config.c0 + (1-config.c0) * zone["covered_count"] / zone["population"]
        if any(number(r["compliance"], "compliance") > 1 or r["compliance"] != round(c, 6) for r in rows):
            raise ValueError(f"V9 服从概率冲突 {z}")
    data["assignment"] = dict(assign_hash=digest, assign_file=path.name,
                              iterations=rounds, converged=converged)
    return by_zone


def people(data, group, seed, config, assign):
    """人员在初始时刻分组一次。每人持有当前边之后的剩余路径。"""
    edges = data["edges"]
    net = _Network(routing_edges(edges, data["closed"], {})[0], {})
    mini = data["status"] == "synthetic"
    defaults = {} if mini else default_paths(data, net)
    if not mini:
        data["defaults"] = defaults
    plan = load_plan(assign, data, group, config, net, defaults) if assign else {}
    rng = Random(seed)
    people = {}
    for z, zone in sorted(data["zones"].items()):
        n = zone["population"]
        ids = [f"{z}.{i}" for i in range(n)]
        draws = {i: rng.random() for i in ids}
        c = (plan[z][0][0]["compliance"] if plan else
             config.c0 + (1 - config.c0) * zone["covered_count"] / n if n else config.c0)
        split = split_by_compliance(dict(zone_id=z, person_ids=ids, population=n, draws=draws), c)
        compliant = set(split["compliant_ids"])
        zone["compliant_count"] = len(compliant)
        if mini:
            path = tuple(zone["edge_ids"])
            dest = edges[path[-1]]["to"]
        else:
            dest = defaults[z][0]
            path = net.shortest(z, dest)[1]
        if not path:
            raise ValueError(f"{z} 无可行路径")
        slots = [(k, route) for r, k, route in plan.get(z, []) for _ in range(r["flow"])]
        rng.shuffle(slots)
        for i in ids:
            assigned = bool(slots) and i in compliant
            target, route = slots.pop() if slots else (dest, path)
            if not assigned:
                target, route = dest, path
            # 离散到 0.1 m/s，同速者共用累计行程表，个人 ID 与出队次序不合并。
            speed = max(0.1, round(rng.gauss(config.v0, SIGMA), 1))
            people[i] = (target, route, assigned, speed)
    order = list(people)
    rng.shuffle(order)
    return {k: people[k] for k in order}
