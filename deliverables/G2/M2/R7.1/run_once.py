"""M2 的 S0/B3 独立验证。仅运行既有检查器，不求解、不判定收敛。"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from comparison import write_table

M2 = Path(__file__).resolve().parents[1]
ROOT = M2.parents[2]
GRAPH = "data/processed/graph.json"
CONFIG = "config/config.yaml"
sys.path.insert(0, str(M2))
from b3_compat import check_inputs as intake, require


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def execute(tag, args, cwd, out, allowed=(0,)):
    cmd = [sys.executable, "-B", "-X", "utf8", *map(str, args)]
    p = subprocess.run(cmd, cwd=cwd, capture_output=True)
    (out / (tag + ".stdout.txt")).write_bytes(p.stdout)
    (out / (tag + ".stderr.txt")).write_bytes(p.stderr)
    with (out / "commands.txt").open("a", encoding="utf-8") as f:
        print(f"{tag} exit={p.returncode} cwd={cwd}", subprocess.list2cmdline(cmd), file=f)
    print(f"{tag} exit={p.returncode}")
    require(p.returncode in allowed, f"{tag} 失败，请检查 {out} 下的输出和错误日志")
    return p.returncode, p.stdout


def review(m3, plan_path, input_path, out):
    reference = json.loads((M2 / "evidence/r2/B3_s1.draft.json").read_bytes())
    require(not any(out.is_relative_to(p) for p in (ROOT, m3)), "输出须位于两份源码目录之外")
    require(not out.exists(), "输出目录已经存在，请使用新目录，避免覆盖上次验证")
    out.mkdir(parents=True, exist_ok=False)
    # 保持原始字节及方案文件名。候选文件完全来自显式参数。
    saved = out / "input" / plan_path.name
    costs = out / "costs" / input_path.name
    for src, dst in ((plan_path, saved), (input_path, costs)):
        dst.parent.mkdir()
        dst.write_bytes(src.read_bytes())
    with (out / "inputs.sha256").open("x", encoding="utf-8") as manifest:
        for path in (saved, costs):
            print(digest(path), path.relative_to(out).as_posix(), sep="  ", file=manifest)
    plan = json.loads(saved.read_bytes())
    expected = intake(plan, json.loads(costs.read_bytes()), reference)
    execute("check_assign", ["proto/check_assign.py", "--assign", saved, "--input", costs,
                             "--config", ROOT / CONFIG], m3, out)

    # 两份相同的 records 可产生同名 run_id。隔离相对路径，避免覆盖仓库结果。
    with TemporaryDirectory(prefix="b3-") as tmp:
        work = Path(tmp)
        for folder in ("config", "data/processed", "scripts", "sim"):
            shutil.copytree(ROOT / folder, work / folder,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (work / "results").mkdir()
        shutil.copyfile(ROOT / "results/run_record.schema.json", work / "results/run_record.schema.json")
        cmd = ["scripts/run_sim_g2.py", "--graph", GRAPH, "--group", "B3",
               "--seed", "1", "--duration", "7200", "--assign", saved]
        execute("dry", [*cmd, "--dry"], work, out)
        _, stdout = execute("simulation", cmd, work, out)
        path = Path(stdout.decode("utf-8").strip())
        require(path.parent.parent == work / "results" and path.name == "run_record.draft.json",
                "结果未写入隔离的未核目录")
        record = json.loads(path.read_bytes())
        require(record["assign_file"] == saved.name and record["assign_hash"] == expected
                and record["group"] == "B3" and record["strategy"] == "route+mode"
                and record["run_id"] == path.parent.name and record["run_id"].endswith("-dry")
                and record["iterations"] == 1 and record["converged"] is False
                and record["data_status"] == "unverified", "运行身份或轮次冲突")
        dest = out / "results" / path.parent.name
        shutil.copytree(path.parent, dest)
        result = dest / path.name
        rc, qa = execute("qa", ["scripts/qa_group_g2.py", "--record", result, "--assign", saved],
                         work, out, allowed=(0, 1))
        report = json.loads(qa)
        require(report["run_id"] == record["run_id"] and not report["schema_errors"]
                and not report["replay_mismatches"], "QA 身份、Schema 或回放冲突")
        # 原始 stdout 已单独留档。按 reproduce.py 的 LF 格式另存交接文件。
        (out / "qa_B3.json").write_bytes(qa.replace(b"\r\n", b"\n"))

        execute("readback", [M2 / "verify_exchange.py", "--record", result,
                             "--m3-root", m3, "--assign", saved, "--input", costs,
                             "--manifest", out / "inputs.sha256"], ROOT, out)
    require(digest(saved) == digest(plan_path) and digest(costs) == digest(input_path),
            "运行过程中来源文件发生变化，请锁定输入后重新运行")
    write_table(out / "comparison.csv", reference, record)
    print("run_id", record["run_id"])
    print("assign_hash", expected)
    print("与首份 records 摘要相同" if expected == reference["assign_hash"] else "与首份 records 摘要不同")
    print("UNVERIFIED，单轮验证。求解过程需另核证。", out)
    return rc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m3-root", type=Path, required=True, help="经复核的 M3 工具工作树")
    parser.add_argument("--assign", type=Path, required=True, help="本次方案原件")
    parser.add_argument("--input", type=Path, required=True, help="对应的 M3 分配输入")
    parser.add_argument("--out", type=Path, required=True, help="仓库外尚不存在的新目录")
    args = parser.parse_args()
    try:
        return review(args.m3_root.resolve(), args.assign.resolve(strict=True),
                      args.input.resolve(strict=True), args.out.resolve())
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
