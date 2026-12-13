"""需求区及服从分组。个人随机数由运行器提供。"""

from typing import TypedDict


class Zone(TypedDict):
    zone_id: str
    population: int
    person_ids: list[str]
    draws: dict[str, float]


class ComplianceGroups(TypedDict):
    compliant_ids: list[str]
    noncompliant_ids: list[str]


def split_by_compliance(zone: Zone, c_z: float) -> ComplianceGroups:
    """按区服从概率划分人员，返回互斥且覆盖全区的两个有序列表。

    纯函数。人数、抽样键集或概率不合法时应抛出 ValueError。
    """
    # TODO(G2): 每人每轮仿真仅分组一次，重路由时保留原分组。
    raise NotImplementedError("G1 stub: split_by_compliance")
