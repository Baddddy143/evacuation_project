"""NCR-G2-02 两代入口隔离。运行记录、轨迹和快照仅写入 pytest 临时目录。"""

import json
from pathlib import Path

import pytest

from deliverables.G2.M2 import reproduce
from scripts import qa_group, qa_group_g2, run_sim, run_sim_g2
from sim import runner, runner_g2


ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "data/processed/graph.json"
MINI = ROOT / "tests/fixtures/mini_graph.json"


def test_frozen_entrypoints_and_g2_reproduction_paths():
    for name in ("run_sim.py", "qa_group.py"):
        frozen = ROOT / "frozen/G1/scripts" / name
        assert (ROOT / "scripts" / name).read_bytes() == frozen.read_bytes()
    assert ROOT / reproduce.RUN == Path(run_sim_g2.__file__)
    assert ROOT / reproduce.QA == Path(qa_group_g2.__file__)
    assert qa_group.runner is runner
    assert qa_group_g2.runner is runner_g2


def test_g1_rejects_real_graph_and_g2_can_run_it(tmp_path, monkeypatch, capsys):
    # 固定的 G1 入口与 M1 的历史检查都通过 sim.runner.load_graph 读取图。
    with pytest.raises(ValueError, match="synthetic=true"):
        runner.load_graph(GRAPH)
    args = ["--graph", str(GRAPH), "--group", "E1", "--seed", "1", "--duration", "30"]
    for command in (run_sim, qa_group):
        with pytest.raises(SystemExit) as exc:
            command.main(args)
        assert exc.value.code == 2
        assert "synthetic=true" in capsys.readouterr().err

    schema = "run_record.schema.json"
    (tmp_path / schema).write_bytes((ROOT / "results" / schema).read_bytes())
    monkeypatch.setattr(runner_g2, "RESULTS", tmp_path)
    assert run_sim_g2.main(args) == 0
    path = Path(capsys.readouterr().out.strip())
    rec = json.loads(path.read_bytes())
    assert path == tmp_path / rec["run_id"] / "run_record.draft.json"
    assert rec["data_status"] == "unverified" and rec["run_id"].endswith("-dry")
    assert rec["strategy"] == "default"
    # 30 s 截止尚未清空。质检应正常返回失败报告，不能当成读入错误。
    assert qa_group_g2.main(["--record", str(path)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["run_id"] == rec["run_id"] and report["source"] == "simulation"
    assert report["checks"]["Q5"]["status"] == "fail"
    assert report["schema_errors"] == report["replay_mismatches"] == []


def test_same_seed_mini_records_do_not_overwrite_or_cross_replay(tmp_path, monkeypatch, capsys):
    args = ["--graph", str(MINI), "--seed", "1", "--duration", "600"]
    for engine in (runner, runner_g2):
        monkeypatch.setattr(engine, "SYNTHETIC_DIR", tmp_path)

    def generate(command):
        assert command.main(args) == 0
        return Path(capsys.readouterr().out.strip())

    first = generate(run_sim)
    original = first.read_bytes(), first.with_name("trace.jsonl").read_bytes()
    second = generate(run_sim_g2)
    assert first.parent != second.parent
    assert (first.read_bytes(), first.with_name("trace.jsonl").read_bytes()) == original
    assert not (first.parent / "iter_0").exists()
    assert (second.parent / "iter_0/realized_edge_times.json").is_file()
    for command, path in ((qa_group, second), (qa_group_g2, first)):
        with pytest.raises(SystemExit) as exc:
            command.main(["--record", str(path)])
        assert exc.value.code == 2
        assert "run_id" in capsys.readouterr().err
