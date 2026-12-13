# M1 合成建图校验样例

`synthetic=true` 标记在两个 GeoJSON 的顶层，数据仅用于检查图结构、通行能力和 S1 删边。坐标为人工生成，路线和位置与实际场馆无关。样例不参与正式仿真、G1 数据门禁或 A 段结论。此目录按 D019 独立于 M2 的测试目录。

从仓库根目录执行以下命令。生成器使用临时目录，签入样例分别保存为 `nodes_synthetic_120.geojson`、`edges_synthetic_480.geojson`。

```powershell
$fixture = Join-Path ([IO.Path]::GetTempPath()) ('g1-m1-synthetic-' + [guid]::NewGuid().ToString('N'))
python -B deliverables/G1/M1/evidence/synthetic_graph.py $fixture
Copy-Item -LiteralPath (Join-Path $fixture 'nodes_synthetic_120.geojson') -Destination (Join-Path $fixture 'nodes.geojson')
Copy-Item -LiteralPath (Join-Path $fixture 'edges_synthetic_480.geojson') -Destination (Join-Path $fixture 'edges.geojson')
$graph = Join-Path $fixture 'graph.json'
python -B scripts/build_graph.py --check --data-dir $fixture --output $graph
python -B scripts/load_scenario.py S1 --graph $graph
```

预期 120 个节点、480 条有向边、零孤点、四门连通，S1 后 472 条边且北门入边从 4 变为 0。
