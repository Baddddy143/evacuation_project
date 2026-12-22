# 散场 · 分配器输入契约与 assign JSON 格式（IC-ASSIGN-01）

| 项 | 内容 |
|---|---|
| 契约编号 | IC-ASSIGN-01 |
| 版本 | **v1.0（2026-12-21 冻结；字段/单位/空值语义不再改）** |
| 修订 | 2026-12-19：按 D023 对齐 F4/F5 的 `reachable` 三态与 §4.5 估算范围；按 M1 复核补 F5 缺行、`reachable`/`status` 分离、F4 `distance_m` 必填。2026-12-20：收紧 D026 估算范围（只读草案已有值）；1.3× 仅显式合成联调。F4 64 格、F5 20 格仍待判定 |
| 起草人 | M3 邓佩（优化与决策算法） |
| 消费者 | M2 刘鑫（带方案仿真）、L0 组长（门禁与答辩口径） |
| 数据供方 | M1 古政然（图、需求区、汇点、步行时间）、M2 刘鑫（实测阻抗、情景参数） |
| 关联门禁 | G1 门禁第 11、12 项；验收标准第 5 条 |
| 关联文件 | `docs/assign_model.md`、`docs/assign_feasibility.md`、`proto/assign_proto.py`、`data/SCHEMA.md`、`docs/kernel_api.md`、`docs/edge_time_exchange.md` |
| 冻结时点 | 2026-12-21（L0 批准并登记；契约字段）；数据值最迟 2026-12-18 18:00 到位 |

> **冻结的含义**：v1.0 冻结的是**字段名、类型、单位、空值语义、文件结构**，不是数据值。数据值可以在冻结后继续由 M1 以 `UNVERIFIED` / `DERIVED` / `VERIFIED` 状态回填；字段名不得再改。
>
> **一句话**：M2 拿到本文件的 §5 就能写 `--assign` 加载器；M1 拿到 §3 就知道要交哪几张表、每个字段什么单位、缺了怎么办。

---

## 0. 为什么需要这份契约

分配器是 A 段（评估）与 B 段（调度）之间的唯一决策接口：

```
M1 数据 ──┐
          ├─→ M3 分配器（本契约 §2–§4）──→ assign JSON（本契约 §5）──→ M2 带方案仿真 ──→ run_record
M2 阻抗 ──┘                                      │
                                                 └─→ L0 复核 Q8/Q9/Q10/Q12
```

- 输入侧：M3 只读 M1/M2 的文件，不修改 `data/`、`config/`、`sim/`。
- 输出侧：M2 只按 §5 解析 assign JSON；G1 定死后，G2–G4 不再改字段名。
- 本契约不规定 M1 表的全部字段，只规定**分配器实际读取的字段**；其余字段以 `data/SCHEMA.md` 为准。

---

## 1. 单位、命名与总体约定

### 1.1 单位

| 量 | 单位 | 记号 | 说明 |
|---|---|---|---|
| 人数 / 流量 | 人 | `pop`, `flow` | 整数；LP 内部允许小数，写出前取整 |
| 时间 / 时长 | 秒 | `s` | 计划清空时间、步行时间、排队时间 |
| 通行能力 | 人/秒 | `人/s` | 门、汇点服务率 |
| 比流量 | 人/(米·秒) | `人/(m·s)` | 仅用于从净宽反推门能力 |
| 距离 | 米 | `m` | 步行距离 |
| 目标值 | 人·秒 | `人·s` | 总人时 = Σ 人数 × 秒数 |
| 比例 | 无量纲 | `[0,1]` | `compliance`, `cov_z`, 利用率 |

### 1.2 标识符（沿用 D015）

| 对象 | 取值 | 来源 |
|---|---|---|
| 需求区 | `Z01`…`Z16` | M1 `zones.csv` |
| 门 | `G_NORTH`、`G_SOUTH`、`G_INNER_1`、`G_INNER_2` | D015；M1 节点 `is_exit=true` |
| 汇点类型 | `metro`、`bus`、`taxi`、`lodging`、`walk_home` | M1 `sinks.csv.type` |
| 分配方式 | `metro`、`bus`、`taxi`、`lodging`、`home` | 本契约；`home` ↔ `walk_home`（唯一映射） |
| 路线 | `R:{zone_id}:{gate_id}:{mode}`，如 `R:Z01:G_NORTH:metro` | 本契约 §5.3 |
| 门到汇点路线 | `GS:{gate_id}:{mode}`，如 `GS:G_NORTH:metro` | 本契约 §3.4 |

### 1.3 空值与状态

1. 数值字段不得为空字符串、`NaN`、`Infinity`。CSV 空单元格表示**缺测**；JSON 用 `null`。
2. 缺测不等于 0。`0` 只表示**已知为零**（例如某 OD 确实不可达时，流量为 0 是结论，不是缺测）。
3. 每张 M1 表必须带 `status`：`VERIFIED` / `DERIVED` / `UNVERIFIED`；F4/F5 另允许 `UNREACHABLE`（仅与 `reachable=false` 配对）。分配器把状态原样写入审计信息，不把 `UNVERIFIED` 当已核实。
4. `UNVERIFIED` 行必须同时有 `assumed_value`、`sensitivity_range`、`verification_plan` 三件套（D017/RL-1）；缺三件套按空值处理并走 §4 降级。
5. F4/F5 的 `reachable` 有三态：`true` / `false` / 空。**空=未判定，`false`=不可达**；二者语义不同（§4.5）。空不等于 `false`，不得据此把该组合的分配量置 0。
6. **可达性与数据状态分开**：`reachable` 判图上可达性，`status` 判证据/数据可用性。`reachable=true` + `status=UNVERIFIED` 表示“草案图可达、路径证据待核”，**不是缺测**；正式求解报待核项并停止，获准联调（如 D026 独立草案）可用但不得进入正式结论。

### 1.4 分配器的四个输入块

| 块 | 内容 | 必需性 |
|---|---|---|
| 需求 | 区人口、默认门、默认汇点、默认路径步行时间 | 必需 |
| 能力 | 门通行能力、汇点服务率（及批次参数）、计划清空时间 | 必需 |
| 阻抗 | 区→门步行时间、门→汇点步行时间 | 必需 |
| 执行 | `cov_z`、`c0`、引导点位、绕行上限 | 必需（G1 可合成） |

---

## 2. 输入文件总表

分配器**只读**以下 7 张表 + 1 组情景参数。文件名、字段名在 v1.0 冻结。

| # | 文件（仓库相对路径） | 供方 | 字段数 | 最迟到位 | 当前状态（2026-12-13） |
|---|---|---|---|---|---|
| F1 | `data/processed/zones.csv` | M1 | 见 §3.1 | 2026-12-16 18:00 | 已有 16 行；`pop` 合计 10,000；全部 `UNVERIFIED` |
| F2 | `data/processed/gate_capacity.csv` | M1 | 见 §3.2 | 2026-12-18 18:00 | **尚无此文件**；M1 预答复"出口能力表 能提供" |
| F3 | `data/processed/sinks.csv` | M1 | 见 §3.3 | 2026-12-18 18:00 | 已有 5 行；能力/服务率均 `UNVERIFIED` |
| F4 | `data/processed/gate_walktimes.csv` | M1 | 见 §3.4 | 2026-12-18 18:00 | 64 个门×区键值齐全；`reachable`/`walk_time_s` 待判定（0/64） |
| F5 | `data/processed/gate_sink_walktimes.csv` | M1 | 见 §3.5 | 2026-12-18 18:00 | 20 格待判定（`reachable` 空、`status=UNVERIFIED`）；M1 供表 |
| F6 | `data/processed/default_paths.csv` | M1 | 见 §3.6 | 2026-12-18 18:00 | **尚无此文件**；缺省时由 §4.6 派生 |
| F7 | `data/processed/guide_points.csv` | M1 | 见 §3.7 | 2026-12-18 18:00 | 已有 20 个候选；坐标/可站人数待现场核 |
| F8 | 情景参数（`config/scenarios/S*.yaml` 或运行参数） | M2 / L0 | 见 §3.8 | 2026-12-16 18:00 | `clearance_time_s` 尚未在 config 中出现，G1 用 900 s 合成值 |
| F9 | `data/processed/zone_coverage.csv` | **M3**（由 F7 计算） | 见 §3.9 | 2026-12-19 18:00 | 由 `proto/coverage.py` 生成 |

> 说明：F2/F5/F6 是本契约**新增**的三张表，已通过 FR-002 向 M1 提出（§8）。在它们到位前，分配器按 §4 的降级分支工作，但降级结果必须标 `DEGRADED_*`，不得进入正式结论。

---

## 3. 逐字段定义

### 3.1 F1 分区人口 `zones.csv`（M1）

| 字段 | 类型 | 单位 | 必填 | 来源/口径 | 缺失或非法时的降级 |
|---|---|---|---|---|---|
| `zone_id` | string | — | 是 | `Z01`…`Z16`，唯一 | 缺行 → 该区不参与分配，报 `E_ZONE_KEY`；不得静默补 0 |
| `pop` | integer | 人 | 是 | 情景人数；M2 映射为 `population` | 缺失 → 退回读 `seats`（同值）；两者都缺 → **fail-fast `E_POP`** |
| `default_gate` | string | — | 是 | A 段默认出口，D015 四门 ID | 缺失/非法 → 按区→门步行时间取最小者（tie 按门 ID 码点序），标 `DERIVED_DEFAULT_GATE` |
| `level` | string | — | 否 | 楼层；仅诊断用 | 缺失 → `UNKNOWN`，不影响求解 |
| `status` | enum | — | 是 | `VERIFIED/DERIVED/UNVERIFIED` | 缺失 → 按 `UNVERIFIED` 处理并记录 |

**校验**：16 行；`Σpop = 10,000`；每区 400–900（D016）；`zone_id` 唯一。任一不满足 → `E_POP_TOTAL` / `E_POP_RANGE`，不进入 LP。

### 3.2 F2 门通行能力 `gate_capacity.csv`（M1，新增）

| 字段 | 类型 | 单位 | 必填 | 来源/口径 | 缺失或非法时的降级 |
|---|---|---|---|---|---|
| `gate_id` | string | — | 是 | 四门 ID，唯一 | 缺行 → 该门不可用，相关 OD 置 0 并告警 |
| `capacity_persons_per_s` | number | 人/s | 是 | 门的持续通行能力；按门口有向边净宽 × 比流量（门 1.2 人/(m·s)）计算或实测 | 缺失/≤0 → 用 `width_m × flow_per_m_s`；两者也缺/≤0 → **fail-fast `E_GATE_CAP`** |
| `width_m` | number | m | 条件必填 | 门有效净宽，>0 | 缺失但 `capacity` 有 → 可缺 |
| `flow_per_m_s` | number | 人/(m·s) | 条件必填 | 门比流量，默认 1.2 | 缺失 → 用 1.2 并标 `DEFAULT_FLOW_RATE` |
| `status` | enum | — | 是 | 同上 | 缺失 → `UNVERIFIED` |
| `evidence_ref` | string | — | 是 | 图纸/实测/推导路径 | 缺失 → `NO_EVIDENCE`，只允许合成/联调 |
| `assumed_value` / `sensitivity_range` / `verification_plan` | JSON/string | — | `UNVERIFIED` 时必填 | 三件套 | 缺 → 按空值走降级 |

**共享物理段**：若两扇门共用同一段通道，M1 必须在 `evidence_ref` 说明；分配器按**门级能力**相加会高估，此时须由 M1 提供已扣减的 `capacity_persons_per_s`。本契约不自行拆分共享段。

### 3.3 F3 汇点容量与服务率 `sinks.csv`（M1）

| 字段 | 类型 | 单位 | 必填 | 来源/口径 | 缺失或非法时的降级 |
|---|---|---|---|---|---|
| `sink_id` | string | — | 是 | 唯一；与 `sink` 节点同名 | 缺行 → 该方式不可用，相关 OD 置 0 |
| `type` | enum | — | 是 | `metro/bus/taxi/lodging/walk_home`；五类各至少一个 | 缺类 → 该 `mode` 无可行 OD；若某区唯一的默认方式缺失 → 该区不可行 |
| `capacity` | integer | 人 | 是 | **同一时刻**可容纳/等候人数（D017），不是累计 | 缺失 → `service_rate × 60 s`（D017 等效缓冲），标 `DEFAULT_CAPACITY_60S` |
| `service_rate` | number | 人/s | 是 | 持续吸收率；批次类 = `batch_size / headway` | 缺失/≤0 → 若有 `batch_size` 与 `headway` 则计算；否则 **fail-fast `E_SINK_RATE`** |
| `batch_size` | number | 人/批 | 批次类必填 | 地铁/公交等 | 缺失 → 该汇点按连续服务处理，标 `BATCH_MISSING` |
| `headway` | number | s/批 | 批次类必填 | 发车间隔 | 同上 |
| `status` | enum | — | 是 | 同上 | 缺失 → `UNVERIFIED` |
| `evidence_ref` | string | — | 是 | 同上 | 缺失 → `NO_EVIDENCE` |

**约束③使用的量**：只使用 `service_rate`（人/s）× 计划清空时间（s）。`capacity`（人）**不进入**约束③；它只进入 M/D/1 排队估计的上限校核（§4.8）和仿真队列模块。

### 3.4 F4 区→门步行时间 `gate_walktimes.csv`（M1）

| 字段 | 类型 | 单位 | 必填 | 来源/口径 | 缺失或非法时的降级 |
|---|---|---|---|---|---|
| `zone_id` | string | — | 是 | 引用 F1 | 未知 ID → 忽略该行并告警 |
| `gate_id` | string | — | 是 | 引用 D015 四门 | 未知 ID → 忽略该行并告警 |
| `reachable` | boolean 或空 | — | 列必填（值可空） | `true`=可达；`false`=不可达；空=未判定/缺测 | 空 → `status=UNVERIFIED`，正式求解报缺项；不得当 `false`、不得置 0 |
| `walk_time_s` | number | s | `reachable=true` 时必填 | 从区到门的**有向**步行时间，含楼梯；有限且 >0 | 缺失/≤0 → 正式求解报 `E_MISSING_WALK`，**保留 `reachable=true`**；仅显式 `synthetic=true`+`data_status=synthetic` 且运行参数开启估算的合成联调可用 §4.5 估算；D026 不估算 |
| `distance_m` | number | m | `reachable=true` 时必填 | 路径长度；有限且 >0；`reachable=false` 时留空 | 缺失/≤0 → 正式求解报 `E_MISSING_DISTANCE`，**保留 `reachable=true`**；仅显式合成联调可用 §4.5 估算；D026 不估算 |
| `status` | enum | — | 是 | `VERIFIED` / `DERIVED` / `UNVERIFIED` / `UNREACHABLE` | 缺失 → `UNVERIFIED`；`UNREACHABLE` 仅允许与 `reachable=false` 配对 |
| `evidence_ref` | string | — | 是；`UNREACHABLE` 时必须含对应图版本的不可达证据 | 路线/实测/推导；不可达时写 `graph_version`/图摘要或证据 ID | 缺失 → `NO_EVIDENCE`；`UNREACHABLE` 缺证据 → 报 `E_UNREACHABLE_EVIDENCE` |
| `verification_plan` | string | — | `UNVERIFIED` / `UNREACHABLE` 时必填 | 待核实或不可达复核计划（对象、方法、留证） | 缺失 → 报缺项，不得把 `reachable=false` 直接当结论 |

**唯一性**：`(zone_id, gate_id)` 唯一；64 行完整。重复 → 取第一条并告警。

**F4 三态（D023，必须逐行判定）**：

| `reachable` | 配套要求 | M3 的行为 |
|---|---|---|
| `true` | `distance_m` 与 `walk_time_s` **都**有限且 >0 | 图上可达；再按 `status` 判断数据可用性：`VERIFIED`/`DERIVED` 可用，`UNVERIFIED` 为草案图可达/证据待核（正式报待核项，获准联调可用） |
| `false` | `status=UNREACHABLE`；`distance_m`/`walk_time_s` 留空；`evidence_ref` 含对应图版本的不可达证据；`verification_plan` 非空 | 仅此时把该 `(zone,gate)` 组合的分配量置 0（不创建变量或上界 0），**不得用大 M 罚函数** |
| 空 | `status=UNVERIFIED`；`walk_time_s` 可空 | 未判定：正式求解**报告缺项**，不置 0、不估算、不当“不可达” |

> 当前 G1 复核期：F4 的 64 格、F5 的 20 格均待判定（`reachable` 空、`status=UNVERIFIED`）；本契约不预填，由 M1 复核后回填。缺项清单必须能在正式求解前导出。
>
> `reachable=true` + `status=UNVERIFIED` 是 D026 独立草案的情形：图上可达、路径证据仍待核实；它不是缺测，不应改写成 `reachable` 空，也不应把分配量置 0。

### 3.5 F5 门→汇点步行时间 `gate_sink_walktimes.csv`（M1，新增）

| 字段 | 类型 | 单位 | 必填 | 来源/口径 | 缺失或非法时的降级 |
|---|---|---|---|---|---|
| `gate_id` | string | — | 是 | 四门 | 缺行 → 报告缺失的 `(gate_id, sink_id)`，正式求解前停止；不得据此置 0 |
| `sink_id` | string | — | 是 | 引用 F3 | 缺行 → 报告缺失的 `(gate_id, sink_id)`，正式求解前停止；不得据此置 0 |
| `reachable` | boolean 或空 | — | 列必填（值可空） | `true`=可达；`false`=不可达；空=未判定/缺测 | 空 → `status=UNVERIFIED`，正式求解报缺项；不得当 `false`、不得置 0 |
| `walk_time_s` | number | s | `reachable=true` 时必填 | 从门到汇点的有向步行时间；>0 | 缺失/≤0 → 正式求解报 `E_MISSING_WALK`；仅显式合成联调可用 §4.5 估算；D026 不估算 |
| `distance_m` | number | m | 否 | 路径长度；`reachable=false` 时留空 | 缺失 → 仅诊断 |
| `route_id` | string | — | `reachable=true` 时必填 | `GS:{gate_id}:{mode}`，mode 由 sink 类型映射 | 不可达/未判定时可空；可达时缺失 → 按规则生成 |
| `status` | enum | — | 是 | `VERIFIED` / `DERIVED` / `UNVERIFIED` / `UNREACHABLE` | 缺失 → `UNVERIFIED`；`UNREACHABLE` 仅允许与 `reachable=false` 配对 |
| `evidence_ref` | string | — | 是；`UNREACHABLE` 时必须含对应图版本的不可达证据 | 同上 | 缺失 → `NO_EVIDENCE`；`UNREACHABLE` 缺证据 → 报 `E_UNREACHABLE_EVIDENCE` |
| `verification_plan` | string | — | `UNVERIFIED` / `UNREACHABLE` 时必填 | 待核实或不可达复核计划 | 缺失 → 报缺项，不得把 `reachable=false` 直接当结论 |

**唯一性**：`(gate_id, sink_id)` 唯一；20 行完整（4×5）。（`reachable=false` 时仍保留该行，不得删行。）

**F5 三态**与 F4 相同：`true` 才是图上可达；`false`+`UNREACHABLE`+图版本证据+复核计划才把该 `(gate,sink)` 的分配量置 0；空=`reachable` 未判定，报缺项。F5 的 `walk_time_s` 在 `reachable=true` 时必填，`distance_m` 若给出须有限正数（M1 本次未要求 F5 距离必填）。

**缺行 ≠ 不可达**：F5 缺 `(gate_id, sink_id)` 行时，报告**缺失的 `(gate_id, sink_id)`** 并在正式求解前停止；只有该行明确填了 `reachable=false`、`status=UNREACHABLE`，并附图版本证据和复核计划，才把该组合的分配量置 0。

**F5 的 `reachable=true` + `status=UNVERIFIED`** 同样是“草案图可达、路径证据待核”（D026 情形）：不是缺测，不置 0；正式求解报待核项并停止，获准联调可用。

### 3.6 F6 默认路径 `default_paths.csv`（M1，新增）

| 字段 | 类型 | 单位 | 必填 | 来源/口径 | 缺失或非法时的降级 |
|---|---|---|---|---|---|
| `zone_id` | string | — | 是 | 引用 F1 | 缺行 → 逐区派生 |
| `default_gate` | string | — | 是 | 通常等于 F1 的 `default_gate` | 缺失 → 取 F1 |
| `default_sink_id` | string | — | 是 | A 段默认目的汇点 | 缺失 → 从默认门出发的最近汇点（tie 按 `sink_id` 码点序），标 `DERIVED_DEFAULT_SINK` |
| `default_mode` | enum | — | 是 | `home` ↔ `walk_home` | 缺失 → 由 `default_sink_id` 的 `type` 映射 |
| `default_walk_time_s` | number | s | 是 | **默认路径**步行时间 = 区→默认门 + 默认门→默认汇点；>0 | 缺失 → 由 F4+F5 相加；仍缺 → **fail-fast `E_DEFAULT_PATH`** |
| `route_id` | string | — | 是 | `R:{zone_id}:{default_gate}:{default_mode}` | 缺失 → 按规则生成 |
| `status` | enum | — | 是 | 同上 | 缺失 → `UNVERIFIED` |

**为什么单列**：绕行上限 1.2 是拿**默认路径**做分母。若临时用“当前最短路径”代替默认路径，S1 关北门后分母会变，Q10 就无法复算。默认路径必须来自 A 段同一情景的固定表。

### 3.7 F7 引导点位 `guide_points.csv`（M1）

| 字段 | 类型 | 单位 | 必填 | 来源/口径 | 缺失或非法时的降级 |
|---|---|---|---|---|---|
| `point_id` | string | — | 是 | 唯一，如 `SURVEY_OSM_01` | 缺行 → 该点不可选 |
| `x` / `y` | number | 度（WGS84） | 是 | 经度/纬度 | 缺失 → 该点不可选 |
| `standing_staff` | integer | 人 | 是 | 每点位可站人数，默认 2 | 缺失 → 2，标 `DEFAULT_STAFF` |
| `coverage_radius_m` | number | m | 是 | 默认 30 | 缺失 → 30，标 `DEFAULT_RADIUS` |
| `status` | enum | — | 是 | 同上 | 缺失 → `UNVERIFIED` |

### 3.8 F8 情景参数（M2 / L0）

| 参数 | 类型 | 单位 | 默认 | 来源 | 缺失时 |
|---|---|---|---|---|---|
| `clearance_time_s` | number | s | **900** | L0 批准的“计划清空时间”；M2 情景文件 | 用 900，标 `DEFAULT_CLEARANCE_900`；敏感性 600/900/1200。**G1 合成原型取 1800 s**，只为在合理能力下演示重分配，不改契约默认值 |
| `c0` | number | — | **0.3** | 配置 `guidance.c0` | 用 0.3；敏感性 0.1/0.3/0.5 |
| `detour_limit` | number | 倍 | **1.2** | 配置 `max_detour_fraction=0.2` → 1.2 | **fail-fast**（安全参数，不静默） |
| `coverage_radius_m` | number | m | 30 | 配置 | 用 30 |
| `guide_point_budget` | integer | 个 | 20 | 配置 | 用 20 |
| `v0` | number | m/s | 1.34 | 配置 `walking_speed_m_s.v0` | 用 1.34（派生步行时间时） |

### 3.9 F9 `zone_coverage.csv`（M3 输出，供 assign 使用）

| 字段 | 类型 | 单位 | 必填 | 口径 |
|---|---|---|---|---|
| `zone_id` | string | — | 是 | 引用 F1 |
| `pop` | integer | 人 | 是 | 与 F1 一致 |
| `covered_pop` | integer | 人 | 是 | 30 m 内被至少一个选中的点位覆盖的去重人口 |
| `cov_z` | number | — | 是 | `covered_pop / pop`，[0,1] |
| `c_z` | number | — | 是 | `c0 + (1−c0) × cov_z`，[c0,1] |
| `c0` | number | — | 是 | 本次使用的自发服从率 |
| `guide_point_id` | string / null | — | 是 | 该区最近覆盖点位；无覆盖为 `null` |
| `status` | enum | — | 是 | `SYNTHETIC` / `UNVERIFIED` / `DERIVED` |

---

## 4. 缺失、冲突与降级（逐条可执行）

> 总原则：**缺失必须显式降级或 fail-fast，不得静默补 0、不得静默用“看起来合理”的数**。每一个降级都写进 `audit.degradations[]`，格式 `{"code","field","action","affected","impact"}`。

### 4.1 分区人口缺失

顺序：`pop` → `seats` → fail-fast `E_POP`。不允许用 `audience / 16` 均分。

### 4.2 默认门缺失

顺序：`zones.default_gate` → `default_paths.default_gate` → 按 F4 中 **`reachable=true` 且 `distance_m`/`walk_time_s` 都可用**的行取步行时间最小的门（tie 按门 ID 码点序）→ fail-fast `E_DEFAULT_GATE`。派生时标 `DERIVED_DEFAULT_GATE`。`reachable` 空/缺测的行不得当无穷大，也不得用于最小门判定；`reachable=true`+`status=UNVERIFIED` 报待核；若没有可用的 `reachable=true` 行，报缺项/不可达，不静默默认。

### 4.3 门能力缺失

顺序：`capacity_persons_per_s` → `width_m × flow_per_m_s`（默认 1.2）→ fail-fast `E_GATE_CAP`。派生时标 `DERIVED_GATE_CAP`。**不允许**用全场总能力均分。

### 4.4 汇点服务率缺失

顺序：`service_rate` → `batch_size / headway` → fail-fast `E_SINK_RATE`。**不允许**用 `capacity / T` 反推（`capacity` 是同时等候人数，语义不同）。

### 4.5 步行时间缺测与不可达（D023 / D026，F4/F5 共用）

对每一对 `(zone, gate)`（F4）与 `(gate, sink)`（F5）：

1. **先读 `reachable`，不要用 `walk_time_s` 是否为空来反推可达性。**
2. **`reachable=false`**：
   - 必须同时满足：`status=UNREACHABLE`；`distance_m`/`walk_time_s` 留空；`evidence_ref` 含**对应图版本**（`graph_version`/图摘要/证据 ID）的不可达证据；`verification_plan` 非空。
   - 满足 → 该组合**不可用**，LP 中 `x=0`（不创建变量或上界置 0）；**不得用大 M 罚函数**。
   - 任一缺失 → 这不是“不可达”的结论，报 `E_UNREACHABLE_EVIDENCE`；正式求解停止，不得置 0。
3. **`reachable=true`：先判“图上可达”，再按 `status` 和运行类型判数据能否使用（见步骤 5）。**
   - **F4**：`distance_m` 与 `walk_time_s` **都**必须有限且 >0。任一缺失/≤0 → 列为待补并报对应字段（`E_MISSING_DISTANCE` / `E_MISSING_WALK`）；**保留该行 `reachable=true`**；正式求解停止，不得改成 `false`、不得置 0。
   - **F5**：`walk_time_s` 必须有限且 >0（缺失/≤0 → `E_MISSING_WALK`，保留 `reachable=true`）；`distance_m` 若给出必须有限且 >0（M1 本次未要求 F5 距离必填）。
   - 上述字段缺失时，只有显式 `synthetic=true` + `data_status=synthetic` 且运行参数开启估算的合成联调可按步骤 6 估算；D026 获准联调不估算，只报缺项；正式求解不得运行时估算。
4. **`reachable` 为空（仅此条件触发缺测；`status=UNVERIFIED` 单独不触发）**：
   - 图上可达性未判定/缺测；正式求解报 `E_MISSING_REACHABILITY`（列出行）；**不得当 `false`、不得置 0、不得估算**。
5. **`reachable=true` 的数据状态（正式求解）**：
   - `VERIFIED`：可用。
   - `DERIVED`：`derivation_inputs`/证据齐全时可用；否则列待核（`E_PENDING_EVIDENCE`）并停止。
   - `UNVERIFIED`：**草案图可达、路径证据待核**；正式求解报 `E_PENDING_EVIDENCE` 并停止；**不得当缺测、不得置 0、不得改成 `false`**。D026 独立草案就是这种情况；仅可按步骤 6 用于获准联调，不得进入正式结论。
   - `UNREACHABLE` 与 `reachable=true` 矛盾 → 报 `E_STATUS_CONFLICT` 并停止。
6. **联调/合成场景（不得作为默认，不得进入正式结论）**：
   - **合成（唯一允许估算的场景）**：必须显式 `synthetic=true` 且 `data_status=synthetic`，并在运行参数显式开启估算。缺失的 `reachable`/`distance_m`/`walk_time_s` 才可用冻结图 `graph.json` 的最短路：`walk_time_s = distance_m / v0 + stair_penalty_s`（`v0=1.34 m/s`）；仍缺且有 WGS84 坐标时，`distance_m = 1.3 × 直线距离`（1.3 为路径迂回系数）、`walk_time_s = distance_m / v0`。**1.3× 直线距离只允许在此显式合成联调中使用。**
   - **获准联调（D026 独立草案）**：须 L0 批准、`data_status=unverified`、`run_id` 带 `-dry`；只读取草案中已有的路网推算值，可使用 `reachable=true` + `status=UNVERIFIED` 的草案图数据。`distance_m` 或 `walk_time_s` 缺失时，报告具体缺项（`E_MISSING_DISTANCE` / `E_MISSING_WALK`），并**保留该行原有的 `reachable` 状态**；不得估算、不得改成 `false`、不得置 0。`reachable` 为空仍按缺测处理，不估算。
   - 估算行只来自合成场景，标 `ESTIMATED_GEODESIC` / `DERIVED_SYNTHETIC`，并记 `synthetic=true`；D026 获准联调不产生估算行。**不得进入正式结论**。
   - 即使联调，`reachable=false` 且证据齐全仍按不可达 `x=0`；`reachable=false` 无证据报错，不估算。
7. **区级结果**：
   - 某区所有 OD 都是“有证据的不可达” → 该区无法分配，LP 不可行；进入 `docs/assign_feasibility.md` 的降级分支，标 `E_ZONE_UNREACHABLE`。
   - 某区存在未判定/缺测项（`reachable` 空）→ 正式求解报 `E_ZONE_MISSING`，**不得把缺测伪装成 LP 不可行**，不得静默置 0。
   - 某区有 `reachable=true` 但 `status=UNVERIFIED`/待核或字段待补 → 正式求解报 `E_ZONE_PENDING` 并停止；不得当缺测/不可达，不得置 0。

### 4.6 默认路径缺失

顺序：`default_paths.default_walk_time_s` → `F4(z, default_gate) + F5(default_gate, default_sink)`（两段都必须 `reachable=true`；F4 的 `distance_m`/`walk_time_s` 都可用，F5 的 `walk_time_s` 可用）→ fail-fast `E_DEFAULT_PATH`。
默认汇点缺失：从默认门出发取 `F5` 中 **`reachable=true` 且 `walk_time_s` 可用**的最小者；tie 按 `sink_id` 码点序。两段任一为 `reachable=false/UNREACHABLE` → 默认路径不可用，报 `E_DEFAULT_PATH`（不得用估算替代）；任一 `reachable` 为空 → 报 `E_MISSING_REACHABILITY`；任一 `reachable=true`+`status=UNVERIFIED` → 按 §4.5 步骤 5 报待核项，不得静默换路；字段缺失 → 报对应字段（`E_MISSING_DISTANCE`/`E_MISSING_WALK`）。

**分母保护**：若 `default_walk_time_s ≤ 0`，置 `max(default_walk_time_s, 1.0)` 并标 `DEFAULT_PATH_FLOOR_1S`，同时打印告警。合成/正式数据不得出现 0；此保护只防除零。

### 4.7 覆盖数据缺失

`F9` 缺失 → `cov_z = 0`、`c_z = c0`，所有 `guide_point = null`、`guide_count = 0`，标 `NO_COVERAGE_DATA`。此时 `compliance` 仍写出 `c0`，不得写 1.0。

### 4.8 汇点同时容量校核

`capacity` 不进入约束③，但求解后必须做一次**排队校核**：若某汇点的预计峰值队列 `L_s = ρ_s/(1−ρ_s)` 超过 `capacity`，打印 `QUEUE_CAPACITY_WARNING`，并在 `audit` 记录 `sink_id`、`L_s`、`capacity`。这是告警，不改变 LP 可行性；是否升级为硬约束由 L0 在 G2 决定。

### 4.9 冲突优先级

| 冲突 | 处理 |
|---|---|
| `zones.default_gate` 与 `default_paths.default_gate` 不一致 | 以 `default_paths` 为准（它绑定 A 段默认路径），标 `DEFAULT_GATE_CONFLICT` |
| 同一 `(zone,gate,sink)` 多行 | 取第一条，标 `DUPLICATE_ROW`；不求和（求和会重复计能力） |
| `status=VERIFIED` 但三件套缺失 | 降级为 `UNVERIFIED` 并告警（宁可保守） |
| `Σpop ≠ 10,000` | fail-fast `E_POP_TOTAL`；不改数、不缩放 |
| 某区全部 OD 为有证据的 `reachable=false/UNREACHABLE` | fail-fast `E_ZONE_UNREACHABLE`；进入可行性降级 |
| 某区有 `reachable` 空/未判定项 | 正式求解报缺项 `E_ZONE_MISSING`；不得伪装成 LP 不可行、不得置 0 |
| 某区有 `reachable=true` 但 `status=UNVERIFIED` 或字段待补 | 正式求解报待核项 `E_ZONE_PENDING` 并停止；获准联调可按 §4.5 使用 |
| F5 缺 `(gate_id, sink_id)` 行 | 报告缺失该组合，正式求解前停止；不得据此置 0（只有该行 `reachable=false`+`UNREACHABLE`+图版本证据+复核计划才置 0） |
| `reachable=true` 且 `status=UNREACHABLE` | 状态矛盾，报 `E_STATUS_CONFLICT` |

---

## 5. 输出：assign JSON v1.0（**G1 冻结，G4 不再改**）

### 5.1 文件与编码

- 编码 UTF-8，无 BOM；JSON 对象；建议文件名 `assign_{assign_id}.json`。
- 数值不得为 `NaN`/`Infinity`；整数不得写成字符串。
- 记录按 `(zone_id, gate_id, mode)` 的 Unicode 码点升序排列。
- 只写 `flow > 0` 的记录；零流量不写记录（但求解器的 320 个变量仍全部保留在 `audit.variables` / 原型输出中）。

### 5.2 顶层结构

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `format_version` | string | 是 | 固定 `"1.0"` |
| `contract_id` | string | 是 | 固定 `"IC-ASSIGN-01"` |
| `contract_version` | string | 是 | 固定 `"1.0"` |
| `assign_id` | string | 是 | `ASG-{scenario_id}-{YYYYMMDDTHHMMSS}-{8hex}`，全局唯一 |
| `scenario_id` | string | 是 | `S0`…`S3` 或 `SYNTH` |
| `synthetic` | boolean | 是 | 合成数据必须 `true`；正式数据 `false` |
| `data_status` | enum | 是 | `synthetic` / `unverified` / `verified`；与 run_record 口径一致（D017） |
| `created_at` | string | 是 | ISO 8601 带时区，如 `2026-12-13T22:00:00+08:00` |
| `config_hash` | string | 是 | 本次加载配置原始字节的 SHA-256，64 位小写十六进制（D021） |
| `graph_hash` | string | 是 | 本次路网/合成路网规格的 SHA-256，64 位小写十六进制 |
| `clearance_time_s` | number | 是 | 计划清空时间，s |
| `detour_limit` | number | 是 | 固定 `1.2`；写出便于 M2 复核 |
| `c0` | number | 是 | 本次自发服从率 |
| `total_flow` | integer | 是 | 必须等于 `Σpop` = 10,000 |
| `records` | array | 是 | 见 §5.3 |
| `audit` | object | 否 | 求解器状态、目标值、降级、变量表；M2 可忽略 |

### 5.3 记录（record）— 8 个冻结字段

| # | 字段 | JSON 类型 | 单位 | 约束 | 说明 |
|---|---|---|---|---|---|
| 1 | `zone_id` | string | — | 引用 F1，16 区之一 | 需求区 |
| 2 | `gate_id` | string | — | 引用 D015 四门 | 出口 |
| 3 | `route_id` | string | — | 必须等于 `R:{zone_id}:{gate_id}:{mode}` | 区→门→汇点的路线键 |
| 4 | `mode` | enum | — | `metro/bus/taxi/lodging/home` | 汇点方式；与汇点类型一一映射 |
| 5 | `flow` | integer | 人 | `1…10,000`；同区求和 = `pop` | 分配人数 |
| 6 | `guide_point` | string / null | — | 引用 F7 `point_id`；无则 `null` | 引导点位 |
| 7 | `guide_count` | integer | 人 | `0…flow`；`guide_point=null` 时必须为 0 | 受该点位引导的人数 |
| 8 | `compliance` | number | — | `[0,1]`；同区所有记录相同 | 该区有效服从率 `c_z` |

**唯一键**：`(zone_id, gate_id, mode)` 唯一；不得出现两条相同键的记录。

**方式与汇点**：`mode` 决定汇点类型，`home` ↔ `walk_home`。G1/G2 的 `sinks.csv` 每类恰有一个汇点，因此 `mode → sink_id` 唯一解析；若同一 `mode` 出现多个汇点，本 assign 文件**不合法**，必须先升版契约（见 §7），不得由 M2 猜测。

> **与 `data/SCHEMA.md` 草稿的差异（需 L0 知悉）**：M1 的 `assign` 草稿表把 `sink_id` 列为字段；本契约按 L0 最低内容下限的 8 字段为准，JSON **不写** `sink_id`，由 `mode` 唯一解析。若 M2 的加载器需要显式 `sink_id`，它应作为**派生字段**（`mode→sinks.type→sink_id`）存在于内存，不得要求 JSON 增字段；确实需要多汇点同类型时走 v2.0。

### 5.4 不变量（M2 加载器必须逐条校验）

| 编号 | 不变量 | 校验方式 | 违反时 |
|---|---|---|---|
| V1 | `format_version == "1.0"` | 字符串相等 | 拒绝文件 |
| V2 | `Σ records.flow == total_flow == Σ zones.pop` | 整数求和 | 拒绝 |
| V3 | 每个 `zone_id` 的 `Σ flow == pop_z` | 按区求和 | 拒绝 |
| V4 | 每条记录 `route_id == R:{zone}:{gate}:{mode}` | 字符串拼接 | 拒绝 |
| V5 | `mode` 在五类内且汇点类型存在 | 查 F3 | 拒绝 |
| V6 | `(zone_id, gate_id, mode)` 唯一 | 集合大小 | 拒绝 |
| V7 | `flow > 0` 且为整数 | 类型/范围 | 拒绝 |
| V8 | `guide_count ≤ flow`；`guide_point=null → guide_count=0` | 逐条 | 拒绝 |
| V9 | 每区 `compliance` 相同且在 `[0,1]` | 分组 | 拒绝 |
| V10 | 每区正向流量满足 `t(z,g,s) ≤ 1.2 × default_walk_time_s[z]` | 用 F4/F5/F6 复算 | 拒绝（Q10） |
| V11 | `Σ_{z,s} flow(z,g,·) ≤ C_g × clearance_time_s` | 按门求和 | 拒绝（C2 总量；Q9 的 15 分钟窗口另由仿真核验） |
| V12 | `Σ_{z,g} flow(·,·,s) ≤ μ_s × clearance_time_s` | 按汇点求和 | 拒绝（C3 总量） |
| V13 | 不同 `guide_point` 数 ≤ 20（配置预算） | 去重计数 | 拒绝 |
| V14 | 无 `NaN`/`Infinity`/数字字符串 | 类型检查 | 拒绝 |
| V15 | `assign_hash` 与规范序列化一致 | 见 §5.5 | 拒绝（运行记录对不上） |

V10 是**硬约束**：等于 1.2 倍允许（“恰好等于上限允许”，与 `docs/kernel_api.md` §4 一致）。

### 5.5 `assign_hash` 的规范算法

M2 的 run_record 里 `assign_hash` 必须能复算。规范定义：

```python
canonical = json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
assign_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
```

- 只对 `records` 数组做规范序列化；不包含顶层元数据（否则 `created_at` 变化会让哈希不稳定）。
- `records` 必须先按 §5.1 排序；`sort_keys=True` 保证字段序无关。
- 浮点 `compliance` 保留 6 位小数后写入，避免 `0.30000000000000004` 造成哈希漂移。

### 5.6 字段示例（节选 2 条；不是完整文件）

```json
{
  "format_version": "1.0",
  "contract_id": "IC-ASSIGN-01",
  "contract_version": "1.0",
  "assign_id": "ASG-SYNTH-20261213T220000-1a2b3c4d",
  "scenario_id": "SYNTH",
  "synthetic": true,
  "data_status": "synthetic",
  "created_at": "2026-12-13T22:00:00+08:00",
  "config_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "graph_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "clearance_time_s": 900,
  "detour_limit": 1.2,
  "c0": 0.3,
  "total_flow": 700,
  "records": [
    {
      "zone_id": "Z01",
      "gate_id": "G_NORTH",
      "route_id": "R:Z01:G_NORTH:metro",
      "mode": "metro",
      "flow": 620,
      "guide_point": "SURVEY_OSM_01",
      "guide_count": 310,
      "compliance": 0.65
    },
    {
      "zone_id": "Z01",
      "gate_id": "G_NORTH",
      "route_id": "R:Z01:G_NORTH:home",
      "mode": "home",
      "flow": 80,
      "guide_point": "SURVEY_OSM_01",
      "guide_count": 40,
      "compliance": 0.65
    }
  ],
  "audit": {
    "solver_status": "OPTIMAL",
    "objective_person_seconds": 0,
    "degradations": []
  }
}
```

> 示例中的 `config_hash`/`graph_hash` 用 0 占位只为展示格式；真实文件必须是 64 位小写十六进制。
> 本示例只截取 Z01 的 2 条记录（620+80=700），用于演示字段；**完整文件必须覆盖 16 区、`total_flow=10,000`**，否则违反 V2/V3，不得作为可加载文件。

---

## 6. 与 M2 的加载约定

1. M2 用 `--assign <path>` 接收本文件；先按 V1–V15 校验，任一失败即拒绝，不部分加载。
2. `mode → sink_id`：查 `sinks.csv` 中 `type` 对应的唯一汇点；`home` 查 `walk_home`。
3. `route_id`：M2 按 `R:{zone}:{gate}:{mode}` 拆出区、门、方式，再按冻结图求 `zone→gate` 与 `gate→sink` 的有向路径；`route_id` 本身不携带边序列，边序列由 `graph_hash` 对应的图唯一决定（多解按边 ID 码点序决胜，见 `kernel_api.md` §4）。
4. `compliance` 是**期望服从率**；实际分组由 `split_by_compliance(zone, c_z)` 用本次种子的随机数实现，Q12 比较实际比例与 `c_z`（允许 ±5 个百分点）。
5. `guide_point`/`guide_count` 只用于引导覆盖统计与显示，不改变路由；`guide_count` 是“受该点位引导”的人数，不是点位数。
6. 若 M2 的图与 `graph_hash` 不一致，拒绝加载并报告双方哈希。

---

## 7. 冻结与变更规则

### 7.1 版本状态

| 状态 | 版本 | 条件 |
|---|---|---|
| 草稿 | v0.x | 起草人可自行升版 |
| 评审中 | v1.0-rc* | 正文完成，M1/M2/L0 评审 |
| 冻结 | **v1.0** | M3 签署 + M1/M2 消费者签署 + L0 批准，登记 `INTERFACE_CONTRACTS.md` |
| 变更中 | v1.x | 已批准变更实施期 |

### 7.2 冻结后允许 / 不允许

| 变更 | 是否允许 | 流程 |
|---|---|---|
| 改字段名、单位、空值语义、`mode` 枚举 | **不允许** | 只能新开 v2.0，G4 前不接受 |
| 增删 8 个 record 字段 | **不允许** | 同上 |
| 在 `audit` 增加诊断字段 | 允许 | 不影响 M2 解析，版本 +0.0（补注） |
| 在顶层增加必填字段 | 不允许 | 会破坏 M2 加载器 |
| 数据值从 `UNVERIFIED` → `VERIFIED` | 允许 | 不改 schema，走数据更新 |
| 新增同类型汇点（同类多汇点） | 不允许 | 会破坏 `mode→sink_id` 唯一性；须 v2.0 |
| 改 `route_id` 命名规则 | 不允许 | 下游无法对齐历史 assign |

### 7.3 变更流程（沿用 `INTERFACE_CONTRACTS.md` §3）

```
提出 → 填 RFC-IC-ASSIGN-01-NN → M2/M1 影响评估（1 个工作日）
→ L0 批准/驳回 → 版本 +0.1（草稿期）或 +1（冻结后大改）
→ 更新登记表 → 通知下游 → 旧版本留档
```

**紧急变更**：站会口头同步 + 24 h 内补书面；未补书面按未批准处理。

---

## 8. 字段需求单（FR-002 / FR-003 / FR-004）

### 8.1 FR-002：M3 → M1

M1 供数以 [PR #4 的 D026 快照 `9359f20`](https://github.com/Baddddy143/evacuation_project/tree/9359f206b101690e3d7e33c99c85f5fc6bb25d9e) 为准。情景或代理字段保留原有证据状态。D026 路网推算值按 §4.5 用于获准联调，实际路径与服务能力待现场或运营资料核对。

| 需求 | 文件/字段 | 用途 | 最迟到位 | M1 供数答复 | 当前状态与交付边界 |
|---|---|---|---|---|---|
| R1 | `zones.csv`: `zone_id,pop,default_gate,level,status` | 需求守恒、默认门 | 2026-12-16 | **能提供。** 16 区字段齐全，`pop=seats` 合计 10,000 人。按 D016，Z02 为 400、Z03 为 700。 [需求区表](https://github.com/Baddddy143/evacuation_project/blob/9359f206b101690e3d7e33c99c85f5fc6bb25d9e/data/processed/zones.csv) | 可提供情景人数、楼层和默认门草案。16 区均为 `UNVERIFIED`，票区与实际路径待核。 |
| R2 | `gate_capacity.csv`: `gate_id,capacity_persons_per_s,width_m,flow_per_m_s,status,evidence_ref` | 约束② | 2026-12-18 | **替代方案。** 可从 4 条 `type=door` 的 `IND_GATE_*` 出场门边映射。取 `from → gate_id`、`width → width_m`、`capacity → capacity_persons_per_s`，比流量读取 `derivation_inputs.specific_flow_people_per_m_s`，原样保留 `status,evidence_ref,segment_id`。 [边表](https://github.com/Baddddy143/evacuation_project/blob/9359f206b101690e3d7e33c99c85f5fc6bb25d9e/data/processed/edges.geojson) | 4 条门边为 `UNVERIFIED`，各用模型假定 3.0 m × 1.2 人/(m·s) = 3.6 人/s。独立门能力表、实际净宽和共享瓶颈扣减待核，按获准联调范围读取。 |
| R3 | `sinks.csv`: `sink_id,type,capacity,service_rate,batch_size,headway,status` | 约束③、排队估计 | 2026-12-18 | **能提供联调表。** 五类汇点均有 `capacity`（同时容纳/等候人数）和 `service_rate`（人/s），`walk_home` 映射为分配方式 `home`。地铁、公交提供批次和间隔，出租保留原表每车平均载客与单上客位秒/车，按 FR-001 §3 读取连续服务总速率。 [汇点表](https://github.com/Baddddy143/evacuation_project/blob/9359f206b101690e3d7e33c99c85f5fc6bb25d9e/data/processed/sinks.csv) | 5 行均为 `UNVERIFIED`。住宿、步行回家按连续服务，批次字段留空。活动日首批时刻或班次、服务能力及完整接入待核。 |
| R4 | `gate_walktimes.csv`: `gate_id,zone_id,reachable,walk_time_s,distance_m,status,evidence_ref,verification_plan` | 约束④、目标 | 2026-12-18 | **能提供 D026 推算表。** 64 个唯一组合均为 `reachable=true`，距离和时间 64/64 非空，计算状态 `DERIVED`，保留图摘要、路径边序、证据和复核计划。 [区到门矩阵](https://github.com/Baddddy143/evacuation_project/blob/9359f206b101690e3d7e33c99c85f5fc6bb25d9e/data/processed/gate_walktimes.csv) | 64 行证据状态均为 `UNVERIFIED`，可达性仅适用于 D026 图。门槛、楼梯与实际步行线待复核。 |
| R5 | `gate_sink_walktimes.csv`: `gate_id,sink_id,reachable,walk_time_s,distance_m,route_id,status,evidence_ref,verification_plan` | 目标、约束④ | 2026-12-18 | **替代方案。** 可提供 C4 的四门 × 五类汇点预检，含 `gate_id,sink_id,mode,route_id,status,evidence_ref,verification_plan`，`route_id=GS:{gate_id}:{mode}`。 [20 格预检](https://github.com/Baddddy143/evacuation_project/blob/9359f206b101690e3d7e33c99c85f5fc6bb25d9e/docs/evidence/C4/C4_F5_%E9%97%A8%E5%88%B0%E6%B1%87%E7%82%B9%E4%BA%A4%E6%8E%A5%E9%A2%84%E6%A3%80_20261214.csv) | 20 格均 `UNVERIFIED`，`reachable`、完整距离和时间留空。候选室外路段供取证，正式 `gate_sink_walktimes.csv` 等实际汇点入口和连续接入核定后提供。 |
| R6 | `default_paths.csv`: `zone_id,default_gate,default_sink_id,default_walk_time_s,status` | 约束④分母 | 2026-12-18 | **不能提供完整表。** 可从 `zones.csv` 提供 `zone_id,default_gate`；F4 有 D026 模型步行值。 [需求区表](https://github.com/Baddddy143/evacuation_project/blob/9359f206b101690e3d7e33c99c85f5fc6bb25d9e/data/processed/zones.csv) | 默认汇点和完整 F5 待核。待 A 段 `default` 的门、汇点与两段路径确认后，按 F4 + F5 形成固定分母并登记版本。 |
| R7 | `guide_points.csv`: `point_id,x,y,standing_staff,coverage_radius_m,status` | `cov_z`、`c_z` | 2026-12-18 | **能提供候选表。** 20 个点有 ID、WGS84 坐标、来源和复核计划，`standing_staff=2`、`coverage_radius_m=30` 来自项目配置。 [引导候选表](https://github.com/Baddddy143/evacuation_project/blob/9359f206b101690e3d7e33c99c85f5fc6bb25d9e/data/processed/guide_points.csv) | 20 个候选均为 `UNVERIFIED`。可布设性、实际站位、净空和覆盖范围待核，`cov_z` 由 M3 派生。 |

> F4 `reachable=true` 时 `distance_m` 与 `walk_time_s` 均必填（有限正数）；F5 `reachable=true` 时 `walk_time_s` 必填、`distance_m` 若给出须有限正数。F5 缺行、`reachable` 空、`reachable=true`+`UNVERIFIED` 与 `reachable=false`+证据四者分开处理，见 §3.4/§3.5/§4.5。

### 8.2 FR-003：M3 → M2（实测阻抗格式）

| 需求 | 文件/字段 | 用途 | 时点 | 状态 |
|---|---|---|---|---|
| R8 | `realized_edge_times.json`：`edge_id,mean_travel_time_s,density,sample_count`，30 s 快照 | MSA 第 2 轮起的路由成本 | G4 正式使用；G1 只定格式 | 格式 `docs/edge_time_exchange.md` v1.0 已由 M2 签署；**M3 于 2026-12-13 回签** |

### 8.3 FR-004：M2 → M3（assign JSON）

| 需求 | 内容 | 状态 |
|---|---|---|
| R9 | 按 §5 解析 assign；`mode→sink_id`；`route_id` 拆解；V1–V15 校验 | **M2 已回签，可按此开工**（见 §9） |

---

## 9. 签署

| 角色 | 姓名 | 确认范围 | 签名 | 日期 | 状态 |
|---|---|---|---|---|---|
| M3 起草 | 邓佩 | 输入字段、降级分支、assign JSON v1.0 | 邓佩 | 2026-12-13 | **已签** |
| M1 数据供方 | 古政然 | F1–F7 可供性与字段映射 | 古政然 | 2026-12-20 | **已签** |
| M2 消费者 | 刘鑫 | §5 格式可解析、V1–V15 可校验 | 刘鑫 | 2026-12-21 | **已签** |
| L0 批准/冻结 | L0 组长 | 冻结 v1.0、登记变更控制 | L0 组长 | 2026-12-21 | **已批准** |

> 签署即表示已读本契约、认领对应责任、同意 §7 变更规则。L0 已于 2026-12-21 批准并登记，本文件为 **v1.0 冻结**（字段名、单位、空值语义不得再改；变更走 §7）。

> **签署状态（2026-12-21）**　M1、M2、M3 均已签署；L0 已批准并登记 IC-ASSIGN-01 v1.0（见 `docs/INTERFACE_CONTRACTS_G2.md`）。M1 的供数范围见 §8.1 R1–R7。
> M2 已在合成样例上复核 §5 的 8 个字段和 V1–V15。本次回签仅确认接口可用性，正式数据和带方案仿真另行验收。

---

## 10. 冻结检查清单（逐项打勾）

- [x] 每个输入字段有字段名、类型、单位、必填性、供方、到位时点
- [x] 每个缺失分支有明确默认或 fail-fast，且降级有 `code`
- [x] 输出 8 个 record 字段与 L0 最低内容下限逐字一致
- [x] `mode → sink_id` 唯一解析规则写明
- [x] `assign_hash` 规范算法写明
- [x] 四约束在输出侧的校验（V2/V3/V10/V11/V12）写明
- [x] 合成数据必须 `synthetic=true`、`data_status=synthetic`
- [x] 冻结后变更规则与 RFC 流程写明
- [x] M1 正式签署
- [x] M2 正式签署
- [x] L0 批准并登记 v1.0（2026-12-21）
