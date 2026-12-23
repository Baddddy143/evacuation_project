"""需求区及服从分组。个人随机数由运行器提供。"""

from typing import TypedDict

from .validation import identifier, identifiers, integer, number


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
    identifier(zone["zone_id"])
    ids, draws = zone["person_ids"], zone["draws"]
    if not isinstance(draws, dict):
        raise TypeError("draws")
    keys = identifiers(ids)
    if integer(zone["population"], "population") != len(ids) or keys != draws.keys():
        raise ValueError("分区人口、人员 ID 与抽样键集不一致")
    if number(c_z, "c_z") > 1:
        raise ValueError("c_z")
    yes, no = [], []
    for person in ids:
        draw = number(draws[person], person)
        if draw >= 1:
            raise ValueError(f"{person} 抽样值应小于 1")
        (yes if draw < c_z else no).append(person)
    return {"compliant_ids": yes, "noncompliant_ids": no}
