#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""散场 · 分配器 LP 原型（M3 / W3 / W6）

只使用合成数据（synthetic=true）；不读 data/、sim/，不写 results/。
按 D021 读取 config/config.yaml 的文件字节作为 config_hash（可用 --config 指定）。

主路径：OR-Tools GLOP 解 320 变量 LP。
后备路径：环境缺少 OR-Tools 时，用同模型的纯 Python 两阶段单纯形求解，
          仅用于本机复现；两条路径输出同一 LP（状态、目标、流量）。

约束编号与 docs/assign_model.md 一一对应：
  C1  Σ_{g,s} x[z,g,s] = pop[z]                  （16 条）
  C2  Σ_{z,s} x[z,g,s] ≤ C_g × T                 （4 条）
  C3  Σ_{z,g} x[z,g,s] ≤ μ_s × T                 （5 条）
  C4  w[z,g] + v[g,s] > 1.2 × D[z] 的 OD 固定为 0（变量上界，不是罚函数）
  OBJ Σ (w + v + W_s) × x
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import secrets
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

try:  # 主路径。缺依赖时退回内置单纯形，保证本机可复现。
    from ortools.linear_solver import pywraplp

    HAS_ORTOOLS = True
except Exception:  # pragma: no cover - 依赖缺失时走后备路径
    pywraplp = None
    HAS_ORTOOLS = False


ROOT = Path(__file__).resolve().parents[1]
_ASSIGN_IDS: set = set()
ZONE_IDS = [f"Z{i:02d}" for i in range(1, 17)]
GATE_IDS = ["G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2"]
SINK_TYPES = ["metro", "bus", "taxi", "lodging", "walk_home"]
MODE_BY_TYPE = {
    "metro": "metro",
    "bus": "bus",
    "taxi": "taxi",
    "lodging": "lodging",
    "walk_home": "home",
}


# ---------------------------------------------------------------------------
# 1. 合成场景
# ---------------------------------------------------------------------------


def build_synthetic_scenario(clearance_time_s: float = 1800.0) -> dict:
    """16×4×5 合成场景。所有参数都是模型假设，标 synthetic=true。

    几何结构：4 个区组分别默认去 4 个门；门与汇点按环形相邻关系给出
    步行时间。能力参数刻意让北门、公交、出租车接近满载，使 LP 必须
    在 1.2 倍绕行上限内重分配。
    """

    groups = {
        "G_NORTH": ["Z01", "Z02", "Z03", "Z04"],
        "G_SOUTH": ["Z05", "Z06", "Z07", "Z08"],
        "G_INNER_1": ["Z09", "Z10", "Z11", "Z12"],
        "G_INNER_2": ["Z13", "Z14", "Z15", "Z16"],
    }
    pops = {
        "Z01": 700, "Z02": 750, "Z03": 750, "Z04": 800,
        "Z05": 500, "Z06": 500, "Z07": 500, "Z08": 500,
        "Z09": 600, "Z10": 600, "Z11": 650, "Z12": 650,
        "Z13": 600, "Z14": 600, "Z15": 650, "Z16": 650,
    }
    assert sum(pops.values()) == 10000
    own_times = [60.0, 80.0, 100.0, 120.0]

    # 门的环形顺序，用于算“跨几个门”
    ring = ["G_NORTH", "G_INNER_1", "G_SOUTH", "G_INNER_2"]
    ring_pos = {g: i for i, g in enumerate(ring)}

    def hop(a: str, b: str) -> int:
        d = abs(ring_pos[a] - ring_pos[b])
        return min(d, 4 - d)

    zones = []
    for gate, zs in groups.items():
        for i, z in enumerate(zs):
            zones.append(
                {
                    "zone_id": z,
                    "pop": pops[z],
                    "default_gate": gate,
                    "level": "1F",
                    "status": "SYNTHETIC",
                }
            )

    # 门→汇点步行时间（s）。每扇门有一个“最近”的主汇点。
    gate_sink_walk = {
        "G_NORTH": {"metro": 90.0, "bus": 110.0, "taxi": 130.0, "lodging": 150.0, "walk_home": 170.0},
        "G_SOUTH": {"metro": 130.0, "bus": 90.0, "taxi": 110.0, "lodging": 110.0, "walk_home": 150.0},
        "G_INNER_1": {"metro": 120.0, "bus": 100.0, "taxi": 120.0, "lodging": 140.0, "walk_home": 90.0},
        "G_INNER_2": {"metro": 160.0, "bus": 140.0, "taxi": 90.0, "lodging": 110.0, "walk_home": 130.0},
    }
    zone_gate_walk: Dict[Tuple[str, str], float] = {}
    for gate, zs in groups.items():
        for i, z in enumerate(zs):
            for g2 in GATE_IDS:
                zone_gate_walk[(z, g2)] = own_times[i] + 30.0 * hop(gate, g2)

    gates = [
        {"gate_id": "G_NORTH", "capacity_persons_per_s": 1.55, "width_m": 1.29,
         "flow_per_m_s": 1.2, "status": "SYNTHETIC"},
        {"gate_id": "G_SOUTH", "capacity_persons_per_s": 1.65, "width_m": 1.375,
         "flow_per_m_s": 1.2, "status": "SYNTHETIC"},
        {"gate_id": "G_INNER_1", "capacity_persons_per_s": 1.70, "width_m": 1.417,
         "flow_per_m_s": 1.2, "status": "SYNTHETIC"},
        {"gate_id": "G_INNER_2", "capacity_persons_per_s": 1.75, "width_m": 1.458,
         "flow_per_m_s": 1.2, "status": "SYNTHETIC"},
    ]

    sinks = [
        {"sink_id": "S_METRO", "type": "metro", "capacity": 1200,
         "service_rate": 2.0, "batch_size": 1200, "headway": 600.0, "status": "SYNTHETIC"},
        {"sink_id": "S_BUS", "type": "bus", "capacity": 120,
         "service_rate": 1.0, "batch_size": 60, "headway": 60.0, "status": "SYNTHETIC"},
        {"sink_id": "S_TAXI", "type": "taxi", "capacity": 30,
         "service_rate": 1.0, "batch_size": None, "headway": None, "status": "SYNTHETIC"},
        {"sink_id": "S_LODGING", "type": "lodging", "capacity": 60,
         "service_rate": 0.4, "batch_size": None, "headway": None, "status": "SYNTHETIC"},
        {"sink_id": "S_WALK_HOME", "type": "walk_home", "capacity": 300,
         "service_rate": 2.2, "batch_size": None, "headway": None, "status": "SYNTHETIC"},
    ]
    sink_by_type = {s["type"]: s for s in sinks}

    # 默认路径：默认门出发，取最近汇点；tie 按 sink_id 码点序。
    default_paths = {}
    for z in zones:
        g = z["default_gate"]
        best = sorted(
            sinks,
            key=lambda s: (gate_sink_walk[g][s["type"]], s["sink_id"]),
        )[0]
        walk = zone_gate_walk[(z["zone_id"], g)] + gate_sink_walk[g][best["type"]]
        default_paths[z["zone_id"]] = {
            "default_gate": g,
            "default_sink_id": best["sink_id"],
            "default_mode": MODE_BY_TYPE[best["type"]],
            "default_walk_time_s": walk,
            "route_id": f"R:{z['zone_id']}:{g}:{MODE_BY_TYPE[best['type']]}",
            "status": "SYNTHETIC",
        }

    # 合成覆盖：cov_z 取 0/0.25/0.5/0.75/1 五档，便于核对 c_z。
    cov_pattern = [0.0, 0.25, 0.5, 0.75, 1.0]
    coverage = {}
    for i, z in enumerate(zones):
        cov = cov_pattern[i % len(cov_pattern)]
        covered_pop = int(round(z["pop"] * cov))
        cov_exact = covered_pop / z["pop"]
        coverage[z["zone_id"]] = {
            "covered_pop": covered_pop,
            "cov_z": cov_exact,
            "c_z": 0.3 + 0.7 * cov_exact,
            "guide_point_id": f"GP_{i + 1:02d}" if cov > 0 else None,
            "status": "SYNTHETIC",
        }

    scenario = {
        "scenario_id": "SYNTH",
        "synthetic": True,
        "data_status": "synthetic",
        "clearance_time_s": float(clearance_time_s),
        "detour_limit": 1.2,
        "c0": 0.3,
        "zones": zones,
        "gates": gates,
        "sinks": sinks,
        "zone_gate_walk": zone_gate_walk,
        "gate_sink_walk": {
            (g, sink_by_type[t]["sink_id"]): sec
            for g, row in gate_sink_walk.items()
            for t, sec in row.items()
        },
        "gate_sink_walk_by_type": {f"{g}:{t}": sec for g, row in gate_sink_walk.items() for t, sec in row.items()},
        "default_paths": default_paths,
        "coverage": coverage,
        "guide_point_budget": 20,
        "coverage_radius_m": 30.0,
    }
    return scenario


def scenario_lookup(scenario: dict) -> dict:
    return {
        "zones": {z["zone_id"]: z for z in scenario["zones"]},
        "gates": {g["gate_id"]: g for g in scenario["gates"]},
        "sinks": {s["sink_id"]: s for s in scenario["sinks"]},
        "sink_by_type": {s["type"]: s for s in scenario["sinks"]},
        "zone_gate": scenario["zone_gate_walk"],
        "gate_sink": scenario["gate_sink_walk"],
    }


def canonical_hash(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def graph_hash(scenario: dict) -> str:
    spec = {
        "zones": [(z["zone_id"], z["pop"], z["default_gate"]) for z in scenario["zones"]],
        "gates": [(g["gate_id"], g["capacity_persons_per_s"]) for g in scenario["gates"]],
        "sinks": [(s["sink_id"], s["type"], s["service_rate"], s["capacity"]) for s in scenario["sinks"]],
        "zone_gate_walk": [[k[0], k[1], v] for k, v in sorted(scenario["zone_gate_walk"].items())],
        "gate_sink_walk": [[k[0], k[1], v] for k, v in sorted(scenario["gate_sink_walk"].items())],
    }
    return canonical_hash(spec)


def param_fingerprint(scenario: dict, gate_scale: float = 1.0, sink_scale: float = 1.0) -> str:
    """内存参数指纹；只用于 audit，不作为 D021 的 config_hash。"""

    return canonical_hash(
        {
            "scenario_id": scenario["scenario_id"],
            "clearance_time_s": scenario["clearance_time_s"],
            "detour_limit": scenario["detour_limit"],
            "c0": scenario["c0"],
            "gate_scale": gate_scale,
            "sink_scale": sink_scale,
        }
    )


def load_config(path: str) -> dict:
    """读取实际配置文件字节并计算 D021 的 SHA-256；缺文件必须失败。"""

    p = Path(path)
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"E_CONFIG_MISSING: 找不到配置文件 {p}")
    raw = p.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"E_CONFIG_PARSE: {p}: {exc}") from exc
    try:
        relative = p.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        relative = p.name
    return {
        "path": str(p),
        "relative_path": relative,
        "hash": digest,
        "data": data,
    }


def apply_config(scenario: dict, info: dict) -> dict:
    """把配置文件的实际取值应用到场景；参数变化只进 audit.param_fingerprint。"""

    data = info["data"]
    total = sum(int(z["pop"]) for z in scenario["zones"])
    audience = int(data.get("audience", total))
    if audience != total:
        raise ValueError(f"E_CONFIG_AUDIENCE: audience={audience} != Σpop={total}")
    guidance = data.get("guidance") or {}
    c0 = float(guidance.get("c0", scenario["c0"]))
    if not 0.0 <= c0 <= 1.0:
        raise ValueError(f"E_CONFIG_C0: {c0}")
    detour = 1.0 + float(data.get("max_detour_fraction", scenario["detour_limit"] - 1.0))
    if detour <= 0:
        raise ValueError(f"E_CONFIG_DETOUR: {detour}")
    scenario["c0"] = c0
    scenario["detour_limit"] = detour
    scenario["coverage_radius_m"] = float(
        guidance.get("coverage_radius_m", scenario.get("coverage_radius_m", 30.0))
    )
    scenario["config"] = {
        "file": info["relative_path"],
        "file_sha256": info["hash"],
        "hash_source": "file_bytes_sha256",
    }
    scenario["config_hash"] = info["hash"]
    # 先确定整数覆盖人数，再计算 cov_z/c_z；build_assign 也用同一顺序。
    for z in scenario["zones"]:
        zid = z["zone_id"]
        pop = int(z["pop"])
        covered = int(scenario["coverage"][zid]["covered_pop"])
        cov = covered / pop
        scenario["coverage"][zid]["cov_z"] = cov
        scenario["coverage"][zid]["c_z"] = c0 + (1.0 - c0) * cov
    scenario["param_fingerprint"] = param_fingerprint(scenario, 1.0, 1.0)
    return scenario


# ---------------------------------------------------------------------------
# 2. 允许 OD（C4）与 LP 模型
# ---------------------------------------------------------------------------


def allowed_ods(scenario: dict) -> Dict[Tuple[str, str, str], float]:
    """返回 {(z,g,s): ratio}，只保留 w+v ≤ 1.2D 的 OD。"""

    look = scenario_lookup(scenario)
    out: Dict[Tuple[str, str, str], float] = {}
    for z in look["zones"]:
        dp = scenario["default_paths"].get(z)
        if not dp:
            raise ValueError(f"E_DEFAULT_PATH: 区 {z} 没有默认路径")
        d = float(dp["default_walk_time_s"])
        if d <= 0:
            d = 1.0
        for g in look["gates"]:
            w = scenario["zone_gate_walk"].get((z, g))
            if w is None or not math.isfinite(w) or w <= 0:
                continue
            for s in look["sinks"]:
                v = scenario["gate_sink_walk"].get((g, s))
                if v is None or not math.isfinite(v) or v <= 0:
                    continue
                ratio = (w + v) / d
                if ratio <= scenario["detour_limit"] + 1e-12:
                    # C4：只有 w+v ≤ 1.2D 的 OD 才进入模型；其余不创建变量 = 固定 0
                    out[(z, g, s)] = ratio
    return out


@dataclass
class LPModel:
    keys: List[Tuple]
    costs: List[float]
    rows: List[Tuple[Dict[int, float], str, float]] = field(default_factory=list)


def build_lp(
    scenario: dict,
    queue_wait: Optional[Dict[str, float]] = None,
    gate_scale: float = 1.0,
    sink_scale: float = 1.0,
    soft: bool = False,
    penalty: float = 0.0,
    relax_gate: bool = False,
    relax_sink: bool = False,
    clearance_time_s: Optional[float] = None,
    populations: Optional[Dict[str, int]] = None,
) -> Tuple[LPModel, dict]:
    """按 §3 建 LP。返回 (model, meta)。C2/C3 的 tags 在 meta 中。"""

    look = scenario_lookup(scenario)
    T = float(clearance_time_s if clearance_time_s is not None else scenario["clearance_time_s"])
    pops = populations or {z: int(look["zones"][z]["pop"]) for z in look["zones"]}
    allowed = allowed_ods(scenario)
    # C4：allowed_ods() 已排除超限 OD；这里不创建它们的变量，等价于 x=0（硬约束）
    queue_wait = queue_wait or {}
    od_keys = [("x", z, g, s) for (z, g, s) in sorted(allowed)]
    idx = {(z, g, s): i for i, (_, z, g, s) in enumerate(od_keys)}
    keys = list(od_keys)
    # OBJ: min Σ (w[z,g] + v[g,s] + W_s) · x[z,g,s]   [人·s]
    costs = []
    for _, z, g, s in od_keys:
        walk = scenario["zone_gate_walk"][(z, g)] + scenario["gate_sink_walk"][(g, s)]
        costs.append(walk + float(queue_wait.get(s, 0.0)))

    rows: List[Tuple[Dict[int, float], str, float]] = []
    row_tags: List[Tuple[str, str]] = []

    # C1: Σ_{g,s} x[z,g,s] = pop[z]
    for z in look["zones"]:
        coeffs = {idx[(z, g, s)]: 1.0 for (zz, g, s) in allowed if zz == z}
        rows.append((coeffs, "=", float(pops[z])))
        row_tags.append(("C1", z))

    # C2: Σ_{z,s} x[z,g,s] ≤ C_g × T
    big = float(sum(pops.values())) * 100.0
    for g in look["gates"]:
        cap = big if relax_gate else float(look["gates"][g]["capacity_persons_per_s"]) * gate_scale * T
        coeffs = {idx[(z, gg, s)]: 1.0 for (z, gg, s) in allowed if gg == g}
        rows.append((coeffs, "<=", cap))
        row_tags.append(("C2", g))

    # C3: Σ_{z,g} x[z,g,s] ≤ μ_s × T
    for s in look["sinks"]:
        cap = big if relax_sink else float(look["sinks"][s]["service_rate"]) * sink_scale * T
        coeffs = {idx[(z, g, ss)]: 1.0 for (z, g, ss) in allowed if ss == s}
        rows.append((coeffs, "<=", cap))
        row_tags.append(("C3", s))

    if soft:
        # 只放宽 C2/C3；C4 仍是硬约束。松弛变量进目标，不进 C1。
        n0 = len(keys)
        gate_row_start = len(look["zones"])
        sink_row_start = gate_row_start + len(look["gates"])
        for i, g in enumerate(look["gates"]):
            j = n0 + i
            keys.append(("over_gate", g))
            costs.append(penalty)
            row = rows[gate_row_start + i][0]
            row[j] = -1.0
        for i, s in enumerate(look["sinks"]):
            j = n0 + len(look["gates"]) + i
            keys.append(("over_sink", s))
            costs.append(penalty)
            row = rows[sink_row_start + i][0]
            row[j] = -1.0

    meta = {
        "T": T,
        "pops": pops,
        "gate_caps": {
            g: (big if relax_gate else look["gates"][g]["capacity_persons_per_s"] * gate_scale * T)
            for g in look["gates"]
        },
        "sink_caps": {
            s: (big if relax_sink else look["sinks"][s]["service_rate"] * sink_scale * T)
            for s in look["sinks"]
        },
        "allowed": allowed,
        "row_tags": row_tags,
        "gate_scale": gate_scale,
        "sink_scale": sink_scale,
        "soft": soft,
        "penalty": penalty,
    }
    return LPModel(keys=keys, costs=costs, rows=rows), meta


# ---------------------------------------------------------------------------
# 3. 求解器：OR-Tools GLOP（主）+ 纯 Python 两阶段单纯形（后备）
# ---------------------------------------------------------------------------


def solve_lp(model: LPModel, prefer_ortools: bool = True) -> dict:
    t0 = time.perf_counter()
    if prefer_ortools and HAS_ORTOOLS:
        status, vals = _solve_ortools(model)
        backend = "ortools-glop"
    else:
        status, vals = _solve_simplex(model)
        backend = "builtin-simplex"
    elapsed = (time.perf_counter() - t0) * 1000.0
    return {"status": status, "values": vals, "backend": backend, "solve_ms": elapsed}


def _solve_ortools(model: LPModel) -> Tuple[str, List[float]]:
    solver = pywraplp.Solver.CreateSolver("GLOP")
    if solver is None:
        raise RuntimeError("OR-Tools 未提供 GLOP 求解器")
    solver.SetTimeLimit(5000)
    variables = [solver.NumVar(0.0, solver.infinity(), str(k)) for k in model.keys]
    for coeffs, sense, rhs in model.rows:
        if sense == "<=":
            ct = solver.Constraint(-solver.infinity(), rhs)
        else:
            ct = solver.Constraint(rhs, rhs)
        for j, v in coeffs.items():
            ct.SetCoefficient(variables[j], v)
    obj = solver.Objective()
    for j, c in enumerate(model.costs):
        obj.SetCoefficient(variables[j], c)
    obj.SetMinimization()
    code = solver.Solve()
    status_map = {
        pywraplp.Solver.OPTIMAL: "OPTIMAL",
        pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
        pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
        pywraplp.Solver.ABNORMAL: "ABNORMAL",
        pywraplp.Solver.NOT_SOLVED: "NOT_SOLVED",
    }
    status = status_map.get(code, "NOT_SOLVED")
    if status == "OPTIMAL":
        return status, [v.solution_value() for v in variables]
    return status, [0.0] * len(model.keys)


TOL = 1e-9


def _solve_simplex(model: LPModel) -> Tuple[str, List[float]]:
    """两阶段单纯形。变量下界 0；≤ 行加松弛；每行加人工变量做 Phase I。"""

    m = len(model.rows)
    n = len(model.keys)
    if m == 0:
        return "OPTIMAL", [0.0] * n
    le_rows = [i for i, (_, sense, _) in enumerate(model.rows) if sense == "<="]
    n_slack = len(le_rows)
    n_art = m
    total = n + n_slack + n_art
    T = np.zeros((m, total + 1), dtype=float)
    for i, (coeffs, _, rhs) in enumerate(model.rows):
        for j, v in coeffs.items():
            T[i, j] = float(v)
        T[i, -1] = float(rhs)
    for k, i in enumerate(le_rows):
        T[i, n + k] = 1.0
    for i in range(m):
        T[i, n + n_slack + i] = 1.0
    basis = [n + n_slack + i for i in range(m)]

    # Phase I
    c1 = np.zeros(total)
    c1[n + n_slack:] = 1.0
    mask1 = np.ones(total, dtype=bool)
    T, basis, status, it1 = _simplex_loop(T, basis, c1, mask1)
    if status != "OPTIMAL":
        return status, [0.0] * n
    phase1_obj = float(sum(T[i, -1] for i, b in enumerate(basis) if b >= n + n_slack))
    if phase1_obj > 1e-6:
        return "INFEASIBLE", [0.0] * n

    # Phase II：人工变量不再进入
    c2 = np.zeros(total)
    for j, c in enumerate(model.costs):
        c2[j] = float(c)
    mask2 = np.ones(total, dtype=bool)
    mask2[n + n_slack:] = False
    T, basis, status, it2 = _simplex_loop(T, basis, c2, mask2)
    if status != "OPTIMAL":
        return status, [0.0] * n
    x = [0.0] * n
    for i, b in enumerate(basis):
        if b < n:
            x[b] = float(T[i, -1])
    return "OPTIMAL", x


def _simplex_loop(T: np.ndarray, basis: List[int], c: np.ndarray, enter_mask: np.ndarray):
    m, cols = T.shape
    N = cols - 1
    for it in range(50000):
        cB = c[basis]
        reduced = c - cB @ T[:, :N]
        candidates = np.where(enter_mask & (reduced < -1e-8))[0]
        if candidates.size == 0:
            return T, basis, "OPTIMAL", it
        j = int(candidates[0])  # Bland：最小下标，防循环
        col = T[:, j]
        valid = np.where(col > 1e-10)[0]
        if valid.size == 0:
            return T, basis, "UNBOUNDED", it
        ratios = T[valid, -1] / col[valid]
        rmin = float(np.min(ratios))
        ties = valid[np.abs(ratios - rmin) <= 1e-10]
        i = int(min(ties, key=lambda r: basis[int(r)]))
        pivot = T[i, j]
        if abs(pivot) < 1e-12:
            return T, basis, "ABNORMAL", it
        T[i, :] = T[i, :] / pivot
        for r in range(m):
            if r == i:
                continue
            factor = T[r, j]
            if abs(factor) > 1e-12:
                T[r, :] -= factor * T[i, :]
        basis[i] = j
    return T, basis, "ABNORMAL", 50000


# ---------------------------------------------------------------------------
# 4. 解的自检、排队估计、MSA、T95 代理
# ---------------------------------------------------------------------------


def x_dict(model: LPModel, values: Sequence[float]) -> Dict[Tuple[str, str, str], float]:
    out = {}
    for key, val in zip(model.keys, values):
        if key[0] == "x":
            out[(key[1], key[2], key[3])] = float(val)
    return out


def overflow_dict(model: LPModel, values: Sequence[float]) -> Dict[str, Dict[str, float]]:
    out = {"gate": {}, "sink": {}}
    for key, val in zip(model.keys, values):
        if key[0] == "over_gate":
            out["gate"][key[1]] = float(val)
        elif key[0] == "over_sink":
            out["sink"][key[1]] = float(val)
    return out


def sink_totals(x: Dict[Tuple[str, str, str], float], scenario: dict) -> Dict[str, float]:
    out = {s["sink_id"]: 0.0 for s in scenario["sinks"]}
    for (z, g, s), v in x.items():
        out[s] += v
    return out


def gate_totals(x: Dict[Tuple[str, str, str], float], scenario: dict) -> Dict[str, float]:
    out = {g["gate_id"]: 0.0 for g in scenario["gates"]}
    for (z, g, s), v in x.items():
        out[g] += v
    return out


def queue_oracle(
    x: Dict[Tuple[str, str, str], float], scenario: dict, T: Optional[float] = None
) -> Dict[str, float]:
    T = float(T if T is not None else scenario["clearance_time_s"])
    loads = sink_totals(x, scenario)
    out = {}
    for s in scenario["sinks"]:
        mu = float(s["service_rate"])
        if mu <= 0:
            out[s["sink_id"]] = 0.0
            continue
        rho = loads[s["sink_id"]] / (mu * T)
        if rho <= 0:
            out[s["sink_id"]] = 0.0
            continue
        rho = min(rho, 0.98)
        out[s["sink_id"]] = rho / (2.0 * mu * (1.0 - rho))
    return out


def walk_objective(x: Dict[Tuple[str, str, str], float], scenario: dict) -> float:
    total = 0.0
    for (z, g, s), v in x.items():
        total += v * (scenario["zone_gate_walk"][(z, g)] + scenario["gate_sink_walk"][(g, s)])
    return total


def queue_objective(x: Dict[Tuple[str, str, str], float], W: Dict[str, float]) -> float:
    total = 0.0
    loads: Dict[str, float] = {}
    for (z, g, s), v in x.items():
        loads[s] = loads.get(s, 0.0) + v
    for s, v in loads.items():
        total += v * float(W.get(s, 0.0))
    return total


def t95_proxy(x: Dict[Tuple[str, str, str], float], scenario: dict) -> float:
    """确定性流体代理：只用于 G1 原型演示 MSA 停止，不是正式 T95。"""

    look = scenario_lookup(scenario)
    completions: List[Tuple[float, float]] = []
    total = 0.0
    for s in look["sinks"]:
        mu = float(look["sinks"][s]["service_rate"])
        if mu <= 0:
            continue
        arrivals = []
        for (z, g, ss), v in x.items():
            if ss != s or v <= 0:
                continue
            walk = scenario["zone_gate_walk"][(z, g)] + scenario["gate_sink_walk"][(g, s)]
            arrivals.append((walk, v))
        arrivals.sort()
        busy = 0.0
        for arrival, qty in arrivals:
            start = max(arrival, busy)
            finish = start + qty / mu
            completions.append((finish, qty))
            busy = finish
            total += qty
    if total <= 0:
        return 0.0
    target = 0.95 * total
    cum = 0.0
    for finish, qty in sorted(completions):
        cum += qty
        if cum >= target - 1e-9:
            return float(finish)
    return float(sorted(completions)[-1][0])


def solve_assignment(
    scenario: dict,
    queue_wait: Optional[Dict[str, float]] = None,
    gate_scale: float = 1.0,
    sink_scale: float = 1.0,
    soft: bool = False,
    penalty: float = 0.0,
    relax_gate: bool = False,
    relax_sink: bool = False,
    clearance_time_s: Optional[float] = None,
    populations: Optional[Dict[str, int]] = None,
    prefer_ortools: bool = True,
) -> dict:
    model, meta = build_lp(
        scenario,
        queue_wait=queue_wait,
        gate_scale=gate_scale,
        sink_scale=sink_scale,
        soft=soft,
        penalty=penalty,
        relax_gate=relax_gate,
        relax_sink=relax_sink,
        clearance_time_s=clearance_time_s,
        populations=populations,
    )
    raw = solve_lp(model, prefer_ortools=prefer_ortools)
    x = x_dict(model, raw["values"]) if raw["status"] == "OPTIMAL" else {}
    over = overflow_dict(model, raw["values"]) if raw["status"] == "OPTIMAL" else {"gate": {}, "sink": {}}
    W = queue_wait or {}
    over_total = sum(over["gate"].values()) + sum(over["sink"].values())
    return {
        "status": raw["status"],
        "backend": raw["backend"],
        "solve_ms": raw["solve_ms"],
        "x": x,
        "over": over,
        "meta": meta,
        "walk_obj": walk_objective(x, scenario) if x else 0.0,
        "queue_obj": queue_objective(x, W) if x else 0.0,
        "penalty_obj": (float(penalty) * over_total) if x and soft else 0.0,
        "over_total": over_total,
        "objective": (
            walk_objective(x, scenario)
            + queue_objective(x, W)
            + (float(penalty) * over_total if soft else 0.0)
        )
        if x
        else 0.0,
    }


def run_msa(
    scenario: dict,
    max_rounds: int = 5,
    gate_scale: float = 1.0,
    sink_scale: float = 1.0,
    epsilon: float = 0.02,
) -> dict:
    """MSA：x^k = (1-1/k)x^{k-1} + (1/k)y^k；k=1 时 x^1=y^1。"""

    x_prev: Dict[Tuple[str, str, str], float] = {}
    history = []
    converged = False
    t95_prev = None
    final = None
    W = {s["sink_id"]: 0.0 for s in scenario["sinks"]}
    all_keys = set()
    for k in range(1, max_rounds + 1):
        sol = solve_assignment(
            scenario, queue_wait=W, gate_scale=gate_scale, sink_scale=sink_scale
        )
        if sol["status"] != "OPTIMAL":
            return {"status": sol["status"], "history": history, "converged": False, "final": sol}
        y = sol["x"]
        all_keys |= set(y.keys())
        if k == 1:
            x = dict(y)
        else:
            x = {}
            for key in all_keys:
                x[key] = (1.0 - 1.0 / k) * x_prev.get(key, 0.0) + (1.0 / k) * y.get(key, 0.0)
        F = sink_totals(x, scenario)
        W = queue_oracle(x, scenario)
        t95 = t95_proxy(x, scenario)
        row = {
            "k": k,
            "status": sol["status"],
            "objective_prev_W": sol["objective"],
            "walk_obj": walk_objective(x, scenario),
            "queue_obj": queue_objective(x, W),
            "objective_final_W": walk_objective(x, scenario) + queue_objective(x, W),
            "T95_hat": t95,
            "T95_proxy": True,
            "sink_loads": F,
            "solve_ms": sol["solve_ms"],
        }
        history.append(row)
        if k >= 2 and t95_prev is not None and t95_prev > 0:
            if abs(t95 - t95_prev) / t95_prev < epsilon:
                converged = True
                x_prev = x
                final = sol
                break
        x_prev = x
        t95_prev = t95
        final = sol
    # 用最终 x 计算报告目标（W 取最终排队估计）
    W_final = queue_oracle(x_prev, scenario)
    return {
        "status": "OPTIMAL",
        "x": x_prev,
        "meta": final["meta"] if final else build_lp(scenario)[1],
        "W": W_final,
        "history": history,
        "converged": converged,
        "rounds": len(history),
        "T95_hat": history[-1]["T95_hat"] if history else 0.0,
        "walk_obj": walk_objective(x_prev, scenario),
        "queue_obj": queue_objective(x_prev, W_final),
        "objective": walk_objective(x_prev, scenario) + queue_objective(x_prev, W_final),
        "backend": final["backend"] if final else "n/a",
    }


def benefit_summary(scenario: dict, msa: dict) -> dict:
    """B 段收益口径：默认路径是否已是最快、受益区占比、收益上界。

    这里只做 LP/解析层面的核算，不替代 M2 仿真的 T95/密度结论。
    """

    look = scenario_lookup(scenario)
    T = float(scenario["clearance_time_s"])
    allowed = allowed_ods(scenario)
    per_zone = {z: [] for z in look["zones"]}
    for (z, g, s), ratio in allowed.items():
        per_zone[z].append((g, s, ratio))

    # 默认方案（A 段 default）：每区走自己的默认门/默认汇点
    default_x = {}
    for z, dp in scenario["default_paths"].items():
        default_x[(z, dp["default_gate"], dp["default_sink_id"])] = float(look["zones"][z]["pop"])
    default_gate_loads = gate_totals(default_x, scenario)
    default_sink_loads = sink_totals(default_x, scenario)
    default_overloads = {}
    for g, load in default_gate_loads.items():
        cap = float(look["gates"][g]["capacity_persons_per_s"]) * T
        if load > cap + 1e-9:
            default_overloads[f"gate:{g}"] = {"load": load, "cap": cap}
    for s, load in default_sink_loads.items():
        cap = float(look["sinks"][s]["service_rate"]) * T
        if load > cap + 1e-9:
            default_overloads[f"sink:{s}"] = {"load": load, "cap": cap}
    W_default = queue_oracle(default_x, scenario)
    default_walk = sum(
        float(look["zones"][z]["pop"]) * float(scenario["default_paths"][z]["default_walk_time_s"])
        for z in look["zones"]
    )
    default_queue = sum(
        float(look["zones"][z]["pop"]) * float(W_default[scenario["default_paths"][z]["default_sink_id"]])
        for z in look["zones"]
    )
    default_total = default_walk + default_queue

    # 恢复 C2/C3 可行所需的最小步行人时（W=0 的 LP）
    min_sol = solve_assignment(scenario, queue_wait={})
    min_walk = min_sol["walk_obj"] if min_sol["status"] == "OPTIMAL" else None
    min_extra_walk = (min_walk - default_walk) if min_walk is not None else None
    upper_bound = (default_queue - min_extra_walk) if min_extra_walk is not None else None

    x = msa["x"]
    W = msa["W"]
    rows = []
    for z in sorted(look["zones"]):
        pop = float(look["zones"][z]["pop"])
        dp = scenario["default_paths"][z]
        d_total = float(dp["default_walk_time_s"]) + float(W_default[dp["default_sink_id"]])
        walk = sum(
            v * (scenario["zone_gate_walk"][(z, g)] + scenario["gate_sink_walk"][(g, s)])
            for (zz, g, s), v in x.items()
            if zz == z
        )
        queue = sum(v * W[s] for (zz, g, s), v in x.items() if zz == z)
        o_total = (walk + queue) / pop if pop > 0 else 0.0
        min_allowed_walk = min(
            scenario["zone_gate_walk"][(z, g)] + scenario["gate_sink_walk"][(g, s)]
            for (g, s, _) in per_zone[z]
        )
        forced = any(
            v > 1e-9 and (g != dp["default_gate"] or s != dp["default_sink_id"])
            for (zz, g, s), v in x.items()
            if zz == z
        )
        rows.append(
            {
                "zone_id": z,
                "pop": pop,
                "default_total_s": d_total,
                "optimized_total_s": o_total,
                "delta_s": o_total - d_total,
                "has_faster_path": min_allowed_walk < float(dp["default_walk_time_s"]) - 1e-9,
                "forced_detour": forced,
                "allowed_od_count": len(per_zone[z]),
            }
        )

    improved = sum(1 for r in rows if r["delta_s"] < -1e-6)
    unchanged = sum(1 for r in rows if abs(r["delta_s"]) <= 1e-6)
    worse = sum(1 for r in rows if r["delta_s"] > 1e-6)
    faster = sum(1 for r in rows if r["has_faster_path"])
    forced = sum(1 for r in rows if r["forced_detour"])
    optimized_total = float(msa["objective"])
    benefit_ids = [r["zone_id"] for r in rows if r["delta_s"] < -1e-6]
    unchanged_ids = [r["zone_id"] for r in rows if abs(r["delta_s"]) <= 1e-6]
    worse_ids = [r["zone_id"] for r in rows if r["delta_s"] > 1e-6]
    forced_ids = [r["zone_id"] for r in rows if r["forced_detour"]]
    faster_ids = [r["zone_id"] for r in rows if r["has_faster_path"]]
    return {
        "allowed_ods": len(allowed),
        "allowed_total": 320,
        "allowed_share": round(len(allowed) / 320.0, 4),
        "zones": len(rows),
        "zones_with_multiple_od": sum(1 for z in per_zone if len(per_zone[z]) > 1),
        "min_od_per_zone": min(len(v) for v in per_zone.values()),
        "max_od_per_zone": max(len(v) for v in per_zone.values()),
        "zones_with_faster_path": faster,
        "faster_path_share": round(faster / max(1, len(rows)), 4),
        "benefit_zones_time": improved,
        "benefit_share_time": round(improved / max(1, len(rows)), 4),
        "benefit_zone_ids": benefit_ids,
        "unchanged_zones": unchanged,
        "unchanged_zone_ids": unchanged_ids,
        "worse_zones": worse,
        "worse_zone_ids": worse_ids,
        "forced_detour_zones": forced,
        "forced_detour_share": round(forced / max(1, len(rows)), 4),
        "forced_detour_ids": forced_ids,
        "faster_path_zone_ids": faster_ids,
        "default_feasible": len(default_overloads) == 0,
        "default_overloads": default_overloads,
        "default_walk_person_s": round(default_walk, 3),
        "default_queue_person_s": round(default_queue, 3),
        "default_total_person_s": round(default_total, 3),
        "optimized_walk_person_s": round(float(msa["walk_obj"]), 3),
        "optimized_queue_person_s": round(float(msa["queue_obj"]), 3),
        "optimized_total_person_s": round(optimized_total, 3),
        "benefit_person_s": round(default_total - optimized_total, 3),
        "min_feasible_walk_person_s": round(min_walk, 3) if min_walk is not None else None,
        "min_extra_walk_person_s": round(min_extra_walk, 3) if min_extra_walk is not None else None,
        "upper_bound_benefit_person_s": round(upper_bound, 3) if upper_bound is not None else None,
        "zone_rows": rows,
        "note": "受益区仅按总人时（步行+排队）比较；默认方案若不可行，其总人时不是可执行基线。",
    }


def print_benefit(b: dict) -> None:
    print(
        f"[benefit] allowed={b['allowed_ods']}/{b['allowed_total']} "
        f"({b['allowed_share']*100:.1f}%) zones_with_faster_path={b['zones_with_faster_path']}/{b['zones']} "
        f"benefit_zones_time={b['benefit_zones_time']}/{b['zones']} "
        f"forced_detour={b['forced_detour_zones']}/{b['zones']}"
    )
    if b["default_feasible"]:
        print("[benefit] default_plan_feasible=True (no C2/C3 overload)")
    else:
        items = ", ".join(
            f"{k}:{v['load']:.0f}/{v['cap']:.0f}"
            for k, v in sorted(b["default_overloads"].items())
        )
        print(f"[benefit] default_plan_feasible=False overloads={items}")
    print(
        f"[benefit] default_total={b['default_total_person_s']:.3f} "
        f"optimized_total={b['optimized_total_person_s']:.3f} "
        f"benefit={b['benefit_person_s']:+.3f} 人·s"
    )
    print(f"[benefit] benefit_ids={','.join(b['benefit_zone_ids']) or '-'}")
    print(f"[benefit] forced_ids={','.join(b['forced_detour_ids']) or '-'}")
    if b["min_extra_walk_person_s"] is not None:
        print(
            f"[benefit] min_feasible_walk={b['min_feasible_walk_person_s']:.3f} "
            f"min_extra_walk={b['min_extra_walk_person_s']:.3f} "
            f"upper_bound={b['upper_bound_benefit_person_s']:+.3f} 人·s"
        )


def check_solution(
    x: Dict[Tuple[str, str, str], float],
    scenario: dict,
    meta: Optional[dict] = None,
) -> dict:
    look = scenario_lookup(scenario)
    T = float(meta["T"]) if meta else float(scenario["clearance_time_s"])
    allowed = meta["allowed"] if meta else allowed_ods(scenario)
    caps_g = meta["gate_caps"] if meta else {
        g["gate_id"]: g["capacity_persons_per_s"] * T for g in scenario["gates"]
    }
    caps_s = meta["sink_caps"] if meta else {
        s["sink_id"]: s["service_rate"] * T for s in scenario["sinks"]
    }

    # C1
    c1_rows = []
    c1_max = 0.0
    for z in look["zones"]:
        load = sum(v for (zz, g, s), v in x.items() if zz == z)
        err = load - float(look["zones"][z]["pop"])
        c1_max = max(c1_max, abs(err))
        c1_rows.append((z, load, err))

    # C2
    g_load = gate_totals(x, scenario)
    c2_rows = []
    c2_max = 0.0
    c2_pass = True
    for g in look["gates"]:
        cap = float(caps_g[g])
        util = g_load[g] / cap if cap > 0 else float("inf")
        ok = g_load[g] <= cap + 1e-6
        c2_pass &= ok
        c2_max = max(c2_max, util)
        c2_rows.append({"gate_id": g, "load": g_load[g], "cap": cap, "util": util, "pass": ok})

    # C3
    s_load = sink_totals(x, scenario)
    c3_rows = []
    c3_max = 0.0
    c3_pass = True
    for s in look["sinks"]:
        cap = float(caps_s[s])
        util = s_load[s] / cap if cap > 0 else float("inf")
        ok = s_load[s] <= cap + 1e-6
        c3_pass &= ok
        c3_max = max(c3_max, util)
        c3_rows.append({"sink_id": s, "load": s_load[s], "cap": cap, "util": util, "pass": ok})

    # C4
    c4_max = 0.0
    violations = []
    at_limit = 0
    for (z, g, s), v in x.items():
        if v <= 1e-12:
            continue
        d = float(scenario["default_paths"][z]["default_walk_time_s"])
        ratio = (scenario["zone_gate_walk"][(z, g)] + scenario["gate_sink_walk"][(g, s)]) / d
        c4_max = max(c4_max, ratio)
        if abs(ratio - scenario["detour_limit"]) < 1e-9:
            at_limit += 1
        if ratio > scenario["detour_limit"] + 1e-9:
            violations.append((z, g, s, ratio))

    total = sum(x.values())
    return {
        "C1": {"pass": c1_max <= 1e-6, "max_abs_error": c1_max, "rows": c1_rows},
        "C2": {"pass": c2_pass, "max_util": c2_max, "rows": c2_rows},
        "C3": {"pass": c3_pass, "max_util": c3_max, "rows": c3_rows},
        "C4": {
            "pass": len(violations) == 0,
            "max_ratio": c4_max,
            "violations": violations,
            "at_limit_count": at_limit,
        },
        "total_flow": total,
        "variables_total": 16 * 4 * 5,
        "variables_allowed": len(allowed),
        "variables_fixed_zero": 16 * 4 * 5 - len(allowed),
        "all_pass": (
            c1_max <= 1e-6
            and c2_pass
            and c3_pass
            and len(violations) == 0
            and abs(total - sum(z["pop"] for z in scenario["zones"])) <= 1e-6
        ),
    }


def precheck(
    scenario: dict,
    populations: Optional[Dict[str, int]] = None,
    gate_scale: float = 1.0,
    sink_scale: float = 1.0,
) -> List[dict]:
    look = scenario_lookup(scenario)
    T = float(scenario["clearance_time_s"])
    pops = populations or {z: int(look["zones"][z]["pop"]) for z in look["zones"]}
    total = float(sum(pops.values()))
    gate_cap = sum(g["capacity_persons_per_s"] for g in scenario["gates"]) * gate_scale * T
    sink_cap = sum(s["service_rate"] for s in scenario["sinks"]) * sink_scale * T
    allowed = allowed_ods(scenario)
    zones_with = {z for (z, g, s) in allowed}
    checks = [
        {
            "id": "P1",
            "ok": gate_cap + 1e-9 >= total,
            "detail": f"Σ gate cap = {gate_cap:.1f} 人 vs 需求 {total:.0f} 人",
        },
        {
            "id": "P2",
            "ok": sink_cap + 1e-9 >= total,
            "detail": f"Σ sink cap = {sink_cap:.1f} 人 vs 需求 {total:.0f} 人",
        },
        {
            "id": "P3",
            "ok": len(zones_with) == len(look["zones"]),
            "detail": f"有允许 OD 的区 {len(zones_with)}/{len(look['zones'])}",
        },
        {
            "id": "P4",
            "ok": all(
                scenario["zone_gate_walk"].get((z, g), 0) > 0
                and scenario["gate_sink_walk"].get((g, s), 0) > 0
                for (z, g, s) in allowed
            ),
            "detail": f"允许 OD {len(allowed)} 条的 w/v 均为有限正数",
        },
        {
            "id": "P5",
            "ok": all(float(dp["default_walk_time_s"]) > 0 for dp in scenario["default_paths"].values()),
            "detail": "所有区默认路径步行时间 >0",
        },
    ]
    return checks


# ---------------------------------------------------------------------------
# 5. 取整与 assign 输出
# ---------------------------------------------------------------------------


def round_solution(
    x: Dict[Tuple[str, str, str], float], scenario: dict, meta: dict
) -> Tuple[Optional[Dict[Tuple[str, str, str], int]], dict]:
    look = scenario_lookup(scenario)
    T = float(meta["T"])
    gate_cap = {g: float(meta["gate_caps"][g]) for g in look["gates"]}
    sink_cap = {s: float(meta["sink_caps"][s]) for s in look["sinks"]}
    gate_used = {g: 0 for g in look["gates"]}
    sink_used = {s: 0 for s in look["sinks"]}
    out: Dict[Tuple[str, str, str], int] = {}

    for z in look["zones"]:
        ods = [(key, val) for key, val in x.items() if key[0] == z]
        base = {key: int(math.floor(val + 1e-12)) for key, val in ods}
        for (zz, g, s), val in base.items():
            gate_used[g] += val
            sink_used[s] += val
            out[(zz, g, s)] = val
        remain = int(look["zones"][z]["pop"]) - sum(base.values())
        order = sorted(
            ods,
            key=lambda kv: (
                -(kv[1] - math.floor(kv[1])),
                scenario["zone_gate_walk"][(z, kv[0][1])] + scenario["gate_sink_walk"][(kv[0][1], kv[0][2])],
                kv[0][1],
                kv[0][2],
            ),
        )
        for key, _ in order:
            if remain <= 0:
                break
            _, g, s = key
            if gate_used[g] + 1 <= gate_cap[g] + 1e-9 and sink_used[s] + 1 <= sink_cap[s] + 1e-9:
                out[key] += 1
                gate_used[g] += 1
                sink_used[s] += 1
                remain -= 1
        if remain > 0:
            # 后备：同区任一有剩余能力的 OD
            for key, _ in order:
                if remain <= 0:
                    break
                _, g, s = key
                if gate_used[g] + 1 <= gate_cap[g] + 1e-9 and sink_used[s] + 1 <= sink_cap[s] + 1e-9:
                    out[key] += 1
                    gate_used[g] += 1
                    sink_used[s] += 1
                    remain -= 1
        if remain > 0:
            return None, {"zone_id": z, "missing": remain, "reason": "本轮已无同时满足门/汇点剩余的 OD"}
    return out, {"gate_used": gate_used, "sink_used": sink_used}


def _new_assign_id(scenario: dict, dt: datetime, assign_hash: str) -> str:
    """保留 ASG-{scenario}-{时间}-{8hex} 格式；后缀含随机 nonce，保证每次唯一。"""

    base = f"ASG-{scenario['scenario_id']}-{dt.strftime('%Y%m%dT%H%M%S')}"
    for _ in range(100):
        suffix = hashlib.sha256(
            f"{assign_hash}:{secrets.token_hex(16)}".encode("utf-8")
        ).hexdigest()[:8]
        assign_id = f"{base}-{suffix}"
        if assign_id not in _ASSIGN_IDS:
            _ASSIGN_IDS.add(assign_id)
            return assign_id
    raise RuntimeError("E_ASSIGN_ID_COLLISION")


def build_assign(
    scenario: dict,
    x_int: Dict[Tuple[str, str, str], int],
    checks: dict,
    msa: Optional[dict],
    gate_scale: float = 1.0,
    sink_scale: float = 1.0,
    degradations: Optional[List[dict]] = None,
    benefit: Optional[dict] = None,
) -> dict:
    look = scenario_lookup(scenario)
    records = []
    by_zone: Dict[str, List[Tuple[str, str, str, int]]] = {}
    for (z, g, s), flow in x_int.items():
        if flow <= 0:
            continue
        mode = MODE_BY_TYPE[look["sinks"][s]["type"]]
        by_zone.setdefault(z, []).append((z, g, s, flow))

    for z, rows in by_zone.items():
        covered_pop = int(scenario["coverage"][z]["covered_pop"])
        total = sum(r[3] for r in rows)
        target = min(covered_pop, total)
        pop = int(look["zones"][z]["pop"])
        cov = covered_pop / pop
        c_z = round(float(scenario["c0"]) + (1.0 - float(scenario["c0"])) * cov, 6)
        # 按 flow 比例分摊 guide_count，最大余数补足
        raw = [target * r[3] / total for r in rows]
        base = [int(math.floor(v)) for v in raw]
        rem = target - sum(base)
        order = sorted(range(len(rows)), key=lambda i: (-(raw[i] - base[i]), rows[i][1], rows[i][3]))
        for i in order[:rem]:
            base[i] += 1
        point = scenario["coverage"][z]["guide_point_id"]
        for (zz, g, s, flow), gc in zip(rows, base):
            records.append(
                {
                    "zone_id": zz,
                    "gate_id": g,
                    "route_id": f"R:{zz}:{g}:{MODE_BY_TYPE[look['sinks'][s]['type']]}",
                    "mode": MODE_BY_TYPE[look["sinks"][s]["type"]],
                    "flow": int(flow),
                    "guide_point": point if gc > 0 else None,
                    "guide_count": int(gc),
                    "compliance": c_z,
                }
            )
    records.sort(key=lambda r: (r["zone_id"], r["gate_id"], r["mode"]))
    mass = [{"zone_id": z, "pop": int(look["zones"][z]["pop"]),
             "assigned": sum(r["flow"] for r in records if r["zone_id"] == z)} for z in look["zones"]]
    total_flow = sum(r["flow"] for r in records)
    now_dt = datetime.now().astimezone()
    now = now_dt.isoformat(timespec="seconds")
    canonical = json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assign_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    assign_id = _new_assign_id(scenario, now_dt, assign_hash)
    audit = {
        "solver_status": "OPTIMAL",
        "variables_total": checks["variables_total"],
        "variables_allowed": checks["variables_allowed"],
        "variables_fixed_zero": checks["variables_fixed_zero"],
        "objective_person_seconds": round(
            (msa["objective"] if msa else 0.0), 6
        ),
        "walk_person_seconds": round((msa["walk_obj"] if msa else 0.0), 6),
        "queue_person_seconds": round((msa["queue_obj"] if msa else 0.0), 6),
        "msa_rounds": msa["rounds"] if msa else 0,
        "converged": bool(msa["converged"]) if msa else False,
        "T95_hat_proxy_s": round(msa["T95_hat"], 3) if msa else None,
        "T95_is_proxy": True,
        "gate_scale": gate_scale,
        "sink_scale": sink_scale,
        "param_fingerprint": param_fingerprint(scenario, gate_scale, sink_scale),
        "config_source": scenario.get("config", {}),
        "assign_id_rule": "ASG-{scenario}-{time}-{8hex}; 8hex = sha256(assign_hash:nonce)[:8]",
        "degradations": degradations or [],
        "benefit": benefit,
        "checks": checks,
        "zone_mass": mass,
        "assign_hash": assign_hash,
    }
    return {
        "format_version": "1.0",
        "contract_id": "IC-ASSIGN-01",
        "contract_version": "1.0",
        "assign_id": assign_id,
        "scenario_id": scenario["scenario_id"],
        "synthetic": bool(scenario.get("synthetic", True)),
        "data_status": str(scenario.get("data_status", "synthetic")),
        "created_at": now,
        "config_hash": scenario["config_hash"],
        "graph_hash": scenario.get("graph_hash") or graph_hash(scenario),
        "clearance_time_s": float(scenario["clearance_time_s"]),
        "detour_limit": float(scenario["detour_limit"]),
        "c0": float(scenario["c0"]),
        "total_flow": int(total_flow),
        "records": records,
        "audit": audit,
    }


# ---------------------------------------------------------------------------
# 6. 不可行诊断与三种降级
# ---------------------------------------------------------------------------


def diagnose_infeasible(scenario: dict, gate_scale: float = 1.0, sink_scale: float = 1.0) -> dict:
    out: Dict[str, object] = {}
    trial_gate = solve_assignment(
        scenario, gate_scale=gate_scale, sink_scale=sink_scale, relax_gate=True
    )
    trial_sink = solve_assignment(
        scenario, gate_scale=gate_scale, sink_scale=sink_scale, relax_sink=True
    )
    out["relax_gate_only"] = trial_gate["status"]
    out["relax_sink_only"] = trial_sink["status"]

    # 最小 T：在 [T, 4T] 二分，向上取整到 5 s
    lo, hi = float(scenario["clearance_time_s"]), float(scenario["clearance_time_s"]) * 4.0
    if solve_assignment(
        scenario, gate_scale=gate_scale, sink_scale=sink_scale, clearance_time_s=hi
    )["status"] != "OPTIMAL":
        out["min_clearance_time_s"] = None
    else:
        for _ in range(40):
            mid = (lo + hi) / 2.0
            st = solve_assignment(
                scenario, gate_scale=gate_scale, sink_scale=sink_scale, clearance_time_s=mid
            )["status"]
            if st == "OPTIMAL":
                hi = mid
            else:
                lo = mid
        out["min_clearance_time_s"] = float(math.ceil(hi / 5.0) * 5.0)

    # 单门 / 单汇点放宽 10% 是否恢复可行
    one_gate = []
    for g in GATE_IDS:
        trial = copy.deepcopy(scenario)
        for gate in trial["gates"]:
            if gate["gate_id"] == g:
                gate["capacity_persons_per_s"] *= 1.10
        st = solve_assignment(trial, gate_scale=gate_scale, sink_scale=sink_scale)["status"]
        if st == "OPTIMAL":
            one_gate.append(g)
    one_sink = []
    for s in [x["sink_id"] for x in scenario["sinks"]]:
        trial = copy.deepcopy(scenario)
        for sink in trial["sinks"]:
            if sink["sink_id"] == s:
                sink["service_rate"] *= 1.10
        st = solve_assignment(trial, gate_scale=gate_scale, sink_scale=sink_scale)["status"]
        if st == "OPTIMAL":
            one_sink.append(s)
    out["one_gate_relax_10pct"] = one_gate
    out["one_sink_relax_10pct"] = one_sink
    return out


def degrade_extend_t(scenario: dict, gate_scale: float = 1.0, sink_scale: float = 1.0) -> dict:
    lo, hi = float(scenario["clearance_time_s"]), float(scenario["clearance_time_s"]) * 4.0
    if solve_assignment(
        scenario, gate_scale=gate_scale, sink_scale=sink_scale, clearance_time_s=hi
    )["status"] != "OPTIMAL":
        return {"strategy": "A_extend_clearance", "feasible": False, "reason": "4×T 仍不可行"}
    for _ in range(40):
        mid = (lo + hi) / 2.0
        if solve_assignment(
            scenario, gate_scale=gate_scale, sink_scale=sink_scale, clearance_time_s=mid
        )["status"] == "OPTIMAL":
            hi = mid
        else:
            lo = mid
    t_req = float(math.ceil(hi / 5.0) * 5.0)
    sol = solve_assignment(
        scenario, gate_scale=gate_scale, sink_scale=sink_scale, clearance_time_s=t_req
    )
    return {
        "strategy": "A_extend_clearance",
        "feasible": sol["status"] == "OPTIMAL",
        "T_required_s": t_req,
        "added_s": t_req - float(scenario["clearance_time_s"]),
        "status": sol["status"],
        "objective": sol["objective"],
        "solve_ms": sol["solve_ms"],
    }


def degrade_soft_capacity(scenario: dict, gate_scale: float = 1.0, sink_scale: float = 1.0) -> dict:
    penalty = 10.0 * float(scenario["clearance_time_s"])
    sol = solve_assignment(
        scenario, gate_scale=gate_scale, sink_scale=sink_scale, soft=True, penalty=penalty
    )
    if sol["status"] != "OPTIMAL":
        return {"strategy": "B_soft_capacity", "feasible": False, "status": sol["status"]}
    overload_gate = {k: round(v, 3) for k, v in sol["over"]["gate"].items() if v > 1e-6}
    overload_sink = {k: round(v, 3) for k, v in sol["over"]["sink"].items() if v > 1e-6}
    return {
        "strategy": "B_soft_capacity",
        "feasible": True,
        "physical_feasible": False,
        "penalty_per_person": penalty,
        "overload_gate": overload_gate,
        "overload_sink": overload_sink,
        "overload_gate_total": round(sum(overload_gate.values()), 3),
        "overload_sink_total": round(sum(overload_sink.values()), 3),
        "total_overload": round(sum(overload_gate.values()) + sum(overload_sink.values()), 3),
        "penalty_total": round(sol["penalty_obj"], 3),
        "objective_with_penalty": sol["objective"],
        "walk_obj": sol["walk_obj"],
        "queue_obj": sol["queue_obj"],
        "status": sol["status"],
    }


def degrade_phased(
    scenario: dict, max_waves: int = 4, gate_scale: float = 1.0, sink_scale: float = 1.0
) -> dict:
    look = scenario_lookup(scenario)
    for K in range(2, max_waves + 1):
        waves = []
        ok = True
        for p in range(K):
            pops = {}
            for z in look["zones"]:
                base = int(look["zones"][z]["pop"]) // K
                rem = int(look["zones"][z]["pop"]) % K
                pops[z] = base + (1 if p < rem else 0)
            sol = solve_assignment(
                scenario, gate_scale=gate_scale, sink_scale=sink_scale, populations=pops
            )
            if sol["status"] != "OPTIMAL":
                ok = False
                break
            waves.append({"wave": p + 1, "population": sum(pops.values()), "objective": sol["objective"]})
        if ok:
            return {
                "strategy": "C_phased_release",
                "feasible": True,
                "waves": K,
                "per_wave": waves,
                "total_wall_clock_s": K * float(scenario["clearance_time_s"]),
                "total_objective": sum(w["objective"] for w in waves),
            }
    return {"strategy": "C_phased_release", "feasible": False, "waves_tried": max_waves}


# ---------------------------------------------------------------------------
# 7. 打印与 CLI
# ---------------------------------------------------------------------------


def print_checks(checks: dict) -> None:
    c1, c2, c3, c4 = checks["C1"], checks["C2"], checks["C3"], checks["C4"]
    print(
        f"[C1] {'PASS' if c1['pass'] else 'FAIL'} 16/16 "
        f"max|Σx-pop|={c1['max_abs_error']:.9f} 人"
    )
    print(
        f"[C2] {'PASS' if c2['pass'] else 'FAIL'} 4/4 "
        f"max_util={c2['max_util']:.6f} "
        f"binding={','.join(r['gate_id'] for r in c2['rows'] if r['util'] >= 0.999999) or '-'}"
    )
    print(
        f"[C3] {'PASS' if c3['pass'] else 'FAIL'} 5/5 "
        f"max_util={c3['max_util']:.6f} "
        f"binding={','.join(r['sink_id'] for r in c3['rows'] if r['util'] >= 0.999999) or '-'}"
    )
    print(
        f"[C4] {'PASS' if c4['pass'] else 'FAIL'} allowed={checks['variables_allowed']}/320 "
        f"max_ratio={c4['max_ratio']:.6f} at_limit={c4['at_limit_count']} "
        f"violations={len(c4['violations'])}"
    )
    print(
        f"[flow] total={checks['total_flow']:.6f} (target 10000)  "
        f"variables={checks['variables_total']} "
        f"(allowed {checks['variables_allowed']}, fixed 0 {checks['variables_fixed_zero']})"
    )


def print_variables(x: Dict[Tuple[str, str, str], float], scenario: dict) -> None:
    look = scenario_lookup(scenario)
    print("[variables] zone gate mode flow walk_s ratio")
    for z in look["zones"]:
        for g in look["gates"]:
            for s in look["sinks"]:
                mode = MODE_BY_TYPE[look["sinks"][s]["type"]]
                v = x.get((z, g, s), 0.0)
                d = float(scenario["default_paths"][z]["default_walk_time_s"])
                w = scenario["zone_gate_walk"][(z, g)] + scenario["gate_sink_walk"][(g, s)]
                print(f"{z} {g} {mode:8s} {v:12.6f} {w:7.2f} {w / d:.6f}")


def print_msa(msa: dict) -> None:
    print("[MSA] k objective walk queue T95_hat proxy solve_ms")
    for row in msa["history"]:
        print(
            f"      {row['k']} {row['objective_final_W']:.3f} {row['walk_obj']:.3f} "
            f"{row['queue_obj']:.3f} {row['T95_hat']:.3f} True {row['solve_ms']:.1f}"
        )
    print(
        f"[MSA] rounds={msa['rounds']} converged={msa['converged']} "
        f"(criterion |ΔT95_hat|/prev<2% or 5 rounds; T95_hat is proxy)"
    )


def run_demo(args: argparse.Namespace, config_info: dict) -> int:
    scenario = build_synthetic_scenario(clearance_time_s=args.clearance)
    apply_config(scenario, config_info)
    print(
        f"[scenario] id={scenario['scenario_id']} synthetic=true "
        f"zones={len(scenario['zones'])} gates={len(scenario['gates'])} "
        f"sinks={len(scenario['sinks'])} vars=320 population=10000 "
        f"T={scenario['clearance_time_s']:.0f}s detour_limit={scenario['detour_limit']}"
    )
    print(
        f"[config] file={scenario['config']['file']} sha256={scenario['config_hash']} "
        f"param_fingerprint={scenario['param_fingerprint']}"
    )
    print(f"[solver] backend={'ortools-glop' if HAS_ORTOOLS else 'builtin-simplex (OR-Tools 未安装，后备路径)'}")
    pc = precheck(scenario)
    for c in pc:
        print(f"[precheck] {c['id']} {'PASS' if c['ok'] else 'FAIL'} {c['detail']}")
    t0 = time.perf_counter()
    msa = run_msa(scenario, max_rounds=args.max_rounds)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if msa["status"] != "OPTIMAL":
        print(f"[solver] status={msa['status']}")
        print("[result] FAIL")
        return 4
    print(f"[solver] status={msa['status']} backend={msa['backend']}")
    print_msa(msa)
    x = msa["x"]
    checks = check_solution(x, scenario, msa.get("meta"))
    print_checks(checks)
    benefit = benefit_summary(scenario, msa)
    print_benefit(benefit)
    print(f"[timing] total_ms={elapsed_ms:.1f} (limit 2000)")
    if args.quiet_vars:
        print(f"[variables] {checks['variables_allowed']} allowed; 320 行明细已省略（--quiet-vars）")
    else:
        print_variables(x, scenario)

    # 取整并复核（demo 必须能写出合法 assign）
    x_int, rinfo = round_solution(x, scenario, msa.get("meta") or build_lp(scenario)[1])
    if x_int is None:
        print(f"[rounding] FAIL {rinfo}")
        return 5
    checks_int = check_solution({k: float(v) for k, v in x_int.items()}, scenario, msa.get("meta"))
    print(
        f"[rounding] integer Σflow={sum(x_int.values())} "
        f"all_pass={checks_int['all_pass']} "
        f"C2max={checks_int['C2']['max_util']:.6f} C3max={checks_int['C3']['max_util']:.6f}"
    )
    if not checks_int["all_pass"]:
        print("[assign] skipped: 取整后复核未通过，不写不可行解")
        print("[result] FAIL")
        return 5
    assign = build_assign(scenario, x_int, checks_int, msa, benefit=benefit)
    if args.emit_assign:
        Path(args.emit_assign).write_text(
            json.dumps(assign, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"[assign] wrote {args.emit_assign} records={len(assign['records'])} total={assign['total_flow']}")
    if args.json_out:
        out = {
            "status": msa["status"],
            "backend": msa["backend"],
            "objective": msa["objective"],
            "checks": checks,
            "benefit": benefit,
            "config_hash": scenario["config_hash"],
            "param_fingerprint": param_fingerprint(scenario),
            "config_source": scenario["config"],
            "msa": msa["history"],
            "variables": [
                {"zone_id": z, "gate_id": g, "mode": MODE_BY_TYPE[scenario_lookup(scenario)["sinks"][s]["type"]],
                 "flow": x.get((z, g, s), 0.0)}
                for z in ZONE_IDS for g in GATE_IDS
                for s in [x["sink_id"] for x in scenario["sinks"]]
            ],
            "timing_ms": elapsed_ms,
        }
        Path(args.json_out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[json] wrote {args.json_out}")
    ok = checks_int["all_pass"] and checks["all_pass"] and elapsed_ms < 2000
    print(f"[result] {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def run_infeasible(args: argparse.Namespace, config_info: dict) -> int:
    scenario = build_synthetic_scenario(clearance_time_s=args.clearance)
    apply_config(scenario, config_info)
    gate_scale = 0.55
    sink_scale = 0.55
    print(
        f"[scenario] id=SYNTH-INFEASIBLE synthetic=true "
        f"gate_scale={gate_scale} sink_scale={sink_scale} T={scenario['clearance_time_s']:.0f}s"
    )
    print(
        f"[config] file={scenario['config']['file']} sha256={scenario['config_hash']} "
        f"param_fingerprint={scenario['param_fingerprint']}"
    )
    for c in precheck(scenario, gate_scale=gate_scale, sink_scale=sink_scale):
        print(f"[precheck] {c['id']} {'PASS' if c['ok'] else 'FAIL'} {c['detail']}")
    sol = solve_assignment(scenario, gate_scale=gate_scale, sink_scale=sink_scale)
    print(f"[solver] status={sol['status']} backend={sol['backend']} solve_ms={sol['solve_ms']:.1f}")
    if sol["status"] != "INFEASIBLE":
        print("[result] expected INFEASIBLE; check the constructed case")
        return 1
    print("[diagnose] 放宽单类约束后重解")
    diag = diagnose_infeasible(scenario, gate_scale, sink_scale)
    print(f"[diagnose] relax_gate_only={diag['relax_gate_only']} relax_sink_only={diag['relax_sink_only']}")
    print(f"[diagnose] min_clearance_time_s={diag['min_clearance_time_s']}")
    print(f"[diagnose] one_gate_relax_10pct={diag['one_gate_relax_10pct']}")
    print(f"[diagnose] one_sink_relax_10pct={diag['one_sink_relax_10pct']}")

    print("[degrade] A 延长计划清空时间")
    a = degrade_extend_t(scenario, gate_scale, sink_scale)
    print(f"[degrade A] {json.dumps(a, ensure_ascii=False)}")
    print("[degrade] B 允许超载加罚")
    b = degrade_soft_capacity(scenario, gate_scale, sink_scale)
    print(f"[degrade B] {json.dumps(b, ensure_ascii=False)}")
    print("[degrade] C 分阶段投放")
    c = degrade_phased(scenario, gate_scale=gate_scale, sink_scale=sink_scale)
    print(f"[degrade C] {json.dumps(c, ensure_ascii=False)}")
    print("[result] INFEASIBLE handled=yes assign_written=no")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="散场分配器 LP 原型（合成数据）")
    parser.add_argument("--demo", action="store_true", help="跑通合成 LP + 四项自检")
    parser.add_argument("--infeasible", action="store_true", help="能力不足用例 + 降级")
    parser.add_argument("--max-rounds", type=int, default=5, help="MSA 轮次上限，默认 5")
    parser.add_argument("--clearance", type=float, default=1800.0, help="计划清空时间 s，默认 1800")
    parser.add_argument("--config", type=str, default=str(ROOT / "config" / "config.yaml"),
                        help="实际读取的配置文件路径（D021 字节哈希；默认 config/config.yaml）")
    parser.add_argument("--quiet-vars", action="store_true", help="不打印 320 个变量明细")
    parser.add_argument("--emit-assign", type=str, default=None, help="写出 assign JSON 路径")
    parser.add_argument("--json-out", type=str, default=None, help="写出运行摘要 JSON 路径")
    args = parser.parse_args(argv)
    if not (args.demo or args.infeasible):
        parser.print_help()
        return 2
    try:
        config_info = load_config(args.config)
    except Exception as exc:
        print(f"[config] ERROR {exc}", file=sys.stderr)
        return 2
    if args.infeasible:
        return run_infeasible(args, config_info)
    if args.demo:
        return run_demo(args, config_info)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
