# IC-RESULTS-01 v1.0 · M3 消费方书面确认

确认人：M3 邓佩（优化与决策算法）

日期：2026-12-29

依据：L0 2026-12-29 要求，按 M2 已签署的三份摘要核对并书面确认。

## 1. 确认对象（M2 已签三份摘要）

| 对象 | SHA-256 |
|---|---|
| `results/run_record.schema.json` | `ff1283d478279c3a7fadb0a3b3de84f1fed341abb678bbb935f0910fb68f0680` |
| `deliverables/G2/M2/contracts/metrics_spec.md` | `267d3f8d71559dd15e33a4eaa2032ef3d5a4abea9224a2313b8c8d63fbe9b40a` |
| `deliverables/G2/M2/contracts/kernel_api.md` | `4fe6a2aad8a5f6d00f07d7f9c7d3fb8bca2ca80c5b979e02cb99415388f96640` |

本组摘要按 PR #18 / `6222d5082e313b7d5a171b259e672dbb15d3de08` 的副本核对
（M2 已按 L0 记录的签署版本提交；本确认不代替 L0 批准）。

## 2. M3 消费核对

- **19 个必填键**保留 G1 结构：`run_id → config_hash`；`assign_hash/assign_file/iterations/converged`
  对 B2/B3/B4 按实际分配方案写入，B3 本次只做单轮验证（`iterations=1`、`converged=false`），
  不据此判定 MSA 收敛。
- **空值语义**：无分配为 `null`、无分配时 `iterations=0`、无分配时 `converged=null`；
  未达标时间不写 0；`data_status=unverified` 且 `synthetic=false`；`run_id` 带 `-dry`。
  这些与 M3 的 B3 回读和 `assign_hash` 对账兼容。
- **B3/阻抗**：`iter_1/realized_edge_times.json` 的 30 s 快照、每窗全图有向边、`mean_travel_time_s`
  的 `null`/`sample_count` 语义可作为 M3 的读取格式；M3 只做独立回读，不把单轮结果当正式 MSA。
- **事故/结果**：80 m `hazard_radius` 上限、封边与 Q6 统计边界已在送审稿中说明；
  E6/E10 的 Q2/Q5/Q6 失败保持，不因本次确认降低阈值或改变口径。
- **记录一致性**：M3 独立回读 B3 包时，`assign_hash` 与本轮 `assign_S0.json` 一致；
  schema/指标/内核三份摘要与 M2 记录一致。

## 3. 结论

**M3 可按 IC-RESULTS-01 v1.0 送审稿及上述三份摘要开工（消费）。**

该确认仅表示 M3 可按此读取/复核 G2 运行记录；不表示 L0 已批准、契约已冻结，也不表示
PR #18 已合并或 G2 门禁放行。Q 失败、E6/E10 复核、NCR-G2-02 和 PR #18 Draft 状态保持不变；
正式 MSA/阻抗闭环仍待后续工作。

签字：**邓佩**　日期：**2026-12-29**
