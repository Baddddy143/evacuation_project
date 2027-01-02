"""R7.2 接收与回读。只依赖本仓库，测试用成本表不参与真实分配。"""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import pytest

from deliverables.G2.M2 import b3_compat as compat
from deliverables.G2.M2.verify_exchange import edge_costs, readback


@pytest.fixture
def record():
    return json.loads((compat.ROOT / "deliverables/G2/M2/evidence/r2/B3_s1.draft.json").read_bytes())


@pytest.fixture
def inputs(record):
    graph = json.loads((compat.ROOT / "data/processed/graph.json").read_bytes())

    def table(start, end):
        a, b = ([n["node_id"] for n in graph["nodes"] if n["type"] == typ] for typ in (start, end))
        return [{start + "_id": i, end + "_id": j, "reachable": True, "walk_time_s": 10}
                for i, j in product(a, b)]

    meta = dict(scenario_id="S0", config_hash=record["config_hash"], graph_hash=compat.BASE_GRAPH,
                synthetic=False, data_status="unverified", clearance_time_s=1800, detour_limit=1.2, c0=0.3)
    # 只覆盖准入层，分配全字段与四约束交给独立联调脚本。
    plan = dict(meta, contract_id="IC-ASSIGN-01", contract_version="1.0", format_version="1.0",
                records=[{"flow": 10}], audit={"assign_hash": sha256(b'[{"flow":10}]').hexdigest()})
    costs = dict(meta, zone_gate_walktimes=table("zone", "gate"), gate_sink_walktimes=table("gate", "sink"))
    return plan, costs, record


def test_explicit_cost_update_keeps_records_digest(inputs):
    plan, costs, _ = inputs
    digest = compat.check_inputs(*inputs)
    assert digest == plan["audit"]["assign_hash"]
    costs["zone_gate_walktimes"][0]["walk_time_s"] = 12.5
    costs["gate_sink_walktimes"].reverse()
    assert compat.check_inputs(*inputs) == digest
    plan["records"][0]["flow"] += 1
    with pytest.raises(ValueError, match="V15"):
        compat.check_inputs(*inputs)


@pytest.mark.parametrize("table", ["zone_gate_walktimes", "gate_sink_walktimes"])
@pytest.mark.parametrize("problem", ["duplicate", "missing", "foreign", True, "5", 0, -1, None,
                                     float("nan"), float("inf")])
def test_invalid_costs(inputs, table, problem):
    rows = inputs[1][table]
    if problem == "duplicate":
        rows[-1] = rows[0].copy()  # 行数未变
    elif problem == "missing":
        rows.pop()
    elif problem == "foreign":
        rows[0]["gate_id"] = "UNKNOWN"
    else:
        rows[0]["walk_time_s"] = problem
    with pytest.raises(ValueError, match=table):
        compat.check_inputs(*inputs)


@pytest.mark.parametrize("fields,reason", [
    ({"reachable": None}, "未判定"), ({"reachable": False}, "标为不可达"),
    ({"reachable": 1}, "标记冲突"), ({"status": "UNREACHABLE"}, "标记冲突"),
])
def test_unknown_reachability_is_distinct_from_unreachable(inputs, fields, reason):
    inputs[1]["gate_sink_walktimes"][0].update(fields)
    with pytest.raises(ValueError, match=reason):
        compat.check_inputs(*inputs)


@pytest.mark.parametrize("update", [{"converged": 0}, {"converged": True}, {"msa_rounds": True},
                                    {"msa_rounds": 1.0}, {"msa_rounds": 2}])
def test_keep_single_run_semantics(inputs, update):
    inputs[0]["audit"].update(update)
    with pytest.raises(ValueError, match="独立验证"):
        compat.check_inputs(*inputs)


@pytest.mark.parametrize("side,update", [(0, {"graph_hash": "0" * 64}), (1, {"config_hash": "a" * 64}),
                                         (0, {"synthetic": 0}), (1, {"data_status": "verified"}),
                                         (1, {"scenario_id": "S1"}), (0, {"c0": 0.4})])
def test_input_identity(inputs, side, update):
    inputs[side].update(update)
    with pytest.raises(ValueError):
        compat.check_inputs(*inputs)


@pytest.mark.parametrize("rec,edge", [
    ({"iterations": True}, {}), ({"converged": True}, {}), ({"strategy": "default"}, {}),
    ({"data_status": "verified"}, {}), ({}, {"iteration": True}), ({}, {"iteration": 1.0}),
    ({}, {"duration_s": 7200.0}), ({}, {"duration_s": 600}), ({}, {"synthetic": 0}),
    ({}, {"source": "field"}), ({}, {"run_id": "other"}), ({}, {"config_hash": "0" * 64}),
    ({}, {"assign_hash": "1" * 64}),
])
def test_record_snapshot_pair(record, rec, edge):
    snapshot = {k: record[k] for k in ("run_id", "config_hash", "assign_hash")}
    snapshot.update(format_version="1.0", source="simulation", synthetic=False, duration_s=7200, iteration=1)
    compat.check_identity(record, snapshot)
    with pytest.raises(ValueError):
        compat.check_identity(record | rec, snapshot | edge)


def test_basename_requires_same_digest_and_safe_label(record):
    path = Path("input/assign_S0.json")
    digest = record["assign_hash"]
    compat.check_assignment(record, path, digest)
    compat.check_assignment(record | {"assign_file": "old/assign_S0.json"}, path, digest)
    for label in ("other.json", "../assign_S0.json", "/assign_S0.json", r"C:\assign_S0.json"):
        with pytest.raises(ValueError, match="assign_file"):
            compat.check_assignment(record | {"assign_file": label}, path, digest)
    with pytest.raises(ValueError, match="V15"):
        compat.check_assignment(record, path, "0" * 64)


def test_explicit_paths_must_travel_together():
    for option in ("assign", "cost_input"):
        with pytest.raises(ValueError, match="成对"):
            readback(Path("unused"), Path("unused"), **{option: Path("only")})
    with pytest.raises(ValueError, match="显式"):
        readback(Path("unused"), Path("unused"), manifest=Path("only"))


def test_manifest_covers_original_bytes_and_names(tmp_path):
    manifest = tmp_path / "inputs.sha256"
    plan, costs = b'{"records":[]}', b'{"cost":10}'
    first = sha256(plan).hexdigest() + "  input/a.json\n"
    second = sha256(costs).hexdigest() + "  costs/b.json\n"
    manifest.write_text(first + second, encoding="utf-8")
    args = (manifest, Path("a.json"), plan, Path("b.json"), costs)
    compat.check_manifest(*args)
    for altered in [(*args[:-1], costs + b" "), (*args[:3], Path("old.json"), costs),
                    (*args[:2], plan + b"\n", *args[3:])]:
        with pytest.raises(ValueError, match="inputs.sha256"):
            compat.check_manifest(*altered)
    manifest.write_text(first + second + first, encoding="utf-8")
    with pytest.raises(ValueError, match="inputs.sha256"):
        compat.check_manifest(*args)


@pytest.fixture
def sample():
    edges = {"A": {"length": 30}, "B": {"length": 12}}
    windows = [dict(time_s=end, edges=[
        dict(edge_id="A", sample_count=n, mean_travel_time_s=avg, density=5.4),
        dict(edge_id="B", sample_count=0, mean_travel_time_s=None, density=0.2),
    ]) for end, n, avg in [(30, 1, 10), (60, 3, 50), (90, 0, None)]]
    return windows, edges, 1.5, 90


def test_across_windows_and_whole_round_fallback(sample):
    weights, counts, empty = edge_costs(*sample)
    assert counts == {"A": 4, "B": 0} and empty == 4
    assert weights == {"A": 40, "B": 8}  # (10 + 3 × 50) / 4，12 / 1.5


@pytest.mark.parametrize("update", [
    {"edge_id": "B"}, {"sample_count": True}, {"sample_count": -1}, {"sample_count": 0},
    {"mean_travel_time_s": None}, {"mean_travel_time_s": True}, {"mean_travel_time_s": 31},
    {"mean_travel_time_s": float("inf")}, {"density": True}, {"density": float("nan")},
    {"density": 5.41}, {"extra": 0},
])
def test_bad_edge_row(sample, update):
    sample[0][0]["edges"][0].update(update)
    with pytest.raises(ValueError):
        edge_costs(*sample)


@pytest.mark.parametrize("change", ["short", "order", "float", "extra", "missing_edge", "no_progress"])
def test_bad_observation_series(sample, change):
    windows = sample[0]
    if change == "short":
        windows.pop()
    elif change == "order":
        windows.reverse()
    elif change == "float":
        windows[0]["time_s"] = 30.0
    elif change == "extra":
        windows[0]["extra"] = 1
    elif change == "missing_edge":
        windows[0]["edges"].pop()
    else:
        for w in windows:
            w["edges"][0].update(sample_count=0, mean_travel_time_s=None)
    with pytest.raises(ValueError):
        edge_costs(*sample)
