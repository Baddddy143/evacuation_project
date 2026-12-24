"""步行速度、方向通行能力和每个采样时刻的密度观测。"""

from math import expm1

from .config import FLOW, MAX_DENSITY
from .validation import number


def speed_density(v0: float, rho: float) -> float:
    """按自由步速（m/s）和原始密度（人/m²）返回当前步速（m/s）。

    纯函数。非正步速、负密度和非有限输入应抛出 ValueError。
    """
    number(v0, "v0", positive=True)
    number(rho, "rho")
    if rho == 0:
        return float(v0)
    floor = min(0.1, float(v0))
    if rho >= MAX_DENSITY:
        return floor
    return max(floor, -v0 * expm1(-1.913 * (1 / rho - 1 / MAX_DENSITY)))


def edge_capacity(width: float, edge_type: str) -> float:
    """按净宽（m）和方向明确的设施类型返回通行能力（人/s）。

    纯函数。无效净宽或未识别的设施类型应抛出 ValueError。
    """
    number(width, "width", positive=True)
    if not isinstance(edge_type, str):
        raise TypeError("edge_type")
    key = "door" if edge_type == "gate" else edge_type
    if key not in FLOW:
        raise ValueError(f"未知设施类型 {edge_type}")
    return number(width * FLOW[key], "capacity", positive=True)


def observe_density(raw_by_edge):
    """同一时刻各有向边只采一次，严格超限才计入 Q3。"""
    limited = {}
    clips = 0
    for key, rho in raw_by_edge.items():
        number(rho, key)
        limited[key] = min(rho, MAX_DENSITY)
        clips += rho > MAX_DENSITY
    return {"density": limited, "density_clip_count": clips}
