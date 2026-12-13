"""步行与通行能力的接口。每步的状态提交由引擎负责。"""


def speed_density(v0: float, rho: float) -> float:
    """按自由步速（m/s）和原始密度（人/m²）返回当前步速（m/s）。

    纯函数。非正步速、负密度和非有限输入应抛出 ValueError。
    """
    # TODO(G2): 按契约实现速度与密度关系。截断次数由引擎另记。
    raise NotImplementedError("G1 stub: speed_density")


def edge_capacity(width: float, edge_type: str) -> float:
    """按净宽（m）和方向明确的设施类型返回通行能力（人/s）。

    纯函数。无效净宽或未识别的设施类型应抛出 ValueError。
    """
    # TODO(G2): 支持走廊、门和上下行楼梯，保留每秒通行能力的小数。
    raise NotImplementedError("G1 stub: edge_capacity")
