"""把只读图、情景和 CSV 映射到内存。只对受控边改宽。"""

import csv
from decimal import Decimal
from hashlib import sha256
from io import StringIO
import json
from math import isclose
from pathlib import Path
import sys

from . import synthetic
from .config import DEFAULT_CONFIG
from .engine import edge_capacity
from .hazard import _distance
from .queue import initial_sink
from .validation import number

ROOT = DEFAULT_CONFIG.parents[1]
DATA = ROOT / "data/processed"
SCENARIOS = {"E1": "S0", "E2": "S0", "E3": "S1", "E4": "S1",
             "E5": "S2", "E6": "S2", "E9": "S3", "E10": "S3",
             "B1": "S0", "B2": "S0", "B3": "S0"}


def read_graph(path):
    if path is None:
        raise ValueError("须指定 --graph")
    raw = path.read_bytes()
    graph = json.loads(raw)
    if not isinstance(graph, dict):
        raise ValueError("图应为 JSON 对象")
    if graph.get("synthetic") is True:
        synthetic.validate(graph)
        return graph
    if (graph.get("synthetic", False) is not False or
            graph.get("data_status", "unverified") not in ("verified", "unverified") or
            graph.get("freeze_status") != "FROZEN" or not graph.get("config_sha256")):
        raise ValueError("输入须为带配置指纹的冻结图或明确标记的合成图")
    graph["_hash"] = sha256(raw).hexdigest()
    return graph


def scenario_copy(graph, name, cfg):
    # M1 脚本使用同目录绝对导入。调用原有的圈层、删边和事故参数校验。
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        from load_scenario import apply_scenario
    finally:
        sys.path.pop(0)
    raw = (ROOT / "config/scenarios" / (name + ".yaml")).read_bytes()
    scenario = json.loads(raw)
    if scenario["scenario_id"] != name:
        raise ValueError("情景编号与文件不符")
    params = {k: Decimal(str(v)) for k, v in cfg["incident"].items()}
    scenario_graph, summary = apply_scenario(graph, scenario, 1000, params)
    return scenario_graph, summary["removed_edge_ids"], sha256(raw).hexdigest()


def table(name, field, hashes):
    raw = (DATA / name).read_bytes()
    hashes[name] = sha256(raw).hexdigest()
    rows = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
    return synthetic._index(rows, field)


def prepare(graph, group, config):
    if group not in SCENARIOS:
        raise ValueError(f"{group} 尚缺正式引导或事故后方案，不能作为 G2 基线运行")
    mini = graph.get("synthetic") is True
    name = SCENARIOS[group]
    cfg = json.loads(DEFAULT_CONFIG.read_bytes())
    variant = "pre_2024" if group in ("E1", "E3", "E5", "E9") else "post_2024"
    width = cfg["stand_passage_width_m"]["variants"][variant]
    if mini:
        synthetic.validate(graph)
        if name != "S0" or group.startswith("B") and group != "B1":
            raise ValueError("合成夹具仅支持 E1/E2/B1")
        closed = set()
        scenario = graph
        hashes = {"mini": sha256(json.dumps(graph, sort_keys=True).encode()).hexdigest()}
        zones = synthetic._index(graph["zones"], "zone_id")
        sinks = {}
        for r in graph["sinks"]:
            # 夹具使用独立、显式的合成服务参数，不猜测真实班次。
            sinks[r["sink_id"]] = initial_sink({k: "" if v is None else str(v) for k, v in r.items()})
        status = "synthetic"
        guides = {}
    else:
        if (config.config_hash != graph["config_sha256"]
                or config.config_hash != sha256(DEFAULT_CONFIG.read_bytes()).hexdigest()
                or config.config_hash != DEFAULT_CONFIG.with_suffix(".sha256").read_text().split()[0]):
            raise ValueError("config_hash 与冻结图或 config.sha256 不符")
        scenario, removed, scenario_hash = scenario_copy(graph, name, cfg)
        hashes = {"graph": graph["_hash"], "scenario": scenario_hash}
        closed = set(removed)
        zrows = table("zones.csv", "zone_id", hashes)
        srows = table("sinks.csv", "sink_id", hashes)
        guides = table("guide_points.csv", "point_id", hashes)
        sinks = {k: initial_sink(v) for k, v in srows.items()}
        if len(sinks) != 5 or {s["type"] for s in sinks.values()} != set(synthetic.MODES):
            raise ValueError("五类汇点须一一映射")
        nodes = synthetic._index(graph["nodes"], "node_id")
        if (len(nodes) != 154 or len(graph["edges"]) != 335 or len(zrows) != 16
                or {k for k,v in nodes.items() if v["is_exit"]} != set(synthetic.GATES)):
            raise ValueError("冻结图规模或门集合不符")
        for row in (*nodes.values(), *graph["edges"], *zrows.values(), *srows.values()):
            if not row["evidence_ref"] or row["status"] not in ("UNVERIFIED", "VERIFIED", "DERIVED"):
                raise ValueError("缺证据或数据状态非法")
            if row["status"] == "UNVERIFIED" and not all(row.get(k) for k in
                    ("assumed_value", "sensitivity_range", "verification_plan")):
                raise ValueError("缺少未核证据")
        for k, n in nodes.items():
            if n.get("capacity") is not None:
                raise ValueError(f"{k} 存在本版冻结图以外的节点限容")
        if any(nodes[k]["type"] != "sink" for k in sinks):
            raise ValueError("汇点键不符")
        zones = {}
        for k, row in zrows.items():
            gate, pop = row["default_gate"], int(row["pop"])
            if (nodes[k]["type"] != "zone" or gate != nodes[k]["default_gate"]
                    or gate not in synthetic.GATES or pop <= 0 or pop != int(row["seats"])):
                raise ValueError(f"{k} 分区或默认门不符")
            covered = group in ("E9", "E10") and any(
                _distance(nodes[k]["coordinates"], [[float(g["x"]), float(g["y"])]] * 2)
                <= cfg["guidance"]["coverage_radius_m"] for g in guides.values())
            zones[k] = dict(zone_id=k, population=pop, default_gate=gate, covered_count=pop if covered else 0)
        if sum(z["population"] for z in zones.values()) != cfg["audience"]:
            raise ValueError("人口不守恒")
        # 接受 verified 供数，但 G2-M3-01 是未实测的需求假设，整轮必须降级。
        status = "unverified"
    edges = {}
    segments = {}
    controlled = []
    for k, r in synthetic._index(graph["edges"], "edge_id").items():
        number(r["length"], k, positive=True)
        number(r["width"], k, positive=True)
        if not mini:
            if (r["direction"] != "forward" or r["from"] == r["to"]
                    or type(r.get("width_controlled", False)) is not bool
                    or r["type"] not in cfg["flow_per_m_s"]
                    or r["coordinates"][0] != nodes[r["from"]]["coordinates"]
                    or r["coordinates"][-1] != nodes[r["to"]]["coordinates"]):
                raise ValueError(f"{k} 方向或端点不符")
            if not isclose(edge_capacity(r["width"], r["type"]), number(r["capacity"], k),
                           abs_tol=1e-6, rel_tol=0):
                raise ValueError(f"{k} 容量与原图净宽不符")
        switch = k == graph["entry_edge_id"] if mini else r.get("width_controlled", False)
        w = (r["width"] if mini and group == "E1" else width) if switch else r["width"]
        segment = k if mini else r["segment_id"]
        if switch:
            controlled.append(segment)
        endpoints = (r["from"], r["to"])
        if segment in segments and segments[segment] != (endpoints[::-1], w, switch):
            raise ValueError(f"{segment} 反向物理段不一致")
        segments[segment] = (endpoints, w, switch)
        cap = w * config.corridor_flow if mini and r["type"] == "corridor" else edge_capacity(w, r["type"])
        edges[k] = {**r, "width": w, "segment_id": segment, "capacity": cap, "closed": k in closed}
    if not mini and (len(controlled), len(set(controlled))) != (32, 16):
        raise ValueError("宽度对照要求 32 条有向边、16 个物理段")
    return dict(edges=edges, zones=zones, sinks=sinks, scenario=scenario, name=name, closed=closed,
                guides=guides, status=status, hashes=hashes, width=width, controlled=len(controlled))
