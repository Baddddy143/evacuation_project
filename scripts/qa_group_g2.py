"""G2 真实图与合成运行的 Q1–Q7 质检。仅向标准输出写 JSON，不修改原记录。"""

import argparse
from collections import Counter
import json
import math
from pathlib import Path, PureWindowsPath
import re
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sim import runner_g2 as runner
from sim.config import DEFAULT_CONFIG, load_config
from sim.metrics import step_observations

MINI_GRAPH = Path(__file__).resolve().parents[1] / "tests/fixtures/mini_graph.json"


def require(condition, reason):
    """显式抛出断言错误，使 python -O 下的质检仍然生效。"""
    if not condition:
        raise AssertionError(reason)


def count(value):
    return type(value) is int and value >= 0


def q1_conservation(rows, record, population=10000):
    """每个时刻的三类人数守恒，且最终吸收人数与运行记录一致。"""
    previous = 0
    for row in rows:
        t = row["time_s"]
        a, n, q = row["absorbed"], row["in_network"], row["queued"]
        require(all(count(v) for v in (a, n, q)), f"{t} s 人数须为非负整数")
        require(a >= previous, f"{t} s 累计吸收人数回退")
        require(a + n + q == population, f"{t} s 合计 {a+n+q} 人，预期 {population} 人")
        require(n == sum(row["edge_occupancy"].values()), f"{t} s 边上人数与在网人数不符")
        previous = a
    for field in ("served_by_gate", "served_by_mode"):
        require(sum(record[field].values()) == previous, f"{field} 合计与最终吸收人数不符")
    return f"{len(rows)} 个时刻均为 {population} 人"


def q2_times(rows, record, population):
    """核对门槛首次达到的时刻，以及两个时间的先后顺序。"""
    t95, t100 = record["T95_s"], record["T100_s"]
    end = rows[-1]["time_s"]
    require(t95 is not None and t100 is not None, f"截至 {end} s 尚未获得完整的 T95、T100")
    require(0 <= t95 <= t100 <= end <= 7200, f"时间顺序或上限错误，T95={t95}，T100={t100}")
    for fraction, actual in ((95, t95), (100, t100)):
        first = next(
            (r["time_s"] for r in rows if r["absorbed"] * 100 >= fraction * population), None
        )
        require(first == actual, f"T{fraction} 与轨迹首次达标时刻不符")
    return f"T95={t95} s，T100={t100} s，截止 {end} s"


def q3_density(rows, record, edges):
    """由原始占用和边面积复算密度及限幅次数，每个边与时刻只计一次。"""
    area = {key: edge["length"] * edge["width"] for key, edge in edges.items()}
    peak, clips = 0.0, 0
    for row in rows:
        t, occupancy = row["time_s"], row["edge_occupancy"]
        require(occupancy.keys() == area.keys(), f"{t} s 边集合不匹配")
        require(all(count(n) for n in occupancy.values()), f"{t} s 边上人数非法")
        raw = [n / area[key] for key, n in occupancy.items()]
        expected = sum(d > 5.4 for d in raw)
        logged = row.get("density_clip_count")
        require(count(logged) and logged == expected, f"{t} s 截断计数缺失或有误，预期 {expected}")
        density = row["peak_density"]
        require(type(density) in (float, int) and 0 <= density <= 5.4, f"{t} s 密度越界")
        require(math.isclose(density, min(5.4, max(raw))), f"{t} s 密度与原始占用不符")
        peak = max(peak, density)
        clips += logged
    value = record["peak_density"]
    require(value is not None and 0 <= value <= 5.4 and math.isclose(peak, value), "记录峰值与轨迹不符")
    return f"峰值 {peak:.4f} 人/m²，截断 {clips} 次"


def q4_queues(rows, sink_ids, sinks=None):
    """总队列不能代替逐汇点队列。即使部分观测缺失，也先报告已发现的负值。"""
    missing = False
    for row in rows:
        t = row["time_s"]
        require(count(row["queued"]), f"{t} s 总排队人数非法")
        queues = row.get("queue_by_sink")
        if queues is None:
            missing = True
            continue
        require(set(queues) == sink_ids, f"{t} s 汇点集合不匹配")
        require(all(count(n) for n in queues.values()), f"{t} s 存在负队列或非整数队列")
        if sinks is not None:
            require(all(n <= sinks[k]["capacity"] for k,n in queues.items()), f"{t} s 队列超容")
        require(sum(queues.values()) == row["queued"], f"{t} s 逐汇点人数与排队总数不符")
    if missing:
        raise NotImplementedError("缺少逐汇点 queue_by_sink，不能只用排队总数判定")
    return f"{len(sink_ids)} 个汇点的队列全程非负"


def q5_unserved(rows, population):
    """按手册以结束时 unserved 为准。"""
    final = rows[-1]
    unserved = population - final["absorbed"]
    require(
        unserved == 0 and final["in_network"] == final["queued"] == 0,
        f"截至 {final['time_s']} s 未吸收 {unserved} 人，在网 {final['in_network']} 人，排队 {final['queued']} 人",
    )
    return "结束时未吸收 0 人，在网和排队均为 0"


def q6_reroutes(rows):
    """每个完整 30 秒窗逐一判定。恰好 20% 也不通过。"""
    missing = False
    ratios = []
    for row in rows:
        t = row["time_s"]
        if t == 0 or t % 30:
            continue
        event = row.get("reroute")
        if event is None:
            missing = True
            continue
        eligible, changed = event["eligible"], event["changed"]
        require(count(eligible) and count(changed) and changed <= eligible, f"{t} s 换路计数非法")
        if eligible:
            require(5 * changed < eligible, f"{t} s 换路 {changed}/{eligible}，达到或超过 20%")
            ratios.append(changed / eligible)
    if missing:
        raise NotImplementedError("缺少 30 s 换路观测，固定路径不能证明动态路由稳定")
    if not ratios:
        raise NotImplementedError("没有可计算换路比例的完整窗口")
    return f"{len(ratios)} 个有效窗口，最高换路比例 {max(ratios):.2%}"


def q7_width(widths, times):
    """只比较同图、同一随机种子和同一时长下的 E1 与 E2。"""
    require(widths == {"E1": 1.5, "E2": 5.1}, f"实际通道宽度不符合对照条件 {widths}")
    a, b = times["E1"], times["E2"]
    require(count(a) and count(b), "两组都须达到 T95 才能通过宽度检查")
    require(a != b, f"两种宽度的 T95 均为 {a} s")
    return f"1.5 m 的 T95 为 {a} s，5.1 m 的 T95 为 {b} s"

def check(function, *args):
    """每项独立执行，单项失败不阻断后面的检查。"""
    try:
        return {"status": "pass", "detail": function(*args)}
    except NotImplementedError as exc:
        return {"status": "not_implemented", "detail": str(exc)}
    except (AssertionError, KeyError, TypeError, ValueError, AttributeError) as exc:
        return {"status": "fail", "detail": str(exc)}


def _record_differences(record, source):
    # 旧版相对路径用 as_posix() 写入。仅在完整摘要一致时兼容目录前缀，
    # 不按记录里的路径打开文件，也不改写用于 schema 校验的原记录。
    label = source.get("assign_file")
    if (record["assign_hash"] is not None and record["assign_hash"] == source.get("assign_hash")
            and isinstance(label, str) and "/" in label):
        old_path = PureWindowsPath(label)
        if not old_path.anchor and old_path.as_posix() == label:
            source = dict(source, assign_file=old_path.name)
    return [k for k in record if record[k] != source.get(k)]


def evaluate(graph, group, seed, duration, saved=None, *, config=DEFAULT_CONFIG, assign=None):
    """两组共享同一张只读输入图。已保存的记录和轨迹仅用于 Q1–Q6。"""
    from jsonschema import Draft202012Validator

    params = load_config(config, duration=duration)
    paired = {}
    for key in dict.fromkeys(("E1", "E2", group)):
        rec, observation = runner.evaluate_graph(
            graph, group=key, seed=seed, duration=duration, config=params,
            assign=assign if key == group else None)
        if key == group:
            record, state = rec, observation
        if key in ("E1", "E2"):
            edges = observation["data"]["edges"]
            if graph.get("synthetic"):
                widths = {edges[graph["entry_edge_id"]]["width"]}
            else:
                controlled = [e for e in edges.values() if e.get("width_controlled")]
                if len(controlled) != 32:
                    raise ValueError("Q7 受控边数量错误")
                widths = {e["width"] for e in controlled}
            paired[key] = {"width_m": widths.pop() if len(widths) == 1 else None,
                           "T95_s": rec["T95_s"], "run_id": rec["run_id"]}
        del observation
    differences = []
    if saved is None:
        rows = list(step_observations(state))
    else:
        source, rows = saved
        for key in ("config_hash", "run_id", "group", "data_status"):
            if record[key] != source[key]:
                raise ValueError(f"{key} 与本次输入不符，请核对 --config、原始图和记录")
        if "run_fingerprint" in source and source["run_fingerprint"] != record["run_fingerprint"]:
            raise ValueError("run_fingerprint 与本次图和配置不符")
        differences = _record_differences(record, source)
        record = source
    if [row["time_s"] for row in rows] != list(range(0, duration + 1, params.dt_s)):
        raise ValueError("轨迹缺步、乱序或未覆盖本次完整时段")

    schema = json.loads((runner.RESULTS / "run_record.schema.json").read_text(encoding="utf-8"))
    errors = [
        f"{error.json_path} {error.message}"
        for error in Draft202012Validator(schema).iter_errors(record)
    ]
    population = state["population"]
    sinks = state["data"]["sinks"]
    widths = {k: item["width_m"] for k, item in paired.items()}
    times = {k: item["T95_s"] for k, item in paired.items()}
    checks = {
        "Q1": check(q1_conservation, rows, record, population),
        "Q2": check(q2_times, rows, record, population),
        "Q3": check(q3_density, rows, record, state["edges"]),
        "Q4": check(q4_queues, rows, set(sinks), sinks),
        "Q5": check(q5_unserved, rows, population),
        "Q6": check(q6_reroutes, rows),
        "Q7": check(q7_width, widths, times),
    }
    if saved is not None:
        for name, field in (("Q4", "queue_by_sink"), ("Q6", "reroute")):
            if any(a.get(field) != b.get(field) for a,b in zip(rows, state["samples"])):
                checks[name] = {"status": "fail", "detail": f"{field} 与同种子复跑不一致"}
        if rows != state["samples"]:
            differences.append("trace.jsonl")
    counts = Counter(item["status"] for item in checks.values())
    return {
        "run_id": record["run_id"],
        "data_status": record["data_status"],
        "synthetic": record["data_status"] == "synthetic",
        "source": "simulation",
        "input": "record" if saved is not None else "in_memory",
        "group": group,
        "seed": seed,
        "duration_s": duration,
        "population": population,
        "schema_errors": errors,
        "checks": checks,
        "width_comparison": paired,
        "replay_mismatches": differences,
        "summary": {key: counts[key] for key in ("pass", "fail", "not_implemented")},
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="执行真实图或合成图 Q1–Q7，输出 JSON。默认在内存中检查迷你图 E1。",
        allow_abbrev=False,
    )
    parser.add_argument("--graph", type=Path, help="冻结图或合成图，默认使用迷你图")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG,
                        help="与仿真相同的配置，默认使用仓库的 config/config.yaml")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--group", choices=runner.GROUP_STRATEGIES, help="在内存中复跑的实验组")
    target.add_argument("--record", type=Path, help="已保存的运行记录，须有同目录 trace.jsonl")
    parser.add_argument("--assign", type=Path, help="B2/B3 的原始分配文件")
    parser.add_argument("--seed", type=int, help="复跑种子，默认 1")
    parser.add_argument("--duration", type=int, help="复跑时长（秒），真实图默认 7200，迷你图 600")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    from jsonschema import ValidationError

    saved = None
    try:
        graph_path = args.graph or MINI_GRAPH
        if args.record is not None:
            if args.seed is not None or args.duration is not None:
                parser.error("--record 使用记录内的种子与时长，不能另传 --seed 或 --duration")
            record = json.loads(args.record.read_text(encoding="utf-8-sig"))
            if not isinstance(record, dict) or record.get("data_status") not in {"synthetic","unverified","verified"}:
                raise ValueError("运行记录缺少数据状态")
            mini = record["data_status"] == "synthetic"
            if record.get("synthetic", mini) is not mini:
                raise ValueError("synthetic 与 data_status 不一致")
            if not mini and args.graph is None:
                graph_path = DEFAULT_CONFIG.parents[1] / "data/processed/graph.json"
            identity = re.fullmatch(
                r"(?:synthetic|S[0-3])_(E[0-9]+|B[1-4])_s([0-9]+)_t([0-9]+)_[0-9a-f]{12}(?:-dry)?",
                record["run_id"],
            )
            if not identity:
                raise ValueError("无法还原组别、种子和时长")
            group, seed, duration = identity.groups()
            with args.record.with_name("trace.jsonl").open(encoding="utf-8-sig") as trace:
                saved = record, [json.loads(line) for line in trace]
            seed, duration = int(seed), int(duration)
        else:
            group = args.group or "E1"
            seed = args.seed if args.seed is not None else 1
            duration = args.duration
        graph = runner.load_graph(graph_path)
        if duration is None:
            duration = 600 if graph.get("synthetic") else 7200
        report = evaluate(graph, group, seed, duration, saved, config=args.config, assign=args.assign)
    except ValidationError as exc:
        parser.error(f"运行记录不符合 W3 约束 {exc.json_path} {exc.message}")
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))

    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 1 if report["schema_errors"] or report["summary"]["fail"] or report["replay_mismatches"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
