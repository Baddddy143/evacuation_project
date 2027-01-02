"""M2 独立回读，使用 PR #15 的输入键核对 S0 联调阻抗。只读，不运行正式 MSA。"""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys

import networkx as nx
from jsonschema import Draft202012Validator, ValidationError

if __package__:
    from .b3_compat import check_assignment, check_identity, check_inputs, check_manifest
else:
    from b3_compat import check_assignment, check_identity, check_inputs, check_manifest

ROOT = Path(__file__).resolve().parents[3]


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def edge_costs(windows, edges, v0, duration_s):
    """S0 单轮人次加权。回退只适用于整轮无样本的开放边。"""
    counts, sums = dict.fromkeys(edges, 0), dict.fromkeys(edges, 0.0)
    no_samples = 0
    keys = sorted(edges)
    check(isinstance(windows, list) and len(windows) == duration_s // 30, "窗口不完整")
    for end, w in enumerate(windows, 1):
        check(set(w) == {"time_s", "edges"} and type(w["time_s"]) is int, "窗口格式异常")
        check(w["time_s"] == end * 30, "窗口时刻错位")
        check(isinstance(w["edges"], list) and [r["edge_id"] for r in w["edges"]] == keys, "有向边键缺失、重复或乱序")
        for r in w["edges"]:
            k, n, avg, density = (r[x] for x in ("edge_id", "sample_count", "mean_travel_time_s", "density"))
            check(len(r) == 4 and type(n) is int and n >= 0, k)
            check(type(density) in (float, int) and 0 <= density <= 5.4, k)
            if n:
                check(type(avg) in (float, int) and 0 < avg <= w["time_s"], k)
                counts[k] += n
                sums[k] += n * avg
            else:
                check(avg is None, k)
                no_samples += 1
    check(sum(counts.values()) > 0, "没有完成样本")
    costs = {k: sums[k] / counts[k] if counts[k] else edge["length"] / v0
             for k, edge in edges.items()}
    return costs, counts, no_samples


def readback(path, m3, *, assign=None, cost_input=None, manifest=None):
    check((assign is None) == (cost_input is None), "--assign 与 --input 必须成对提供")
    check(manifest is None or assign is not None, "--manifest 需要显式提供 --assign 和 --input")
    rec = json.loads(path.read_bytes())
    Draft202012Validator(json.loads((ROOT / "results/run_record.schema.json").read_bytes())).validate(rec)
    file = path.parent / "iter_1/realized_edge_times.json"
    data = json.loads(file.read_bytes())
    check_identity(rec, data)
    config = (ROOT / "config/config.yaml").read_bytes()
    graph = (ROOT / "data/processed/graph.json").read_bytes()
    inputs = m3 / "deliverables/G2/M3"
    assign = assign or inputs / "assign_S0.json"
    cost_input = cost_input or inputs / "inputs/assign_inputs_S0.json"
    plan_bytes, cost_bytes = assign.read_bytes(), cost_input.read_bytes()
    if manifest is not None:
        check_manifest(manifest, assign, plan_bytes, cost_input, cost_bytes)
    plan, raw_input = json.loads(plan_bytes), json.loads(cost_bytes)
    check_assignment(rec, assign, check_inputs(plan, raw_input, rec))
    edges = {e["edge_id"]: e for e in json.loads(graph)["edges"]}
    windows = data["snapshots"]
    v0 = json.loads(config)["walking_speed_m_s"]["v0"]
    weights, counts, no_samples = edge_costs(windows, edges, v0, data["duration_s"])
    print("run", rec["run_id"], "assign_hash", rec["assign_hash"])
    print("edge file SHA-256", sha256(file.read_bytes()).hexdigest())
    print("windows", len(windows), "edges/window", len(edges), "null rows", no_samples,
          "completed traversals", sum(counts.values()))
    net = nx.MultiDiGraph()
    for k, edge in edges.items():
        net.add_edge(edge["from"], edge["to"], key=k, weight=weights[k])
    print("whole-round free-flow fallbacks", sum(n == 0 for n in counts.values()))
    # 只加载经复核的 M3 工作树。M3 此版本没有原生的阻抗导入函数。
    sys.path.insert(0, str(m3 / "proto"))
    from g2_assign import load_input
    scenario, raw, _ = load_input(str(cost_input), str(ROOT / "config/config.yaml"))
    check(raw == raw_input and cost_input.read_bytes() == cost_bytes and assign.read_bytes() == plan_bytes,
          "回读期间输入发生变化")
    for key, expected, start, end in (("zone_gate_walk", 64, "zone_id", "gate_id"),
                                      ("gate_sink_walk", 20, "gate_id", "sink_id")):
        declared = {(r[start], r[end]): float(r["walk_time_s"]) for r in raw_input[key + "times"]}
        check(scenario[key] == declared, f"{key} 加载的成本与本次输入不符")
        costs = {pair: nx.shortest_path_length(net, *pair, weight="weight") for pair in scenario[key]}
        check(len(costs) == expected and all(x > 0 and isfinite(x) for x in costs.values()), key)
        print(key, len(costs), "keys readable, range_s", round(min(costs.values()), 3),
              round(max(costs.values()), 3))
    print("M2 readback PASS / UNVERIFIED / no official MSA")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True, type=Path)
    parser.add_argument("--m3-root", required=True, type=Path)
    parser.add_argument("--assign", type=Path, help="本次方案原件，与 --input 同时提供")
    parser.add_argument("--input", type=Path, help="本次对应的 M3 分配输入表")
    parser.add_argument("--manifest", type=Path, help="用独立验证的 inputs.sha256 核对两个文件原件")
    args = parser.parse_args()
    try:
        readback(args.record, args.m3_root.resolve(), assign=args.assign, cost_input=args.input,
                 manifest=args.manifest)
    except ValidationError as exc:
        parser.error(f"记录不符合 Schema {exc.json_path} {exc.message}")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        parser.error(str(exc))
