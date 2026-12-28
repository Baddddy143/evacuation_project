"""两个命令版本共用的组别约束与记录文件名。"""

from pathlib import Path

from .config import GROUP_STRATEGIES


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


def record_filename(data_status: str) -> str:
    """D017 未核数据使用带 draft 的文件名，和无落盘的 --dry 区分。"""
    if data_status == "unverified":
        return "run_record.draft.json"
    if data_status in {"verified", "synthetic"}:
        return "run_record.json"
    raise ValueError(f"未知数据状态 {data_status}")
