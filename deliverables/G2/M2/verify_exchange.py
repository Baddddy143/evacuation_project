"""M2 独立回读，使用 PR #15 的输入键核对 S0 联调阻抗。只读，不运行正式 MSA。"""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys

import networkx as nx
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[3]


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def readback(path, m3):
    rec = json.loads(path.read_bytes())
    Draft202012Validator(json.loads((ROOT / "results/run_record.schema.json").read_bytes())).validate(rec)
    check(rec["data_status"] == "unverified" and rec["group"] == "B3", "仅用于 B3 未核联调")
    file = path.parent / f"iter_{rec['iterations']}/realized_edge_times.json"
    data = json.loads(file.read_bytes())
    check(data["format_version"] == "1.0" and data["source"] == "simulation"
          and data["synthetic"] is False and data["duration_s"] == 7200, "版本、来源或时长冲突")
    for key in ("run_id", "assign_hash", "config_hash"):
        check(data[key] == rec[key], key)
    check(data["iteration"] == rec["iterations"] == 1, "非首轮")
    config = (ROOT / "config/config.yaml").read_bytes()
    graph = (ROOT / "data/processed/graph.json").read_bytes()
    check(sha256(config).hexdigest() == rec["config_hash"], "config_hash")
    inputs = m3 / "deliverables/G2/M3"
    plan = json.loads((inputs / "assign_S0.json").read_bytes())
    payload = json.dumps(plan["records"], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    check(sha256(payload.encode()).hexdigest() == rec["assign_hash"] == plan["audit"]["assign_hash"], "V15")
    edges = {e["edge_id"]: e for e in json.loads(graph)["edges"]}
    counts, sums = dict.fromkeys(edges, 0), dict.fromkeys(edges, 0.0)
    no_samples = 0
    windows = data["snapshots"]
    check([w["time_s"] for w in windows] == list(range(30, 7201, 30)), "窗口不完整")
    for w in windows:
        check(set(w) == {"time_s", "edges"} and type(w["time_s"]) is int, "窗口格式异常")
        check([r["edge_id"] for r in w["edges"]] == sorted(edges), "有向边键缺失、重复或乱序")
        for r in w["edges"]:
            k, n, avg, density = (r[x] for x in ("edge_id", "sample_count", "mean_travel_time_s", "density"))
            check(len(r) == 4 and type(n) is int and n >= 0, k)
            check(type(density) in (float, int) and 0 <= density <= 5.4, k)
            if n:
                check(type(avg) in (float, int) and isfinite(avg) and 0 < avg <= w["time_s"], k)
                counts[k] += n
                sums[k] += n * avg
            else:
                check(avg is None, k)
                no_samples += 1
    print("run", rec["run_id"], "assign_hash", rec["assign_hash"])
    print("edge file SHA-256", sha256(file.read_bytes()).hexdigest())
    print("windows", len(windows), "edges/window", len(edges), "null rows", no_samples,
          "completed traversals", sum(counts.values()))
    check(sum(counts.values()) > 0, "没有完成样本")
    net = nx.MultiDiGraph()
    v0 = json.loads(config)["walking_speed_m_s"]["v0"]
    for k, edge in edges.items():
        cost = sums[k]/counts[k] if counts[k] else edge["length"]/v0
        net.add_edge(edge["from"], edge["to"], key=k, weight=cost)
    print("whole-round free-flow fallbacks", sum(n == 0 for n in counts.values()))
    # 只加载经复核的 M3 工作树。M3 此版本没有原生的阻抗导入函数。
    sys.path.insert(0, str(m3 / "proto"))
    from g2_assign import load_input
    scenario, raw, _ = load_input(str(inputs / "inputs/assign_inputs_S0.json"),
                                  str(ROOT / "config/config.yaml"))
    check(raw["graph_hash"] == plan["graph_hash"] == sha256(graph).hexdigest(), "graph_hash")
    check(raw["config_hash"] == rec["config_hash"] and scenario["scenario_id"] == "S0", "批次混用")
    for key, expected in (("zone_gate_walk", 64), ("gate_sink_walk", 20)):
        costs = {pair: nx.shortest_path_length(net, *pair, weight="weight") for pair in scenario[key]}
        check(len(costs) == expected and all(x > 0 and isfinite(x) for x in costs.values()), key)
        print(key, len(costs), "keys readable, range_s", round(min(costs.values()), 3),
              round(max(costs.values()), 3))
    print("M2 readback PASS / UNVERIFIED / no official MSA")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True, type=Path)
    parser.add_argument("--m3-root", required=True, type=Path)
    args = parser.parse_args()
    readback(args.record, args.m3_root.resolve())
