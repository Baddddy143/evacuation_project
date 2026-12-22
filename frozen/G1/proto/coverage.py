#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""散场 · 覆盖到服从率（M3 / W5）

输入：点位坐标集 + 分区人口分布（质心或网格）
输出：cov_z（30 m 内被覆盖的人口比例）、c_z = c0 + (1-c0)·cov_z

边界口径：
  - 距离恰好等于 30 m 算覆盖（≤，含边界）
  - cov=0 → c_z=c0；cov=1 → c_z=1.0（精确，不做浮点近似）
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


EARTH_R_M = 6371008.8


def distance_m(a: Tuple[float, float], b: Tuple[float, float], crs: str = "xy") -> float:
    """crs='xy' 按米；crs='wgs84' 按经纬度 haversine。"""

    if crs == "xy":
        return math.hypot(a[0] - b[0], a[1] - b[1])
    if crs != "wgs84":
        raise ValueError(f"未知 crs: {crs!r}（只支持 xy / wgs84）")
    lon1, lat1 = math.radians(a[0]), math.radians(a[1])
    lon2, lat2 = math.radians(b[0]), math.radians(b[1])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_R_M * math.asin(math.sqrt(min(1.0, h)))


def compliance(cov: float, c0: float = 0.3) -> float:
    """c_z = c0 + (1-c0)·cov，边界值精确。"""

    cov = float(cov)
    c0 = float(c0)
    if not (0.0 <= cov <= 1.0):
        raise ValueError(f"cov 必须在 [0,1]，收到 {cov!r}")
    if not (0.0 <= c0 <= 1.0):
        raise ValueError(f"c0 必须在 [0,1]，收到 {c0!r}")
    if cov == 0.0:
        return c0
    if cov == 1.0:
        return 1.0
    return round(c0 + (1.0 - c0) * cov, 12)


def _units(zone: dict) -> List[dict]:
    if "cells" in zone:
        return list(zone["cells"])
    return [{"x": zone["x"], "y": zone["y"], "pop": zone["pop"]}]


def _nearest_covering_point(
    unit: dict, points: Sequence[dict], crs: str
) -> Optional[Tuple[float, dict]]:
    best: Optional[Tuple[float, dict]] = None
    for p in points:
        radius = float(p.get("radius_m", 30.0))
        d = distance_m((unit["x"], unit["y"]), (p["x"], p["y"]), crs)
        if d <= radius + 1e-9:
            if best is None or (d, p["point_id"]) < (best[0], best[1]["point_id"]):
                best = (d, p)
    return best


def coverage_for_zones(
    zones: Sequence[dict],
    points: Sequence[dict],
    c0: float = 0.3,
    crs: str = "xy",
    radius_m: float = 30.0,
) -> List[dict]:
    """逐区算 cov_z、c_z、覆盖人数与最近覆盖点位。"""

    rows = []
    for zone in zones:
        units = _units(zone)
        total = sum(float(u["pop"]) for u in units)
        if total <= 0:
            raise ValueError(f"区 {zone.get('zone_id')} 人口必须为正")
        covered = 0.0
        nearest = None
        for u in units:
            hit = _nearest_covering_point(u, points, crs)
            if hit is not None:
                covered += float(u["pop"])
                if nearest is None or (hit[0], hit[1]["point_id"]) < (nearest[0], nearest[1]["point_id"]):
                    nearest = hit
        cov = covered / total
        # 浮点收口：9/25 这类比例保留可复核值
        cov = round(cov, 12)
        rows.append(
            {
                "zone_id": zone["zone_id"],
                "pop": int(round(total)),
                "covered_pop": int(round(covered)),
                "cov_z": cov,
                "c0": float(c0),
                "c_z": compliance(cov, c0),
                "guide_point_id": nearest[1]["point_id"] if nearest else None,
                "crs": crs,
                "radius_m": radius_m,
            }
        )
    return rows


def select_points(
    zones: Sequence[dict],
    points: Sequence[dict],
    budget: int = 20,
    crs: str = "xy",
) -> List[dict]:
    """预算小于候选数时，贪心最大化覆盖人口；候选≤预算则全选。"""

    if budget <= 0:
        return []
    if len(points) <= budget:
        return list(points)
    selected: List[dict] = []
    remaining = list(points)
    # 预计算每个 unit 到每个点的覆盖关系
    units = []
    for z in zones:
        for u in _units(z):
            units.append((z["zone_id"], u))
    covered = [False] * len(units)
    for _ in range(budget):
        best = None
        for p in remaining:
            gain = 0.0
            for i, (_, u) in enumerate(units):
                if covered[i]:
                    continue
                if distance_m((u["x"], u["y"]), (p["x"], p["y"]), crs) <= float(p.get("radius_m", 30.0)) + 1e-9:
                    gain += float(u["pop"])
            key = (gain, p["point_id"])
            if best is None or key > best[0]:
                best = (key, p)
        if best is None or best[0][0] <= 0:
            break
        p = best[1]
        selected.append(p)
        remaining.remove(p)
        for i, (_, u) in enumerate(units):
            if not covered[i] and distance_m((u["x"], u["y"]), (p["x"], p["y"]), crs) <= float(p.get("radius_m", 30.0)) + 1e-9:
                covered[i] = True
    return selected


def c0_table(covs: Sequence[float] = (0.0, 0.25, 0.5, 0.75, 1.0),
             c0s: Sequence[float] = (0.1, 0.3, 0.5)) -> List[dict]:
    rows = []
    for c0 in c0s:
        for cov in covs:
            rows.append({"c0": c0, "cov_z": cov, "c_z": compliance(cov, c0)})
    return rows


def _boundary_demo() -> int:
    zones = [{"zone_id": "ZB0", "x": 0.0, "y": 0.0, "pop": 100}]
    print("[boundary] 距离恰好 30.000000 m（含边界）")
    p30 = [{"point_id": "P30", "x": 30.0, "y": 0.0, "radius_m": 30.0}]
    r30 = coverage_for_zones(zones, p30, c0=0.3)
    print(f"  d=30.000000 cov={r30[0]['cov_z']} c_z={r30[0]['c_z']} (期望 1 / 1.0)")
    print("[boundary] 距离 30.000001 m（超出边界）")
    p31 = [{"point_id": "P31", "x": 30.000001, "y": 0.0, "radius_m": 30.0}]
    r31 = coverage_for_zones(zones, p31, c0=0.3)
    print(f"  d=30.000001 cov={r31[0]['cov_z']} c_z={r31[0]['c_z']} (期望 0 / 0.3)")
    assert r30[0]["cov_z"] == 1.0 and r30[0]["c_z"] == 1.0
    assert r31[0]["cov_z"] == 0.0 and r31[0]["c_z"] == 0.3
    assert compliance(0.0, 0.3) == 0.3
    assert compliance(1.0, 0.3) == 1.0
    return 0


def _grid_demo(c0: float = 0.3) -> int:
    zones = []
    points = []
    for i in range(16):
        bx = (i % 4) * 100.0
        by = (i // 4) * 100.0
        cells = [
            {"x": bx + 20.0 * c, "y": by + 20.0 * r, "pop": 25}
            for r in range(5)
            for c in range(5)
        ]
        zones.append({"zone_id": f"Z{i + 1:02d}", "cells": cells})
        points.append(
            {"point_id": f"GP_{i + 1:02d}", "x": bx + 40.0, "y": by + 40.0,
             "radius_m": 30.0, "standing_staff": 2}
        )
    for i in range(4):
        bx = i * 100.0
        points.append(
            {"point_id": f"GP_{17 + i:02d}", "x": bx + 0.0, "y": 0.0,
             "radius_m": 30.0, "standing_staff": 2}
        )
    print(f"[grid] zones=16 cells/zone=25 pop/cell=25 total=10000 points={len(points)} radius=30m")
    rows = coverage_for_zones(zones, points, c0=c0)
    print("[grid] zone pop covered cov_z c_z guide_point")
    for r in rows:
        print(
            f"       {r['zone_id']} {r['pop']:5d} {r['covered_pop']:5d} "
            f"{r['cov_z']:.6f} {r['c_z']:.6f} {r['guide_point_id']}"
        )
    covered = sum(r["covered_pop"] for r in rows)
    print(f"[grid] 覆盖人口合计={covered} / 10000 = {covered / 10000:.6f}")
    return 0


def run_demo(c0: float = 0.3) -> int:
    print("[coverage] 30 m 半径；距离按 ≤ 判覆盖；c_z=c0+(1-c0)·cov_z")
    _boundary_demo()
    print()
    _grid_demo(c0)
    print()
    print("[c0 table] c0 cov_z c_z")
    for row in c0_table():
        print(f"           {row['c0']:.1f}  {row['cov_z']:.2f}  {row['c_z']:.6f}")
    print("[self-test]")
    assert compliance(0.0, 0.3) == 0.3
    assert compliance(1.0, 0.3) == 1.0
    assert abs(compliance(0.5, 0.3) - 0.65) < 1e-12
    assert abs(compliance(0.25, 0.1) - 0.325) < 1e-12
    print("[self-test] PASS")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="30 m 覆盖 → cov_z → c_z（合成示例）")
    parser.add_argument("--demo", action="store_true", help="边界 + 网格 + c0 三档")
    parser.add_argument("--c0", type=float, default=0.3, help="网格表的 c0，默认 0.3")
    args = parser.parse_args(argv)
    if not args.demo:
        parser.print_help()
        return 2
    if args.c0 != 0.3:
        print(f"[note] --c0={args.c0} 只影响网格表的 c_z；边界验收仍用 0.3")
    return run_demo(args.c0)


if __name__ == "__main__":
    sys.exit(main())
