"""B3 人工复核表。汇总已校验的独立运行，原运行记录不回写。"""

import csv
from decimal import Decimal
from pathlib import Path


def observations(reference: dict, current: dict | None = None):
    """生成模板或本次对照。空白为尚未提供，null 为运行中不可定义。"""
    yield ["字段", "单位", "首份", "本次验证", "本次减首份"]

    def row(name, unit, a, b, scale=1, diff=True):
        change = ""
        if current is not None and diff:
            change = "不适用" if a is None or b is None else (
                (Decimal(str(b)) - Decimal(str(a))) * scale
            )
        return [name, unit, "null" if a is None else a,
                "" if current is None else ("null" if b is None else b), change]

    for name in ("run_id", "assign_hash"):
        yield row(name, "标识", reference[name], current and current[name], diff=False)
    for name, unit in (
        ("T95_s", "s"), ("T100_s", "s"), ("peak_density", "人/m²"),
        ("high_risk_duration_s", "s"), ("gate_gini", "无量纲"),
        ("guide_coverage", "比例，差值为百分点"),
        ("effective_compliance", "比例，差值为百分点"),
    ):
        scale = 100 if name in {"guide_coverage", "effective_compliance"} else 1
        yield row(name, unit, reference[name], current and current[name], scale)
    for group in ("served_by_gate", "served_by_mode"):
        for key, value in reference[group].items():
            yield row(f"{group}.{key}", "人", value, current and current[group][key])
    yield row("合计吸收", "人", sum(reference["served_by_mode"].values()),
              current and sum(current["served_by_mode"].values()))

    def ranked(run):
        return {item["edge_id"]: (i, item["travel_time_share"])
                for i, item in enumerate(run["bottleneck_top3"] or [], 1)}

    base = ranked(reference)
    other = ranked(current) if current is not None else {}
    for key in dict.fromkeys([*base, *other]):
        i, a = base.get(key, (None, None))
        j, b = other.get(key, (None, None))
        yield row(f"bottleneck_top3.{key}.名次", "名次", i, j, diff=False)
        yield row(f"bottleneck_top3.{key}.travel_time_share",
                  "比例，差值为百分点", a, b, 100)
    if not base and not other:
        yield row("bottleneck_top3", "无可比边", reference["bottleneck_top3"],
                  current and current["bottleneck_top3"], diff=False)


def write_table(path: Path, reference: dict, current: dict | None = None):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerows(observations(reference, current))
