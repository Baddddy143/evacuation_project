# IC-GRAPH-01 v1.0 · M3 消费方评审回复（2026-12-23）

**回复人：M3 邓佩（优化与决策算法）**

**评审对象：PR #14 / `edebf04`**

| 文件 | SHA-256 |
|---|---|
| `deliverables/G2/M1/IC-GRAPH-01_v1.0.md` | `6de28d1515faa24dae6362c8efc6447498de539d3aaa9db3117e1a9d212ef778` |
| `docs/DATA_DICTIONARY_v1.1.md` | `8962eec5df55295b6f63aab0ca08a1077b2a86b373d0879f4f2a43a56120a1fb` |

已按上述同一对摘要核对实际文件字节，摘要一致；评审对象为 M1 2026-12-22 签署送审稿。

## 结论

**M3 可按此开工。**

确认范围为 IC-GRAPH-01 v1.0 已定义的图节点/边、区、门、汇点、F4 区→门步行矩阵
`gate_walktimes.csv`、`guide_points.csv` 及本送审稿明确列出的批次/不可达/拒收口径；
**不需要修改现有条款即可开工**。以下两条是范围注记，不改变本契约字段，也不作为
M3 反对冻结的理由，但请 L0 在冻结登记时保留，避免把未定义输入误认为已冻结。

## M3 核对结果

1. **区→门键**：`zones.csv` 16 区 Z01–Z16；`gate_walktimes.csv` 64 行，键为
   `gate_id + zone_id`，四门 `G_NORTH/G_SOUTH/G_INNER_1/G_INNER_2` 齐全；64/64 行
   `reachable=true`。实际样例 `Z01 → G_NORTH`：`distance_m=146.390`、
   `walk_time_s=109.246`、`reachable=true`、`calculation_status=DERIVED`、
   `status=UNVERIFIED`，与送审稿一致。
2. **方向**：冻结图 335 条边全部 `direction=forward`；F4 按有向边读取，不做反向补值。
3. **汇点键**：`sinks.csv` 5 个 `sink_id`（`PENDING_METRO/BUS/TAXI/LODGING/WALK_HOME`）
   与 graph 的 5 个 sink 节点一致；`type` 五类齐全。门的 ID 与汇点 ID 均不在同一命名
   空间，M3 分别以 `gate_id`、`sink_id` 读取。
4. **不可达/缺测**：接受字典第 51 行口径——不通时 `reachable=false`、
   `status=UNREACHABLE`，距离/时间空，并附可达集/出边/图摘要；缺测不得转写为不通。
   当前实际 F4 没有 false 行；M3 对空 `reachable`/缺行按 fail-fast 处理，不估算补齐。
5. **绕行**：IC-GRAPH 不定义 1.2× 绕行上限，M3 仍按 IC-ASSIGN-01 §4.7 的 C4 硬约束
   使用 F4（及 F5）时间；不改成罚函数。F4 的 `walk_time_s` 与 F5 口径均按有向最短
   步行时间，未使用 1.3× 直线估算。
6. **批次服务**：接受地铁 `1200/300`、公交 `40/300`、出租 `batch_size=1.5/headway=60`
   且 `service_rate=0.025`、住宿/步行连续且 batch/headway 为空的口径；M3 的 LP 使用
   `service_rate`，不逐车取整，不把空 headway 当零除数。LP 目标/约束不因批次字段被
   改写。
7. **容量与真实输入**：`config/config.yaml` SHA-256 `c6eeff3752d6…`；`graph.json`
   SHA-256 `1d23e85c…`、154 节点/335 边；4 门 door 边容量各 3.6 人/s；5 汇点
   capacity/service_rate 与 `sinks.csv` 一致。所有来源行保留 `UNVERIFIED`，不将
   派生值升级为 `VERIFIED`。

## 两条范围注记（不要求修改本版）

1. **F5 门→汇点矩阵不在 IC-GRAPH v1.0 正文中**：字典 v1.1 只定义
   `gate_walktimes`（F4），没有 `gate_sink_walktimes` 表/字段；IC-ASSIGN-01 §3.5
   才是 F5 契约，R5 目前仍未供正式表。M3 的 G2 联调从冻结图派生了 20 格 F5，标
   `DERIVED_F5_G2` + `UNVERIFIED/DEGRADED`，只作为联调输入，不冒充 M1 正式供数。
   **如果 L0 的 IC-GRAPH 冻结范围要包含门→汇点矩阵，需先补 F5 字段表并重新送审；
   当前这版确认不包含该范围。**
2. **F6/R6 默认路径不在 IC-GRAPH v1.0 正文中**：M1 未供完整 `default_paths.csv`；
   M3 的 G2 输入用 `G2-M3-01` 联调假设（最近且 `service_rate*T≥1000` 的汇点）。
   严格按契约“默认门最近汇点”会落到低能力出租车并导致 LP 不可行；这是
   G3/G4 的风险，不属于本图契约的冻结条件。

以上注记已在 M3 的 G2 输入映射/联调报告中保留；M3 不代替 M2 确认，也不代替 L0 批准。

**签字：邓佩**

**日期：2026-12-23**

**引用摘要（与送审文件同一对）**：

- `IC-GRAPH-01_v1.0.md`：`6de28d1515faa24dae6362c8efc6447498de539d3aaa9db3117e1a9d212ef778`
- `DATA_DICTIONARY_v1.1.md`：`8962eec5df55295b6f63aab0ca08a1077b2a86b373d0879f4f2a43a56120a1fb`

## L0 边界确认补记（2026-12-27）

L0 已核对并确认上述范围判断成立，并将编号精确如下：

- **IC-GRAPH-01 v1.0（PR #14 / `edebf04`）只定义**：图、节点/边、zones、zones_mapping、
  sinks、F4 `gate_walktimes`、`guide_points`；**不含** `gate_sink_walktimes` 与
  `default_paths`。
- **不属于 IC-GRAPH-01 的两项**：IC-ASSIGN-01 的 F5/R5 `gate_sink_walktimes.csv` 与
  F6/R6 `default_paths.csv`。IC-ASSIGN-01 v1.0 的**字段定义已冻结**；未关闭的是
  R5/R6 的**数据供给/取证**（F5 20 格未正式供数，F6 无文件）。
- **L0 的处理**：不把 M3 在 G2 中派生的 F5 与默认汇点纳入本次 IC-GRAPH-01 冻结范围；
  这些值只作 IC-ASSIGN-01 联调输入，保留 **UNVERIFIED/DEGRADED** 标记并单独登记于
  `deliverables/G2/M3/G2_联调派生输入登记_20261227.md`。
- **将来若纳入 IC-GRAPH-01**：需补充字段表、修改正文并重新送审，由 M1/M2/M3 重新确认；
  当前 `edebf04` 的摘要对（`6de28d15…` / `8962eec5…`）随之失效。

M3 按此边界继续 G2 W1 联调输入；不修改 IC-ASSIGN-01 字段定义。

补记签字：**邓佩**　日期：**2026-12-27**
