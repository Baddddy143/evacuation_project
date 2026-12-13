"""事故情景的危险区范围。"""


def hazard_radius(t: float) -> float:
    """按散场起算的秒数返回危险区半径（m），点燃前半径为零。

    纯函数。负时间或非有限时间应抛出 ValueError。
    """
    # TODO(G2): 按事故参数实现半径变化，空间封边由调用方负责。
    raise NotImplementedError("G1 stub: hazard_radius")
