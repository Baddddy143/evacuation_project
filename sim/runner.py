"""运行入口。按执行手册第三节锁定各实验组的分配策略。"""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from . import synthetic
from .config import DEFAULT_CONFIG, RunConfig, load_config
from .metrics import compute_metrics, step_observations

RESULTS = Path(__file__).resolve().parents[1] / "results"
SYNTHETIC_DIR = RESULTS / "synthetic"

GROUP_STRATEGIES = {
    **{f"E{i}": "default" for i in range(1, 13)},
    "B1": "default",
    "B2": "route",
    "B3": "route+mode",
    "B4": "route+mode",
}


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


def load_graph(graph: Path | None) -> dict:
    """读取合成图，仿真与独立质检使用相同的输入限制。"""
    if graph is None:
        raise ValueError("请用 --graph 指定 synthetic=true 的迷你图")
    data = json.loads(graph.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("synthetic") is not True:
        raise ValueError("G1 stub 只接收 synthetic=true 的合成图")
    if data.get("data_status", "synthetic") != "synthetic":
        raise ValueError("合成图的数据状态冲突")
    return data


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

    # G1 stub 仅接入人造图。TODO(G2): 正式引擎和 B 段分配校验。
    strategy = resolve_strategy(group, strategy, assign)
    if group not in {"E1", "E2", "B1"}:
        raise NotImplementedError("G1 stub 只支持无事故、无分配的 E1、E2 和 B1 合成测试")
    if type(seed) is not int or seed < 0:
        raise ValueError("随机种子须为非负整数")

    data = deepcopy(graph)
    try:
        # 手册第三节的改造宽度只作用于本次载入的图，不修改夹具文件。
        if group in {"E2", "B1"}:
            for edge in data["edges"]:
                if edge["edge_id"] == data["entry_edge_id"]:
                    edge["width"] = 5.1
        state = synthetic.simulate(data, seed, duration, config)
    except (KeyError, TypeError) as exc:
        raise ValueError(f"合成图字段或引用无效 {exc}") from exc
    # 同一份配置可用于多张图。将有效图纳入运行指纹，避免结果目录互相覆盖。
    inputs = {"source": "stub", "graph": data, "config_hash": config.config_hash}
    canonical = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False)
    fingerprint = sha256(canonical.encode("utf-8")).hexdigest()
    run_id = f"synthetic_{group}_s{seed}_t{duration}_{fingerprint[:12]}"
    record = {
        "run_id": run_id,
        "data_status": "synthetic",
        "synthetic": True,
        "group": group,
        "strategy": strategy,
        "assign_hash": None,
        "assign_file": None,
        "iterations": 0,
        "converged": None,
        **compute_metrics(state),
        "served_by_gate": state["served_by_gate"],
        "served_by_mode": state["served_by_mode"],
        "config_hash": config.config_hash,
        "run_fingerprint": fingerprint,
    }
    schema = json.loads((RESULTS / "run_record.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(record)
    return record, state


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
    if dry:
        return None

    directory = SYNTHETIC_DIR / record["run_id"]
    directory.mkdir(parents=True, exist_ok=True)
    output = directory / record_filename(record["data_status"])
    with (directory / "trace.jsonl").open("w", encoding="utf-8", newline="\n") as trace:
        for sample in step_observations(state):
            trace.write(json.dumps(sample, allow_nan=False) + "\n")
    output.write_text(payload + "\n", encoding="utf-8", newline="\n")
    return output
