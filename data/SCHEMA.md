# 数据契约 v0.1

适用阶段为 G1。此版为 M1 工作稿，待与 L0、M2、M3 核对。CSV 使用 UTF-8、逗号分隔、首行列名，GeoJSON 使用 WGS84 经纬度，坐标顺序为经度、纬度。ID 在各自表内唯一。空值用 CSV 空单元格或 JSON `null`，数值 `0` 表示已知零值。所有数值须有限。

## 五张表通用字段

| 字段 | 类型 | 必填 | 范围与含义 |
| --- | --- | --- | --- |
| `status` | 枚举 | 是 | `VERIFIED`（证据已核实）、`DERIVED`（按记录的输入计算）、`UNVERIFIED`（待核实） |
| `evidence_ref` | 字符串 | 是 | 来源索引 ID、仓库相对路径或原文链接。待补项目可引用实测表中的任务 |
| `derivation_formula` | 字符串 | `DERIVED` | 可复算的公式或算法说明，含单位与取整规则 |
| `derivation_inputs` | JSON 对象 | `DERIVED` | 输入字段及其值、单位、来源。输入待核实的物理量时，结果行仍标 `UNVERIFIED` |
| `assumed_value` | JSON 对象 | `UNVERIFIED` | 字段到假设值或公式的映射，缺少依据时用 `null` |
| `sensitivity_range` | JSON 对象 | `UNVERIFIED` | 字段到 `[低,高]`、范围公式或 `null` 的映射。`null` 表示待测后确定 |
| `verification_plan` | 字符串 | `UNVERIFIED` | 对象、方法与留证要求 |

## nodes · `data/processed/nodes.geojson`

每条记录是 `Feature`，下列业务字段位于 `properties`。待定位记录保留在实测表。

| 字段 | 类型 | 必填 | 范围与含义 |
| --- | --- | --- | --- |
| `geometry` | Point | 是 | `[lon,lat]`，经度 −180…180、纬度 −90…90 |
| `node_id` | 字符串 | 是 | 非空稳定 ID。需求区节点以 `Z01`–`Z16` 标识 |
| `type` | 枚举 | 是 | `zone/gate/stair/corridor/plaza/road/sink` |
| `level` | 字符串 | 是 | 场馆图纸楼层标称，室外统一 `outdoor` |
| `name` | 字符串 | 否 | 来源记录中的名称 |
| `x` / `y` | 数值 | 图导出时必填 | 取 Point 的经纬度，`x=lon`、`y=lat` |
| `is_exit` | 布尔 | 图导出时必填 | 暂按四门清单生成，物理出口角色待核 |
| `capacity` | 数值或空 | 否 | 待 M2 定义节点容量单位与约束，各门通行能力优先按边计算 |

四门暂定 ID 为 `G_NORTH`、`G_SOUTH`、`G_INNER_1`、`G_INNER_2`，依序对应北门、南门、1# 内场通道、2# 内场通道。等图纸核对这四个模型节点的物理位置和出口角色。

## edges · `data/processed/edges.geojson`

每条记录是一个有向边。双向可走的物理段拆成两条有向边，并用同一 `segment_id` 防止下游把同一净宽误作两份独立通行能力。

| 字段 | 类型 | 必填 | 范围与含义 |
| --- | --- | --- | --- |
| `geometry` | LineString | 是 | 至少两个 WGS84 点，顺序从 `from` 到 `to` |
| `edge_id` | 字符串 | 是 | 非空唯一有向边 ID |
| `segment_id` | 字符串 | 是 | 同一物理通行段的 ID |
| `from` / `to` | 字符串 | 是 | 两个不同的 `nodes.node_id` |
| `width` | 数值 | 是 | 有效净宽（m），>0 |
| `length` | 数值 | 是 | 沿边行走长度（m），>0 |
| `type` | 枚举 | 是 | `corridor/door/stair_up/stair_down`。广场及外部人行边暂按 `corridor` 流量类别，分类待 L0 确认 |
| `slope` | 数值 | 是 | 沿有向边的升高量 ÷ 水平行程，无量纲 |
| `direction` | 枚举 | 是 | `forward`，通行从 `from` 到 `to` |
| `capacity` | 数值 | 是 | 人/s，精确等于 `width × config.flow_per_m_s[type]` |
| `width_controlled` | 布尔 | 否 | `true` 指向参与改造宽度对比的看台通道，须有图纸或现场标定。源表使用 `data_variant` 对应宽度，图导出按 `active` 计算宽度和能力 |

室外 500 m 主范围、1,000 m 扩展范围以有效散场出口为起点，按可步行路网求路径长度及自由流时间。以 `距离/v0` 换算时间预算，沿有向路网累计行走时间并在阈值处截断路段。入口管制和道路横穿条件要随路网记录。

## sinks · `data/processed/sinks.csv`

| 字段 | 类型 | 必填 | 范围与含义 |
| --- | --- | --- | --- |
| `sink_id` | 字符串 | 是 | 唯一，正式数据引用对应 `sink` 节点 ID |
| `type` | 枚举 | 是 | `metro/bus/taxi/lodging/walk_home`，五类均需覆盖 |
| `x` / `y` | 数值 | 正式数据必填 | 经度 −180…180、纬度 −90…90 |
| `capacity` | 整数 | 正式数据必填 | 汇点同时容纳的排队人数，≥0 |
| `service_rate` | 数值 | 正式数据必填 | 有效服务率（人/s），≥0。多上客位合计须记录同时开放数 |
| `batch_size` | 数值 | 批次服务必填 | 平均每批服务人数，>0，地铁为人/列 |
| `headway` | 数值 | 批次服务必填 | 发车或服务间隔（s），>0 |

连续服务的批次字段正式导出编码，待 M2 与 L0 确认。当前待实测表保留缺失；仅有模型假设的汇点保留 `UNVERIFIED`。

## zones · `data/processed/zones.csv`

| 字段 | 类型 | 必填 | 范围与含义 |
| --- | --- | --- | --- |
| `zone_id` | 字符串 | 是 | `Z01`–`Z16`，各一行，引用同 ID 的 `zone` 节点 |
| `zone_name` | 字符串 | 是 | 建模需求区名称 |
| `seats` | 整数 | 是 | 情景人数，每区 400–900，合计 10,000 |

映射源 `data/mapping/zones_mapping.csv` 保留 `raw_id,raw_name,level,zone_id,seats,evidence_ref`。其中 `seats` 为情景分配人数，物理席位数单独保留在来源与推算明细。拟在六类内按原始可用席位占比分配，整数余数按小数余量降序分配，同余量按 `raw_id` 排序。汇总按 `zone_id` 求和。聚合规则须核对空间邻接、各类定额以及每区人数下限。VIP 300 的归区口径待裁定。

## assign · 分配方案

| 字段 | 类型 | 必填 | 范围与含义 |
| --- | --- | --- | --- |
| `assign_id` | 字符串 | 是 | 方案编号 |
| `zone_id` | 字符串 | 是 | 引用 `zones.zone_id` |
| `gate_id` | 字符串 | 是 | 引用 `gate` 节点 |
| `sink_id` | 字符串 | 是 | 引用 `sinks.sink_id` |
| `route_id` | 字符串 | 是 | 引用该出口到汇点的有向边序列 |
| `mode` | 枚举 | 是 | `metro/bus/taxi/lodging/home`，`home` 映射到汇点类型 `walk_home`，待 M3 签认 |
| `flow` | 整数 | 是 | [0,10,000] 人，同一方案同一区求和等于该区 `seats` |
| `guide_point` | 字符串 | 否 | 引用 `guide_points.point_id` |
| `guide_count` | 整数 | 是 | [0,`flow`] 人，未配置点位用 0 |
| `compliance` | 数值 | 是 | [0,1]，需求区有效服从率 |

`(assign_id,zone_id,gate_id,sink_id,route_id,guide_point)` 联合唯一。`assign` 先定义交换契约，优化产物由 M3 负责。

## 补测表

- `gate_walktimes.csv` 每门×每区一行，测量方向为需求区 → 门，待团队确认。`distance_m`、`stair_width_m`、`walk_time_s` 单位分别为 m、m、s。`stairs_up` / `stairs_down` 暂按楼梯级数登记，路线另附梯段数。`slope` 为沿路线净升高 ÷ 水平路程。无楼梯时 `stair_width_m` 无适用值。
- `guide_points.csv` 记录 `point_id, x, y, standing_staff, coverage_radius_m` 与通用证据字段。30 m 与 2 人/点来自模型配置。点位必须定位并核查实际可站人数，覆盖方式和 `cov_z` 口径与 M3 确认。
