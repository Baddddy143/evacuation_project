"""D021 配置绑定。变体只写 pytest 临时副本，仓库配置保持只读。"""

from hashlib import sha256
import json
from pathlib import Path

import pytest

from sim.config import load_config


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/config.yaml"
GRAPH = ROOT / "tests/fixtures/mini_graph.json"


@pytest.fixture
def demo(tmp_path, monkeypatch, capsys, sim_cli):
    monkeypatch.setattr(sim_cli.engine, "SYNTHETIC_DIR", tmp_path / "out")

    def run(*flags):
        args = ["--graph", str(GRAPH), "--seed", "1", "--duration", "600", *flags]
        assert sim_cli.run.main(args) == 0
        output = Path(capsys.readouterr().out.strip())
        return output, json.loads(output.read_bytes())

    return run


def test_demo_references_config_file_bytes(demo, monkeypatch, tmp_path):
    # 门禁 #8。工作目录中没有 config/ 时也要读到仓库配置。
    monkeypatch.chdir(tmp_path)
    output, record = demo()
    assert record["config_hash"] == sha256(CONFIG.read_bytes()).hexdigest()
    assert demo("--config", str(CONFIG)) == (output, record)


def test_byte_changes_affect_digest_and_qa_even_when_parameters_match(demo, tmp_path, capsys, sim_cli):
    first, original = demo()
    variant = tmp_path / "crlf.yaml"
    raw = b"\xef\xbb\xbf" + CONFIG.read_bytes().replace(b"\n", b"\r\n")
    variant.write_bytes(raw)
    second, record = demo("--config", str(variant))
    assert record["config_hash"] == sha256(raw).hexdigest() != original["config_hash"]
    assert first != second
    assert first.with_name("trace.jsonl").read_bytes() == second.with_name("trace.jsonl").read_bytes()
    with pytest.raises(SystemExit) as error:
        sim_cli.qa.main(["--record", str(second)])
    assert error.value.code == 2
    assert "config_hash" in capsys.readouterr().err
    assert sim_cli.qa.main(["--record", str(second), "--config", str(variant)]) == 0


@pytest.mark.parametrize(
    ("field", "value"),
    [("dt_s", 10), ("walking_speed_m_s.v0", 0.9),
     ("flow_per_m_s.corridor", 0.65), ("guidance.c0", 0.45)],
)
def test_config_values_drive_simulation(field, value, demo, tmp_path, capsys, sim_cli):
    _, baseline = demo()
    data = json.loads(CONFIG.read_bytes())
    parent, _, key = field.rpartition(".")
    target = data[parent] if parent else data
    target[key] = value
    path = tmp_path / "custom.yaml"
    path.write_text(json.dumps(data), encoding="utf-8")
    output, record = demo("--config", str(path))
    assert record["config_hash"] == sha256(path.read_bytes()).hexdigest()
    assert record["data_status"] == "synthetic" and record["strategy"] == "default"
    if field == "dt_s":
        rows = output.with_name("trace.jsonl").read_bytes().splitlines()
        assert [json.loads(row)["time_s"] for row in rows] == list(range(0, 601, value))
    elif field == "guidance.c0":
        assert record["effective_compliance"] == pytest.approx(value)
    else:
        assert record["T95_s"] > baseline["T95_s"]
    assert sim_cli.qa.main(["--record", str(output), "--config", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["summary"] == sim_cli.expected_summary


@pytest.mark.parametrize(
    "issue", ["missing", "malformed", "field", "strategy", "step", "duration", "speed", "flow", "c0"]
)
def test_invalid_config_never_falls_back_to_stub_defaults(issue, demo, tmp_path, sim_cli):
    data = json.loads(CONFIG.read_bytes())
    if issue == "field":
        del data["guidance"]["c0"]
    elif issue == "strategy":
        data["strategy"] = "route"
    elif issue == "step":
        data["dt_s"] = True
    elif issue == "duration":
        data["dt_s"] = 7
    elif issue == "speed":
        data["walking_speed_m_s"]["v0"] = 0
    elif issue == "flow":
        data["flow_per_m_s"]["corridor"] = float("nan")
    elif issue == "c0":
        data["guidance"]["c0"] = 1.01
    path = tmp_path / "invalid.yaml"
    if issue != "missing":
        path.write_text("{" if issue == "malformed" else json.dumps(data), encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        demo("--config", str(path))
    assert error.value.code == 2
    assert not sim_cli.engine.SYNTHETIC_DIR.exists()


def test_same_config_different_graph_rejected_by_qa(demo, tmp_path, sim_cli):
    output, original = demo()
    graph = json.loads(GRAPH.read_bytes())
    graph["edges"][0]["length"] += 1
    variant = tmp_path / "other.json"
    variant.write_text(json.dumps(graph), encoding="utf-8")
    record, _ = sim_cli.engine.evaluate_graph(
        graph, group="E1", seed=1, duration=600,
        config=load_config(CONFIG, duration=600),
    )
    assert original["config_hash"] == record["config_hash"]
    assert original["run_fingerprint"] != record["run_fingerprint"]
    assert original["run_id"] != record["run_id"]
    with pytest.raises(SystemExit) as error:
        sim_cli.qa.main(["--record", str(output), "--graph", str(variant)])
    assert error.value.code == 2


def test_config_cannot_bypass_record_constraints(demo, tmp_path, capsys, sim_cli):
    data = json.loads(CONFIG.read_bytes())
    data["guidance"]["c0"] = 0.2  # 基线 W3 不接受低于 0.3 的有效服从率
    path = tmp_path / "outside-baseline.yaml"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        demo("--config", str(path))
    assert error.value.code == 2
    assert "effective_compliance" in capsys.readouterr().err
    assert not sim_cli.engine.SYNTHETIC_DIR.exists()


def test_qa_rejects_tampered_fingerprint(demo, capsys, sim_cli):
    output, record = demo()
    record["run_fingerprint"] = "0" * 64
    output.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        sim_cli.qa.main(["--record", str(output)])
    assert error.value.code == 2
    assert "run_fingerprint" in capsys.readouterr().err
