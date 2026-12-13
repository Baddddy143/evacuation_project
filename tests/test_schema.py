"""用内存中的合成输入验证 W3，测试不会生成任何实验记录。"""

from hashlib import sha256
import json
from pathlib import Path
import re

import pytest
from jsonschema import Draft202012Validator, ValidationError

from sim.metrics import Bottleneck, Metrics
from sim.synthetic import GATES


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "results/run_record.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)


@pytest.fixture
def record():
    """构造仅用于检查字段的未清空样本。"""
    return {
        "run_id": "synthetic_schema_E1_s1",
        "data_status": "synthetic",
        "group": "E1",
        "strategy": "default",
        "assign_hash": None,
        "assign_file": None,
        "iterations": 0,
        "converged": None,
        "T95_s": None,
        "T100_s": None,
        "peak_density": 0,
        "high_risk_duration_s": 0,
        "bottleneck_top3": [],
        "gate_gini": None,
        "guide_coverage": 0,
        "effective_compliance": 0.3,
        "served_by_gate": {"G_NORTH": 0, "G_SOUTH": 0, "G_INNER_1": 0, "G_INNER_2": 0},
        "served_by_mode": {"metro": 0, "bus": 0, "taxi": 0, "lodging": 0, "home": 0},
        "config_hash": sha256(b"schema test fixture").hexdigest(),
        "synthetic": True,
    }


def test_schema_and_unfinished_record(record):
    Draft202012Validator.check_schema(SCHEMA)
    VALIDATOR.validate(record)


def test_metrics_agree_with_spec_and_schema():
    spec = (ROOT / "docs/metrics_spec.md").read_text(encoding="utf-8")
    fields = re.findall(r"^\|\s*\d+\s*\|[^|]+\|\s*`([^`]+)`", spec, re.MULTILINE)
    assert len(fields) == 8
    assert set(fields) == Metrics.__required_keys__
    assert set(fields) <= set(SCHEMA["required"])
    assert set(fields) <= set(SCHEMA["properties"])
    assert Bottleneck.__required_keys__ == set(SCHEMA["$defs"]["bottleneck"]["required"])


@pytest.mark.parametrize("field", sorted(Metrics.__required_keys__))
def test_missing_metric_is_an_error_even_if_nullable(record, field):
    del record[field]
    with pytest.raises(ValidationError, match=field):
        VALIDATOR.validate(record)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("strategy", "route"),
        ("T95_s", 6),
        ("T100_s", 7205),
        ("peak_density", 5.41),
        ("high_risk_duration_s", -5),
        ("bottleneck_top3", [{"edge_id": "e", "travel_time_share": 0}]),
        ("gate_gini", 0.8),
        ("guide_coverage", 1.1),
        ("effective_compliance", 0.2),
        ("config_hash", "invalid"),
    ],
)
def test_schema_rejects_invalid_values(record, field, value):
    record[field] = value
    with pytest.raises(ValidationError) as error:
        VALIDATOR.validate(record)
    assert error.value.path[0] == field


def test_lodging_is_required(record):
    del record["served_by_mode"]["lodging"]
    with pytest.raises(ValidationError, match="lodging"):
        VALIDATOR.validate(record)


def test_four_gate_keys_match_graph_contract(record):
    gates = {"G_NORTH", "G_SOUTH", "G_INNER_1", "G_INNER_2"}
    gate_spec = SCHEMA["properties"]["served_by_gate"]
    assert set(GATES) == set(gate_spec["required"]) == set(gate_spec["properties"]) == gates
    record["served_by_gate"] = {"N": 0, "S": 0, "G1": 0, "G2": 0}
    with pytest.raises(ValidationError):
        VALIDATOR.validate(record)


def test_data_status_is_required_even_with_legacy_marker(record):
    del record["data_status"]
    with pytest.raises(ValidationError, match="data_status"):
        VALIDATOR.validate(record)


def test_valid_statuses_and_optional_draft_reference(record):
    # 仅测试 Schema，不将测试样本写为正式运行。
    del record["synthetic"]
    VALIDATOR.validate(record)
    record.update(data_status="verified", run_id="E1_s1")
    VALIDATOR.validate(record)
    record.update(data_status="unverified", run_id="E1_s1-dry", synthetic=False)
    VALIDATOR.validate(record)
    record["draft_of"] = "E1_s1"
    VALIDATOR.validate(record)


@pytest.mark.parametrize(
    "change",
    [
        {"data_status": "UNVERIFIED"},
        {"data_status": None},
        {"data_status": "verified", "synthetic": True},
        {"data_status": "synthetic", "synthetic": False},
        {"data_status": "unverified", "run_id": "E1_s1-dry", "synthetic": True},
        {"data_status": "unverified", "run_id": "E1_s1"},
        {"data_status": "verified", "run_id": "E1_s1-dry"},
        {"data_status": "verified", "draft_of": "E1_s2"},
        {"draft_of": ""},
        {"draft_of": 123},
        {"draft_of": "E1_s1-dry"},
    ],
)
def test_status_conflicts_fail_schema(record, change):
    record.update(run_id="E1_s1-dry", data_status="unverified", synthetic=False)
    if "data_status" in change:
        record["run_id"] = "E1_s1"
    record.update(change)
    with pytest.raises(ValidationError):
        VALIDATOR.validate(record)
