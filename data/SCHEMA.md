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
| `level` | 字符串 | 是 | 楼层标称。D026 采用 `1F`、`2F`、`3F`，梯间平台按相邻层组合标记，室外为 `outdoor`。实际标高待核 |
| `name` | 字符串 | 否 | 来源记录中的名称 |
| `default_gate` | 字符串 | D026 需求区节点 | 取 `zones.csv` 的默认门，引用 D015 门 ID |
| `location_role` | 字符串 | D026 汇点节点 | `roadside_access_proxy` 表示汇点路网接入代理，坐标按 `UNVERIFIED` 保留 |
| `x` / `y` | 数值 | 图导出时必填 | 取 Point 的经纬度，`x=lon`、`y=lat` |
| `is_exit` | 布尔 | 图导出时必填 | 暂按四门清单生成，物理出口角色待核 |
| `ring` | 整数 | 室外等时圈 | `500` 为主圈，`1000` 为扩展层；取该节点进入的最小圈层 |
| `network_distance_m` | 数值 | 室外等时圈 | 四个接入参考中沿有向路网的最短距离（m） |
| `boundary` | 布尔 | 室外等时圈 | `true` 表示 1,000 m 外圈阈值处的截断端点 |
| `capacity` | 数值或空 | 否 | 待 M2 定义节点容量单位与约束，各门通行能力优先按边计算 |

D015 定稿四门 ID 为 `G_NORTH`、`G_SOUTH`、`G_INNER_1`、`G_INNER_2`，依序对应北门、南门、1# 内场通道、2# 内场通道。图纸仍需核对物理位置和出口角色。

D026 新增节点的 `assumed_value.elevation_m` 为模型结构高程假定（m）。`derivation_inputs` 留 WGS84 原点、南向长轴、场内方位与楼层输入。跨层边留起终楼层、水平行程与高差。五类汇点的 `x/y` 与 `location_role=roadside_access_proxy` 节点对应，实际入口待核。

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
| `ring` | 整数 | 室外等时圈 | `500` 为主圈，`1000` 为扩展层。跨阈值时沿原线内插后按段标记 |
| `parallel_of` | 字符串 | 否 | 同起终点、物理独立性待核的有向边索引。核对前避免将未确认的共享截面容量累加 |

室外 500 m 主范围、1,000 m 扩展范围以有效散场出口为起点，按可步行路网求路径长度及自由流时间。以 `距离/v0` 换算时间预算，沿有向路网累计行走时间并在阈值处截断路段。入口管制和道路横穿条件要随路网记录。

## sinks · `data/processed/sinks.csv`

| 字段 | 类型 | 必填 | 范围与含义 |
| --- | --- | --- | --- |
| `sink_id` | 字符串 | 是 | 唯一，正式数据引用对应 `sink` 节点 ID |
| `type` | 枚举 | 是 | `metro/bus/taxi/lodging/walk_home`，五类均需覆盖 |
| `x` / `y` | 数值 | 正式数据必填 | 经度 −180…180、纬度 −90…90 |
| `capacity` | 整数 | 正式数据必填 | 同一时刻可容纳或等候人数，≥0，按 D017 执行 |
| `service_rate` | 数值 | 正式数据必填 | 有效服务率（人/s），≥0。多上客位合计须记录同时开放数 |
| `batch_size` | 数值 | 批次服务必填 | 平均每批服务人数，>0，地铁为人/列 |
| `headway` | 数值 | 批次服务必填 | 发车或服务间隔（s），>0 |

连续服务的批次字段正式导出编码，待 M2 与 L0 确认。当前待实测表保留缺失；仅有模型假设的汇点保留 `UNVERIFIED`。

D017 的住宿容量按前台或入口等候空间计。床位配额放入 `assumed_value` 或证据记录，用于说明 `min(床位数, service_rate × 有效时长)`。步行回家只在抵达边界节点后吸收，步行时间全部计入。基准服务率为边界有效净宽 × 1.2 人/(m·s)，敏感性试算基准系数为 1.2–1.3。边界就地等候容量待实测，联调未确认缓冲带时采用 `capacity = service_rate × 60 s`。

## zones · `data/processed/zones.csv`

| 字段 | 类型 | 必填 | 范围与含义 |
| --- | --- | --- | --- |
| `zone_id` | 字符串 | 是 | `Z01`–`Z16`，各一行，引用同 ID 的 `zone` 节点 |
| `zone_name` | 字符串 | 是 | 建模需求区名称 |
| `seats` | 整数 | 是 | 情景人数，每区 400–900，合计 10,000 |
| `pop` | 整数 | 是 | 下游人口字段，取与 `seats` 完全相同的值 |
| `level` | 字符串 | 是 | 拟定楼层，待票务映射复核 |
| `default_gate` | 字符串 | 是 | V0.2 设计默认出口，引用正式门 ID |

映射源 `data/mapping/zones_mapping.csv` 保留 `raw_id,raw_name,level,zone_id,seats,evidence_ref` 和推导字段。`DRAFT_*` 是交接稿候选键，真实原始编号仍待签认。D016 批准内场 1,800 人按 4:7:7 分配给 Z02/Z03/Z04。相对原 3:8:7，Z02 与 Z03 情景人数区间分别为 300–400 和 700–800，两者联动并保持内场 1,800；这些区间用于比较设计情景。物理席位数与可售席位区间需要票务核验。正式映射以实际可用席位和逐层区号为准。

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

- `gate_walktimes.csv` 每门×每区一行，方向为需求区 → 门。`distance_m`、`stair_width_m`、`walk_time_s` 单位分别为 m、m、s。`stairs_up` / `stairs_down` 暂按楼梯级数登记，路线另附梯段数。`slope` 为沿路线净升高 ÷ 水平路程。无楼梯时 `stair_width_m` 无适用值。
- D023 的 `reachable` 用文本 `true` / `false`。待建图行留空；`true` 须有距离和时间。`false` 行状态为 `UNREACHABLE`，距离和时间留空，`evidence_ref` 指向同一行 `derivation_inputs` 中的图摘要、可达节点及出边清单，`verification_plan` 记现场复核方式。`UNREACHABLE` 仅用于此矩阵，表示指定图上的拓扑判定。
- `scripts/derive_gate_walktimes.py` 使用有效基准图的有向最短路线按长度计算。估计行追加 `calculation_status=DERIVED`，路线使用任一 `UNVERIFIED` 节点或边时，整行证据状态仍为 `UNVERIFIED`。`derivation_inputs` 留图版本摘要、图规模、配置指纹前 12 位、速度和边 ID 序列。上下阶、净宽和坡度仍按路线实测记录回填。
- D026 的 64 格为 `reachable=true`、`calculation_status=DERIVED`、`status=UNVERIFIED`。`reachable` 表示本图拓扑可达，`calculation_status` 记录数值由算法生成，`status` 记录路径证据的核验状态。
- `guide_points.csv` 记录 `point_id, x, y, standing_staff, coverage_radius_m` 与通用证据字段。30 m 与 2 人/点来自模型配置。点位必须定位并核查实际可站人数，覆盖方式和 `cov_z` 口径与 M3 确认。
