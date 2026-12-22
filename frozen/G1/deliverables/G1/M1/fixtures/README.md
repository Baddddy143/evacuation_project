# M1 合成建图校验样例

`synthetic=true` 标记在两个 GeoJSON 的顶层并随图导出，数据仅用于回归 D022 结构门槛、D023 可达性和 S0–S3 载入。坐标为人工生成，路线和位置与实际场馆无关。样例不参与正式仿真、G1 数据门禁或 A 段结论。此目录按 D019 独立于 M2 的测试目录。

从仓库根目录执行以下命令。生成器使用临时目录，签入样例分别保存为 `nodes_synthetic_120.geojson`、`edges_synthetic_480.geojson`。

```powershell
$fixture = Join-Path ([IO.Path]::GetTempPath()) ('g1-m1-synthetic-' + [guid]::NewGuid().ToString('N'))
python -B deliverables/G1/M1/evidence/synthetic_graph.py $fixture
Copy-Item -LiteralPath (Join-Path $fixture 'nodes_synthetic_120.geojson') -Destination (Join-Path $fixture 'nodes.geojson')
Copy-Item -LiteralPath (Join-Path $fixture 'edges_synthetic_480.geojson') -Destination (Join-Path $fixture 'edges.geojson')
$graph = Join-Path $fixture 'graph.json'
python -B scripts/build_graph.py --check --data-dir $fixture --output $graph
python -B scripts/load_scenario.py S1 --graph $graph
python -B scripts/load_scenario.py S2 --graph $graph
python -B scripts/load_scenario.py S3 --graph $graph
```

预期 120 节点、480 有向边、零孤点、四门连通，主圈 94 条室外边、全层 198 条室外边、141 个室内及接驳物理段、32 条受控边。S1 默认主圈 370→366 边，北门入边 2→0。用 `--ring 1000` 时为 480→472 边，北门入边 4→0。S2/S3 打印 `G_NORTH` / `Z03` 与 `UNVERIFIED`。
