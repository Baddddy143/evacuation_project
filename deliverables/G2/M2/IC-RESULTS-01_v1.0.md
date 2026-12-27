# IC-RESULTS-01 v1.0 运行记录契约（送审稿）

M2 拟稿，2026-12-27。等待本人审批、M3 确认与 L0 批准登记。只用于 G2 未核联调。[变更申请](RFC-IC-RESULTS-01-01.md)含保留 G1 原件的方案。

## 1. 评审对象

以下 SHA-256 按原始字节计算。批准前，原目录中的 G1 版保持原样。

| 对象 | SHA-256 |
|---|---|
| [JSON Schema 2020-12](../../../results/run_record.schema.json) | `ff1283d478279c3a7fadb0a3b3de84f1fed341abb678bbb935f0910fb68f0680` |
| [指标规范 G2 稿](contracts/metrics_spec.md) | `267d3f8d71559dd15e33a4eaa2032ef3d5a4abea9224a2313b8c8d63fbe9b40a` |
| [内核接口 G2 稿](contracts/kernel_api.md) | `4fe6a2aad8a5f6d00f07d7f9c7d3fb8bca2ca80c5b979e02cb99415388f96640` |

## 2. 记录与适用范围

保留 schema 的 19 个必填键及合成图可选键。JSON 使用 UTF-8，禁止非有限值。一个运行目录只含一个方案的一轮结果。读者先验 schema，再核对运行标识、图与配置、方案哈希、数据等级，最后检查质检报告和同目录轨迹。

| 分组 | 规则 |
|---|---|
| `run_id`、`data_status`、`group`、`strategy` | 本轮实际图以情景、组、种子、时长、输入指纹前 12 位和 `-dry` 组成标识，`unverified` 只写 `run_record.draft.json`。E 组及 B1 固定 `default`。B2 用 `route`，B3 用 `route+mode`。 |
| `assign_hash`、`assign_file`、`iterations`、`converged` | 无分配写 null、null、0、null。有分配按 [IC-ASSIGN-01](../../../docs/assign_contract.md) 核对记录数组摘要并保存文件名。此轮 B3 只做一次验证，写 1 和 false，不能据此判定 MSA 收敛。 |
| `T95_s`、`T100_s`、`peak_density`、`high_risk_duration_s` | 基于汇点实际吸收的首次达标秒数、限幅后的峰值人/m²、任意边严格超过 4 人/m² 的去重秒数。未达标时间写 null，原因写入 `run.log`。 |
| `bottleneck_top3`、`gate_gini`、`guide_coverage`、`effective_compliance` | 按边上人时占比降序取前三，平局按边 ID。基尼计入未使用出口。引导覆盖率与服从率按人口加权，完整公式、单位和空值见指标附件。 |
| `served_by_gate`、`served_by_mode` | 分别按首经门和最终被吸收的方式统计，两组总计均等于截止已吸收人数。门键为 G_NORTH、G_SOUTH、G_INNER_1、G_INNER_2。方式键为 metro、bus、taxi、lodging、home。 |
| `config_hash` | [config.yaml](../../../config/config.yaml) 原始字节 SHA-256，须与图及配置摘要文件一致。 |

合成记录另存 `results/synthetic/`。联调假设、未核图或供数字段未核时不得升格。不将合成或未核输入送入正式汇总或正式 MSA。参见 [E1](evidence/r2/E1_s1.draft.json)、[E6](evidence/r2/E6_s1.draft.json)及其[空值理由](evidence/r2/E6_s1.txt)、[B3](evidence/r2/B3_s1.draft.json)。

## 3. 旁路证据

- 每 5 s 记录 `trace.jsonl`，含初始与截止时刻。Q4 按 `queue_by_sink` 逐汇点查非负整数、容量及总数。Q6 按每 30 s 的 `reroute.eligible` 和 `reroute.changed` 比较。分母为仍有后续路径、所在边开放的重算对象，包括有效指派保持者。分子为本次实际更换后续路径人数。分母为 0 的窗口不计算比例。每个有效窗口严格小于 20% 才合格。
- 常规重算在预计下一窗可出边时提交。封边迫使路径失效时立即响应。恰逢 30 s 边界的后续路径强制更改计入 Q6。其他时刻的临时改道、已在封边上的中止、给出的指令和实际退回数分别记入 `run.log`，不把指令当成已执行改道。请 L0 复核此统计边界。
- [阻抗规范](../../../docs/edge_time_exchange.md)保持签署版。`iter_<轮号>/realized_edge_times.json` 每窗给全图每个有向边恰好一行，键为 `edge_id`、`mean_travel_time_s`、`density`、`sample_count`。完成样本归入 (a,b]，密度用 [a,b) 六次限幅步首的均值。无完成样本时计数为 0、均值为 null。消费方回退不得写回文件，封边不可用。是否可达须查情景和图，不能靠 null 推断。
- 轨迹、日志、阻抗和 QA 报告均与主记录分离。整组复跑命令见[内核说明](G2内核说明.md)。

## 4. 变更与签认

按[契约续册 §3](../../../docs/INTERFACE_CONTRACTS_G2.md)登记、评估和批准。字段、单位、计算口径或空值语义拟变更时，由 M2 提交影响范围与复算方案，M3 会签，L0 批准后升版、归档旧件、登记摘要并通知相关成员。阻抗签署不能替代本契约确认。

| 身份 | 结论 | 签名及日期 |
|---|---|---|
| M2 起草方 | 待本人审批 | |
| M3 消费方 | 待书面确认上述三个摘要 | |
| L0 批准人 | 待裁定并登记版本 | |
