"""固定 S0 的本地兼容性试验。只生成测试夹具，不求解，也不发布运行结果。"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

M2 = Path(__file__).resolve().parents[1]
ROOT = M2.parents[2]
RUN = M2 / "R7.1/run_once.py"
READER = M2 / "verify_exchange.py"
ARCHIVE = M2 / "evidence/r2/B3-UNVERIFIED.zip"
EDGE = "iter_1/realized_edge_times.json"
RECORD = "run_record.draft.json"
FIRST = "deliverables/G2/M3/assign_S0.json"
COST = "deliverables/G2/M3/inputs/assign_inputs_S0.json"
PINNED = {
    FIRST: "c1eb1b4c1fa6dca37f47d908e0228fbfc347aab7c150d9b9a10826ca53b8e28f",
    COST: "34196b23db5681f02869948aeb0a0a67e2b39129b0019da6491d8672ffa8bb94",
    "proto/assign_proto.py": "8efbfe20bd0bb745b3814c80a357570413d36655e804ba832c28061d4130aaf9",
    "proto/g2_assign.py": "62d1471e4988af21472b05dd3d3eebbb0389c8d6d1e2baebb07ac0b5139fab71",
    "proto/check_assign.py": "4a9d523df2e48d050585445ae17439d3328a94c80f0e1e760dfcd0cb49b2b97b",
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    path.write_bytes(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2).encode("utf-8"))


def run(out, tag, *args, reject=None):
    p = subprocess.run([sys.executable, "-B", "-X", "utf8", *map(str, args)],
                       capture_output=True, cwd=ROOT)
    (out / (tag + ".stdout.txt")).write_bytes(p.stdout)
    (out / (tag + ".stderr.txt")).write_bytes(p.stderr)
    expected = 2 if reject else 0
    require(p.returncode == expected and (not reject or reject in p.stderr.decode("utf-8")),
            f"{tag} 非预期结果，检查 {out} 的 stdout 与 stderr")
    print(tag, "exit", p.returncode, "expected rejection: " + reject if reject else "PASS")


def totals(plan):
    result = Counter()
    for row in plan["records"]:
        result[row["zone_id"]] += row["flow"]
    return result


def fixture(m3, out):
    plan = load(m3 / FIRST)
    before = totals(plan)
    for row in plan["records"]:
        if row["zone_id"] == "Z11":
            row["flow"] += {"metro": -100, "home": 100, "lodging": 0}[row["mode"]]
    require(before == totals(plan) and len(before) == 16 and sum(before.values()) == 10000,
            "测试夹具未逐区守恒")
    canonical = json.dumps(plan["records"], ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False)
    h = sha256(canonical.encode()).hexdigest()
    # 固定夹具标识。禁止将原方案的求解器审计信息带到测试副本。
    plan["assign_id"] = "ASG-S0-20261230T000000-" + h[:8]
    plan["created_at"] = "2026-12-30T00:00:00+08:00"
    plan["audit"] = dict(assign_hash=h, msa_rounds=1, converged=False)
    assign, costs = out / "M2_TEST_ONLY_assign_S0.json", out / "M2_TEST_ONLY_costs.json"
    save(assign, plan)
    data = load(m3 / COST)
    for table in ("zone_gate_walktimes", "gate_sink_walktimes"):
        data[table].reverse()  # 改行序与文件名，保持每一项成本原值。
    save(costs, data)
    return assign, costs


def replay(out, m3, tag, assign, costs):
    dest = out / tag
    run(out, tag, RUN, "--m3-root", m3, "--assign", assign, "--input", costs, "--out", dest)
    qa = load(dest / "qa_B3.json")
    require(qa["summary"] == {"pass": 7, "fail": 0, "not_implemented": 0}, f"{tag} QA 异常")
    folder = dest / "results" / qa["run_id"]
    rec = load(folder / RECORD)
    require(rec["assign_hash"] == load(assign)["audit"]["assign_hash"], "记录方案不符")
    require(digest(costs) == digest(dest / "costs" / costs.name), "成本文件不符")
    print(tag, rec["run_id"], "Q1-Q7 7/7", "assign_hash", rec["assign_hash"])
    print((dest / "readback.stdout.txt").read_text(encoding="utf-8").strip())
    return folder


def compare_archive(folder):
    with ZipFile(ARCHIVE) as z:
        files = {f"results/{folder.name}/{name}": folder / name
                 for name in (RECORD, EDGE, "trace.jsonl", "run.log")}
        files["deliverables/G2/M2/evidence/r2/qa_B3.json"] = folder.parents[1] / "qa_B3.json"
        require(sorted(files) == sorted(z.namelist()), "首包文件清单不符")
        for member, file in files.items():
            require(z.read(member) == file.read_bytes(), f"首包回放不一致 {member}")


def check(m3, out):
    require(not any(out.is_relative_to(p) for p in (ROOT, m3)), "输出目录必须在两份工作树之外")
    require(not out.exists(), "输出目录已存在")
    require(all(digest(m3 / k) == v for k, v in PINNED.items()), "M3 输入或工具偏离已复核版本")
    require(digest(ARCHIVE) == "5302c00a696b053f06e33eec74be1ffad45833ba76a1dce34e20eb86340cc049",
            "首包字节摘要不符")
    out.mkdir(parents=True)
    warning = "M2 TEST ONLY / UNVERIFIED / no re-solve, no official MSA, no field measurements"
    print(warning)
    (out / "TEST_ONLY.txt").write_text(warning + "\n", encoding="utf-8")
    first = replay(out, m3, "first", m3 / FIRST, m3 / COST)
    compare_archive(first)
    cli = [READER, "--m3-root", m3, "--record"]
    run(out, "legacy", *cli, first / RECORD)
    assign, costs = fixture(m3, out)
    test = replay(out, m3, "FIXTURE_ONLY", assign, costs)
    for key in ("run_id", "assign_hash"):
        require(load(first / RECORD)[key] != load(test / RECORD)[key], f"换方案后 {key} 未变")
    require(digest(first / "trace.jsonl") != digest(test / "trace.jsonl"), "轨迹未变")
    require(load(first / EDGE)["snapshots"] != load(test / EDGE)["snapshots"], "快照观测未变")
    print("Z11 TEST ONLY metro -100 home +100 / 16 zone totals unchanged / traces and snapshots differ")

    # 只在独立副本中错配。确认错误原因，防止拿路径缺失等无关失败充数。
    explicit = ["--assign", assign, "--input", costs]
    run(out, "stale_plan", *cli, test / RECORD, reject="V15 记录与方案摘要不匹配")
    run(out, "partial_pair", *cli, test / RECORD, "--assign", assign, reject="必须成对提供")
    mix = out / "REJECT_ONLY" / test.name
    (mix / EDGE).parent.mkdir(parents=True)
    shutil.copyfile(test / RECORD, mix / RECORD)
    shutil.copyfile(first / EDGE, mix / EDGE)
    run(out, "stale_snapshot", *cli, mix / RECORD, *explicit, reject="阻抗 run_id 不匹配")
    bad = load(costs)
    bad["gate_sink_walktimes"].pop()
    invalid = mix / "incomplete.json"
    save(invalid, bad)
    run(out, "bad_costs", *cli, test / RECORD, "--assign", assign, "--input", invalid,
        reject="gate_sink_walktimes 缺少键")
    # 键、版本、文件名都合法，只改一个成本值。V15 自身不覆盖这项变化。
    swapped = load(costs)
    swapped["zone_gate_walktimes"][0]["walk_time_s"] += 1
    save(mix / costs.name, swapped)
    run(out, "substituted_costs", *cli, test / RECORD, "--assign", assign, "--input", mix / costs.name,
        "--manifest", out / "FIXTURE_ONLY/inputs.sha256", reject="inputs.sha256 与方案或成本表原件不匹配")
    run(out, "no_overwrite", RUN, "--m3-root", m3, *explicit, "--out", out / "first",
        reject="输出目录已经存在")
    compare_archive(first)
    require(all(digest(m3 / k) == v for k, v in PINNED.items()), "来源文件已变化")
    print("archive 5/5 byte-identical before and after / 6/6 expected rejections / TEST ONLY PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m3-root", required=True, type=Path, help="已经复核的 PR #15 工作树")
    parser.add_argument("--out", required=True, type=Path, help="两份工作树之外的新测试目录")
    args = parser.parse_args()
    try:
        check(args.m3_root.resolve(strict=True), args.out.resolve())
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
