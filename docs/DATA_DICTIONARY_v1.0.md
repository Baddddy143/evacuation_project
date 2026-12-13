# G1 数据字典 v1.0 审阅稿

当前状态为待核销、待冻结。字段、类型和必填规则见 [数据契约](../data/SCHEMA.md)。来源和状态见 [证据索引](evidence/README.md)。

| 数据 | 关键字段与单位 | 来源与计算 | 当前状态 |
| --- | --- | --- | --- |
| `nodes.geojson` | 节点 ID、节点类别、楼层、WGS84 点 | 平面图、步行路网和现场定位；图导出从点提取 `x/y` | 空底表 |
| `edges.geojson` | 两端节点、净宽 m、路径 m、坡度、方向、能力 人/s | 数字化路线与测量，能力按 `width × flow_per_m_s[type]` 逐边复算 | 空底表 |
| `graph.json` | 有向节点表、边表、配置指纹、宽度情景 | `build_graph.py --output` 在结构校验成功后写出。切换宽度仅重算受控边的净宽和能力 | 待图数据 |
| `zones_mapping.csv` | 原始 ID、名称、楼层、Z01–Z16、分配人数与证据 | 待原始分区和席位表。按活动可用席位比例分配并保留推算明细 | 仅表头 |
| `zones.csv` | 需求区 ID、名称、情景人数 | V0.2 交接第 4 节，共 10,000 人。Z02 暂保留 300 | `UNVERIFIED`，映射和人数区间待裁定 |
| `gate_walktimes.csv` | 四门×16 区、距离 m、上下阶、最窄梯宽 m、坡度、时间 s | 现场踏勘。自由流代理计算为有效路长 ÷ `v0`，当前缺路线长度 | 64 条待测 |
| `sinks.csv` | 汇点位置、排队容量、服务率 人/s、批次 人、间隔 s | 交通/住宿运营资料与现场记录。地铁及出租模型假设和公式随行保留 | 五类待测 |
| `guide_points.csv` | 点位位置、可站人员、覆盖半径 m | 场馆允许布设的点位与实测。半径 30 m 与 2 人配置来自项目参数 | 仅表头 |
| `assign` | 方案、区、出口、汇点、路线、人数和引导字段 | 方案由 M3 输出，交换契约待会签 | 契约草稿 |

## 复现建图检查

使用 Python 3.10 或更新版本，在交付工作区根目录执行。脚本依赖 Python 标准库，YAML 文件采用 JSON 兼容语法。

```powershell
python -B scripts/build_graph.py --check
$LASTEXITCODE
```

`nodes` 和 `edges` 统计通过字段校验的记录，`isolated` 统计无相邻边的节点。`exits_connected` 要求 16 个区可沿有向边到门、各门至少接到一个区并可沿有向边到汇点，且四门在同一弱连通分量。最低门槛为 120 个节点、400 条有向边、零孤点、四门连通、七类节点齐全及看台对照边已标定。草稿空图会返回退出码 1。

底图校验通过后可导出供 M2 与 S1 检查使用。

```powershell
python -B scripts/build_graph.py --check --output data/processed/graph.json
python -B scripts/load_scenario.py S1
```

S1 打印边数、被删除的边 ID、北门入边数量前后对比。关闭北门时删除所有与北门相接的有向边，保留节点用于追溯。S2/S3 采用已记录的事故模型参数，具体中心节点与仿真交接方式待确认。字段冻结和 G1 完成验收见 [数据基线说明](../deliverables/G1/M1/数据基线说明.md)。
