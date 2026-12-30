# G2 契约登记与变更控制总表（续册）

| 项 | 内容 |
|---|---|
| 版本 | **G2-REG-v0.13（2026-12-31 更新）** |
| 最近更新 | 2026-12-31：PR #15、PR #17 已合并；NCR-G2-01 关闭；IC-GRAPH-01 v1.0 于 **2026-12-31 00:48** 冻结；IC-RESULTS-01、IC-ASSIGN-01、IC-GRAPH-01 三份 G2 契约均为 v1.0 |
| 维护人 | L0 组长（唯一可写人） |
| 与 G1 的关系 | G1 冻结快照为 `docs/INTERFACE_CONTRACTS.md`（SHA-256 `f33182353bda7aacef6b7aa1dc3cee12629d5739a4e1374b39525f8a58c4f41c`，在 `frozen/G1/SHA256SUMS.txt` 内）；**该文件的冻结字面不得再改**。本文件是 G2 续册，承载 G2 的契约状态、冻结审计与变更登记，不改变 G1 快照。 |
| 适用 | G2 内核打通期至结项；G2 结束时 IC-GRAPH-01、IC-RESULTS-01 必须冻结为 v1.0（IC-ASSIGN-01 已冻结）。 |
| 规则 | 谁起草、谁维护正文；谁冻结、谁批准变更。冻结后字段名、单位、空值语义不得改名；变更走本文件 §3。 |

> **为什么有续册**：2026-12-22 G2 W1 时，L0 曾在 `docs/INTERFACE_CONTRACTS.md` 内追加 G2 审计，触发 G1 清单工作树 150/151（M1 PR #14 发现）。L0 已将该文件**恢复为 G1 冻结字面**（SHA-256 `f3318235…`），G2 内容移入本续册；同时补入被 `.gitignore` 漏掉的四份 M2 归档日志。此后 `sha256sum -c frozen/G1/SHA256SUMS.txt`（工作树）与归档副本均 151/151、无例外。**G1 冻结基线只读，G2 契约控制以本续册为准。**

## 1. 契约总表

| 契约ID | 契约名称 | 起草人 | 消费者 | 冻结时点 | 当前版本 | 状态 | 变更审批 | 载体文件 | 关联门禁项 |
|---|---|---|---|---|---|---|---|---|---|
| **IC-GRAPH-01** | 图数据契约（graph） | M1 古政然 | M2、M3 | **2026-12-31 00:48（L0 批准）** | **v1.0**（PR #14 / `edebf04` 的送审稿；M1 2026-12-22；M2 2026-12-23；M3 2026-12-23；PR #15 最终 head `cecaf51` 合并修复 NCR-G2-01） | **冻结**（M1 已签、M2/M3 已确认、L0 2026-12-31 批准；NCR-G2-01 已关闭） | L0 批准；数据字段变更需 M1 会签 + M2/M3 影响评估 | `docs/DATA_DICTIONARY_v1.1.md`（冻结字段正文）、`deliverables/G2/M1/IC-GRAPH-01_v1.0.md`（冻结正文）；G1 载体 `data/SCHEMA.md` | 4、5、6、7、12 |
| **IC-RESULTS-01** | 运行记录契约（results） | M2 刘鑫 | M3、L0 | **2026-12-29 23:49（L0 批准）** | **v1.0**（PR #18 / `93162f6` 的 G2 送审稿；G2 附件 `deliverables/G2/M2/contracts/kernel_api.md`、`metrics_spec.md`；G1 原文件未改） | **冻结**（M2 已签、M3 已确认、L0 2026-12-29 批准；NCR-G2-02 已关闭） | L0 批准；字段变更需 M2 起草 + M3 会签 | `results/run_record.schema.json`、`deliverables/G2/M2/IC-RESULTS-01_v1.0.md`（冻结正文）；G1 载体 `docs/metrics_spec.md`、`docs/kernel_api.md` | 10、12 |
| **IC-ASSIGN-01** | 分配契约（assign） | M3 邓佩 | M2、L0 | 2026-12-21（实际冻结） | **v1.0** | **冻结**（M3 12-13、M1 12-20、M2 12-21 已签；L0 2026-12-21 批准） | L0 批准；字段变更需 M3 起草 + M1/M2 会签 | `docs/assign_contract.md`、`docs/assign_model.md`、`docs/assign_feasibility.md` | 11、12 |

**状态取值**：草稿 → 评审中 → 冻结（v1.0）→ 变更中（v1.x）。当前 **IC-GRAPH-01**（2026-12-31 00:48）、**IC-RESULTS-01**（2026-12-29 23:49）、**IC-ASSIGN-01**（2026-12-21）均为 **v1.0 冻结**。

## 2. G2 冻结前置审计（按 G1 §6 检查清单）

> 2026-12-22 更新：IC-GRAPH-01 已收到 M1 的 v1.0 送审稿；IC-RESULTS-01 尚未收到 M2 的 G2 交付。**结论：两份都不满足冻结条件，本期不批准冻结、不升 v1.0、不代签。**
>
> **2026-12-23 更新**：M1 已提交 `edebf04`（基于 L0 更正提交 `d32b7e2`）落实预审返工；L0 现场复验通过（`g2_m1.py` exit 0，工作树/归档 151/151，exceptions 均为空）。IC-GRAPH-01 v1.0 已由 M1 于 2026-12-22 签署；仍待 M2/M3 消费方书面确认与 L0 批准登记，**仍不冻结**。详见 `deliverables/G2/L0/G2_M1_PR14_edebf04_现场复验_2026-12-23.md`。
>
> **2026-12-23 21:00 更新**：M2 刘鑫已通过 PR #16（`d5ba878`）出具 `deliverables/G2/M2/IC-GRAPH-01_M2.md`，结论“可按此开工”，正确引用并绑定 `edebf04` 的同一对摘要；L0 核对有效并登记。**M3 邓佩仍待确认**；IC-GRAPH-01 仍不冻结。

| §6 检查项 | IC-GRAPH-01（M1 起草；M2/M3 消费） | IC-RESULTS-01（M2 起草；M3/L0 消费） |
|---|---|---|
| 字段名/类型/单位/必填齐全，无“待定” | **满足**：`docs/DATA_DICTIONARY_v1.1.md` 给出字段、类型、必填/可缺/条件必填、单位与语义；`IC-GRAPH-01_v1.0.md` 给出输入、拒收、容量/批次口径。M1 已于 2026-12-22 签署 v1.0 送审稿（`edebf04`） | **满足**：PR #18 / `93162f6` 的 `IC-RESULTS-01_v1.0.md` + `contracts/kernel_api.md`/`metrics_spec.md`；保留 G1 19 键与 80 m 上限；已冻结 2026-12-29 23:49 |
| 空值/未知值语义明确（`UNVERIFIED` + 假定值，非留空） | **满足**：v1.1 定义 CSV 空单元格与 JSON null 同义；未核必带 `assumed_value` / `sensitivity_range` / `verification_plan`；缺测不得转“不通”；0 仅作数值 | **满足**：G1 schema 与 IC-RESULTS-01 v1.0 明确 null/未达标/缺测语义；已冻结 |
| 至少一个真实样例可被 schema/解析器接受 | **满足**：真实冻结图（154/335）及 v2 矩阵；样例 `Z01 → G_NORTH`：`distance_m=146.390`、`walk_time_s=109.246`、`reachable=true`、`calculation_status=DERIVED`、`status=UNVERIFIED`（已对 G1 基线核对） | **满足**：PR #18 已合并；E1/E2/E6/E10/B3 记录与 schema 校验、B3 单轮回读已入库；已冻结 2026-12-29 |
| 消费方书面确认“可按此开工” | **满足**：M2 已确认（2026-12-23，PR #16 / `d5ba878`）；M3 已确认（PR #15 正式回复，随 `cecaf51` 合并）；L0 已批准 | **满足**：M2 已签、M3 已确认 2026-12-29（PR #19 / `2e3952e`）；L0 已批准并冻结 |
| 变更控制条款已写入正文 | **满足**：`IC-GRAPH-01_v1.0.md` 有“变更及签认”条款，并引用本续册 §3；已冻结 | **满足**：IC-RESULTS-01 §4 已写变更/签认；L0 已批准冻结 |
| 状态/版本/冻结时点 | **满足**：v1.0，冻结时点 **2026-12-31 00:48** | **满足**：v1.0，冻结时点 **2026-12-29 23:49** |
| 冻结版本哈希记录 | **满足**：`IC-GRAPH-01_v1.0.md` = `6de28d1515faa24dae6362c8efc6447498de539d3aaa9db3117e1a9d212ef778`；`DATA_DICTIONARY_v1.1.md` = `8962eec5df55295b6f63aab0ca08a1077b2a86b373d0879f4f2a43a56120a1fb` | **满足**：契约 `b76a24fa…`；schema `ff1283d4…`；metrics `267d3f8d…`；kernel `41b07a3c…`；已登记 2026-12-29 |

> 2026-12-22 20:55：M1 PR #14（`g2/m1-data` / `9036d7a`）已提交 IC-GRAPH-01 v1.0 送审稿与数据字典 v1.1；L0 阶段性预审 **有条件通过（材料层面）**，见 `deliverables/G2/L0/G2_M1_PR14_阶段性预审_2026-12-22.md`。M1 签署与 M2/M3 消费方确认仍待完成，**不冻结**。

> 2026-12-23 16:15：M1 返工提交 `edebf04`；L0 现场复验通过，工作树/归档 151/151、exceptions 均为 `[]`；M1 已签。评审请求已发给 M2/M3（见 §4）；**待两位书面确认后由 L0 批准登记冻结**。

**W2 冻结前置（由 L0 验收、成员本人签署）**：
1. **M1（已完成 2026-12-22）**：已提交 IC-GRAPH-01 v1.0 与数据字典 v1.1，已签署并绑定同一对摘要，引用已更新为本续册 §3（`edebf04`）；冻结时点由 L0 在冻结时填写。
2. **M2（已完成 2026-12-23）**：已出具书面“可按此开工”（PR #16 / `d5ba878`）。**M3（已完成）**：已正式回复“可按此开工”（PR #15；最终 head `cecaf51`），L0 已于 2026-12-31 登记冻结。
3. **M2**：已提交 IC-RESULTS-01 v1.0 送审稿（PR #18 / `6222d508`，G2 附件及 169 passed 证据）；M2 待签、M3 待确认、L0 未批准；NCR-G2-02 待修。
4. **L0**：收到上述证据后按 §6 七项逐项打勾，在本续册 §1/§5 登记批准与冻结时点，通知下游。

## 3. 变更控制流程

```
提出（任何人） → 填《契约变更单》 → 影响评估（受影响方 1 个工作日内）
→ L0 批准/驳回 → 版本 +0.1（草稿期）/ +1（冻结后大改）→ 更新本续册 → 通知下游 → 旧版本留档
```

- 冻结后（v1.0+）：任何字段名、单位、空值语义变更须 L0 批准；未批准变更视为无效，下游有权拒接。
- 紧急变更：允许先口头（站会）同步、24 小时内补书面；未补书面按未批准处理。
- 变更单编号：`RFC-IC-{契约编号}-{NN}`；登记在下表。

### 变更登记表

| 变更单号 | 契约ID | 提出人 | 变更内容 | 影响评估 | 批准人 | 批准日期 | 新版本 |
|---|---|---|---|---|---|---|---|
| 〔暂无〕 | — | — | — | — | — | — | — |

## 4. G2 消费者评审请求

| 请求 | 契约 | 送审版本/哈希 | 接收方 | 要求 | 状态 |
|---|---|---|---|---|---|
| REV-G2-IC-GRAPH-01-01 | IC-GRAPH-01 | `IC-GRAPH-01_v1.0.md`（SHA-256 `6de28d15…`）+ `DATA_DICTIONARY_v1.1.md`（SHA-256 `8962eec5…`），PR #14 / `edebf04` | M2 刘鑫、M3 邓佩 | 按同一对 SHA-256 审阅；逐项确认字段/单位/必填/null/键/方向/不可达/批次与绕行；书面回复“可按此开工”或列出需修改条款 | **M2 已确认（PR #16 / `d5ba878`）；M3 已确认（PR #15 最终 `cecaf51`）；L0 已批准并登记冻结（2026-12-31 00:48）** |
| REV-G2-IC-RESULTS-01-01 | IC-RESULTS-01 | PR #18 / `93162f6` 的 `IC-RESULTS-01_v1.0.md` + `contracts/kernel_api.md` + `contracts/metrics_spec.md`；Schema `ff1283…`、指标 `267d3f8d…`、接口 `41b07a3c…`（完整值见送审稿 §1） | M3 邓佩、L0 | M3 核对三份摘要并书面“可按此开工”；独立回读 B3；L0 审阅并批准 | **M2 已签 2026-12-29；M3 已确认（PR #19 / `2e3952e`）；L0 已批准并登记冻结（2026-12-29 23:49）** |

> 详细评审请求与签回区见 `deliverables/G2/L0/G2_IC-GRAPH-01_v1.0_消费方评审请求_2026-12-23.md`。

## 5. 签署区

| 契约ID | 起草人签署 | 消费者签署 | L0 登记 | 冻结签署（v1.0） |
|---|---|---|---|---|
| IC-GRAPH-01 | M1 古政然：**已签 2026-12-22（PR #14 / `edebf04`）** | M2 刘鑫：**已确认 2026-12-23（PR #16 / `d5ba878`）**　M3 邓佩：**已确认 2026-12-23（PR #15 最终 `cecaf51`）** | **L0 已批准 2026-12-31 00:48** | **v1.0 冻结（2026-12-31 00:48）** |
| IC-RESULTS-01 | M2 刘鑫：**已签 2026-12-29（PR #18 / `93162f6`）** | M3 邓佩：**已确认 2026-12-29（PR #19 / `2e3952e`）** | **L0 已批准 2026-12-29 23:49** | **v1.0 冻结（2026-12-29 23:49）** |
| IC-ASSIGN-01 | M3 邓佩：已签 2026-12-13 | M1 古政然：已签 2026-12-20　M2 刘鑫：已签 2026-12-21 | L0：已批准 2026-12-21 | **v1.0 冻结（2026-12-21）** |

## 6. L0 冻结检查清单（逐项打勾后方可冻结）

- [ ] 字段名、类型、单位、必填性齐全，无“待定”
- [ ] 空值/未知值语义明确（`UNVERIFIED` + 假定值，非留空）
- [ ] 至少一个真实样例（demo 输出或手工样例）可被 schema/解析器接受
- [ ] 消费方（M2/M3）书面确认“可按此开工”
- [ ] 变更控制条款已写入正文
- [ ] 本续册“状态”改为「冻结」、版本改为 v1.0、冻结时点填写实际时间
- [ ] 冻结版本哈希记入本续册附注或 `docs/config_freeze_note.md`

> **IC-RESULTS-01 专用核对（2026-12-29 23:49）**：以上七项已逐项满足并记录于 `deliverables/G2/L0/G2_M2_PR18_合并与IC-RESULTS冻结_2026-12-29.md`；IC-RESULTS-01 v1.0 已冻结。
>
> **IC-GRAPH-01 专用核对（2026-12-31 00:48）**：以上七项已逐项满足并记录于 `deliverables/G2/L0/G2_M3_PR15_PR17_合并与IC-GRAPH冻结_2026-12-31.md`；IC-GRAPH-01 v1.0 已冻结。NCR-G2-01 已关闭。

## 7. 附注

- IC-ASSIGN-01 v1.0 已冻结（2026-12-21），`docs/assign_contract.md` 页首/§6 的元数据滞后。**更正**：该文件在 G1 151 清单内，不能回写；元数据差异只在 G2 续册登记（见 NCR-G2-01）。M3 PR #15 的 8 行元数据同步已打回。
- 2026-12-22 L0 更正：G1 归档缺四份 M2 日志（`.gitignore` 的 `*.log` 导致未被跟踪；工作树原件哈希匹配）。L0 已以原字节补入 `frozen/G1`，`SHA256SUMS.txt` 未改；G1 清单工作树与归档副本均 151/151。
- 2026-12-22 L0 更正：`docs/INTERFACE_CONTRACTS.md` 恢复 G1 冻结字面；G2 契约审计与登记移入本续册。
- 2026-12-23 L0 现场复验：`edebf04` 上 `g2_m1.py` exit 0；工作树/归档 151/151；`work_exceptions=[]`、`archive_exceptions=[]`；M1 已签 v1.0 送审稿；阶段材料可申请合并，契约仍不冻结。评审请求已登记为 REV-G2-IC-GRAPH-01-01。
- 2026-12-23 M2 消费方确认：PR #16 / `d5ba878` 的 `deliverables/G2/M2/IC-GRAPH-01_M2.md` 明确“可按此开工”，绑定 `edebf04` 的同一对摘要；L0 核对有效。M3 仍未确认，IC-GRAPH-01 不冻结。
- 2026-12-23 M2 评审附注：G1 `docs/kernel_api.md` §6 未写 `hazard_radius` 80 m 上限，M2 代码按冻结配置 `incident.max_radius_m=80` 实现并已测试；要求在 IC-RESULTS-01 v1.0 正文对齐。该事项不阻塞 IC-GRAPH-01 的 M2 确认。
- 2026-12-24：L0 合并 M1 PR #14（合并提交 `74c1077`），M1 的 G2 阶段数据复核包及 IC-GRAPH-01 v1.0 送审稿、数据字典 v1.1 已入 main。合并后 `g2_m1.py` exit 0，工作树/归档 151/151，exceptions 均为 `[]`。**合并不使契约冻结**；仍待 M3 确认后由 L0 批准登记。
- 2026-12-24：PR #16 已合并（merge commit `859773ad047621b8dc1d5b36fbee3614b5119dfd`），`deliverables/G2/M2/IC-GRAPH-01_M2.md` 消费方确认已入 main；M2 的 W1–W3 代码/测试亦入 main。合并后 L0 现场 36/36、全量 159 passed、`review_graph.py` exit 0、`g2_m1.py` exit 0。**IC-GRAPH-01 仍不冻结，待 M3 确认。**
- 2026-12-28：PR #15（M3）已 rebase 到 `5f3c9e9`（head `3759647`），M3 回签内容有效；但 PR 修改 `docs/assign_contract.md`、`docs/assign_model.md`、`proto/README.md`、`proto/assign_proto.py` 四个 G1 冻结清单文件，现场 `g2_m1.py` exit 1（work 4 exceptions）。开 NCR-G2-01 打回；PR #17 暂缓；IC-GRAPH-01 未冻结。
- 2026-12-28：M2 PR #18（Draft，head `6222d508`）提交真实图/Q/B3 与 IC-RESULTS-01 v1.0 送审稿。L0 现场 169 passed；`g2_m1.py` exit 1（`scripts/qa_group.py`、`scripts/run_sim.py`，工作树 149/151、归档 151/151）→ NCR-G2-02。独立重跑 E6/E10 复现 E6 Q2/Q5/Q6、E10 Q2/Q5 失败。IC-RESULTS-01 仅登记为送审稿，M2 待签、M3 待确认、L0 未批准；PR #18 不合并。
- 2026-12-29：M1 分支 `g2/m1-incident-supply` / `fae9160` 经 L0 独立复验后 FF 合入 main；L0 现场 `g2_m1.py` exit 0（151/151）、M1 复算脚本 exit 0；E6/E10 封边集合与 PR #18 日志逐项一致；9 个唯一出边区（E6 3 区/2050 人，E10 6 区/3700 人）；E6 Z05/Z09 在 70 s 已无门路径、75 s 才封唯一出边；E10 60 s 仅封 Z03。跨层封边/备用通道物理判定仍 `UNVERIFIED`，Q2/Q5/Q6 失败保留。F2/R2、F5/R5、F6/R6 接受书面降级，正式表仍未供、R2/R5/R6 未关闭；F5/F6 不在 IC-GRAPH-01 v1.0 冻结范围。G2-01/02/05 现场排期待日期；IC-RESULTS-01 仍为 PR #18 送审稿，未批准、未冻结。
- 2026-12-29：M2 PR #18 新 head `93162f6`；NCR-G2-02 入口整改经 L0 复验通过并关闭（`g2_m1.py` exit 0、151/151、244 passed；G1 原入口迷你图 5/0/2；G2 新入口 E1 7/7）。M2 已签 IC-RESULTS-01 v1.0（Schema/指标/接口三摘要已核对），M3 待确认、L0 未批准；PR #18 仍 Draft，不合并。Q2/Q5/Q6 失败保留，E6 Q6 还见 240 s 2035/7950；NCR-G2-01/PR #15 仍 OPEN，契约未冻结。
- 2026-12-29 22:15：用户确认取消全部现场实测；L0 按范围降级记录。G2-01/02/05、L-01/L-02、L-17 维持 `UNVERIFIED`/未关闭，现有桌面/模拟派生证据不作为现场实测；预检二不触发；Q 失败、NCR-G2-01、PR #17、PR #18 Draft 及两份契约未冻结不变。契约字段/版本状态不变。
- 2026-12-29 M3 邓佩：IC-RESULTS-01 v1.0 消费方确认“可按此开工”，绑定 M2 已签三摘要（schema `ff1283d4…`、metrics `267d3f8d…`、kernel `41b07a3c…`），详见 `deliverables/G2/M3/IC-RESULTS-01_v1.0_M3确认_20261229.md`。B3 独立回读 PASS 但为单轮验证，E6/E10 可达性复核保留 Q 失败；不代替 L0 批准，不表示 PR #18 放行或契约冻结。
- 2026-12-29 L0：PR #19（head `2e3952e`）经 L0 独立复验后 FF 合入 main：`g2_m1.py` exit 0（151/151）、`pytest` 159 passed、B3 独立回读 PASS（单轮，240×335，T95/T100/assign_hash 一致）、E6/E10 BFS 结果与 M3 报告一致。M2/M3 对 IC-RESULTS-01 已签/已确认，L0 **未批准、未冻结**；契约正文仍在 PR #18。NCR-G2-01、PR #17、PR #18 Draft、Q 失败与现场取消状态不变。B3 证据的 `zip_label` 仍标 `6222d508`，`m2_commit` 已为 `93162f6`，为标签一致性问题，非结论问题（请 M3 后续修订）。
- 2026-12-30：M3 PR #20（head `c6aafe6`）仅修正 `B3_readback.json` 的 `zip_label` 与脚本默认 `--source-label` 为 `93162f6`，`zip_sha256`/`m2_commit`/B3 单轮结论不变；L0 已合并（merge `6713c57`）。标签一致性问题关闭。PR #21 Draft 增量复核通过但不合并；PR #15 新 head `848f5db` 仍待 L0 处理；IC-RESULTS-01 冻结、IC-GRAPH-01 未冻结、Q 失败与现场取消不变。
- 2026-12-29 23:49 L0：PR #18 本地合并入 main（合并提交 `216c74e`），M2 W4–W7/IC-RESULTS-01 正文及附件进入 main；合并后 `g2_m1.py` exit 0、工作树/归档 151/151、全量 `pytest` 244 passed、`review_graph.py` exit 0。**IC-RESULTS-01 v1.0 经 M2 签、M3 确认、L0 批准，于 2026-12-29 23:49 冻结**。冻结摘要：契约正文 `b76a24fa…`；schema `ff1283d4…`；metrics `267d3f8d…`；kernel `41b07a3c…`；M3 确认件 `689bfc73…`。L0 未改写契约正文签署表，以保持 M2 已签字节；IC-GRAPH-01/NCR-G2-01、PR #17、G2 门禁与 Q 失败仍开放。
- 2026-12-22 M3 邓佩：已确认 IC-GRAPH-01 v1.0 送审稿的键、方向、不可达、绕行和批次口径可按此开工；F5/R5 与 F6/R6 仍标 UNVERIFIED，详见 `deliverables/G2/M3/IC-GRAPH-01_M3确认_20261222.md`。IC-ASSIGN-01 页首元数据保留 G1 原字面，G2 续册登记，字段未改。
- 2026-12-23 M3 邓佩：按 PR #14 / `edebf04` 的同一对摘要正式回签 IC-GRAPH-01 v1.0，结论“可按此开工”；确认范围为已定义的图/区/门/汇点键、F4、方向、不可达、绕行与批次口径，F5/R5 与 F6/R6 未在本稿定义、仍按 IC-ASSIGN-01/后续数据变更管理。正式回复见 `deliverables/G2/M3/IC-GRAPH-01_v1.0_M3评审回复_20261223.md`。
- 2026-12-27 M3 邓佩：按 L0 边界确认，IC-GRAPH-01 v1.0（`edebf04`）只定义图/节点/边/zones/zones_mapping/sinks/F4/guide_points；F5/R5 `gate_sink_walktimes.csv` 与 F6/R6 `default_paths.csv` 属于 IC-ASSIGN-01 v1.0，字段定义已冻结，R5/R6 数据供给/取证未关闭。M3 的 G2 派生 F5/默认汇点不纳入 IC-GRAPH 冻结，保留 UNVERIFIED/DEGRADED 并单独登记于 `deliverables/G2/M3/G2_联调派生输入登记_20261227.md`；未来纳入需重新送审，`edebf04` 摘要对失效。
- 2026-12-28 M3 邓佩：按 NCR-G2-01 恢复 `docs/assign_contract.md`、`docs/assign_model.md`、`proto/README.md`、`proto/assign_proto.py` 四个 G1 冻结文件的 G1 原字面；G2 增量迁至 `proto/G2_README.md`、`proto/g2_assign.py` 及 `deliverables/G2/M3/` 新文件。IC-ASSIGN-01 的冻结元数据不在 G1 文件内改写，G2 续册记录其状态；`g2_m1.py` exit 0、工作树/归档 151/151、exceptions 均为空，见 `deliverables/G2/M3/NCR-G2-01_修复说明_20261228.md`。
- 2026-12-31 00:48 L0：PR #15（最终 head `cecaf51`，NCR-G2-01 修复）经复验后合并（merge `ac6fb05`）；PR #17（head `7ff6803`，M1 docs-only）合并（merge `85c6d67`）；合并后 `g2_m1.py` exit 0、G1 151/151、全量 244 passed。NCR-G2-01 于 2026-12-31 00:48 关闭。**IC-GRAPH-01 v1.0 经 M1 签、M2/M3 确认、L0 批准，于 2026-12-31 00:48 冻结**（契约正文 `6de28d15…`；字典 `8962eec5…`；M2 确认件 `ad818cb0…`；M3 回复 `7c157e22…`）。PR #17 的 M3 输入核对是 2083cc1 历史快照（输入 SHA `ec5b65df…`），PR #15 最终输入 SHA 已为 `34196b23…`；M1 文档待补记（R37），不改变契约/字典摘要，不阻断冻结。

*本续册由 L0 维护；成员可在 PR 中追加本人确认行，不得改写 L0 既有行。*
