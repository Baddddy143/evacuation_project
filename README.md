# evacuation_project
A project based on WebGIS

## 散场 · G1 仿真与实验（M2）

该 fixture 只用于 `run_sim` 回归，不用于 `build_graph.py --check`。默认读取仓库的 `config/config.yaml`，`config_hash` 取该文件原始字节的 SHA-256。使用自定义配置时，仿真与质检须指定同一个 `--config` 文件。

在仓库根目录的 PowerShell 中执行以下命令。首次使用时创建环境并安装依赖，已安装时可从设置 PATH 开始。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:Path = (Resolve-Path .\.venv\Scripts).Path + [IO.Path]::PathSeparator + $env:Path
$record = python scripts/run_sim.py --graph tests/fixtures/mini_graph.json --seed 1 --duration 600
if ($LASTEXITCODE -ne 0) { throw "合成仿真失败" }
Get-Content -LiteralPath $record -Raw -Encoding utf8 | ConvertFrom-Json | Format-List
python scripts/qa_group.py --record $record
pytest -q
```

迷你图使用 100 人、3 个出口和 2 个汇点。输出位于 `results/synthetic/`，只供接口与回归验证。此版预期 Q1、Q2、Q3、Q5、Q7 通过。Q4、Q6 缺少逐汇点队列和换路观测，标记为 `not_implemented`。正式路网和场馆结论须另行核验。

[复现与验收说明](deliverables/G1/M2/README.md) · [自查表](deliverables/G1/M2/G1自查表.md) · [接口规范](docs/kernel_api.md)
