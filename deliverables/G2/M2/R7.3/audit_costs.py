"""M2 对首包 S0/B3 的只读成本复核。生成诊断表，不生成分配输入或求解方案。"""

import argparse
import csv
from hashlib import sha256
import json
from math import fsum, isclose
from pathlib import Path
import sys
from zipfile import ZipFile

import networkx as nx

M2 = Path(__file__).resolve().parents[1]
ROOT = M2.parents[2]
sys.path.insert(0, str(ROOT))
from deliverables.G2.M2.b3_compat import check_assignment, check_identity, check_inputs, require
from deliverables.G2.M2.verify_exchange import edge_costs
from sim.config import DEFAULT_CONFIG, load_config
from sim.inputs import DATA, prepare, read_graph
from sim.router import _Network

RUN = "S0_B3_s1_t7200_e311677153bc-dry"
PINNED = {
    "B3-UNVERIFIED.zip": "5302c00a696b053f06e33eec74be1ffad45833ba76a1dce34e20eb86340cc049",
    "assign_S0.json": "c1eb1b4c1fa6dca37f47d908e0228fbfc347aab7c150d9b9a10826ca53b8e28f",
    "assign_inputs_S0.json": "34196b23db5681f02869948aeb0a0a67e2b39129b0019da6491d8672ffa8bb94",
}


def routes(edges, weights):
    """与仿真使用同一个有向图和并列路径规则，再用独立的最短路实现核对秒数。"""
    graph = nx.MultiDiGraph()
    for key, edge in edges.items():
        if not edge["closed"]:
            graph.add_edge(edge["from"], edge["to"], key=key, weight=weights[key])
    net = _Network({k: dict(e, travel_time_s=weights[k]) for k, e in edges.items()}, {})

    def shortest(start, end):
        cost, path = net.shortest(start, end)
        require(cost is not None and path, f"{start} → {end} 不可达，停止本次 S0 复核")
        expected = nx.shortest_path_length(graph, start, end, weight="weight")
        require(isclose(expected, cost, rel_tol=1e-12), f"{start} → {end} 最短耗时不一致")
        return cost, path

    return shortest


def audit(edges, windows, inputs, v0, duration):
    weights, counts, _ = edge_costs(windows, edges, v0, duration)
    free = {k: e["length"] / v0 for k, e in edges.items()}
    baseline, observed = routes(edges, free), routes(edges, weights)
    detail = []
    for k in sorted(edges):
        e = edges[k]
        require(not e["closed"], f"S0 出现封闭边 {k}，先复核场景版本")
        detail.append([k, e["from"], e["to"], counts[k], "首轮自由流回退" if not counts[k] else "按人次加权",
                       free[k], weights[k]])
    segments = []
    for name, table, src, dst in (("F4", "zone_gate_walktimes", "zone_id", "gate_id"),
                                  ("F5", "gate_sink_walktimes", "gate_id", "sink_id")):
        for row in sorted(inputs[table], key=lambda r: (r[src], r[dst])):
            start, end = row[src], row[dst]
            seconds, path = observed(start, end)
            free_seconds, free_path = baseline(start, end)
            fallback = [k for k in path if counts[k] == 0]
            segments.append([name, start, end, row["walk_time_s"], free_seconds, seconds,
                             fsum(weights[k] for k in fallback), len(fallback), len(path),
                             "是" if path != free_path else "否", " ".join(path), " ".join(fallback)])
    return detail, segments


def write(path, labels, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(labels)
        writer.writerows(rows)


def main(m3, out):
    require(not out.exists() and not any(out.is_relative_to(p) for p in (ROOT, m3)),
            "请指定两份工作树外尚不存在的目录")
    folder = m3 / "deliverables/G2/M3"
    plan, costs = folder / "assign_S0.json", folder / "inputs/assign_inputs_S0.json"
    archive = M2 / "evidence/r2/B3-UNVERIFIED.zip"
    for path in (archive, plan, costs):
        require(sha256(path.read_bytes()).hexdigest() == PINNED[path.name], f"首份原件变化 {path.name}")
    with ZipFile(archive) as z:
        rec = json.loads(z.read(f"results/{RUN}/run_record.draft.json"))
        raw = z.read(f"results/{RUN}/iter_1/realized_edge_times.json")
    data = json.loads(raw)
    inputs = json.loads(costs.read_bytes())
    check_identity(rec, data)
    require(rec["run_id"] == RUN, "首份运行编号不匹配")
    check_assignment(rec, plan, check_inputs(json.loads(plan.read_bytes()), inputs, rec))
    cfg = load_config(DEFAULT_CONFIG, duration=data["duration_s"])
    base = prepare(read_graph(DATA / "graph.json"), "B3", cfg)
    require(base["name"] == "S0" and base["status"] == "unverified" and not base["closed"],
            "当前仅核对未核 S0，封边场景须另行处理")
    rows, od = audit(base["edges"], data["snapshots"], inputs, cfg.v0, data["duration_s"])
    require(len(rows) == 335 and len(od) == 84, "边或分段数异常")
    out.mkdir(parents=True)
    write(out / "B3_edges_UNVERIFIED.csv",
          ["edge_id", "起点", "终点", "完成人次", "取值依据", "自由流秒", "首轮复核秒"], rows)
    write(out / "B3_segments_UNVERIFIED.csv",
          ["分段", "起点", "终点", "M3原表秒", "图上自由流最短秒", "首轮复核最短秒",
           "其中回退秒", "回退边数", "总边数", "与图上自由流路径不同", "有向边序列", "其中回退边"], od)
    print(RUN, "UNVERIFIED / M2 audit only / no re-solve")
    print("edge file SHA-256", sha256(raw).hexdigest())
    print("edges", len(rows), "traversals", sum(r[3] for r in rows), "fallback", sum(r[3] == 0 for r in rows))
    for key in ("F4", "F5"):
        part = [r for r in od if r[0] == key]
        print(key, len(part), "no fallback", sum(r[7] == 0 for r in part),
              "mixed", sum(0 < r[7] < r[8] for r in part), "only fallback", sum(r[7] == r[8] for r in part),
              "path changed", sum(r[9] == "是" for r in part))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m3-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        main(args.m3_root.resolve(strict=True), args.out.resolve())
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
