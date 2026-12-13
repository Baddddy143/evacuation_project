#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""散场 · 绕行上限护栏（M3 / W4）

公平性硬约束：分配步行时间 ≤ 1.2 × 默认路径步行时间。

本模块只做判定与审计，不是优化器：
  - classify()      给出 COMPLIANT / EXCEEDED（正式判定）
  - scale_to_cap()  把超限时间“缩放到上限”，给出 SCALED 审计值；
                    明确标 hard_feasible=false，绝不能把 SCALED 当可行解
  - split_legs()    把总时间拆成“区→门”与“门→汇点”两段，定位超限段

在 LP 里，超限 OD 的处理是 x=0（变量上界），不是罚函数。
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Optional, Sequence


COMPLIANT = "COMPLIANT"
EXCEEDED = "EXCEEDED"
SCALED = "SCALED"
TOL = 1e-9


def _positive(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} 必须是有限正数，收到 {value!r}")
    return value


def classify(default_s: float, assigned_s: float, limit: float = 1.2) -> dict:
    """正式判定。恰好等于 1.2 倍算 COMPLIANT（与 kernel_api §4 一致）。"""

    d = _positive(default_s, "default_s")
    a = _positive(assigned_s, "assigned_s")
    cap = limit * d
    ratio = a / d
    status = COMPLIANT if a <= cap + TOL else EXCEEDED
    return {
        "status": status,
        "default_s": d,
        "assigned_s": a,
        "limit": float(limit),
        "cap_s": cap,
        "ratio": ratio,
        "excess_s": max(0.0, a - cap),
        "within_limit": status == COMPLIANT,
        "hard_constraint": True,
        "lp_action": "allow" if status == COMPLIANT else "x=0",
        "note": "硬约束：超限 OD 在 LP 中固定为 0；不允许用罚函数替代",
    }


def scale_to_cap(default_s: float, assigned_s: float, limit: float = 1.2) -> dict:
    """把超限路径的时间投影到上限。

    SCALED 只是审计/出图用的“上限投影值”，**不改变物理路径**，因此
    hard_feasible=false。LP 不能使用这个值把超限 OD 变成可行 OD。
    """

    base = classify(default_s, assigned_s, limit)
    if base["status"] == COMPLIANT:
        return {
            **base,
            "status": COMPLIANT,
            "scaled_s": base["assigned_s"],
            "scale_factor": 1.0,
            "hard_feasible": True,
            "note": "未超限，无需缩放",
        }
    return {
        **base,
        "status": SCALED,
        "scaled_s": base["cap_s"],
        "scale_factor": base["cap_s"] / base["assigned_s"],
        "original_assigned_s": base["assigned_s"],
        "hard_feasible": False,
        "note": "上限投影，仅用于审计；物理路径仍超限，LP 中该 OD 固定 x=0",
    }


def split_legs(
    default_leg_a_s: float,
    default_leg_b_s: float,
    assigned_leg_a_s: float,
    assigned_leg_b_s: float,
    limit: float = 1.2,
) -> dict:
    """把总时间拆成两段，逐段对照“默认段 × 1.2”。

    注意：正式约束是**总时间** ≤ 1.2 × 总默认时间；逐段判定更严格，
    只用于定位是哪一段把总时间拉高（换门还是换汇点）。
    """

    da = _positive(default_leg_a_s, "default_leg_a_s")
    db = _positive(default_leg_b_s, "default_leg_b_s")
    aa = _positive(assigned_leg_a_s, "assigned_leg_a_s")
    ab = _positive(assigned_leg_b_s, "assigned_leg_b_s")
    d = da + db
    a = aa + ab
    total = classify(d, a, limit)
    legs = []
    for name, d_leg, a_leg in (("zone_to_gate", da, aa), ("gate_to_sink", db, ab)):
        cap = limit * d_leg
        over = max(0.0, a_leg - cap)
        legs.append(
            {
                "leg": name,
                "default_s": d_leg,
                "assigned_s": a_leg,
                "cap_s": cap,
                "ratio": a_leg / d_leg,
                "status": COMPLIANT if a_leg <= cap + TOL else EXCEEDED,
                "reduction_needed_s": over,
            }
        )
    over_legs = [leg["leg"] for leg in legs if leg["status"] == EXCEEDED]
    return {
        "status": total["status"],
        "default_total_s": d,
        "assigned_total_s": a,
        "cap_total_s": total["cap_s"],
        "total_ratio": total["ratio"],
        "total_excess_s": total["excess_s"],
        "legs": legs,
        "over_legs": over_legs,
        "leg_diagnostic_is_stricter": True,
        "note": (
            "逐段判定只用于定位超限来源；正式判定仍看总时间。"
            "若总时间超限，优先重排 over_legs 中的那一段（换门或换汇点）。"
        ),
    }


def _print_case(title: str, default_s: float, assigned_s: float, limit: float) -> None:
    print(f"\n[{title}] default={default_s:g}s assigned={assigned_s:g}s limit={limit:g}")
    verdict = classify(default_s, assigned_s, limit)
    print(
        f"[{COMPLIANT} 参考] 反事实 assigned={default_s * 1.1:g}s ratio=1.100000 "
        f"cap={verdict['cap_s']:g}s"
    )
    print(
        f"[input] assigned={assigned_s:g}s ratio={verdict['ratio']:.6f} "
        f"cap={verdict['cap_s']:g}s excess={verdict['excess_s']:g}s status={verdict['status']}"
    )
    scaled = scale_to_cap(default_s, assigned_s, limit)
    orig = scaled.get("original_assigned_s", scaled["assigned_s"])
    print(
        f"[{SCALED}] assigned={orig:g}s "
        f"→ capped={scaled['scaled_s']:g}s scale={scaled['scale_factor']:.9f} "
        f"hard_feasible={scaled['hard_feasible']}"
    )
    print(f"[formal] {verdict['status']} lp_action={verdict['lp_action']}")


def run_demo(limit: float) -> int:
    print("[detour_check] 公平性硬约束：分配步行时间 ≤ 1.2 × 默认路径；等于允许")
    _print_case("case A 合规", 200.0, 220.0, limit)
    _print_case("case B 超限 1.30", 200.0, 260.0, limit)
    _print_case("case C 边界 1.20", 200.0, 240.0, limit)

    print("\n[split] 同一超限路径拆成两段：默认 80+120=200，分配 100+160=260")
    s = split_legs(80, 120, 100, 160, limit)
    print(f"[split] total={s['assigned_total_s']:g}s ratio={s['total_ratio']:.6f} "
          f"cap={s['cap_total_s']:g}s status={s['status']}")
    for leg in s["legs"]:
        print(
            f"[split] {leg['leg']:14s} default={leg['default_s']:g}s "
            f"assigned={leg['assigned_s']:g}s cap={leg['cap_s']:g}s "
            f"ratio={leg['ratio']:.6f} {leg['status']} "
            f"need_cut={leg['reduction_needed_s']:g}s"
        )
    print(f"[split] over_legs={s['over_legs']}；总超限 20s，两段各超 4s/16s")
    print("[split] 处理：换汇点使 gate_to_sink 160→140，总 240s=1.2 倍；"
          "再换门使 zone_to_gate 100→96，两段都合规")

    print("\n[self-test]")
    assert classify(200, 240, 1.2)["status"] == COMPLIANT
    assert classify(200, 240.0001, 1.2)["status"] == EXCEEDED
    sc = scale_to_cap(200, 260, 1.2)
    assert sc["status"] == SCALED and abs(sc["scaled_s"] - 240) < 1e-12
    assert abs(sc["scale_factor"] - 240 / 260) < 1e-12
    assert abs(sc["excess_s"] - 20) < 1e-12
    assert sc["hard_feasible"] is False
    sp = split_legs(80, 120, 100, 160, 1.2)
    assert abs(sp["cap_total_s"] - 240) < 1e-12
    assert sp["over_legs"] == ["zone_to_gate", "gate_to_sink"]
    assert abs(sp["legs"][0]["reduction_needed_s"] - 4) < 1e-12
    assert abs(sp["legs"][1]["reduction_needed_s"] - 16) < 1e-12
    print("[self-test] PASS")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="绕行上限 1.2 的硬判定（合成示例）")
    parser.add_argument("--demo", action="store_true", help="三态 + 分段示例")
    parser.add_argument("--default", type=float, default=None, help="默认路径步行时间 s")
    parser.add_argument("--assigned", type=float, default=None, help="分配路径步行时间 s")
    parser.add_argument("--limit", type=float, default=1.2, help="上限倍数，默认 1.2")
    parser.add_argument("--legs", nargs=4, type=float, default=None,
                        metavar=("D_A", "D_B", "A_A", "A_B"),
                        help="两段默认/分配时间：D_A D_B A_A A_B")
    args = parser.parse_args(argv)
    if args.demo or (args.default is None and args.assigned is None):
        return run_demo(args.limit)
    if args.default is None or args.assigned is None:
        parser.error("--default 与 --assigned 必须同时给")
    _print_case("input", args.default, args.assigned, args.limit)
    if args.legs:
        s = split_legs(*args.legs, args.limit)
        print(json.dumps(s, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
