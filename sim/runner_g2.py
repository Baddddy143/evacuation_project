"""G2 真实图与带服务参数的合成图运行器。"""

from hashlib import sha256
import json
from pathlib import Path
import re

from .config import DEFAULT_CONFIG, DT_S, GROUP_STRATEGIES, RunConfig, load_config
from .dynamics import Simulation
from .inputs import prepare, read_graph as load_graph
from .metrics import compute_metrics, step_observations, synthetic_metrics
from .run_contract import record_filename, resolve_strategy

RESULTS = Path(__file__).resolve().parents[1] / "results"
SYNTHETIC_DIR = RESULTS / "synthetic"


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
    metrics = (synthetic_metrics(state, config) if status == "synthetic" and config.dt_s != DT_S
               else compute_metrics(state))
    record = dict(run_id=run_id, data_status=status, group=group, strategy=strategy,
                  **assignment, **metrics, served_by_gate=state["served_by_gate"],
                  served_by_mode=state["served_by_mode"], config_hash=config.config_hash)
    if status == "synthetic":
        record.update(synthetic=True, run_fingerprint=fingerprint)
    schema = json.loads((RESULTS / "run_record.schema.json").read_bytes())
    Draft202012Validator(schema).validate(record)
    return record, state


_HASH = re.compile(r"[0-9a-f]{64}")
_WINDOW_FIELDS = {"time_s", "edges"}
_EDGE_FIELDS = {"edge_id", "mean_travel_time_s", "density", "sample_count"}


def _validate_window(window, end_s, keys):
    if type(window) is not dict or window.keys() != _WINDOW_FIELDS:
        raise ValueError(f"{end_s} s 窗口必须恰含 time_s 和 edges")
    if type(window["time_s"]) is not int or window["time_s"] != end_s:
        raise ValueError(f"{end_s} s 窗口 time_s 类型或顺序错误")
    rows = window["edges"]
    if type(rows) is not list or len(rows) != len(keys):
        raise ValueError(f"{end_s} s 全图有向边数量不符")
    for key, row in zip(keys, rows):
        if type(row) is not dict or row.keys() != _EDGE_FIELDS:
            raise ValueError(f"{end_s} s 边 {key} 字段缺失或多余")
        if row["edge_id"] != key:
            raise ValueError(f"{end_s} s 预期边 {key}，实际 edge_id={row['edge_id']!r}")
        n, avg, density = row["sample_count"], row["mean_travel_time_s"], row["density"]
        if type(n) is not int or n < 0:
            raise ValueError(f"{end_s} s 边 {key} 的 sample_count 必须为非负整数")
        # 仅接受 JSON 数值。闭区间比较同时排除 NaN 和无穷大。
        if type(density) not in (int, float) or not 0 <= density <= 5.4:
            raise ValueError(f"{end_s} s 边 {key} 的 density 应在 [0, 5.4] 内")
        if n == 0:
            if avg is not None:
                raise ValueError(f"{end_s} s 边 {key} 零样本的 mean_travel_time_s 必须为 null")
        elif type(avg) not in (int, float) or not 0 < avg <= end_s:
            # 跨窗通行保留完整耗时，但不可能早于仿真起点入边。
            raise ValueError(f"{end_s} s 边 {key} 的 mean_travel_time_s 应在 (0, {end_s}] 内")


def exchange(record, state):
    """在创建输出目录前校验交换身份、完整窗口与每条有向边的观测。"""
    run_id, iteration = record.get("run_id"), record.get("iterations")
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("阻抗 run_id 不能为空")
    status = record.get("data_status")
    synthetic = status == "synthetic"
    if status not in ("synthetic", "verified", "unverified") or record.get("synthetic", synthetic) is not synthetic:
        raise ValueError(f"{run_id} 阻抗数据状态与 synthetic 标记冲突")
    if type(iteration) is not int or not 0 <= iteration <= 5:
        raise ValueError(f"{run_id} 阻抗轮号非法")
    for field in ("config_hash", "assign_hash"):
        value = record.get(field)
        if field == "assign_hash" and iteration == 0:
            if field not in record or value is not None:
                raise ValueError(f"{run_id} 未分配时 assign_hash 必须为 null")
        elif not isinstance(value, str) or not _HASH.fullmatch(value):
            raise ValueError(f"{run_id} 阻抗 {field} 非法")

    duration, snapshots = state.get("duration_s"), state.get("snapshots")
    if type(duration) is not int or not 0 <= duration <= 7200 or duration % DT_S:
        raise ValueError(f"{run_id} 阻抗 duration_s 非法")
    if type(snapshots) is not list or len(snapshots) != duration // 30:
        raise ValueError(f"{run_id} 阻抗窗口序列不完整")
    edges = state.get("edges")
    if not isinstance(edges, dict) or any(not isinstance(k, str) or not k.strip() for k in edges):
        raise ValueError(f"{run_id} 图中有向边标识非法")
    keys = sorted(edges)
    for i, window in enumerate(snapshots, 1):
        try:
            _validate_window(window, i * 30, keys)
        except ValueError as exc:
            raise ValueError(f"{run_id} 第 {iteration} 轮阻抗校验失败，{exc}") from exc
    return dict(format_version="1.0", run_id=run_id, iteration=iteration,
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
                     f"按目标边统计 {dict(sorted(targets.items()))}，仅为指令，须有连通路径后执行")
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
