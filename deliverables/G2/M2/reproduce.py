"""复跑 M2 的 G2 联调。保留未清空和 Q6 超限的原始退出码。"""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[3]
RUN = "scripts/run_sim_g2.py"
QA = "scripts/qa_group_g2.py"
GRAPH = "data/processed/graph.json"
MINI = "tests/fixtures/mini_graph.json"
SCHEMA = Draft202012Validator(json.loads((ROOT / "results/run_record.schema.json").read_bytes()))


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m3-root", type=Path, help="本地 PR #15 的只读工作树")
    parser.add_argument("--out", type=Path, default=ROOT / "results/g2_checks")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    m3 = args.m3_root.resolve() if args.m3_root else None
    plan = m3 / "deliverables/G2/M3/assign_S0.json" if m3 else None
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONIOENCODING", None)
    report = []
    timing = []
    issues = []

    def log(msg):
        msg = str(msg)
        if m3:
            msg = msg.replace(str(m3), "<PR15>")
        msg = msg.replace(str(ROOT), ".")
        print(msg, flush=True)
        report.append(msg)
        (out/"commands.txt").write_bytes((chr(10).join(report)+chr(10)).encode())

    def execute(cmd, accepted=(0,), cwd=ROOT):
        log("> python " + " ".join(str(x) for x in cmd))
        start = perf_counter()
        p = subprocess.run([sys.executable, *cmd], cwd=cwd, env=env, capture_output=True,
                           encoding="utf-8")
        elapsed = perf_counter() - start
        log(f"exit={p.returncode} wall_s={elapsed:.4f}")
        if p.stderr:
            log(p.stderr.strip())
        if p.returncode not in accepted:
            raise RuntimeError(p.stdout[-500:] + p.stderr[-500:])
        return p.stdout.strip(), elapsed, p.returncode

    def run(group, seed=1, mini=False):
        tag = "mini" if mini else group + "_s" + str(seed)
        graph, duration = (MINI, 600) if mini else (GRAPH, 7200)
        extra = ["--assign", str(plan)] if group == "B3" else []
        name, elapsed, _ = execute([RUN, "--graph", graph, "--group", group,
                                     "--seed", str(seed), "--duration", str(duration), *extra])
        path = Path(name)
        record = json.loads(path.read_bytes())
        SCHEMA.validate(record)
        if mini:
            if record["data_status"] != "synthetic" or path.parent.parent != ROOT / "results/synthetic":
                raise ValueError("合成记录未隔离")
        elif record["data_status"] != "unverified" or not path.parent.name.endswith("-dry") or "draft" not in path.name:
            raise ValueError("未核记录未标记")
        iteration = path.parent / f"iter_{record['iterations']}/realized_edge_times.json"
        trace, diag = path.with_name("trace.jsonl"), path.with_name("run.log")
        hashes = tuple(map(digest, (path, trace, iteration, diag)))
        log(f"{tag} {path.relative_to(ROOT).as_posix()} schema=PASS T95_s={record['T95_s']} "
            f"T100_s={record['T100_s']} served={sum(record['served_by_mode'].values())}")
        log("SHA256 record trace impedance log " + " ".join(hashes))
        if not mini:
            timing.append(elapsed)
            (out / f"{tag}.draft.json").write_bytes(path.read_bytes())
            (out / f"{tag}.txt").write_bytes(diag.read_bytes())
        return path, hashes

    def qa(tag, path):
        extra = ["--assign", str(plan)] if tag == "B3" else []
        body, _, rc = execute([QA, "--record", str(path.relative_to(ROOT)), *extra],
                              accepted=(0, 1))
        result = json.loads(body)
        (out / f"qa_{tag}.json").write_bytes((body+chr(10)).encode())
        bad = [k for k,v in result["checks"].items() if v["status"] != "pass"]
        log(f"{tag} {result['summary']} non_pass={bad} Q6={result['checks']['Q6']['detail']}")
        if result["schema_errors"] or result["replay_mismatches"]:
            raise ValueError("记录或轨迹复跑不一致")
        if rc or bad:
            issues.append(tag + " " + ",".join(bad))

    log(f"CPython {platform.python_version()} {platform.system()} {platform.machine()}")
    log("config SHA256 " + digest(ROOT / "config/config.yaml"))
    log("graph SHA256 " + digest(ROOT / GRAPH))
    frozen = ROOT / "frozen/G1"
    entries = (frozen / "SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines()
    for base in (ROOT, frozen):
        bad = [f for h,f in (s.split("  ",1) for s in entries) if digest(base / f) != h]
        log(f"G1 {base.relative_to(ROOT)} {len(entries)-len(bad)}/{len(entries)} differences={bad}")
        if bad:
            issues.append("G1 " + str(base.relative_to(ROOT)) + " " + ",".join(bad))
    paths = {}
    paths["mini"] = run("E1", mini=True)[0]
    for group in ("E1", "E2", "E4", "E6", "E10"):
        path, proof = run(group)
        if group != "E4":
            if proof != run(group)[1]:
                raise ValueError(group + " 重复运行字节不一致")
            log(group + " same-seed record/trace/impedance/log byte replay PASS")
        paths[group] = path
        if group in ("E1", "E2"):
            run(group, seed=2)
    if m3:
        log("M3 worktree " + subprocess.check_output(["git","rev-parse","HEAD"], cwd=m3, text=True).strip())
        log(execute(["proto/check_assign.py"], cwd=m3)[0])
        execute([RUN, "--graph", GRAPH, "--group", "B2",
                 "--assign", str(plan), "--dry"], accepted=(2,))
        paths["B3"] = run("B3")[0]
        log(execute(["deliverables/G2/M2/verify_exchange.py", "--record",
                     str(paths["B3"].relative_to(ROOT)), "--m3-root", str(m3)])[0])
    log(f"max_real_7200_wall_s={max(timing):.4f} count={len(timing)}")
    if max(timing) > 5:
        issues.append("wall time > 5 seconds")
    for tag, path in paths.items():
        qa(tag, path)
    log("Open findings: " + str(issues))
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
