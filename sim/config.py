"""D021：从同一份只读字节解析 G1 参数并计算配置哈希。"""

from dataclasses import dataclass
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path


DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "config.yaml"


@dataclass(frozen=True)
class RunConfig:
    dt_s: int
    v0: float
    corridor_flow: float
    c0: float
    config_hash: str


def load_config(path: Path, *, duration: int) -> RunConfig:
    """读取 JSON 兼容的配置，校验合成运行所用的四项参数和终点。"""
    raw = path.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8-sig"))
        dt = data["dt_s"]
        v0 = data["walking_speed_m_s"]["v0"]
        flow = data["flow_per_m_s"]["corridor"]
        c0 = data["guidance"]["c0"]
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"--config {path} 无法解析或缺少必要字段 {exc}") from exc
    if data.get("strategy", "default") != "default":
        raise ValueError("G1 合成配置只允许 strategy=default")
    if type(dt) is not int or dt <= 0:
        raise ValueError("dt_s 必须为正整数")
    if type(duration) is not int or not 0 <= duration <= 7200 or duration % dt:
        raise ValueError(f"--duration 必须在 0 至 7200 秒之间且为 dt_s={dt} 的倍数")
    for key, value in (("walking_speed_m_s.v0", v0), ("flow_per_m_s.corridor", flow)):
        if type(value) not in (float, int) or not isfinite(value) or value <= 0:
            raise ValueError(f"{key} 必须为有限正数")
    if type(c0) not in (float, int) or not 0 <= c0 <= 1:
        raise ValueError("guidance.c0 必须在 [0, 1] 内")
    return RunConfig(dt, v0, flow, c0, sha256(raw).hexdigest())
