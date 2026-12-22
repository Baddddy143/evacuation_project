#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""散场 · 门能力 / 汇点能力 ±20% 灵敏度（M3 / W6）

对同一合成场景分别把门能力、汇点服务率乘以 0.8 / 1.0 / 1.2，
记录 LP 状态、目标、利用率与瓶颈。输出 CSV + SVG（纯标准库，不依赖
matplotlib）。
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import assign_proto as ap


ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("baseline", 1.0, 1.0),
    ("gate_-20%", 0.8, 1.0),
    ("gate_+20%", 1.2, 1.0),
    ("sink_-20%", 1.0, 0.8),
    ("sink_+20%", 1.0, 1.2),
    ("both_-20%", 0.8, 0.8),
    ("both_+20%", 1.2, 1.2),
]


def evaluate(scenario: dict, gate_scale: float, sink_scale: float) -> dict:
    pc = ap.precheck(scenario, gate_scale=gate_scale, sink_scale=sink_scale)
    sol = ap.solve_assignment(scenario, gate_scale=gate_scale, sink_scale=sink_scale)
    if sol["status"] != "OPTIMAL":
        return {
            "status": sol["status"],
            "objective": None,
            "walk_obj": None,
            "queue_obj": None,
            "total_flow": None,
            "max_gate_util": None,
            "max_sink_util": None,
            "binding_gates": "",
            "binding_sinks": "",
            "precheck_fail": ",".join(c["id"] for c in pc if not c["ok"]),
        }
    x = sol["x"]
    W = ap.queue_oracle(x, scenario)
    checks = ap.check_solution(x, scenario, sol["meta"])
    return {
        "status": sol["status"],
        "objective": ap.walk_objective(x, scenario) + ap.queue_objective(x, W),
        "walk_obj": ap.walk_objective(x, scenario),
        "queue_obj": ap.queue_objective(x, W),
        "total_flow": sum(x.values()),
        "max_gate_util": checks["C2"]["max_util"],
        "max_sink_util": checks["C3"]["max_util"],
        "binding_gates": ",".join(r["gate_id"] for r in checks["C2"]["rows"] if r["util"] >= 0.999999),
        "binding_sinks": ",".join(r["sink_id"] for r in checks["C3"]["rows"] if r["util"] >= 0.999999),
        "precheck_fail": ",".join(c["id"] for c in pc if not c["ok"]),
    }


def make_svg(rows: List[dict]) -> str:
    w, h = 1080, 640
    left, top = 70, 90
    panel_w, panel_h = 440, 380
    # 相对基线的目标变化（%）
    base = next((r["objective"] for r in rows if r["case"] == "baseline" and r["objective"]), None)
    objs = [r["objective"] for r in rows if r["objective"]]
    min_o, max_o = (min(objs), max(objs)) if objs else (0.0, 1.0)
    if max_o == min_o:
        max_o = min_o + 1.0
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;fill:#222}'
        '.axis{stroke:#888;stroke-width:1}.grid{stroke:#e5e5e5;stroke-width:1}'
        '.bar{fill:#3b7ddd}.bad{fill:#d64545}.ok{fill:#2e9e5b}</style>',
        f'<text x="{w/2}" y="34" text-anchor="middle" font-size="20" font-weight="bold">'
        f'门能力 / 汇点能力 ±20% 灵敏度（合成 16×4×5，T=1800s）</text>',
        f'<text x="{w/2}" y="58" text-anchor="middle" font-size="12" fill="#666">'
        f'目标 = 总人时（步行 + M/D/1 排队）；INFEASIBLE 表示该能力组合下 LP 无可行解</text>',
    ]

    # 左图：目标（人·s）
    parts.append(f'<text x="{left}" y="{top-12}" font-size="14" font-weight="bold">目标总人时（人·s）</text>')
    parts.append(f'<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{top+panel_h}"/>')
    parts.append(f'<line class="axis" x1="{left}" y1="{top+panel_h}" x2="{left+panel_w}" y2="{top+panel_h}"/>')
    for frac in (0, 0.25, 0.5, 0.75, 1.0):
        y = top + panel_h - frac * panel_h
        parts.append(f'<line class="grid" x1="{left}" y1="{y:.1f}" x2="{left+panel_w}" y2="{y:.1f}"/>')
        val = min_o + frac * (max_o - min_o)
        parts.append(f'<text x="{left-8}" y="{y+4:.1f}" text-anchor="end" font-size="10">'
                     f'{val/1e6:.2f}M</text>')
    n = len(rows)
    slot = panel_w / max(1, n)
    bar_w = slot * 0.62
    for i, r in enumerate(rows):
        x = left + slot * (i + 0.5)
        if r["objective"] is None:
            parts.append(f'<rect class="bad" x="{x-bar_w/2:.1f}" y="{top+panel_h-6}" width="{bar_w:.1f}" height="6"/>')
            parts.append(f'<text x="{x:.1f}" y="{top+panel_h-12}" text-anchor="middle" font-size="11" fill="#d64545">INFEAS</text>')
        else:
            bh = (r["objective"] - min_o) / (max_o - min_o) * (panel_h - 20) + 4
            parts.append(f'<rect class="bar" x="{x-bar_w/2:.1f}" y="{top+panel_h-bh:.1f}" width="{bar_w:.1f}" height="{bh:.1f}"/>')
            pct = (r["objective"] / base - 1.0) * 100.0 if base else 0.0
            parts.append(f'<text x="{x:.1f}" y="{top+panel_h-bh-4:.1f}" text-anchor="middle" font-size="10">'
                         f'{pct:+.2f}%</text>')
        label = r["case"].replace("_", " ")
        parts.append(f'<text x="{x:.1f}" y="{top+panel_h+18}" text-anchor="middle" font-size="11">{html.escape(label)}</text>')

    # 右图：排队人时（汇点能力最直接的响应量）
    left2 = 600
    parts.append(f'<text x="{left2}" y="{top-12}" font-size="14" font-weight="bold">排队人时（人·s）</text>')
    parts.append(f'<line class="axis" x1="{left2}" y1="{top}" x2="{left2}" y2="{top+panel_h}"/>')
    parts.append(f'<line class="axis" x1="{left2}" y1="{top+panel_h}" x2="{left2+panel_w}" y2="{top+panel_h}"/>')
    qmax = max([r["queue_obj"] for r in rows if r["queue_obj"] is not None] or [1.0])
    for frac in (0, 0.25, 0.5, 0.75, 1.0):
        y = top + panel_h - frac * panel_h
        parts.append(f'<line class="grid" x1="{left2}" y1="{y:.1f}" x2="{left2+panel_w}" y2="{y:.1f}"/>')
        parts.append(f'<text x="{left2-8}" y="{y+4:.1f}" text-anchor="end" font-size="10">'
                     f'{frac*qmax/1000:.0f}k</text>')
    slot2 = panel_w / max(1, n)
    bar_w2 = slot2 * 0.55
    for i, r in enumerate(rows):
        x = left2 + slot2 * (i + 0.5)
        val = r["queue_obj"]
        if val is None:
            parts.append(f'<rect class="bad" x="{x-bar_w2/2:.1f}" y="{top+panel_h-6}" width="{bar_w2:.1f}" height="6"/>')
            parts.append(f'<text x="{x:.1f}" y="{top+panel_h-12}" text-anchor="middle" font-size="11" fill="#d64545">INFEAS</text>')
        else:
            bh = val / qmax * (panel_h - 20) + 4
            parts.append(f'<rect class="ok" x="{x-bar_w2/2:.1f}" y="{top+panel_h-bh:.1f}" width="{bar_w2:.1f}" height="{bh:.1f}"/>')
            parts.append(f'<text x="{x:.1f}" y="{top+panel_h-bh-4:.1f}" text-anchor="middle" font-size="10">'
                         f'{val/1000:.1f}k</text>')
        parts.append(f'<text x="{x:.1f}" y="{top+panel_h+18}" text-anchor="middle" font-size="11">'
                     f'{html.escape(r["case"].replace("_", " "))}</text>')
    parts.append(f'<text x="{left2}" y="{top+panel_h+44}" font-size="11" fill="#666">'
                 f'汇点 +20%：排队人时从 {rows[0]["queue_obj"]/1000:.1f}k 降到 '
                 f'{next((r["queue_obj"] for r in rows if r["case"]=="sink_+20%"), 0)/1000:.1f}k</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="门/汇点能力 ±20% 灵敏度")
    parser.add_argument("--out-dir", type=str, default=str(ROOT / "deliverables/G1/M3/evidence"))
    parser.add_argument("--print-svg", action="store_true", help="把 SVG 打到 stdout")
    parser.add_argument("--clearance", type=float, default=1800.0)
    args = parser.parse_args(argv)

    rows = []
    for name, gs, ss in CASES:
        scenario = ap.build_synthetic_scenario(clearance_time_s=args.clearance)
        r = evaluate(scenario, gs, ss)
        rows.append(
            {
                "case": name,
                "gate_scale": gs,
                "sink_scale": ss,
                **r,
            }
        )
    base = next((r["objective"] for r in rows if r["case"] == "baseline" and r["objective"]), None)
    for r in rows:
        r["pct_vs_baseline"] = (
            round((r["objective"] / base - 1.0) * 100.0, 4)
            if r["objective"] and base
            else None
        )

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "sensitivity.csv"
    fields = [
        "case", "gate_scale", "sink_scale", "status", "objective",
        "pct_vs_baseline", "walk_obj", "queue_obj", "total_flow",
        "max_gate_util", "max_sink_util", "binding_gates", "binding_sinks", "precheck_fail",
    ]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})
    svg = make_svg(rows)
    svg_path = out_dir / "sensitivity.svg"
    svg_path.write_text(svg, encoding="utf-8")

    print("[sensitivity] case gate_scale sink_scale status objective pct max_gate_util max_sink_util")
    for r in rows:
        obj = f"{r['objective']:.3f}" if r["objective"] is not None else "None"
        pct = f"{r['pct_vs_baseline']:+.3f}%" if r["pct_vs_baseline"] is not None else "n/a"
        print(
            f"  {r['case']:10s} {r['gate_scale']:.2f} {r['sink_scale']:.2f} "
            f"{r['status']:10s} {obj:>14s} {pct:>9s} "
            f"{r['max_gate_util'] if r['max_gate_util'] is not None else 'n/a':>8} "
            f"{r['max_sink_util'] if r['max_sink_util'] is not None else 'n/a':>8} "
            f"bind={r['binding_gates'] or '-'}|{r['binding_sinks'] or '-'}"
        )
    print(f"[sensitivity] csv={csv_path}")
    print(f"[sensitivity] svg={svg_path}")
    if args.print_svg:
        print(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
