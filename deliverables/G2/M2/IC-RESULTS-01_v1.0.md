# IC-RESULTS-01 v1.0 运行记录契约（送审稿）

M2 于 2026-12-27 起草，2026-12-29 修订并签署送审稿。仅供 G2 未核联调。M3 待书面确认，L0 尚未批准或冻结。[变更申请](RFC-IC-RESULTS-01-01.md)记录入口整改和历史差异。

## 1. 评审对象

三方以同一组三份文件的原始字节 SHA-256 为准。复核时从同一版本取得三份文件，逐项核对下表。任一文件发生变化，须更新下表并按新摘要重新确认。G1 冻结原件保持只读。

| 对象 | SHA-256 |
|---|---|
| [JSON Schema 2020-12](../../../results/run_record.schema.json) | `ff1283d478279c3a7fadb0a3b3de84f1fed341abb678bbb935f0910fb68f0680` |
| [指标规范 G2 稿](contracts/metrics_spec.md) | `267d3f8d71559dd15e33a4eaa2032ef3d5a4abea9224a2313b8c8d63fbe9b40a` |
| [内核接口 G2 稿](contracts/kernel_api.md) | `41b07a3c499a5ab17419a85db26c35de8e597a4c74be04012bde96777cc7cbd4` |

## 2. 记录与适用范围

保留 Schema 的 19 个必填键。可选键 `draft_of` 供未核记录引用同一实验的正式编号，无对应编号时省略。`run_fingerprint` 为合成输入指纹，兼容标记 `synthetic` 若出现须与 `data_status` 一致。JSON 使用 UTF-8，禁止非有限值。一个运行目录只含一个方案的一轮结果。读者先验 Schema，再核对运行标识、图与配置、方案哈希、数据等级，最后检查质检报告和同目录轨迹。

| 分组 | 规则 |
|---|---|
| `run_id`、`data_status`、`group`、`strategy` | 真实图标识由情景、组、种子、时长和输入指纹前 12 位组成。`unverified` 追加 `-dry`，记录名为 `run_record.draft.json`。命令行 `--dry` 则只校验、不落盘。E 组及 B1 固定 `default`。B2 用 `route`，B3 和可选 B4 用 `route+mode`。 |
| `assign_hash`、`assign_file`、`iterations`、`converged` | 无分配依次写 `null`、`null`、`0`、`null`。有分配按 [IC-ASSIGN-01 §5.5](../../../docs/assign_contract.md) 重算 `records` 数组的 SHA-256，保存完整摘要和文件名。本轮 B3 只验证一次，写 `1` 和 `false`。 |
| `T95_s`、`T100_s`、`peak_density`、`high_risk_duration_s` | 基于汇点实际吸收的首次达标秒数、限幅后的峰值人/m²、任意边严格超过 4 人/m² 的去重秒数。未达标时间写 null，原因写入 `run.log`。 |
| `bottleneck_top3`、`gate_gini`、`guide_coverage`、`effective_compliance` | 按边上人时占比降序取前三，平局按边 ID。基尼计入未使用出口。引导覆盖率与服从率按人口加权，完整公式、单位和空值见指标附件。 |
| `served_by_gate`、`served_by_mode` | 分别按首经门和最终被吸收的方式统计，两组总计均等于截止已吸收人数。门键为 G_NORTH、G_SOUTH、G_INNER_1、G_INNER_2。方式键为 metro、bus、taxi、lodging、home。 |
| `config_hash` | [config.yaml](../../../config/config.yaml) 原始字节 SHA-256，须与图及配置摘要文件一致。 |

**分配与回放。** 通过 `--assign` 指定实际文件。新记录的 `assign_file` 只写文件名。回放旧版相对路径记录时，仅当双方的完整 `assign_hash` 非空且一致，才允许忽略旧标签的相对目录前缀。文件名、运行标识及其余字段仍须核对。回放保留原记录字节，不按记录中的路径读取文件。输入文件如声明了 `audit.assign_hash`，须与重算值一致。

**B3 单轮边界。** 本轮若输入声明 `audit.msa_rounds` 或 `audit.converged`，须分别为整数 `1` 和布尔值 `false`。声明冲突时拒绝运行，缺省时按单轮处理。该记录仅证明完成一次仿真验证，不能据此判定 MSA 已收敛。

合成记录另存 `results/synthetic/`。使用联调假设、未核图或未核字段时，结果保留未核状态。合成和未核记录均不得进入正式汇总或正式 MSA。历史样例见 [E1](evidence/r2/E1_s1.draft.json)、[E6](evidence/r2/E6_s1.draft.json)及其[空值理由](evidence/r2/E6_s1.txt)、[B3](evidence/r2/B3_s1.draft.json)。

## 3. 旁路证据

- 每 5 s 记录 `trace.jsonl`，含初始与截止时刻。Q4 按 `queue_by_sink` 逐汇点查非负整数、容量及总数。Q6 按每 30 s 的 `reroute.eligible` 和 `reroute.changed` 比较。分母为仍有后续路径、所在边开放的重算对象，包括有效指派保持者。分子为本次实际更换后续路径人数。分母为 0 的窗口不计算比例。每个有效窗口严格小于 20% 才合格。
- 按 L0 对 Q6 的裁定，恰逢 30 s 边界的后续路径强制改道计入该窗。常规重算在预计下一窗可出边时提交，封边迫使路径失效时立即响应。其他时刻的临时改道、已在封边上的中止、给出的指令和实际退回数分别记入 `run.log`。仅发出指令不计为已换路。
- S2、S3 按[内核接口 §6](contracts/kernel_api.md)计算事故半径。点燃前为 0，60 s 时为 10 m，之后每秒扩张 1.5 m，上限 80 m。新增封边及重定向事件随时间写入诊断日志，主记录不增字段。
- [阻抗规范](../../../docs/edge_time_exchange.md)保持签署版。`iter_<轮号>/realized_edge_times.json` 每窗给全图每个有向边恰好一行，键为 `edge_id`、`mean_travel_time_s`、`density`、`sample_count`。完成样本归入 (a,b]，密度用 [a,b) 六次限幅步首的均值。无完成样本时计数为 0、均值为 null。消费方回退不得写回文件，封边不可用。是否可达须查情景和图，不能靠 null 推断。
- 轨迹、日志、阻抗和 QA 报告均与主记录分离。整组复跑命令见[内核说明](G2内核说明.md)。

## 4. 变更与签认

按[契约续册 §3](../../../docs/INTERFACE_CONTRACTS_G2.md)登记、评估和批准。字段、单位、计算口径或空值语义拟变更时，由 M2 提交影响范围与复算方案，M3 会签，L0 批准后升版、归档旧件、登记摘要并通知相关成员。阻抗签署不能替代本契约确认。

| 身份 | 结论 | 签名及日期 |
|---|---|---|
| M2 起草方 | 同意按 §1 三份摘要将本版作为 G2 未核联调送审稿提交 M3 复核。保留 E6、E10 原质检结论。 | 刘鑫，2026-12-29 |
| M3 消费方 | 待书面确认上述三个摘要 | |
| L0 批准人 | 待裁定并登记版本 | |
