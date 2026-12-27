"""运行入口。按执行手册第三节锁定各实验组的分配策略。"""

from hashlib import sha256
import json
from pathlib import Path

from .config import DEFAULT_CONFIG, GROUP_STRATEGIES, RunConfig, load_config
from .dynamics import Simulation
from .inputs import prepare, read_graph
from .metrics import compute_metrics, step_observations

RESULTS = Path(__file__).resolve().parents[1] / "results"
SYNTHETIC_DIR = RESULTS / "synthetic"


def resolve_strategy(group: str, strategy: str | None, assign: Path | None) -> str:
    """校验组别、显式策略与分配文件是否匹配，省略策略时沿用组别约定。"""
    if group not in GROUP_STRATEGIES:
        raise ValueError(f"未知实验组 {group}")
    expected = GROUP_STRATEGIES[group]
    if strategy is not None and strategy != expected:
        raise ValueError(f"{group} 只允许 --strategy {expected}")
    if expected == "default" and assign is not None:
        raise ValueError(f"{group} 禁止使用 --assign")
    if expected != "default" and assign is None:
        raise ValueError(f"{group} 需要 --assign 指定分配文件")
    return expected


load_graph = read_graph


def record_filename(data_status: str) -> str:
    """D017 未核数据使用带 draft 的文件名，和无落盘的 --dry 区分。"""
    if data_status == "unverified":
        return "run_record.draft.json"
    if data_status in {"verified", "synthetic"}:
        return "run_record.json"
    raise ValueError(f"未知数据状态 {data_status}")


def evaluate_graph(
    graph: dict,
    *,
    group: str,
    seed: int,
    duration: int,
    config: RunConfig,
    strategy: str | None = None,
    assign: Path | None = None,
) -> tuple[dict, dict]:
    """在内存中运行并校验记录，返回记录和按实际宽度采样的状态。"""
    from jsonschema import Draft202012Validator

    strategy = resolve_strategy(group, strategy, assign)
    if type(seed) is not int or seed < 0:
        raise ValueError("随机种子须为非负整数")
    if type(duration) is not int or not 0 <= duration <= 7200 or duration % config.dt_s:
        raise ValueError("运行时长无效")
    try:
        data = prepare(graph, group, config)
        state = Simulation(data, config, group, seed, assign).run(duration)
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError(f"图或方案字段、引用无效 {exc}") from exc
    status = data["status"]
    assignment = data.get("assignment", dict(assign_hash=None, assign_file=None, iterations=0, converged=None))
    inputs = [data["hashes"], data["width"], config.config_hash, assignment["assign_hash"],
              assignment["iterations"], "G2-M3-01" if status != "synthetic" else "mini-g2"]
    fingerprint = sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    prefix = "synthetic" if status == "synthetic" else data["name"]
    run_id = f"{prefix}_{group}_s{seed}_t{duration}_{fingerprint[:12]}"
    if status == "unverified":
        run_id += "-dry"
    record = dict(run_id=run_id, data_status=status, group=group, strategy=strategy,
                  **assignment, **compute_metrics(state), served_by_gate=state["served_by_gate"],
                  served_by_mode=state["served_by_mode"], config_hash=config.config_hash)
    if status == "synthetic":
        record.update(synthetic=True, run_fingerprint=fingerprint)
    schema = json.loads((RESULTS / "run_record.schema.json").read_bytes())
    Draft202012Validator(schema).validate(record)
    return record, state


def exchange(record, state):
    """逐窗校验时刻、字段、全有向边集及零样本语义。"""
    synthetic = record["data_status"] == "synthetic"
    duration = state["duration_s"]
    snapshots = state["snapshots"]
    if [w["time_s"] for w in snapshots] != list(range(30, duration+1, 30)):
        raise ValueError("阻抗窗口序列不完整")
    keys = sorted(state["edges"])
    for w in snapshots:
        if [r["edge_id"] for r in w["edges"]] != keys:
            raise ValueError("阻抗边集合或顺序不符")
        for r in w["edges"]:
            n, avg = r["sample_count"], r["mean_travel_time_s"]
            if (type(n) is not int or n < 0 or (n == 0) != (avg is None)
                    or (n and not 0 < avg <= duration) or not 0 <= r["density"] <= 5.4):
                raise ValueError(f"阻抗观测非法 {r}")
    return dict(format_version="1.0", run_id=record["run_id"], iteration=record["iterations"],
                config_hash=record["config_hash"], assign_hash=record["assign_hash"],
                synthetic=synthetic, source="simulation", duration_s=duration, snapshots=snapshots)


def diagnostics(record, state):
    data = state["data"]
    lines = [record["run_id"], f"config_hash={record['config_hash']}",
             f"受控有向边 {data['controlled']} 净宽 {data['width']} m"]
    if record["data_status"] == "unverified":
        lines.append("UNVERIFIED / G2-M3-01 默认汇点假设，按 1800 s 能力筛选，仅限联调。")
        lines.extend(f"{k} SHA-256 {v}" for k, v in data["hashes"].items())
    lines.append(f"静态删边 {sorted(data['closed'])}")
    for z, zone in sorted(state["zones"].items()):
        lines.append(f"{z} 人口 {zone['population']} 覆盖 {zone['covered_count']} "
                     f"服从分组 {zone['compliant_count']}")
    for t, radius, closed, aborted, moved, changed in state["events"]:
        lines.append(f"{t} s 半径 {radius} m 新封 {len(closed)} 条 中止 {aborted} "
                     f"退回重定向 {moved} 提前改道 {changed} {closed}")
    for t, radius, targets in state["guidance"]:
        lines.append(f"{t} s 半径 {radius} m 区内重定向指令 {sum(targets.values())} "
                     f"按目标边统计 {dict(targets)}，仅为指令，须有连通路径后执行")
    last = state["samples"][-1]
    lines.append(f"截止吸收 {last['absorbed']} 在网 {last['in_network']} 排队 {last['queued']}")
    for k, n in sorted(last["edge_occupancy"].items()):
        if n:
            lines.append(f"截止在网 {k} {n} 人")
    reasons = {"T95_s": "截止未吸收 95%", "T100_s": "截止未全部吸收", "gate_gini": "尚无吸收或出口不足",
               "peak_density": "缺占用观测", "high_risk_duration_s": "无完整观测区间",
               "bottleneck_top3": "无完整观测区间", "guide_coverage": "人口或去重覆盖缺失",
               "effective_compliance": "覆盖或自发服从率缺失"}
    lines += [f"{k}=null {why}" for k, why in reasons.items() if record[k] is None]
    return chr(10).join(lines)+chr(10)


def run_simulation(
    *,
    graph: Path | None,
    group: str,
    seed: int,
    duration: int,
    strategy: str,
    assign: Path | None,
    dry: bool,
    config: Path = DEFAULT_CONFIG,
) -> Path | None:
    """返回通过 W3 校验的运行记录路径。干跑时不写记录并返回 None。"""
    params = load_config(config, duration=duration)
    record, state = evaluate_graph(
        load_graph(graph), group=group, seed=seed, duration=duration,
        strategy=strategy, assign=assign, config=params,
    )
    payload = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False)
    observations = exchange(record, state)
    if dry:
        return None
    base = SYNTHETIC_DIR if record["data_status"] == "synthetic" else RESULTS
    directory = base / record["run_id"]
    iteration = directory / f"iter_{record['iterations']}"
    iteration.mkdir(parents=True, exist_ok=True)
    output = directory / record_filename(record["data_status"])
    with (directory / "trace.jsonl").open("w", encoding="utf-8", newline="") as trace:
        for sample in step_observations(state):
            trace.write(json.dumps(sample, allow_nan=False, separators=(",", ":")) + chr(10))
    (directory / "run.log").write_bytes(diagnostics(record, state).encode())
    (iteration / "realized_edge_times.json").write_bytes(json.dumps(
        observations, separators=(",", ":"), allow_nan=False).encode())
    output.write_bytes((payload + chr(10)).encode())
    return output
