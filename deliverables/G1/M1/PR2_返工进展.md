# M1 PR #2 复验整改进展

工作基线为 `main` 的 `fa71513`。已通过的参数、需求人数、现有室外图和合成样例保持其原有验收口径。以下为 v3 阶段交付，正式图与矩阵仍欠场内证据。

## 产物路径

- `data/mapping/C1_标签对账.csv` 登记 77 个图上可读区号，逐条记录未对应到票务台账或 Z 区的原因。现有 `DRAFT_*` 候选表保留。图上两块无可读编号的灰块仅见 C1 核验说明。
- `docs/evidence/README.md` 链接 L0 正式口径裁定，追加 `C2-CITIC-DESIGN`。`docs/evidence/C2/C2_中信设计图版核查_20261213.md` 索引来源页、总平面、二层和四层图版。
- `scripts/derive_gate_walktimes.py` 将基准图的 64 条有向最短路转成可复算的距离和自由流时间，并记录证据状态、路径和速度敏感性。入口契约、复跑命令见 `data/SCHEMA.md` 和 `docs/DATA_DICTIONARY_v1.0.md`。

## 验证命令与关键数字

```powershell
python -B scripts/build_graph.py --check --output data/processed/graph.json
python -B scripts/check_g1_data.py
git diff --name-only origin/main HEAD
```

正式图检查返回 `nodes=35, edges=54, isolated=0, exits_connected=false`，退出 `1`。35 个节点全部为 `road`。其余六类节点为 0、受控边为 0，边数距 400 差 346 条。区到门矩阵 `distance_m`、`walk_time_s` 均为 0/64。C1 对账 77 个观察标签、已匹配 0 个、未匹配 77 个。

在已归档的 M1 合成图上，按 `deliverables/G1/M1/fixtures/README.md` 生成临时图，再执行 `python -B scripts/derive_gate_walktimes.py --graph <临时图.json> --output <新的临时矩阵.csv>`。输出 64 个区门组合，距离与时间均为 64/64，逐行路径长度与所列边长度之和一致。去掉合成图北门入边后，脚本报告没有有向路径并退出 1，未写出部分矩阵。这些数值属于脚本回归数据。

## 未解决项与协作

| 事项 | 欠项 | 协作对象与时间 |
| --- | --- | --- |
| C1 对账 | 最新逐层票务原件、区号边界与 Z 区对应 | 项目负责人联系场馆或票务方，M1 核对，12-16 18:00 前争取补件 |
| 场内外连接 | 现有历史总平面、二层与四层图版还缺当前楼层对应及 1#、2# 通道依据。需要馆方标明四个实体门槛、上下层楼梯、2024 年受控通道位置及可配准标尺 | 项目负责人联系场馆，现场组复核，M1 数字化，12-18 18:00 前争取补齐 |
| 图规模及步行矩阵 | 当前证据支撑 35 节点、54 边。完整图生成后复算矩阵，再用实际图核查 S0/S1 | L0 复验。有证据仍达不到 120 节点或 400 边时，提交真实缺口给 L0 裁定 |
| 冻结 | 当前 `graph.json`、正式哈希与正式运行记录均待补 | 场内外端到端拓扑就绪后，L0 见证配置冻结，M2 支持试运行 |
