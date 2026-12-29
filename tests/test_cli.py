"""从仓库外启动各脚本，防止依赖调用者的工作目录。"""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def invoke(cwd, script, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        timeout=10,
    )


@pytest.mark.parametrize(
    ("script", "flags"),
    [
        ("run_sim.py", ("--graph", "--config", "--seed", "--duration", "--group", "--strategy", "--assign", "--dry")),
        ("qa_group.py", ("--group", "--record", "--config")),
        ("run_sim_g2.py", ("--graph", "--config", "--seed", "--duration", "--group", "--strategy", "--assign", "--dry")),
        ("qa_group_g2.py", ("--graph", "--group", "--record", "--config", "--assign")),
        ("aggregate.py", ("--group",)),
        ("check_config.py", ("--config", "--expect-hash")),
    ],
)
def test_help(tmp_path, script, flags):
    result = invoke(tmp_path, script, "--help")
    assert result.returncode == 0, result.stderr
    for flag in flags:
        assert flag in result.stdout
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--group", "E1", "--strategy", "route"], "default"),
        (["--group", "B2"], "--assign"),
        (["--duration", "601"], "--duration"),
        (["--duration", "7205"], "--duration"),
        (["--seed", "-1"], "--seed"),
    ],
)
@pytest.mark.parametrize("script", ["run_sim.py", "run_sim_g2.py"])
def test_bad_arguments_fail_before_simulation(tmp_path, script, args, expected):
    result = invoke(tmp_path, script, *args)
    assert result.returncode == 2
    assert expected in result.stderr
    assert not result.stdout
    assert not list(tmp_path.iterdir())


def test_qa_emits_utf8_json_with_gbk_stdout(tmp_path, sim_cli):
    # 仅在测试子进程模拟 GBK，确保密度单位中的 ² 能原样输出。
    result = subprocess.run(
        [sys.executable, "-B", sim_cli.qa.__file__, "--group", "E1"],
        cwd=tmp_path,
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "gbk:strict"},
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout.decode("utf-8"))
    assert "人/m²" in report["checks"]["Q3"]["detail"]
    assert report["summary"] == sim_cli.expected_summary
