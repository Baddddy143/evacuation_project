#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G2 M3 · B3 未核阻抗包的独立回读。

只读取 M2 PR #18 的 B3-UNVERIFIED.zip 与 M3 assign_S0.json，不调用 M2 代码，
不把单轮验证写成 MSA 收敛。默认路径在 PR #18 合并后可用；也可显式指定 --zip。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "data/processed/graph.json"
ASSIGN = ROOT / "deliverables/G2/M3/assign_S0.json"
ZIP = ROOT / "deliverables/G2/M2/evidence/r2/B3-UNVERIFIED.zip"


def canonical_hash(records: list) -> str:
    s = json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="G2 M3 B3 independent readback")
    ap.add_argument("--zip", default=str(ZIP))
    ap.add_argument("--assign", default=str(ASSIGN))
    ap.add_argument("--source-label",
                    default="PR #18 6222d508:deliverables/G2/M2/evidence/r2/B3-UNVERIFIED.zip")
    ap.add_argument("--out", default=str(ROOT / "deliverables/G2/M3/evidence/B3_readback.json"))
    args = ap.parse_args()
    zpath = Path(args.zip)
    if not zpath.is_file():
        raise SystemExit(f"E_B3_ZIP_MISSING: {zpath}（需 PR #18 或显式 --zip）")
    z = zipfile.ZipFile(zpath)
    names = z.namelist()
    rec_name = next(n for n in names if n.endswith("/run_record.draft.json"))
    edge_name = next(n for n in names if n.endswith("/iter_1/realized_edge_times.json"))
    trace_name = next(n for n in names if n.endswith("/trace.jsonl"))
    qa_name = next((n for n in names if n.endswith("/qa_B3.json")), None)
    record = json.loads(z.read(rec_name))
    edges = json.loads(z.read(edge_name))
    trace = [json.loads(line) for line in z.read(trace_name).decode("utf-8").splitlines()]
    graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    graph_edges = {e["edge_id"] for e in graph["edges"]}
    assign = json.loads(Path(args.assign).read_text(encoding="utf-8"))
    assign_hash = canonical_hash(assign["records"])

    # 单轮验证：只允许 iter_1；iterations=1 且 converged=false。
    iter_dirs = sorted({n.split("/iter_")[1].split("/")[0] for n in names if "/iter_" in n})
    times = [snap["time_s"] for snap in edges["snapshots"]]
    edge_sets = [{e["edge_id"] for e in snap["edges"]} for snap in edges["snapshots"]]
    edge_ok = all(s == graph_edges for s in edge_sets)
    edge_rows = sum(len(snap["edges"]) for snap in edges["snapshots"])
    null_ok = True
    finite_ok = True
    for snap in edges["snapshots"]:
        for e in snap["edges"]:
            sc = e["sample_count"]
            mt = e["mean_travel_time_s"]
            if not isinstance(sc, int) or isinstance(sc, bool) or sc < 0:
                null_ok = False
            if (sc == 0) != (mt is None):
                null_ok = False
            if mt is not None and (not isinstance(mt, (int, float)) or not math.isfinite(float(mt))):
                finite_ok = False
            if not isinstance(e["density"], (int, float)) or not math.isfinite(float(e["density"])):
                finite_ok = False
    # 独立从 trace 计算 T95/T100（5 s 粒度）。
    t95 = next((r["time_s"] for r in trace if r["absorbed"] >= 9500), None)
    t100 = next((r["time_s"] for r in trace if r["absorbed"] >= 10000), None)
    trace_times = [r["time_s"] for r in trace]
    trace_ok = (
        trace_times == list(range(0, 7201, 5))
        and trace[-1]["absorbed"] == 10000
        and trace[-1]["in_network"] == 0
        and trace[-1]["queued"] == 0
    )
    served_gate = sum(record["served_by_gate"].values())
    served_mode = sum(record["served_by_mode"].values())
    required = {
        "run_id", "data_status", "group", "strategy", "assign_hash", "assign_file",
        "iterations", "converged", "T95_s", "T100_s", "peak_density",
        "high_risk_duration_s", "bottleneck_top3", "gate_gini", "guide_coverage",
        "effective_compliance", "served_by_gate", "served_by_mode", "config_hash",
    }
    record_context_ok = (
        required <= set(record)
        and record["data_status"] == "unverified"
        and record["group"] == "B3"
        and record["strategy"] == "route+mode"
        and record["run_id"].endswith("-dry")
    )
    qa = json.loads(z.read(qa_name)) if qa_name else None
    result = {
        "source": {
            "zip": str(zpath),
            "zip_label": args.source_label,
            "zip_sha256": hashlib.sha256(zpath.read_bytes()).hexdigest(),
            "m2_branch": "origin/g2/m2-sim-20261227",
            "m2_commit": "6222d5082e313b7d5a171b259e672dbb15d3de08",
            "zip_members": names,
        },
        "single_round": {
            "iter_dirs": iter_dirs,
            "iterations": record["iterations"],
            "converged": record["converged"],
            "note": "只验证一轮；不等同于 MSA 收敛",
        },
        "assign": {
            "assign_file": record["assign_file"],
            "record_assign_hash": record["assign_hash"],
            "m3_assign_hash": assign_hash,
            "hash_match": record["assign_hash"] == assign_hash,
        },
        "record": {
            "run_id": record["run_id"],
            "data_status": record["data_status"],
            "group": record["group"],
            "strategy": record["strategy"],
            "T95_s": record["T95_s"],
            "T100_s": record["T100_s"],
            "peak_density": record["peak_density"],
            "high_risk_duration_s": record["high_risk_duration_s"],
            "served_gate_sum": served_gate,
            "served_mode_sum": served_mode,
            "required_19_keys_ok": required <= set(record),
            "context_ok": record_context_ok,
        },
        "impedance": {
            "snapshot_count": len(times),
            "first_time_s": times[0],
            "last_time_s": times[-1],
            "step_s": times[1] - times[0] if len(times) > 1 else None,
            "edge_rows": edge_rows,
            "edges_per_snapshot_all_335": edge_ok,
            "null_semantics_ok": null_ok,
            "finite_ok": finite_ok,
        },
        "trace": {
            "lines": len(trace),
            "t95_from_trace_s": t95,
            "t100_from_trace_s": t100,
            "final": {k: trace[-1][k] for k in ("absorbed", "in_network", "queued")},
            "trace_ok": trace_ok,
        },
        "m2_qa": {
            "present": qa is not None,
            "summary": qa.get("summary") if qa else None,
        },
        "conclusion": "PASS" if (record["iterations"] == 1 and record["converged"] is False
                                  and record["assign_hash"] == assign_hash
                                  and record_context_ok
                                  and edge_ok and null_ok and finite_ok and trace_ok
                                  and record["T95_s"] == t95 and record["T100_s"] == t100) else "FAIL",
    }
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[B3] {record['run_id']} iterations={record['iterations']} converged={record['converged']}")
    print(f"[B3] assign_hash_match={record['assign_hash'] == assign_hash} "
          f"T95={t95} T100={t100} absorbed={trace[-1]['absorbed']}")
    print(f"[B3] snapshots={len(times)} edges/snapshot=335 all={edge_ok} "
          f"null_ok={null_ok} finite_ok={finite_ok}")
    print(f"[B3] conclusion={result['conclusion']} out={args.out}")
    return 0 if result["conclusion"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
