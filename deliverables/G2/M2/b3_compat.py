"""仅用于 G2 当前 S0 / B3 未核联调，不能用于判定其他场景的可达性。"""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path, PureWindowsPath
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
BASE_GRAPH = "1d23e85cd3c87ff4524fabe82ed31dbaaa778ac7d846ea652e0b73c94102a372"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_costs(data, graph):
    """检查当前 S0 的全量键集，禁止在 M3 转字典时覆盖同键行。"""
    def ids(kind):
        return {n["node_id"] for n in graph["nodes"] if n["type"] == kind}

    for table, start, end in (("zone_gate_walktimes", "zone", "gate"),
                              ("gate_sink_walktimes", "gate", "sink")):
        expected = set(product(ids(start), ids(end)))
        rows = data.get(table)
        require(isinstance(rows, list), f"{table} 缺表或格式错误")
        seen = set()
        for row in rows:
            require(isinstance(row, dict), f"{table} 非法行")
            key = row.get(start + "_id"), row.get(end + "_id")
            label = f"{table} {key}"
            require(all(isinstance(k, str) for k in key) and key in expected, f"{label} 未知键")
            require(key not in seen, f"{label} 重复键")
            seen.add(key)
            reachable = row.get("reachable")
            require(reachable is not None, f"{label} 可达性未判定，不能按不可达处理")
            require(reachable is not False, f"{label} 标为不可达，与本次 S0 可达集不符")
            require(reachable is True and row.get("status") != "UNREACHABLE", f"{label} 可达标记冲突")
            t = row.get("walk_time_s")
            require(type(t) in (float, int) and 0 < t <= sys.float_info.max,
                    f"{label} walk_time_s 必须是有限正数")
        require(seen == expected, f"{table} 缺少键 {sorted(expected - seen)}")


def check_inputs(plan, data, reference):
    """校验两端共用的身份、输入键和 V15。其他约束仍由两端各自执行。"""
    config = sha256((ROOT / "config/config.yaml").read_bytes()).hexdigest()
    graph = (ROOT / "data/processed/graph.json").read_bytes()
    for doc in (plan, data):
        require(doc["scenario_id"] == "S0" and doc["synthetic"] is False
                and doc["data_status"] == "unverified", "仅接受 S0 未核非合成输入")
        require(doc["config_hash"] == config == reference["config_hash"]
                and doc["graph_hash"] == sha256(graph).hexdigest() == BASE_GRAPH, "配置或图不匹配")
        require((doc["clearance_time_s"], doc["detour_limit"], doc["c0"])
                == (1800, 1.2, 0.3), "能力窗、绕行或服从基准变化，不能直接对比")
    require(plan["contract_id"] == "IC-ASSIGN-01" and plan["format_version"] == "1.0"
            and plan["contract_version"] == "1.0", "分配版本冲突")
    check_costs(data, json.loads(graph))
    encoded = json.dumps(plan["records"], ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    expected = sha256(encoded).hexdigest()
    audit = plan["audit"]
    require(audit["assign_hash"] == expected, "V15 规范摘要不符")
    rounds = audit.get("msa_rounds", 1)
    require(type(rounds) is int and rounds == 1 and audit.get("converged", False) is False,
            "B3 仅接收一次独立验证，保留原件并复核轮次")
    return expected


def check_identity(record, data):
    """JSON 数值相等不足以证明整数字段类型相同。"""
    require(record["data_status"] == "unverified" and record["group"] == "B3"
            and record["strategy"] == "route+mode" and record.get("synthetic", False) is False
            and re.fullmatch(r"S0_B3_s[0-9]+_t7200_[0-9a-f]{12}-dry", record["run_id"]),
            "仅用于 S0 B3 未核联调")
    require(type(record["iterations"]) is int and record["iterations"] == 1
            and record["converged"] is False, "运行记录不是 B3 单轮验证")
    require(data["format_version"] == "1.0" and data["source"] == "simulation"
            and data["synthetic"] is False and type(data["duration_s"]) is int
            and data["duration_s"] == 7200, "阻抗版本、来源或时长冲突")
    require(type(data["iteration"]) is int and data["iteration"] == 1, "阻抗轮号非法")
    for field in ("run_id", "assign_hash", "config_hash"):
        require(data[field] == record[field], f"阻抗 {field} 不匹配")


def check_assignment(record, file, expected):
    """仅在摘要一致时接受旧版相对目录标签，文件始终从显式路径读取。"""
    require(expected == record["assign_hash"], "V15 记录与方案摘要不匹配")
    name = record["assign_file"]
    label = PureWindowsPath(name)
    require(not label.anchor and ".." not in label.parts and label.as_posix() == name
            and label.name == file.name, "assign_file 与实际文件名不匹配")


def check_manifest(manifest, assign, plan_bytes, costs, cost_bytes):
    """V15 仅覆盖 records。用本次独立运行留档的两个文件摘要核对原件。"""
    lines = manifest.read_text(encoding="utf-8").splitlines()
    expected = {f"{sha256(plan_bytes).hexdigest()}  input/{assign.name}",
                f"{sha256(cost_bytes).hexdigest()}  costs/{costs.name}"}
    require(len(lines) == 2 and set(lines) == expected, "inputs.sha256 与方案或成本表原件不匹配")
