# G1 数据字典 v1.0 审阅稿

当前状态为待核销、待冻结。字段、类型和必填规则见 [数据契约](../data/SCHEMA.md)。来源和状态见 [证据索引](evidence/README.md)。

| 数据 | 关键字段与单位 | 来源与计算 | 当前状态 |
| --- | --- | --- | --- |
| `nodes.geojson` | 节点 ID、节点类别、楼层、WGS84 点、`ring`、`network_distance_m` | OpenStreetMap 道路端点、过街点和等时圈阈值交点；图导出从点提取 `x/y`，1,000 m 截断点标 `boundary=true` | 69 个 `road` 节点，含 500 m 主圈 41 个，室内和四门待补 |
| `edges.geojson` | 两端节点、净宽 m、路径 m、坡度、方向、能力 人/s、`ring` | OSM 折线 Haversine 求和，`derivation_inputs` 保存源 way、原始点序列和裁剪偏移；能力为 `width × flow_per_m_s[type]` | 79 个室外物理段、158 条有向边，含主圈 98 条；全部 `UNVERIFIED`，看台受控边待补 |
| `gate_approach_anchors.json` / `stadium_scaffold.csv` | 代理接点、16 个区 ID、四门 ID、楼层、待定位坐标 | 公开导引、CITIC 历史图版、OSM 接点及 V0.2 需求区键 | 两个代理接点和 20 个待定位室内骨架记录，实际门槛与连线待图纸 |
| `graph.json` | 有向节点表、边表、配置指纹、宽度情景 | `build_graph.py --output` 在结构校验成功后写出。切换宽度仅重算受控边的净宽和能力 | 待图数据 |
| `zones_mapping.csv` | 原始 ID、名称、楼层、Z01–Z16、分配人数与证据 | 交接稿范围展开为 `DRAFT_*` 键，记录等权分配。有票务数据后按可用席位比例替换 | 156 条草稿，已核原始编号 0 条 |
| `zones.csv` | 需求区 ID、名称、`seats/pop`、楼层、设计默认门 | V0.2 交接 + D016，Z02=400、Z03=700。内场 1,800 人按 4:7:7 分配；与原 3:8:7 比较得到联动区间 | `UNVERIFIED`，总量 10,000，实际票区待对应 |
| `gate_walktimes.csv` | 四门×16 区、`reachable`、距离 m、上下阶、最窄梯宽 m、坡度、时间 s | D023。有向最短路径计算距离和时间，不可达时保存图摘要及可达节点和出边清单 | 64 条可达性待判定，数值距离/时间 0/64 |
| `sinks.csv` | 汇点位置、同一时刻等候容量 人、服务率 人/s、批次 人、间隔 s | 五类联调参数随行保留公式。D017 下住宿前台容量 20 人，步行边界 2.4 人/s、60 秒等效容量 144 人 | 容量和服务率 5/5，均 `UNVERIFIED` |
| `guide_points.csv` | 点位位置、候选可站人数、覆盖半径 m | OSM 步行连接点和公交站台位置作室外踏勘参考。2 人和 30 m 是模型假设 | 20 个室外候选，全部待现场核实 |
| `assign` | 方案、区、出口、汇点、路线、人数和引导字段 | 方案由 M3 输出，交换契约待会签 | 契约草稿 |

## 复现建图检查

使用 Python 3.10 或更新版本，在交付工作区根目录执行。脚本依赖 Python 标准库，YAML 文件采用 JSON 兼容语法。

```powershell
python -B scripts/build_graph.py --check
$LASTEXITCODE
```

`nodes` 和 `edges` 统计通过字段校验的记录，`isolated` 统计无相邻边的节点。`exits_connected` 要求 16 个区可沿有向边到门、各门至少接到一个区并可沿有向边到汇点，且四门在同一弱连通分量。D022 按 1,000 m 全层图验收 ≥120 节点、≥330 有向边。室外按道路节点间 `ring` 有向边计，500 m 主圈 ≥90、全层 ≥150。室内及场馆接驳按有 `derivation_inputs` 且至少一端为场馆或汇点节点的唯一 `segment_id` 计，须 ≥90 段。检查还要求七类节点、零孤点、四门连通及 ≥16 条受控边，并覆盖每个区的出边。当前仅有室外道路，检查返回 1。可用 `python -B scripts/check_g1_data.py` 复核草案的可达、不可达和待判定行数。

从已归档的 OSM 快照重建室外层时，使用独立目录避免覆盖之后接入的室内网络。预期输出 69 个室外节点、158 条有向边、79 个物理段，以及 134 条 B 类有向边抽核记录。已有引导点位仍按仓库的踏勘候选表复核。 [室外数据取证](evidence/C4/C4_OpenStreetMap_20261213.md)

```powershell
$outside = Join-Path ([IO.Path]::GetTempPath()) ('g1-outdoor-' + [guid]::NewGuid().ToString('N'))
python -B scripts/prepare_osm_survey.py data/raw/C4_OpenStreetMap_20261213.osm --output-dir $outside --audit-sample (Join-Path $outside 'B_sample.csv')
```

底图校验通过后可导出供 M2 与 S1 检查使用。

```powershell
python -B scripts/build_graph.py --check --output data/processed/graph.json
python -B scripts/load_scenario.py S1
```

场景默认使用 `--ring 500`，扩展敏感性显式指定 `--ring 1000`。S1 在所选圈层内打印关闭前后边数、被删除的边 ID、北门入边数量对比，并保留北门节点。S2/S3 读取 `config.yaml#incident`，联调中心分别选 `G_NORTH` 与 `Z03`。场景输出保留中心节点、坐标、参数和 `UNVERIFIED` 核实计划，随时步变化的事故半径与动态封边由 M2 的仿真执行。 [数据基线说明](../deliverables/G1/M1/数据基线说明.md)

## 复算区到门步行时间

四门和 16 区完整接入基准图后，可先输出至临时文件。脚本要求配置指纹一致，逐对计算路径并始终生成 64 行。正式基准图可使用现有模板同名输出，整张表验证通过后原子替换。`reachable=false` 行的 `evidence_ref` 指向同一行的可达节点清单、出边清单及图摘要。未证实的可达性在当前模板保留空值。

```powershell
$walk = Join-Path ([IO.Path]::GetTempPath()) ('g1-gate-walktimes-' + [guid]::NewGuid().ToString('N') + '.csv')
python -B scripts/derive_gate_walktimes.py --graph data/processed/graph.json --output $walk
```

原始行的楼梯级数、梯宽和坡度仍按实测核对。路径量测的算法状态记录为 `DERIVED`。只要任一经过的节点或边尚待核验，整行证据状态保持 `UNVERIFIED`。
