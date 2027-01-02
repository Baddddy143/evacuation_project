# 「散场」项目台账（PROJECT_LEDGER）

| 项 | 内容 |
|---|---|
| 项目 | 散场 · 大型活动人群疏散沙盘（中国大学生计算机设计大赛·软件应用与开发） |
| 当前阶段 | **G2 内核打通期**（PR #22/#23 已合并；三份 G2 契约均 v1.0；NCR-G2-01/02、R37 关闭；门禁 #9 待 M2 独立回放；Q 失败与现场取消保留；W5 未启动） |
| 阶段窗口 | 按依赖推进，无日历日程（G2 任务包明确“按依赖，无日程”）；W5 前置满足后触发 |
| 台账维护人 | L0 组长（唯一可写人；成员只读，通过站会/汇报驱动更新） |
| 版本 | v3.2（2027-01-02 G2：PR #22/#23 合并；R37 关闭；门禁 #9 待 M2 回放；Q/W5 缺口） |
| 更新频率 | 每日站会后、每个里程碑/预检/评审后即时更新 |

> **读法**：先看第 0 节门禁摘要，再按需查四张表。表内状态用词固定为：未开始 / 进行中 / 待验收 / 通过 / 打回 / 阻塞。
> **铁律**：只做二维与数字；A 段 `strategy` 固定 `default`；`config.yaml` 一变即旧结果作废；人数总量 10,000 不许擅改。
> **职责边界（D011）**：L0 只做管理件、排期、预检、口径评审、门禁签发；M1/M2/M3 的任务由项目部分派，**L0 不派子 agent、不代写、不代改其文件**，发现问题只提 NCR / 需求单。
> **G2 启动口径（D037）**：G1 已结项（CONDITIONAL PASS，2026-12-22）；冻结基线只读；W1 已确认无阻塞；M2 真内核接入是 G2 门禁项 2–9 的硬前置；W5 未开展，门禁单 v0.1 仅为建档。

---

## 0. 阶段目标与门禁摘要

### 0.1 G2（当前阶段，2026-12-22 启动）

- **G2 目标**：把 G1 冻结基线接入真实仿真内核，跑通 S0–S3，产出可复算的基线运行记录；补齐 Q4/Q6；推 G2-01～05、L-01/L-02；冻结 IC-GRAPH-01、IC-RESULTS-01。**不做 A 段 12 组正式实验（G3）与 B 段实验（G4）。**
- **主责**：M2 刘鑫（仿真内核与实验）；M1/M3 并行交付数据、契约与分配器联调。
- **当前状态（2026-12-22 20:55）**：G1 冻结基线校验通过（`frozen/G1` 工作树与归档均 151/151；L0 已更正归档缺件与契约快照）；config `c6eeff37…` 未变；G2 门禁单建档（G2-GATE-v0.1，**未评审**）；M1 第一版 W1–W8 已提交 PR #14（`9036d7a`），L0 阶段性预审 **有条件通过（材料层面）**；任务确认 M1 1/3（按交付行为），M2/M3 待确认；W2 契约冻结前置未满足，W3 两项预检仍未触发，W4 默认基线无变更，W5 未开展。
- **2026-12-23 16:15 更新**：M1 PR #14 最新提交 `edebf04` L0 现场复验 **通过**：`g2_m1.py` exit 0；工作树/归档 151/151，`work_exceptions=[]`、`archive_exceptions=[]`；stdout 已留存。M1 已签 IC-GRAPH-01 v1.0（contract `6de28d15…`、字典 `8962eec5…`）；评审请求 REV-G2-IC-GRAPH-01-01 待 M2/M3 回复；**阶段材料可申请合并**；契约**未冻结**；M2_loader 仍拒绝真实图；G2-01～05、L-01/L-02、L-17 仍开放；预检二仍不触发（实测率 0）。
- **2026-12-23 21:10 更新**：M2 PR #16（`g2/m2-precheck1-20261223` / `d5ba878`）提交 W1–W3 四项机制与边界单测；L0 现场预检一 **通过**（36/36，全量 159 passed，`review_graph.py` exit 0，G1 151/151）。M2 另出具 IC-GRAPH-01 v1.0 消费方评审「可按此开工」（正确绑定 `edebf04` 同一对摘要），L0 确认有效并登记。**M1 已签、M2 已确认、M3 待确认；IC-GRAPH-01 仍不冻结。** M2 已以 PR #16 正文确认任务包（成员确认 **2/3**）。W4–W7、Q1–Q7、性能、M3 阻抗闭环仍待；M2 的 `hazard_radius` 80 m 文字对齐转入 IC-RESULTS-01 v1.0。
- **2026-12-24 15:02 更新**：M1 古政然申请合并 PR #14（Ready，head 仍为 L0 现场复验通过的 `edebf04`）；L0 执行本地 merge，**合并提交 `74c1077`**（parents `8da5d45` + `edebf04`）。合并后主分支现场复跑 `python -B -X utf8 scripts/g2_m1.py` **exit 0**；`work_exceptions=[]`、`archive_exceptions=[]`、`manifest_each=151`；工作树/归档 **151/151**；受保护路径相对合并前 main 无差异。M1 阶段数据复核包已入 main；**IC-GRAPH-01 仍不冻结**（待 M3 邓佩书面确认）、G2 门禁未评审、G2-01～05/L-01/L-02/L-17 仍开放。待推送到 origin/main。
- **2026-12-24 15:13 更新**：M2 PR #16 已由项目组合并，**合并提交 `859773ad047621b8dc1d5b36fbee3614b5119dfd`**（GitHub merge commit，2026-12-24 15:10:34 +08:00；父提交 `c3db993`）。M2 的 W1–W3 代码/测试与 `deliverables/G2/M2/IC-GRAPH-01_M2.md` 消费方确认已入 main。合并后 L0 现场复验：36/36、全量 **159 passed**、`review_graph.py` exit 0、`g2_m1.py` exit 0（工作树/归档 151/151，exceptions 均为 `[]`）；受保护路径 `c3db993..859773a` 无差异。**IC-GRAPH-01 仍不冻结**（待 M3）、G2 门禁未评审、G2-01～05/L-01/L-02/L-17 仍开放；W4 真实图运行器、Q1–Q7、性能、M3 阻抗闭环仍待。
- **2026-12-28 21:48 更新**：M3 PR #15 已 rebase 到 main `5f3c9e9`（head `3759647`，GitHub mergeable clean，28 文件），M3 的 IC-GRAPH-01 回签有效（评论 `7997425660`，同一对摘要，可按此开工）。但 L0 预审发现 PR #15 仍修改 **4 个 G1 冻结清单文件**：`docs/assign_contract.md`、`docs/assign_model.md`、`proto/README.md`、`proto/assign_proto.py`；在其 head 独立 worktree 上运行 `scripts/g2_m1.py` **exit 1**，`work_exceptions` 为这 4 个文件、`archive_exceptions=[]`。若合并将破坏 G1 151/151 基线（门禁 #1 / 红线 5 风险）。L0 开 **NCR-G2-01** 打回 PR #15；**PR #17 暂缓合并；IC-GRAPH-01 v1.0 暂不登记冻结**，待 PR #15 修正并合并后处理。此前 L0 要求 M3 同步 `docs/assign_contract.md` 元数据的口头许可更正为：只在 G2 契约续册登记，不回写 G1 冻结文件。
- **2026-12-28 21:58 更新**：M2 PR #18 仍为 **Draft**（M2 明确暂不申请合并/门禁）。L0 现场独立核验：`pytest` **169 passed**；`scripts/g2_m1.py` **exit 1**（`work_exceptions=['scripts/qa_group.py','scripts/run_sim.py']`，归档 151/151、工作树 149/151），开 **NCR-G2-02**；独立重跑 E6/E10 复现 Q 失败（E6 Q2/Q5/Q6；E10 Q2/Q5）。L0 不降阈值；Q6 按 30 s 窗口、恰逢边界强制改道计入；要求 M1 复核 9 个唯一出边区与跨层封边、M3 复核备用路径/默认路径，M2 保留失败证据。IC-RESULTS-01 仅在 PR #18 为送审稿，M2 待签、M3 待确认、L0 未批准。PR #18 不合并。
- **2026-12-29 13:36 更新**：M1 分支 `g2/m1-incident-supply` / `fae9160` L0 独立复验通过：`g2_m1.py` exit 0（工作树/归档 151/151）、`review_e6_e10_supply.py` exit 0；E6/E10 封边集合与 PR #18 日志逐项一致。E6 3 区/2050 人、E10 6 区/3700 人留网；E6 Z05/Z09 在 70 s 已无门路径、75 s 才封唯一出边；E10 60 s 仅封 Z03。跨层封边/备用通道物理依据仍待现场图纸与场馆证据；Q2/Q5/Q6 失败保留。F2/F5/F6 接受书面降级，正式表仍未供、R2/R5/R6 未关闭；G2-01/02/05 现场排期日期待确认。分支已 FF 合入 main；PR #17 仍暂缓；NCR-G2-01/02 仍 OPEN，契约未冻结。
- **2026-12-29 13:48 更新**：M2 PR #18 新 head `93162f6` 现场复核通过：`g2_m1.py` exit 0（工作树/归档 151/151）、全量 **244 passed**、G1 原入口迷你图 5 pass/0 fail/2 not_implemented、G2 新入口 E1 7 pass/0 fail；两个新入口脚本摘要与 README 一致。**NCR-G2-02 关闭**（入口整改）；M2 已签 IC-RESULTS-01 v1.0（三摘要已核对），M3 待确认、L0 未批准；PR #18 仍 Draft、不合并。Q2/Q5/Q6 失败保留，E6 Q6 另见 240 s 2035/7950；NCR-G2-01/PR #15 仍 OPEN；契约未冻结。
- **2026-12-29 22:15 更新**：用户确认**取消全部现场实测**。L0 按范围降级处理：本轮不再确认/执行 M1 的 G2-01/02/05、九区备用通道、北侧跨层、F2/F5/F6 等现场排期；不填日期、人员、许可、照片、场馆签认，不勾完成。G2-01/02/05、L-01/L-02、L-17 维持 `UNVERIFIED`/未关闭，桌面/模拟派生证据不作为现场实测；预检二不触发。Q2/Q5/Q6 失败、R35、NCR-G2-01/PR #15、PR #17 暂缓、PR #18 Draft、契约未冻结不变。详见 `deliverables/G2/L0/G2_范围降级_取消现场实测_2026-12-29.md`。
- **2026-12-29 23:39 更新**：M3 PR #19（head `2e3952e`，非 Draft）经 L0 独立复验后 FF 合入 main：`g2_m1.py` exit 0（151/151）、`pytest` 159 passed、B3 独立回读 PASS（单轮，240×335，T95=3300/T100=3600，assign_hash 一致）、E6/E10 BFS 与 M3 报告一致。M3 已确认 IC-RESULTS-01 v1.0 三摘要（M2 已签、M3 已确认），L0 未批准、未冻结；契约正文仍在 PR #18。PR #19 不修 PR #15/NCR-G2-01；PR #17 暂缓、PR #18 Draft、Q 失败与现场取消状态不变。
- **2026-12-29 23:49 更新**：L0 将 PR #18 合并入 main（merge `216c74e`，parents `eb46c26` + `93162f6`）：合并后 `g2_m1.py` exit 0、G1 151/151、全量 244 passed、`review_graph.py` exit 0。**IC-RESULTS-01 v1.0 经 M2 签、M3 确认、L0 批准，于 2026-12-29 23:49 冻结**（正文 `b76a24fa…`；schema `ff1283d4…`；metrics `267d3f8d…`；kernel `41b07a3c…`）。PR #18 在 GitHub 仍为 Draft/open（本地合并）。IC-GRAPH-01/NCR-G2-01、PR #17、Q 失败（E6/E10）与现场取消状态不变。
- **2026-12-30 17:45 更新**：M2 PR #21（head `4bf4eb7`，Draft，不申请合并/放行）经 L0 增量复核通过：`g2_m1.py` exit 0（151/151）、全量 335 passed、`review_graph.py` exit 0；未改 G1/config/data/frozen 或 IC-RESULTS-01 冻结正文/附件（摘要一致）。接受为增量阶段材料，PR #21 保持 Draft；其 R6 复跑引用 PR #15 `848f5db`，该提交尚未由 L0 处理/合并；Q 失败、现场取消与 IC-GRAPH/NCR 状态不变。
- **2026-12-30 19:29 更新**：M3 PR #20（head `c6aafe6`）仅修正 B3 证据 `zip_label` 与脚本默认标签为 `93162f6`，B3 单轮结论/摘要不变；G1 151/151。L0 已合并（merge `6713c57`），B3 标签一致性问题关闭。IC-RESULTS 冻结、PR #21 Draft、PR #15 `848f5db` 待处理、Q 失败与现场取消不变。
- **2026-12-31 00:48 更新**：PR #15（最终 head `cecaf51`，NCR-G2-01 修复）合并（merge `ac6fb05`）；PR #17（head `7ff6803`，M1 docs-only）合并（merge `85c6d67`）；合并后 `g2_m1.py` exit 0、G1 151/151、244 passed。**NCR-G2-01 关闭**；**IC-GRAPH-01 v1.0 于 2026-12-31 00:48 冻结**（契约 `6de28d15…`、字典 `8962eec5…`）。三份 G2 契约均为 v1.0；PR #17 的 M3 输入核对为 `2083cc1` 历史快照（最终输入 SHA `34196b23…`），M1 待补记（R37，非阻断）。
- **2026-12-31 01:08 更新**：M2 PR #21 新增 R7.1–R7.4，head `0ece2db`，仍 Draft；L0 复核 `g2_m1.py` exit 0（151/151）、全量 410 passed；R7 增量未改 G1/sim/proto/契约/config/data；IC-GRAPH/IC-RESULTS 冻结摘要未变。接受为阶段材料；未在当前 main 重跑，M3 实际再求解证据与 M2 回放仍缺，门禁 #9 未满足。
- **W2–W5**：W2 阻塞（IC-GRAPH-01 v1.0 已由 M1 签、M2 确认，待 M3 书面确认 + L0 批准登记；IC-RESULTS-01 未到）；W3 预检一已触发并通过，预检二仍未触发（M1 实测率 0/64）；W4 默认基线无变更；W5 未开展（前置未满足）。`frozen/G2/` 未创建。
- **G2 门禁规则**：12 项全过 → PASS；≤2 项非阻塞且不影响下游 → CONDITIONAL PASS（48h 补齐）；其余 FAIL；红线一票 FAIL（伪造/静默填数、改人数总量、config 无哈希或与 run 不匹配、A 段 strategy 非 default、改冻结数据不走变更单）。
- **G2 门禁证据**：`deliverables/G2/G2_门禁验收单.md`；`deliverables/G2/L0/evidence/G2-00_W1启动自检_哈希与基线_2026-12-22.txt`；`deliverables/G2/L0/G2_M1_PR14_edebf04_现场复验_2026-12-23.md`；`deliverables/G2/L0/evidence/G2-02_M1_PR14_edebf04_g2_m1_stdout.txt`；`deliverables/G2/L0/G2_M1_PR14_合并记录_2026-12-24.md`；`deliverables/G2/L0/evidence/G2-04_M1_PR14_merge_postcheck_stdout.txt`；`deliverables/G2/L0/G2_M2_PR16_合并记录_2026-12-24.md`；`deliverables/G2/L0/evidence/G2-05_M2_PR16_*`；`deliverables/G2/L0/G2_M3_PR15_预审与NCR-G2-01_2026-12-28.md`；`deliverables/G2/L0/evidence/G2-06_M3_PR15_precheck_g1manifest_stderr.txt`；`deliverables/G2/L0/G2_M2_PR16_评审确认_2026-12-23.md`；`deliverables/G2/L0/G2_预检一_M2_PR16_通过_2026-12-23.md`；`deliverables/G2/L0/evidence/G2-03_M2_PR16_*`；`docs/INTERFACE_CONTRACTS_G2.md`。

### 0.2 G1（已结项，2026-12-22）

- **G1 目标**：冻结一份 M2、M3 可以直接开工的数据基线，并通过 12 项门禁。
- **主责**：M1 古政然（数据与场景工程）。
- **门禁**：12 项逐项判 PASS / CONDITIONAL PASS / FAIL，每项必须有证据路径。
- **判定规则**：
  - 12 项全过 → PASS，产物进 `frozen/G1/`；
  - ≤ 2 项非阻塞缺陷 → CONDITIONAL PASS，限 48 小时补齐，可先行进入 G2；
  - 其余 → FAIL，24 小时内出 NCR；连续 2 次 FAIL 或单次修正超 3 个工作日 → 触发范围裁剪评审。
- **红线（一票 FAIL）**：伪造/静默填充实测数据；擅自改人数总量；config 无哈希或哈希与试运行不匹配；A 段 `strategy` 非 `default`。
- **本轮预审结论（2026-12-13）**：**FAIL / 打回**，12 项全部"证据缺失"（`data/`、`config/`、`results/`、`tests/`、`sim/`、`proto/` 六个目录不存在），NCR-G1-01～12 已下发；`frozen/G1/` 未归档。正式评审计划 2026-12-25 前。
- **正式评审结论（2026-12-21）**：**CONDITIONAL PASS** —— 10 项 PASS（#3–#12）+ 2 项 CONDITIONAL（#1 票务逐项对应、#2 真实原始号牌）+ 0 项 FAIL，红线 0 命中；NCR-G1-01/02 限 48h 补齐（至 2026-12-23 20:40），NCR-G1-03～12 已关闭；G2 可先行开工；`frozen/G1/` 归档待 48h 补齐与 M1/M2/M3 会签后完成。**2026-12-22：NCR-G1-01/02 经 M1 降级移交说明关闭、M1/M2/M3 会签完成、`frozen/G1/` 已归档 FROZEN（151 文件，清单哈希 `0f07e671…`）。**

---

## 1. 任务表

> 任务包按依赖顺序推进，日期仅为**最晚截止时点**，不是开工日期。前置未满足时不得开验。
> M1/M2/M3 的交付物由项目部分派；L0 尚未收到交付物，故其任务状态以实际落盘为准，未落盘一律记"未开始"。

| 任务ID | 任务包 | 负责人 | 前置 | 最晚截止 | 验收人 | 状态 | 备注/证据 |
|---|---|---|---|---|---|---|---|
| L0-W1 | 管理件三件套（台账/门禁单/契约总表） | L0 | 无 | 2026-12-13 18:00 | L0 自检 | 通过 | `docs/PROJECT_LEDGER.md`、`deliverables/G1/G1_门禁验收单.md`、`docs/INTERFACE_CONTRACTS.md` |
| L0-W2 | 排期与例行机制 | L0 | L0-W1 | 2026-12-14 12:00 | 四人确认 | 通过（公示完成，确认回收 0/3） | `deliverables/G1/G1_排期表.md`；站会四行已随表公示；待 M1/M2/M3 补签 |
| L0-W3 | 两次触发式中期预检 | L0 | L0-W1；M1 产物 | 产物落盘后 24h | M1/M2/M3 | 已并入正式评审复跑（预检一/二未单独开立，记为 L0 流程瑕疵） | `deliverables/G1/L0/G1_预检记录.md`；`deliverables/G1/L0/evidence/G1-02_正式评审复跑_2026-12-21.txt` |
| L0-W4 | 口径评审与冻结见证 | L0 | M1-W5 | 2026-12-22 18:00 | M1 | **通过**（config 冻结见证 2026-12-21） | `docs/config_freeze_note.md`（冻结哈希 `c6eeff37…`，run_id `synthetic_E1_s1_t600_982ada971272`） |
| L0-W5 | G1 门禁评审与签发 | L0 | L0-W1～W4 | 2026-12-25 18:00 | 项目组 | **CONDITIONAL PASS（已归档 FROZEN，2026-12-22）** | `deliverables/G1/G1_门禁验收单.md`（G1-GATE-v1.2）：10 PASS + 2 CONDITIONAL；NCR-G1-01/02 已按降级移交关闭；`frozen/G1/` 151 文件 |
| M1-W1 | 数据契约与证据规范（SCHEMA/C1–C6） | M1 | 无 | 2026-12-15 12:00 | L0 | **通过**（#3 PASS） | `data/SCHEMA.md`、`docs/C1-C6_核销表.md`（6 项全 UNVERIFIED，带假定/敏感性/核实计划） |
| M1-W2 | 16 需求区定稿 | M1 | M1-W1 | 2026-12-16 18:00 | L0 | **CONDITIONAL**（门禁 #2，NCR-G1-02，48h） | `zones_mapping.csv` 156 行、Σ=10,000、D016 已执行；`raw_id` 为 `DRAFT_*` 占位，真实号牌 0 |
| M1-W3 | 路网数字化与建图自检 | M1 | M1-W1 | 2026-12-18 18:00 | L0 | **通过**（冻结后重建 `75bd763` 已合入 main `2d6277c`） | `--check` exit 0：154 节点/335 边、七类齐、室内 97 段、受控边 32、户外 98/158、四门连通；S0–S3 exit 0；64 格 64/64；新图/矩阵哈希 `1d23e85c…` / `85469d7d…`，绑定冻结配置 `c6eeff37…` |
| M1-W4 | 汇点与引导点位 | M1 | M1-W1 | 2026-12-18 18:00 | L0 | **通过**（#7 PASS） | capacity 5/5、service_rate 5/5（D017 口径）、引导点 20；全部 `UNVERIFIED`，待运营方与现场核实 |
| M1-W5 | 参数冻结与情景配置 | M1 | M1-W2/W3/W4 | 2026-12-22 12:00 | L0 见证 | **通过**（2026-12-21 见证冻结） | `config/config.yaml` 冻结哈希 `c6eeff37…`（`config.sha256` 一致）；20 项参数核对通过；合成迷你图 E1 试运行 `synthetic_E1_s1_t600_982ada971272`；冻结说明 L0、M1 均已签（2026-12-21） |
| M1-W6 | 数据字典与说明文档 | M1 | M1-W1～W5 | 2026-12-24 12:00 | L0 | **通过**（#12 PASS） | `docs/DATA_DICTIONARY_v1.0.md`、`deliverables/G1/M1/数据基线说明.md`、`待人工实测表.md` |
| M2-W1 | 指标规范（8 项） | M2 | 无 | 2026-12-15 18:00 | L0 | **通过**（#10/#12） | `docs/metrics_spec.md`；门 ID 按 D015 |
| M2-W2 | 内核接口契约 + 阻抗交换格式 | M2 | M2-W1 | 2026-12-17 12:00 | L0/M3 | **通过**（#11 PASS） | `docs/kernel_api.md`、`docs/edge_time_exchange.md` 已签 |
| M2-W3 | 运行记录格式 | M2 | M2-W1 | 2026-12-16 18:00 | L0 | **通过**（#10 PASS） | `results/run_record.schema.json`；D021 config_hash 语义已修（原始字节 SHA-256） |
| M2-W4 | 仓库骨架与最小可跑闭环 | M2 | M2-W2/W3 | 2026-12-19 18:00 | L0 | **通过**（#10 PASS） | `sim/`、`tests/`、`scripts/`；L0 复跑 `pytest -q` = 123 passed（G1-02 §9） |
| M2-W5 | 质检断言骨架 Q1–Q7 | M2 | M2-W4 | 2026-12-22 18:00 | L0 | **通过**（#10/#12） | `scripts/qa_group.py`；Q4/Q6 如实标 `not_implemented` |
| M2-W6 | 数据需求单与设计说明 | M2 | M2-W1～W5 | 2026-12-24 18:00 | L0/M1 | **通过**（#11 PASS，M1 已签） | `docs/data_requirements_M1.md` §6 M1 已签 |
| M3-W1 | 分配器输入契约 | M3 | 无 | 2026-12-16 12:00 | L0/M1/M2 | **通过**（IC-ASSIGN-01 v1.0 冻结） | `docs/assign_contract.md` §9 四方已签 |
| M3-W2 | 数学模型定稿 | M3 | 无 | 2026-12-17 18:00 | L0 | **通过**（#11/#12） | `docs/assign_model.md` |
| M3-W3 | LP 原型 | M3 | M3-W2 | 2026-12-19 12:00 | L0 | **通过**（#12） | `proto/assign_proto.py`、`deliverables/G1/M3/evidence/demo_run.txt` |
| M3-W4 | 公平性护栏 | M3 | M3-W2 | 2026-12-21 12:00 | L0 | **通过**（#12） | `proto/detour_check.py`、`evidence/detour_check.txt` |
| M3-W5 | 覆盖到服从率 | M3 | M3-W1 | 2026-12-19 18:00 | L0 | **通过**（#12） | `proto/coverage.py`、`evidence/coverage.txt` |
| M3-W6 | 可行性、降级与灵敏度 | M3 | M3-W3 | 2026-12-22 18:00 | L0 | **通过**（#12） | `docs/assign_feasibility.md`、`evidence/infeasible.txt`、`sensitivity.csv` |
| M3-W7 | 契约签署与说明文档 | M3 | M3 全部 | 2026-12-24 18:00 | L0 | **通过**（#11/#12） | `deliverables/G1/M3/优化层契约与原型验证报告.md` |

**关键路径**：M1-W1（SCHEMA）→ M1-W3（graph）→ M1-W5（config）→ L0-W4（冻结见证）→ L0-W5（门禁）。M1 任一环节打回，门禁整体顺延，L0 在 24 小时内决定是否裁剪范围。

**排期唯一有效版本**：`deliverables/G1/G1_排期表.md`（本表与排期表冲突时以排期表为准，L0 24h 内对齐）。

### 1.2 G2 任务表（进行中，2026-12-22 启动）

> 详细任务包、完成信号与成员确认区见 `deliverables/G2/L0/G2_任务分派表.md`；本表为台账摘要。截止时点为事件触发，不是日历日程。

| 任务ID | 任务包 | 负责人 | 前置 | 截止时点（事件） | 验收人 | 状态 | 备注/证据 |
|---|---|---|---|---|---|---|---|
| L0-W1 | 启动与接管 | L0 | 无 | G2 启动即办 | M1/M2/M3 + 项目组 | 进行中 | 哈希/基线证据已落盘；G2 门禁单 v0.1、台账 G2 段、分派表已建；成员确认 2/3（M1 PR #14、M2 PR #16 交付确认；M3 待确认，L0 不代签）；`deliverables/G2/L0/G2_W1_启动接管记录.md` |
| L0-W2 | 契约冻结 | L0 | W1 + M1/M2 交付 | 前置闭合后 24h | M1/M2/M3 + L0 | 阻塞 | IC-GRAPH-01 v1.0 已由 M1 签、M2 确认（PR #16 / `d5ba878`），待 M3 书面确认 + L0 批准登记；IC-RESULTS-01 未到；见 `docs/INTERFACE_CONTRACTS_G2.md` §2 |
| L0-W3 | 触发式预检 | L0 | M2 四项单测 / M1 实测数据包 | 触发后 24h | M1/M2/M3 | 进行中 | 预检一已触发并 **通过**（L0 现场 36/36、全量 159 passed、`review_graph.py` exit 0）；预检二未触发（M1 实测率 0）；见 `deliverables/G2/L0/G2_预检记录.md` |
| L0-W4 | 数据与配置修订审批 | L0 | 无（全程） | 变更提出后 1 个工作日 | 全体 | 进行中（无变更） | 当前无变更；`deliverables/G2/L0/G2_变更登记表.md` |
| L0-W5 | 门禁评审与签发 | L0 | W1–W4 + 12 项证据 + 成员交付 | 前置满足后 | 项目组 | 未开始 | 门禁单 v0.1 未评审；`frozen/G2/` 未创建 |
| M1-W1～W8 | 数据与场景工程 | M1 | 见分派表 | 按依赖触发 | L0 | **PR #14 已合并**（`74c1077`）；**E6/E10 + F2/F5/F6 复核分支 `fae9160` 已合并**；**现场实测已取消（范围降级）** | E6/E10 数据/日志复核完成；F2/F5/F6 正式供数仍缺；G2-01/02/05 等现场实测取消、维持 UNVERIFIED；PR #17 仍暂缓 |
| M2-W1～W7 | 仿真内核与实验 | M2 | 见分派表 | 按依赖触发 | L0 | **W1–W3 已合并（`859773a`）；W4–W7 已随 PR #18 合并（`216c74e`）；PR #21 R7 Draft 复核通过** | 合并后 244 passed；PR #21 R7 分支 410 passed；IC-RESULTS-01 v1.0 冻结；E6/E10 Q 失败仍 Blocking；PR #18/#21 GitHub 状态仍 Draft/open |
| M3-W1～W5 | 优化与决策算法 | M3 | 见分派表 | 按依赖触发 | L0 | **PR #15、#19、#20、#23 已合并**；IC-GRAPH-01 已冻结；PR #23 首轮 B3 再求解已入 main | W1/W2/W4/W5 入 main；W3 的 M3 侧已交付，**M2 独立回放仍待**；B3 单轮、非 MSA |

---

## 2. 进度表

> 进度记录只认**证据路径**，不认"已完成"三个字。站会记录、里程碑、预检、评审、打回/复验均入此表。

| 序号 | 日期时间 | 记录人 | 类型 | 主体 | 内容摘要 | 证据路径 |
|---|---|---|---|---|---|---|
| P-0001 | 2026-12-13 11:07 | L0 | 里程碑 | L0 | W1 完成：台账、G1 门禁验收单模板、契约总表 v0.1 建立；三份契约均登记责任人与状态 | `docs/PROJECT_LEDGER.md`；`deliverables/G1/G1_门禁验收单.md`；`docs/INTERFACE_CONTRACTS.md` |
| P-0002 | 2026-12-13 11:08 | L0 | 公示 | 全体 | W2 排期表与站会四行机制公示；关键路径与检查点明确；待 M1/M2/M3 书面确认 | `deliverables/G1/G1_排期表.md` |
| P-0003 | 2026-12-13 11:22 | L0 | 纠正 | L0 | 纠正职责边界：L0 不再派子 agent、不代写 M1/M2/M3 产物；删除本轮误生成的 data/、sim/、tests/、results/、build_graph.py、SCHEMA、C1-C6、assign_contract 等文件；只保留 L0 管理件 | `docs/PROJECT_LEDGER.md` D011；本行 |
| P-0004 | 2026-12-13 11:50 | L0 | 公示 | 全体 | W2 落地：排期表 v1.0 发布（25 条：20 条团队交付 + 5 条 L0 门禁线，含负责人/截止/验收人/对应门禁项），站会四行格式与缺报升级规则随表公示；确认回收 0/3（未确认不阻塞开工，12-14 09:30 前补签） | `deliverables/G1/G1_排期表.md` §2、§5 |
| P-0005 | 2026-12-13 11:55 | L0 | 预检 | L0 | W3 建档：两项预检均**未触发**（`data/SCHEMA.md`、`nodes/edges` 均不存在），已备 7 项/8 项检查表、判定规则、分工调整预案与 G2 挤压评估方法；不预判结论 | `deliverables/G1/L0/G1_预检记录.md`；`deliverables/G1/L0/evidence/G1-00_产物存在性审计.txt` |
| P-0006 | 2026-12-13 12:00 | L0 | 评审 | L0/M1 | W4 口径评审预备会：五项议题逐项核验，结论"不通过（未召开）"；发现 2 个结构性问题——Z02=300 与门禁"每区 400–900"冲突（Q-01）、门 ID `G1/G2` 与阶段名同名（Q-02）；另登记 Q-03、Q-04 | `deliverables/G1/L0/G1_口径评审记录.md`；`deliverables/G1/L0/evidence/G1-01_16区人数核算.txt` |
| P-0007 | 2026-12-13 12:05 | L0 | 门禁 | 全体 | W5 预审：12 项逐项判 FAIL（证据缺失），红线四项未命中但无可核验对象；整单**打回**；开立 NCR-G1-01～12，期限对齐排期；`frozen/G1/` 不归档 | `deliverables/G1/G1_门禁验收单.md`；`frozen/G1/GATE_STATUS.md` |
| P-0008 | 2026-12-13 12:10 | L0 | 决策 | L0 | 登记 D012（Q-01 裁定路径）、D013（预检触发原则）、D014（预审/正式评审分离）；`docs/config_freeze_note.md` 标注"未冻结"，禁止预填哈希与 run_id | 本文件 §4；`docs/config_freeze_note.md` §0 |
| P-0009 | 2026-12-13 12:15 | L0 | 审阅 | M1 | PR #1（`a939938`，21 文件）审阅：**REQUEST CHANGES**。结构/溯源/脚本设计达标、红线 RL-1 通过；但基线为空（nodes/edges 0、映射 0 行、点位 0、sinks 容量 0/5、64 格数值 0%），且越界新增 `docs/INTERFACE_CONTRACTS.md` 与 main 冲突。BLOCKER 3 条、整改 C-1～C-10 | `deliverables/G1/L0/G1_M1_PR1审阅_2026-12-13.md` |
| P-0010 | 2026-12-13 14:05 | L0 | 裁定 | M1 | 就 M1 四个提问裁定：Q-01 批准 A′（Z02=400/Z03=700，总量与组小计不变，D016）；Q-03 capacity=同时等候人数（人）、步行回家按净宽×1.2 且必须计步行时间（D017）；原始资料指定 4 渠道 + 降级（D018）；返工走新分支 PR #2、合成图放 M1 目录（D019） | `deliverables/G1/L0/G1_口径裁定_2026-12-13.md` |
| P-0011 | 2026-12-13 14:55 | L0 | 复验 | M1 | PR #2（`5e93d0e`，已合并 `d2a5227`）复验：P0/P1 全关闭（D016/D017/D019 执行到位、`capacity` 54/54 一致、合成图 120/480 与 S1 480→472 复现、OSM 复跑逐字节一致）；P2 未达标（35/54、无五类节点、受控边 0、矩阵 0/64）。门禁 #4/#6/#8 仍 FAIL | `deliverables/G1/L0/G1_M1_PR2复验_2026-12-13.md` |
| P-0012 | 2026-12-13 15:20 | L0 | 复验 | M1 | PR #3（`bb73698`，已合并 `f376b7c`）复验：**准备性交付，门禁零推进**。增量=77 条标签对账（全未对上，诚实）、`derive_gate_walktimes.py`（合成图 64/64 实测通过）、C2 中信设计图版来源。查明 120/400 瓶颈在 OSM 抽取口径（548 way 只取 footway/path/pedestrian → 27 段），非场馆不可达 | `deliverables/G1/L0/G1_M1_PR3复验_2026-12-13.md` |
| P-0013 | 2026-12-13 15:35 | L0 | 纠正 | 全体 | 本地 main 已同步 `f376b7c`；D016–D019 与 PR2/PR3 复验记录已归档。记录流程问题：PR #2、#3 均在未经 L0 复验时被合入，后续门禁件必须先有复验结论再合并 | `docs/PROJECT_LEDGER.md` R16 |
| P-0014 | 2026-12-13 16:35 | L0 | 复验 | M1 | PR #4（`7edb304`，未合并）复验：规模 211/510 过线但**仍只有 road 一类**，#4 仍 FAIL；新发现①范围超缓冲（最远 3.36 km，47 节点 >1,250 m）；②85.9% 边依赖 B 类假定，剔除后最大连通分量 195→12；③2 条平行有向边。裁定 D020：图必须裁剪到 1,000 m 等时圈、门槛按裁剪后计、室内需按真实建筑粒度 | `deliverables/G1/L0/G1_M1_PR4复验_2026-12-13.md` |
| P-0015 | 2026-12-13 17:05 | L0 | 复验 | M2 | PR #5（`16d4a0c`，未合并）复验：demo exit 0、schema 校验通过、`data_status`/`draft_of`/`G_INNER_*` 均已落地、测试 104 个（70 通过 / 34 被沙箱挡住）；**阻断项：`config_hash` 是内存 stub 摘要而非 `config.yaml` 字节哈希**（D021）；待补 M1/M3 签字与干净 pytest 日志 | `deliverables/G1/L0/G1_M2_PR5复验_2026-12-13.md` |
| P-0016 | 2026-12-13 17:35 | L0 | 签收 | M1 | PR #4 `3a9ed96` 阶段签收：裁剪（500 m 41/98、1,000 m 69/158、11 截断点、边界 max 1000.0）与 B 类抽样框（134/438=30.6%）**签收通过**；完整 G1 不签收（`--check` exit 1、室内未接、受控边 0、矩阵 0/64）。裁定 D022（edges 门槛 400→330 + 四条质量约束）、D023（不可达区门组合记法） | `deliverables/G1/L0/G1_M1_PR4_阶段签收_2026-12-13.md` |
| P-0017 | 2026-12-13 17:50 | L0 | 复验 | M2 | PR #5 `0bd37b8` 第二轮：D021 **整改通过**——`config_hash` 与 `sha256(config/config.yaml)` 逐字节相等（`d5b761c4ac06…`），`run_fingerprint` 独立；M2 已签阻抗契约，M3 待签；新增 1 个 GBK 控制台编码 bug（`qa_group` 遇 `人/m²` 崩溃），修掉即可合并 | `deliverables/G1/L0/G1_M2_PR5复验_第二轮_2026-12-13.md` |
| P-0018 | 2026-12-13 17:55 | L0 | 复验 | M2 | PR #5 `79060b3` 第三轮：GBK 编码修复验证通过（默认控制台 `qa_group` exit 0，pass 5 / fail 0 / not_implemented 2，无 UnicodeEncodeError）；**合并条件满足**。门禁 #10 可判 PASS，#11 仍缺 M1/M3 签字 | `deliverables/G1/L0/G1_M2_PR5复验_第三轮_2026-12-13.md` |
| P-0019 | 2026-12-13 18:05 | L0 | 复验 | M1 | PR #4 `c9b5fc9`：D022 门槛在 `build_graph.py` 落地且**三处主动加严**（每区必须有受控边、受控边须带室内 derivation_inputs、synthetic 图禁写基线）；D023 矩阵 `reachable` 列与不可达行落地；S0–S3 在合成图上全部可加载（S1 370→366、北门入边 2→0）。**图未变（69/158 全 road），`--check` 仍 exit 1 → 不能合并** | `deliverables/G1/L0/G1_M1_PR4复验_D022落地_2026-12-13.md` |
| P-0020 | 2026-12-13 20:45 | L0 | 复验 | M1 | PR #4 `531c6e5`：仅 +2 行文档（R20 共用锚点的影响说明），`nodes/edges` 零改动；`--check` 仍 exit 1（69/158、七类 0、室内 0、受控 0、16 区无受控边）。**连续两轮无可验收增量**，室内建图仍未开工，登记 R22 并设 12-15 18:00 里程碑 | `docs/PROJECT_LEDGER.md` R22 |
| P-0021 | 2026-12-14 00:20 | L0 | 复验 | M3 | PR #7 `d3a99d0` 复验：`assign_proto --demo` exit 0（320 变量、Σ=10,000、C1–C4 全过、31 ms、整数化守恒）、`--infeasible` 走三降级且不写方案、`detour_check` 三态与 1.2 边界正确、`coverage` 边界精确、`sensitivity` ±20% 出 CSV/SVG；全程 `synthetic=true`。**有条件通过**：越界改 L0 总表（D024）+ 需补「B 段收益上界」论证（allowed 81/320） | `deliverables/G1/L0/G1_M3_PR7复验_2026-12-14.md` |
| P-0022 | 2026-12-14 15:10 | L0 | 复验 | M3 | PR #7 `c233c2c` 第二轮：D024 落实（未再动总表、出 `M1M2_签字催办.md` 不代签）；§4.6 收益上界完成，并**纠正 L0 误判**——默认方案本身不可行（北门 3000/2790、公交 2000/1800、出租 2500/1800），B 段价值是"不可行→可行 + 排队 −17.9%"，总人时反而 +0.685%。**仍有一处必改**：§4.6.1 区级名单与代码不一致（文档"被迫改道 6/16：Z01/Z05/Z08/Z13/Z15/Z16" vs 代码 4/16：Z03/Z07/Z14/Z16；受益区名单同样错），登记 D025 | `deliverables/G1/L0/G1_M3_PR7复验_第二轮_2026-12-14.md` |
| P-0023 | 2026-12-14 15:20 | L0 | 复验 | M3 | PR #7 `a9c6763` 第三轮：D025 修正到位——`[benefit] benefit_ids=Z01,Z02,Z04,Z14`、`forced_ids=Z03,Z07,Z14,Z16`，文档 §4.6.1 与 §4.6.4 已同步；新增 `l0_recheck_D025.md` 说明"LP 最优面退化、区名以脚本输出为准"。**合并条件满足**，#11 仅缺 M1/M2 签字 | `deliverables/G1/L0/G1_M3_PR7复验_第三轮_2026-12-14.md` |
| P-0024 | 2026-12-18 15:20 | L0 | 复核 | M1 | 复核 M1 12-14 两份取证文档（微信提交、未入库）：申报数字与仓库实测逐项一致（69/158、98/158、B132/A26、156 映射、64 待判定、三件套齐、全 UNVERIFIED）；外部抽查 92 座、1.5→5.1、29,951、规划科电话均属实。**真实性通过（RL-1 未命中）**；但两文档与 `data/raw/C2/` 线索文件均不在仓库（死链），且 PR #4 自 `531c6e5` 起 4 天零增量。按 D018 触发图纸降级（D026） | `deliverables/G1/L0/G1_M1_真实性核查_复核_2026-12-18.md` |
| P-0025 | 2026-12-19 20:50 | L0 | 复验 | M1 | PR #4 `3cf0c1a`：两份 12-14 核查文档已入库、`data/raw/C2` 死链已清除；新增 C2 论文图版核查（DOI、页码、图号、SHA-256 齐全，结构图用途边界写清）、C4 门到汇点预检 20 行 + 候选 21 行。**证据质量通过、可合并这部分文档**；但图零改动（69/158、室内 0、受控 0、`--check` exit 1），D026 的 12-19 18:00 骨架节点已错过。下 D028：12-20 18:00 再交不出室内骨架即对第 4 项判 FAIL 并触发范围裁剪评审 | `deliverables/G1/L0/G1_M1_PR4复验_证据补录_2026-12-19.md` |
| P-0026 | 2026-12-19 21:35 | L0 | 复核 | M1 | 复核 `D026_UNVERIFIED` 验收包：哈希 5/5 一致；以 PR #4 脚本复跑 `--check` **exit 0**（154 节点/335 边、七类齐、室内 97 段、受控边 32、户外 98/158、0 孤点、四门连通）；S1 275→273、北门入边 1→0；64/64 可达非空；capacity 0 不一致；全 UNVERIFIED。R20 结构解决（G_INNER_1 219°/G_INNER_2 140° 已分开）。**技术通过**；5 项待确认（A1–A3 需项目负责人、A4 门禁 CONDITIONAL 口径、A5 先传草案后重建顺序） | `deliverables/G1/L0/G1_M1_D026验收包_复核_2026-12-19.md` |
| P-0027 | 2026-12-19 22:10 | L0 | 回执 | M1 | 经项目负责人授权，L0 对 D026 验收包出具**回执**：A1–A5 全部确认（接受降级基线；1#=西/2#=东按假定入库并标注；32 条受控边 5.1 作为 E1/E2 前提并注明逐边待核；#6 判 PASS、#1/#2 为 CONDITIONAL 两项；先传 draft 再冻结再重建；graph.json 入库）。上传后由 M1 在 PR #4 自检，门禁前须关闭 #8 config 冻结与 #11 契约签字 | `deliverables/G1/L0/G1_M1_D026验收包_回执_2026-12-19.md` |
| P-0028 | 2026-12-20 11:05 | L0 | 补充回执 | M1 | M1 指出回执 219°/140° 与包内坐标换算 221.34°/138.34° 不符。复核：差异源于中心取值不同（包内 `outline_center_wgs84` [114.1284901,30.63905575] vs L0 粗用中心），左右对应一致；包内 `angle_deg` 本用南向轴约定（-41°/+42°，与论文图 13 一致）。**裁定采用选项 1**：以已验收包坐标/哈希为准，不改坐标不重建；回执 219°/140° 作废，统一记为南向轴 −41°/+42°（北向 221.34°/138.34°） | `deliverables/G1/L0/G1_M1_D026验收包_回执_补充1_2026-12-20.md` |
| P-0029 | 2026-12-20 11:25 | L0 | 复验 | M1 | PR #4 `9359f20` 复验：5 个 `data/processed` 文件哈希与 D026 验收包逐字节一致；`--check` **exit 0**（154/335、七类、室内 97、受控边 32、户外 98/158、四门连通）；S0–S3 exit 0（S1 275→273、北门入边 1→0）；64/64 非空、pending 0；A1–A3 已写入数据基线说明与 C1–C6，SCHEMA/DATA_DICTIONARY 已补字段；config 未改、无 config.sha256、未动 L0 文件。**通过，可以合并** | `deliverables/G1/L0/G1_M1_PR4复验_D026入库_2026-12-20.md` |
| P-0030 | 2026-12-21 18:30 | L0 | 同步 | 全体 | 远端全部分支已合并：PR #4 → `7cf624b`（含 `fae2f65` C4 班次证据）、PR #6（M2 数据需求）、PR #8（M3 rc4）→ `6c3b550`；本地已 merge `origin/main`（`e35a498`）。`fae2f65` 只补 C4 班次证据，D026 数据与 config 未改，复核通过。main 上 `--check` 仍 **exit 0**（154/335）；M1 已签 `assign_contract.md` §9 与 `data_requirements_M1.md`，M3 已签，**M2 仍待签**（门禁 #11）。D026 三个 JSON 为 CRLF 字节导致 `git status` 误报修改，已加 `.gitattributes -text` 保留原始字节与哈希 | `deliverables/G1/L0/G1_配置冻结见证安排_2026-12-21.md` |
| P-0031 | 2026-12-21 19:28 | L0 | 见证 | M1 | **config 冻结见证完成**：检出 `44e5df8`（分支 `g1/m1-config-freeze-prep`），工作树干净、`config.yaml` 为 `i/lf w/lf`；L0 独立重算 SHA-256 = `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3`，与 `config.sha256` 一致；20 项冻结参数逐项通过（`freeze_status=FROZEN`）。合成迷你图 E1 试运行 exit 0：`run_id=synthetic_E1_s1_t600_982ada971272`，记录 `config_hash` 与冻结哈希一致、`data_status=synthetic`、schema 通过。旧图 `config_sha256=d5b761c4ac06…` 与新配置不匹配，`load_scenario` 报 "Config changed"，须用冻结 config 重建。`docs/config_freeze_note.md` 已填并签 L0；M1 会签待补。本地已 ff 至 `44e5df8` | `docs/config_freeze_note.md` |
| P-0032 | 2026-12-21 20:30 | L0 | 复验 | M1/M2 | M1 冻结后重建 `75bd763` 复核并合入 main（`2d6277c`）：`--check` exit 0（154/335、七类、97 室内段、32 受控边）；`graph.json` 的 `config_sha256=c6eeff37…`、`freeze_status=FROZEN`；S0–S3 exit 0（S1 275→273、北门入边 1→0）；`derive_gate_walktimes` 复跑哈希与提交文件**逐字节一致**；`check_g1_data` 64/64、pending 0；新哈希 graph `1d23e85c…`、walktimes `85469d7d…`，nodes/edges/sinks 不变。M2 已签 FR-004 分配契约（PR #9），门禁 #11 的 M1/M2 双向签署补齐；L0 批准 IC-ASSIGN-01 **v1.0 冻结**并登记 `docs/INTERFACE_CONTRACTS.md`；`config_freeze_note.md` 增 §6 重建登记 | `deliverables/G1/M1/G1_冻结后重建复验.md` |
| P-0033 | 2026-12-21 20:35 | L0 | 合并 | M1 | 合并 PR #10（分支 `kcin0927-patch-1`，`e13862f`，M1 补签 config 冻结记录）：解决 `docs/config_freeze_note.md` 冲突——保留主分支 §6 重建登记，§5 签署行取 PR 的 M1 已签版本；冲突标记已清除。冻结说明 L0/M1 双方签署完成，门禁 #8 证据链闭合 | `docs/config_freeze_note.md` |
| P-0034 | 2026-12-21 20:50 | L0 | 门禁 | 全体 | **G1 正式门禁评审**：10 项 PASS（#3–#12）+ 2 项 CONDITIONAL（#1 票务逐项对应、#2 真实原始号牌）+ 0 项 FAIL，红线 0 命中；判 **CONDITIONAL PASS**，NCR-G1-01/02 限 48h（至 2026-12-23 20:40），NCR-G1-03～12 关闭。L0 现场复跑：`--check` exit 0（154/335）、S0–S3 exit 0（S1 275→273）、64/64、capacity 335/335、pytest 123 passed、schema 通过、config↔graph 指纹一致。`frozen/G1/` 暂不归档（待 48h 补齐与 M1/M2/M3 会签） | `deliverables/G1/G1_门禁验收单.md`（G1-GATE-v1.1）、`deliverables/G1/L0/evidence/G1-02_正式评审复跑_2026-12-21.txt` |
| P-0035 | 2026-12-22 15:55 | L0 | 合并+归档 | 全体 | 顺序合并 PR #11（M1 降级移交）、#12（M2 补签+自验证据）、#13（M3 补签+冻结配置证据刷新），冲突均保留正式门禁单 v1.1 并并入签字；L0 复验后**接受 M1 降级移交**，NCR-G1-01/02 关闭（转 G2 遗留 L-01/L-02）；门禁单升 **v1.2**（三方会签完成）。`frozen/G1/` 归档 **151 文件**，`SHA256SUMS.txt` 151 行逐一校验 0 错，清单 SHA-256 = `0f07e671d49cc73e49f9310389630b23037a7c379d62a0083ed1ee853a1e6bef`；`GATE_STATUS.md` 改写为 FROZEN | `deliverables/G1/G1_门禁验收单.md`、`frozen/G1/GATE_STATUS.md`、`frozen/G1/SHA256SUMS.txt` |
| P-0036 | 2026-12-22 16:30 | L0 | 交接 | G2 的 L0 | 出具 **G1→G2 交接卡** `deliverables/G1/HANDOFF_L0_G1toG2.md`（按模板：门禁结论、冻结件哈希、已裁定口径、未关闭风险 Top、G2 预告、人员、降级范围、启动自检）与 **G1 阶段报告** `deliverables/G1/G1_阶段报告.md`；两者为归档后新增，不纳入 `frozen/G1/SHA256SUMS.txt` | `deliverables/G1/HANDOFF_L0_G1toG2.md`、`deliverables/G1/G1_阶段报告.md` |
| P-0037 | 2026-12-22 16:32 | L0 | 启动 | G2 | **W1 启动接管**：现场校验 `frozen/G1` 清单 151/151（仓库根 + 归档副本，0 错）；config 哈希 `c6eeff…` 与清单/`config.sha256`/`graph.json` 一致；确认无阻塞 W1 的遗留项（M2 真内核接入为后续硬前置）；建立 **G2 门禁单 v0.1（建档未评审）**、台账 G2 段、任务分派表、预检记录、变更登记表；成员任务确认 0/3 待回收（L0 不代签） | `deliverables/G2/L0/evidence/G2-00_W1启动自检_哈希与基线_2026-12-22.txt`、`deliverables/G2/G2_门禁验收单.md`、`deliverables/G2/L0/G2_任务分派表.md`、`deliverables/G2/L0/G2_W1_启动接管记录.md` |
| P-0038 | 2026-12-22 16:33 | L0 | 审计 | M1/M2/M3 | **W2 契约冻结前置审计**：IC-GRAPH-01、IC-RESULTS-01 仍 v0.1 草稿；§6 七项均未全部满足（字段待定、消费方未确认、变更条款未入正文、无签署/冻结时点/哈希）；**不冻结、不代签**；前置清单见 G2 契约续册 §2（原 §0.1 已迁入续册）；IC-ASSIGN-01 v1.0 已冻结，正文页首/§6 元数据滞后交 M3 同步（非阻塞，不改字段） | `docs/INTERFACE_CONTRACTS_G2.md` §2、§5、§6 |
| P-0039 | 2026-12-22 16:34 | L0 | 预检 | L0 | **W3 触发式预检**：预检一（M2 四项单测）与预检二（M1 任一实测数据包）均**未触发**；按 D013 只登记未触发、不预判；待触发后 24h 内出书面结论 | `deliverables/G2/L0/G2_预检记录.md` |
| P-0040 | 2026-12-22 16:35 | L0 | 变更 | 全体 | **W4 变更登记**：G2 启动时点无 config/数据基线变更；config 哈希未变；建立 CR-G2-CFG/DATA 变更登记表与模板；无静默修改 | `deliverables/G2/L0/G2_变更登记表.md` |
| P-0041 | 2026-12-22 20:45 | L0 | 更正 | L0/全体 | **G1 归档与冻结契约更正**：恢复 `docs/INTERFACE_CONTRACTS.md` 为 G1 冻结字面（`f3318235…`）；以原字节补入 `frozen/G1` 四份被 `.gitignore` 漏掉的 M2 日志；`SHA256SUMS.txt` 与 config 未改；工作树与归档清单均恢复 151/151；G2 契约登记移入 `docs/INTERFACE_CONTRACTS_G2.md`；M1 PR #14 上报的 #1 差异属实，非 M1 引入 | `deliverables/G2/L0/evidence/G2-01_归档修复与基线复验_2026-12-22.txt` |
| P-0042 | 2026-12-22 20:55 | L0 | 预审 | M1/M2/M3 | **M1 PR #14 阶段性预审**：PR #14（`g2/m1-data` / `9036d7a`，18 files +1589/−0，Draft）材料审阅 **有条件通过（材料层面）**；CR-G2-DATA-01～14 受理为旁路复核件（不切换默认），CR-15 受理为 IC-GRAPH-01 v1.0 送审稿（不冻结）；G2-01～05、L-01/L-02、L-17 仍开放；M1-REV-01～05 返工；M2/M3 消费方评审待回复；M1 以 PR #14 交付实质确认任务包（1/3）；L0 本会话 `git fetch` 被网络阻断，现场复跑待 rebase 后 | `deliverables/G2/L0/G2_M1_PR14_阶段性预审_2026-12-22.md`、`docs/INTERFACE_CONTRACTS_G2.md` |
| P-0043 | 2026-12-23 16:15 | L0 | 复验 | M1 | **PR #14 `edebf04` L0 现场复验通过**：`python -B -X utf8 scripts/g2_m1.py` exit 0；工作树与归档 151/151；`work_exceptions=[]`、`archive_exceptions=[]`；stdout 留存；受保护路径相对 `d32b7e2` 无差异；M1 已签 IC-GRAPH-01 v1.0（contract `6de28d15…`、字典 `8962eec5…`）；**阶段材料可申请合并**；契约仍未冻结 | `deliverables/G2/L0/G2_M1_PR14_edebf04_现场复验_2026-12-23.md`、`deliverables/G2/L0/evidence/G2-02_M1_PR14_edebf04_g2_m1_stdout.txt` |
| P-0044 | 2026-12-23 16:15 | L0 | 评审请求 | M2/M3 | **IC-GRAPH-01 v1.0 消费方评审请求 REV-G2-IC-GRAPH-01-01**：M2/M3 按 `v2/自查.json` 同一对摘要（contract `6de28d15…`、字典 `8962eec5…`）书面评审，回复“可按此开工”或列需修改条款；待回复；L0 未冻结、未代签 | `deliverables/G2/L0/G2_IC-GRAPH-01_v1.0_消费方评审请求_2026-12-23.md`、`docs/INTERFACE_CONTRACTS_G2.md` §4 |
| P-0045 | 2026-12-23 21:10 | L0 | 评审确认 | M2 | **M2 消费方确认 IC-GRAPH-01 v1.0**：PR #16 / `d5ba878` 的 `deliverables/G2/M2/IC-GRAPH-01_M2.md` 明确“可按此开工”，绑定 `edebf04` 同一对摘要；L0 核对有效并登记；M1 已签、M2 已确认、M3 待确认；IC-GRAPH-01 仍不冻结 | `deliverables/G2/L0/G2_M2_PR16_评审确认_2026-12-23.md`、`docs/INTERFACE_CONTRACTS_G2.md` §4/§5 |
| P-0046 | 2026-12-23 21:10 | L0 | 预检 | M2 | **预检一通过**：M2 PR #16 / `d5ba878` 提交 W1–W3；L0 独立 worktree 现场 `tests/test_g2_engine.py` + `tests/test_g2_routing.py` **36 passed**、全量 `pytest -q` **159 passed**、`review_graph.py` **exit 0**（G1 151/151）；边界覆盖 ρ=0/5.4/5.5、截断计数、上下楼梯比流量、队列守恒、批量入账、30 s 重路由、事故 80 m 上限均通过；W4–W7 等仍待；预检二未触发 | `deliverables/G2/L0/G2_预检一_M2_PR16_通过_2026-12-23.md`、`deliverables/G2/L0/evidence/G2-03_M2_PR16_*` |
| P-0047 | 2026-12-24 15:02 | L0 | 合并 | M1 | **合并 PR #14**：M1 已转 Ready，head 仍为 `edebf04`；M2 已按同一对摘要确认；L0 现场复验通过；合并提交 `74c1077`（`8da5d45` + `edebf04`）。合并后主分支 `g2_m1.py` exit 0；工作树/归档 151/151，exceptions 均为 `[]`；受保护路径无差异；M1 阶段数据复核包入 main；IC-GRAPH-01 仍未冻结（待 M3）；待 push origin/main | `deliverables/G2/L0/G2_M1_PR14_合并记录_2026-12-24.md`、`deliverables/G2/L0/evidence/G2-04_M1_PR14_merge_postcheck_stdout.txt` |
| P-0048 | 2026-12-24 15:13 | L0 | 合并后复验 | M2 | **PR #16 合并确认**：GitHub merge commit `859773ad047621b8dc1d5b36fbee3614b5119dfd`（2026-12-24 15:10:34，父 `c3db993`）。合并后 L0 现场复验：36 项 **36 passed**、全量 **159 passed**、`review_graph.py` **exit 0**、`g2_m1.py` **exit 0**（工作树/归档 151/151，exceptions 均为 `[]`）；受保护路径 `c3db993..859773a` 无差异。M2 W1–W3 代码/测试与 M2 消费方确认入 main；IC-GRAPH-01 仍未冻结；W4–W7 等仍待 | `deliverables/G2/L0/G2_M2_PR16_合并记录_2026-12-24.md`、`deliverables/G2/L0/evidence/G2-05_M2_PR16_*` |
| P-0049 | 2026-12-28 21:48 | L0 | 预审/打回 | M3 | **PR #15 预审打回（NCR-G2-01）**：PR #15 head `3759647` 已 rebase、GitHub mergeable clean，M3 回签有效；但修改 `docs/assign_contract.md`、`docs/assign_model.md`、`proto/README.md`、`proto/assign_proto.py` 四个 G1 冻结清单文件。L0 在其 head 独立 worktree 运行 `scripts/g2_m1.py` **exit 1**，`work_exceptions` 为这 4 个文件、`archive_exceptions=[]`。PR #17 暂缓合并；IC-GRAPH-01 不冻结；NCR 关闭前不合并 PR #15 | `deliverables/G2/L0/G2_M3_PR15_预审与NCR-G2-01_2026-12-28.md`、`deliverables/G2/L0/evidence/G2-06_M3_PR15_precheck_g1manifest_stderr.txt` |
| P-0050 | 2026-12-28 21:58 | L0 | 预审/裁定 | M2 | **PR #18 Draft 预审**：L0 现场 `pytest` 169 passed；`g2_m1.py` exit 1，`work_exceptions=['scripts/qa_group.py','scripts/run_sim.py']`、归档 151/151、工作树 149/151 → **NCR-G2-02**；独立重跑 E6/E10 复现 E6 Q2/Q5/Q6、E10 Q2/Q5 失败。裁定：不降阈值；Q6 30 s 窗口、边界强制改道计入；同意独立 G2 入口版本、不同意原地改 G1 入口；M1 核 9 个唯一出边区/跨层封边、M3 复核备用路径、M2 保留证据；IC-RESULTS-01 仅登记送审稿（M2 待签、M3 待确认）；PR #18 保持 Draft、不合并 | `deliverables/G2/L0/G2_M2_PR18_预审与NCR-G2-02_2026-12-28.md`、`deliverables/G2/L0/evidence/G2-07_M2_PR18_*` |
| P-0051 | 2026-12-29 13:36 | L0 | 复验/合并 | M1 | **M1 E6/E10 封边与 F2/F5/F6 复核**：分支 `g2/m1-incident-supply` / `fae9160` 基于 `36b4129`，新增报告、stdout、复算脚本；L0 `g2_m1.py` exit 0、`review_e6_e10_supply.py` exit 0；封边集合与 PR #18 日志一致；E6 3 区/2050、E10 6 区/3700；E6 Z05/Z09 70 s 失门路径、75 s 封唯一边；E10 60 s 仅 Z03；F2/F5/F6 书面降级（正式表仍缺）；G2-01/02/05 排期待日期。FF 合入 main。Q 失败、R35、NCR-G2-01/02、PR #17 暂缓不变 | `deliverables/G2/L0/G2_M1_E6_E10封边与F2F5F6供数复核_2026-12-29.md`、`deliverables/G2/M1/E6_E10复核与供数结论_2026-12-28.md`、`deliverables/G2/L0/evidence/G2-08_M1_incident_supply_*` |
| P-0052 | 2026-12-29 13:48 | L0 | 复验/关闭 NCR | M2 | **PR #18 入口整改复验**：head `93162f6`；`g2_m1.py` exit 0（工作树/归档 151/151）、全量 244 passed、G1 原入口迷你图 5/0/2、G2 新入口 E1 7/7；新入口脚本摘要与 README 一致；**NCR-G2-02 关闭**。M2 已签 IC-RESULTS-01（Schema/指标/接口三摘要已核），M3 待确认、L0 未批准；PR #18 仍 Draft、不合并。Q2/Q5/Q6 失败保留；E6 Q6 60 s 4000/10000、240 s 2035/7950；NCR-G2-01/PR #15 仍 OPEN | `deliverables/G2/L0/G2_M2_PR18_NCR-G2-02复验_2026-12-29.md`、`deliverables/G2/L0/evidence/G2-09_M2_PR18_recheck_*` |
| P-0053 | 2026-12-29 22:15 | L0 | 范围降级 | 全体 | **取消全部现场实测**：用户确认后，L0 决定本轮不开展 G2-01/02/05、九区备用通道、北侧跨层、F2/F5/F6 等现场核验；M1 现场排期不确认、不填日期/人员/许可/照片/签认。G2-01/02/05、L-01/L-02、L-17 维持 UNVERIFIED/未关闭；模拟派生证据不作为现场实测；预检二不触发。Q 失败、NCR-G2-01/PR #15、PR #17、PR #18 Draft、契约未冻结不变 | `deliverables/G2/L0/G2_范围降级_取消现场实测_2026-12-29.md` |
| P-0054 | 2026-12-29 23:39 | L0 | 复验/合并 | M3 | **M3 PR #19 复核并 FF 合入 main**：head `2e3952e`、base `39a0532`、11 文件；`g2_m1.py` exit 0（151/151）、`pytest` 159 passed、B3 独立回读 PASS（单轮 240×335、T95/T100/assign_hash 一致）、E6/E10 BFS 与 M3 报告一致；M3 IC-RESULTS-01 确认（三摘要）接收。L0 未批准/未冻结（契约正文仍在 PR #18）；NCR-G2-01/PR #15 仍 OPEN；PR #18 Draft、Q 失败、现场取消不变。B3 证据 zip_label 仍标 6222d508（m2_commit=93162f6），非结论问题 | `deliverables/G2/L0/G2_M3_PR19_评审交付复核_2026-12-29.md`、`deliverables/G2/L0/evidence/G2-10_M3_PR19_*` |
| P-0055 | 2026-12-29 23:49 | L0 | 合并/冻结 | M2 | **PR #18 本地合并与 IC-RESULTS-01 v1.0 冻结**：merge `216c74e`（`eb46c26` + `93162f6`）；合并后 `g2_m1.py` exit 0、G1 151/151、`pytest` 244 passed、`review_graph.py` exit 0。M2/M3/L0 签认链齐备；L0 批准冻结，正文 `b76a24fa…`、schema `ff1283d4…`、metrics `267d3f8d…`、kernel `41b07a3c…`。PR #18 GitHub 仍 Draft/open（本地合并）；Q2/Q5/Q6 失败保留；NCR-G2-01/PR #15、PR #17 与现场取消状态不变 | `deliverables/G2/L0/G2_M2_PR18_合并与IC-RESULTS冻结_2026-12-29.md`、`deliverables/G2/L0/evidence/G2-11_M2_PR18_merge_*` |
| P-0056 | 2026-12-30 17:45 | L0 | 增量复核 | M2 | **PR #21 Draft 增量复核通过**：head `4bf4eb7`、base `a7a1031`、29 文件；`g2_m1.py` exit 0（151/151）、全量 335 passed、`review_graph.py` exit 0；未改 G1/config/data/frozen 或 IC-RESULTS-01 冻结正文/附件（哈希一致）。接受为增量阶段材料；PR #21 保持 Draft、不合并；其 R6 使用 PR #15 `848f5db`（尚未由 L0 处理/合并）；Q 失败、现场取消与 IC-GRAPH/NCR 状态不变 | `deliverables/G2/L0/G2_M2_PR21_增量复核_2026-12-30.md`、`deliverables/G2/L0/evidence/G2-12_M2_PR21_*` |
| P-0057 | 2026-12-30 19:29 | L0 | 合并 | M3 | **PR #20 合并**：head `c6aafe6`，仅修正 `B3_readback.json` 的 `zip_label` 与 `proto/g2_b3_readback.py` 默认 `--source-label` 为 `93162f6`；`zip_sha256`/`m2_commit`/单轮结论不变；G1 151/151；merge `6713c57`。B3 标签一致性问题关闭 | `deliverables/G2/L0/G2_M3_PR20_B3标签修正_2026-12-30.md` |
| P-0058 | 2026-12-31 00:48 | L0 | 复核/合并 | M3 | **PR #15 复核并合并**：最终 head `cecaf51`，NCR-G2-01 修复；`g2_m1.py` exit 0、G1 151/151、244 passed；4 个 G1 原文件恢复；merge `ac6fb05`；**NCR-G2-01 关闭**。M3 W1/W2/W4/W5 入 main，W3 仍待 M2 | `deliverables/G2/L0/G2_M3_PR15_PR17_合并与IC-GRAPH冻结_2026-12-31.md`、`G2-13_M3_PR15_*` |
| P-0059 | 2026-12-31 00:48 | L0 | 合并 | M1 | **PR #17 合并**：head `7ff6803`，docs-only（`G2数据说明.md` + `M3输入核对_2026-12-24.txt`）；G1 151/151、244 passed；merge `85c6d67`。其 M3 输入核对为 `2083cc1` 历史快照（最终输入 `34196b23…`），已登记 R37 待 M1 补记 | `deliverables/G2/L0/G2_M3_PR15_PR17_合并与IC-GRAPH冻结_2026-12-31.md` |
| P-0060 | 2026-12-31 00:48 | L0 | 冻结 | M1/M2/M3 | **IC-GRAPH-01 v1.0 冻结**：契约 `6de28d15…`、字典 `8962eec5…`；M1 签、M2/M3 确认、L0 批准；merge `ac6fb05`、`85c6d67`；三份 G2 契约均 v1.0 | `deliverables/G2/L0/G2_M3_PR15_PR17_合并与IC-GRAPH冻结_2026-12-31.md` |
| P-0061 | 2026-12-31 01:08 | L0 | 增量复核 | M2 | **PR #21 R7.1–R7.4 复核通过**：head `0ece2db`、Draft；`g2_m1.py` exit 0（151/151）、全量 410 passed；R7 增量未改 G1/sim/proto/契约/config/data；IC-GRAPH/IC-RESULTS 摘要未变。接受为阶段材料；未在当前 main 重跑，M3 再求解证据与 M2 回放仍缺，门禁 #9 未满足；不合并 | `deliverables/G2/L0/G2_M2_PR21_R7增量复核_2026-12-31.md`、`G2-15_M2_PR21_R7_*` |
| P-0062 | 2026-12-31 16:50 | L0 | 草案复核 | M1 | **PR #22 R37 草案复核通过**：head `e9fc6c6`、Draft；仅 2 份 M1 文档；G1 151/151；最终输入 `34196b23…`、四版本一致；六源摘要/F4/F5/F6 标记匹配；契约未变。PR #22 保持 Draft、不合并；合并后关闭 R37 | `deliverables/G2/L0/G2_M1_PR22_R37草案复核_2026-12-31.md`、`G2-16_M1_PR22_*` |
| P-0063 | 2027-01-02 20:39 | L0 | 合并/关闭 | M1 | **PR #22 合并**（merge `4c62067`）；R37 最终输入核对与 IC-GRAPH 冻结状态入库；R37 关闭 | `deliverables/G2/L0/G2_M1_PR22_R37草案复核_2026-12-31.md` |
| P-0064 | 2027-01-02 20:39 | L0 | 复核/合并 | M3 | **PR #23 复核并合并**：head `34c99c9`；G1 151/151、244 passed；候选 check_assign V1–V15/C1–C4 PASS、assign_hash `0e07ac54…`；merge `e6720d9`。M3 首轮 B3 再求解入 main；门禁 #9 待 M2 独立回放 | `deliverables/G2/L0/G2_M3_PR23_复核与合并_2027-01-02.md`、`G2-17_M3_PR23_*` |

---

## 3. 风险表

| 风险ID | 描述 | 概率 | 影响 | 等级 | 应对 | 责任人 | 状态 |
|---|---|---|---|---|---|---|---|
| R01 | C1–C6 现场实测数据缺失（无踏勘/票务原件） | 高 | 高 | 极高 | C 类一律 `UNVERIFIED` + 假定值 + 敏感性区间 + 核实计划；G2 前安排核实；受影响结论标注"待实测校准" | M1 | 监控中 |
| R02 | 路网规模不足 nodes≥120 / edges≥400 | 中 | 高 | 高 | 500 m 主圈 + 1,000 m 扩展圈分级建图；不靠拆边虚增；仍不达标则报 L0 调整口径，不得静默放宽 | M1 | 监控中 |
| R03 | M3 等真实数据空转 | 中 | 中 | 中 | 先用合成数据跑 LP/覆盖/绕行原型；契约先定，G2 再接真数据 | M3 | 监控中 |
| R04 | config 冻结后仍变更，旧结果作废 | 中 | 高 | 高 | 冻结前一次口径评审；哈希锁定；变更必须升版本并作废旧 run | M1/L0 | 监控中 |
| R05 | 门禁证据链不全（口头描述/截图缺失） | 中 | 高 | 高 | 每项必须落证据路径；L0 现场重跑命令并留输出 | L0 | 监控中 |
| R06 | 10 个工作日与课业/场地冲突 | 高 | 中 | 高 | 任务包按依赖推进；关键路径优先；每日站会滚动调整；预备范围裁剪 | L0 | 监控中 |
| R07 | B 段调度收益小，结论偏弱 | 中 | 中 | 中 | 如实写"设施是瓶颈、调度是微调"；B3 主判据改为汇点排队下降≥15% | M3 | 监控中 |
| R08 | AI 生成数据被误当实测（红线） | 中 | 极高 | 极高 | 数据三级分类 A/B/C；`UNVERIFIED` 强制标注；L0 抽查来源；发现即门禁 FAIL | M1/L0 | 监控中 |
| R09 | 契约冻结后字段改名导致返工 | 中 | 高 | 高 | 契约总表登记；变更需 L0 批准并升版本；G1 后字段名冻结 | L0 | 监控中 |
| R10 | S1 关北门偷懒只删点不删边 | 低 | 高 | 高 | 强制 diff 证据；`load_scenario.py` 打印前后边数差；L0 复跑 | M1 | 监控中 |
| R11 | L0 越界代派/代写 M1/M2/M3 工作，污染产物 | 已发生 | 高 | 高 | 已按 D011 纠正并删除误生成文件；后续只提 NCR/需求单，不碰其目录 | L0 | 已纠正 |
| R12 | 16 区人数与门禁"每区 400–900"硬冲突（Z02=300） | **已确认** | 高 | 高 | D012：M1 于 12-16 前提方案（调至 ≥400 并等量扣减 / 申请例外口径），L0 裁定并写进门禁附注；未裁定前 M1-W2 不得定稿 | M1/L0 | 新开 |
| R13 | G1 第 0 天产物为 0，首件（SCHEMA）若 12-15 逾期，关键路径整体顺延 | 中 | 高 | 高 | 预检一开检即触发分工调整（M3 转纯数学原型、M2 用迷你图）；逾期 1 个工作日 L0 介入 | L0 | 新开 |
| R14 | 预检长期未触发 = M2/M3 长期无真实数据，G2 起点被动 | 中 | 中 | 中 | 迷你图 + 合成 LP 双保险；预检未触发不得写成"通过"，避免虚假进度感 | L0 | 新开 |
| R15 | M1 分支基于旧 main，且越界新增 L0 独占文件，合入即冲突/覆盖登记总表 | **已发生** | 中 | 高 | 已要求 rebase 到当前 main + 撤回该文件（C-1、C-10）；契约预答复并入总表 §4/§5 并补签 | M1/L0 | 已提整改 |
| R16 | 数据版本未经 L0 复验即合入 main（PR #2、#3 连续两次） | **已发生** | 中 | 高 | 门禁时按 commit 逐条核对"是否有对应复验结论"；后续必须先开 PR 等 L0 复验再合并，未复验的 commit 不计入验收证据 | M1/L0 | 已记录 |
| R17 | OSM 路网 85.9% 的边（438/510）依赖 B 类"假定有人行道"；剔除后最大连通分量 195→12 | **已确认** | 高 | 高 | D020：G2 前抽核 ≥30% B 类边并留证；未抽核前凡涉及这些边的结论一律加注"依赖 B 类通行假设"；发现系统性不可步行则剔除重算 | M1 | 新开 |
| R18 | 图范围超出 500/1,000 m 缓冲（47 节点 >1,250 m，最远 3.36 km），等于用扩大范围凑边数 | **已确认** | 高 | 高 | D020：裁剪到 1,000 m 等时圈，边界截断 way 并生成边界节点；超界不参与规模与连通统计 | M1/L0 | 新开 |
| R19 | 仿真 `config_hash` 与 `config/config.yaml` 脱钩（哈希内存 stub 字典），冻结链在源头断裂 | **已确认** | 高 | 高 | D021：`run_sim` 读 config.yaml 作参数源，`config_hash` = config 文件字节 SHA-256；改完由 L0 现场比对一次 | M2/L0 | 整改中 |
| R20 | 四门锚点只有 2 个不同参考点（南门与 1#、2# 共用"金山大道侧"），1#/2# 空间无法区分 | **已确认** | 中 | 高 | 1#、2# 内场通道必须各自锚定；否则 S1 关北门的空间意义与 B 段分配收益都会被稀释；12-18 前由 CITIC 图版 + 现场补齐 | M1 | 新开 |
| R21 | `qa_group.py` 在 GBK 控制台崩溃（`人/m²` 的 `²` 无法编码），门禁证据在默认 Windows 控制台跑不出来 | **已修复** | 中 | 中 | `79060b3` 在 `__main__` 加 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`；L0 默认控制台复跑 exit 0 | M2 | **已关闭** |
| R22 | 室内建图连续两轮零增量（`c9b5fc9`、`531c6e5` 均只改工具/文档），`--check` 始终 exit 1；G1 关键路径已压到 12-18 | **已确认** | 高 | 高 | ① 明确"拿到可配准图纸"不是开工前置：允许用 OSM 场馆轮廓 + 三层标高做几何近似，标 `UNVERIFIED` + 核实计划；② 12-15 18:00 里程碑：16 zone + 4 gate 必须进图；③ 逾期 1 个工作日触发范围裁剪评估（D007） | M1 / L0 | 新开 |
| R23 | 取证类文档只存在于微信/本地，未入库；核查文档引用的 `data/raw/C2/` 文件在 PR #4 与 main 均不存在（死链） | **已确认** | 中 | 高 | D027：门禁证据必须落在仓库内；引用路径必须存在（`git cat-file -e` 可验证）；本地原件写存档位置 + 哈希 + 日期。12-19 12:00 前补齐 | M1 | 新开 |
| R24 | config 仍是 DRAFT；冻结时若改动任何字节，图的 `config_sha256` 立即失效、`load_scenario` 拒载，图与 64 格须用冻结后的 config 重建 | **已确认** | 中 | 高 | 顺序固定：先传 draft 进 PR #4 → L0 复验 → L0 见证 config 冻结并出 `config.sha256` → 用冻结 config 重建 graph、重出矩阵、重跑 S0–S3 → 门禁评审；不得先冻结后仍用旧图 | M1/L0 | 新开 |
| R25 | D026 导入的三个 JSON 以 CRLF 字节入库，与 `.gitattributes` 的 `eol=lf` 冲突：`git status` 误报修改，一旦被 `add`/renormalize 就会改哈希、破坏验收证据 | **已修复** | 中 | 中 | 为这三个路径加 `-text`（保留原始 CRLF 字节，哈希不变），状态恢复干净；冻结后重建的 `graph.json` 会以新字节登记新哈希。**禁止在重建前对这三个文件做 `git add --renormalize`** | L0 | 已关闭 |
| R26 | **G2 真内核未接入**：`sim` 仍 stub，`run_sim` 只收 `synthetic=true` 图，Q4/Q6 `not_implemented` | 高 | 极高 | 极高 | M2 按 W1–W7 交付；四项单测落盘即触发预检一；真实图运行记录/性能/阻抗输出作为 W5 证据；L0 只验收不代写；触发点未交付 24h 内开 NCR | M2 | 新开 |
| R27 | **IC-GRAPH-01 与 IC-RESULTS-01 v1.0 均已冻结；NCR-G2-01 已关闭** | 高 | 高 | 高 | 已关闭（2026-12-31）；契约冻结不等于 Q/数据未核项关闭 | M1/M2/M3 | **已关闭（2026-12-31 00:48）** |
| R28 | **成员 G2 任务确认 2/3（M1 PR #14、M2 PR #16）、M3 未确认** | 中 | 中 | 中 | M1/M2 已交付；M3 待确认与交付；L0 不代签；无日程按触发点推进，逾期开 NCR | M1/M2/M3 | 监控中 |
| R29 | L0 现场复跑 `pytest` 受 DSH Windows 沙箱临时目录权限限制（70 passed / 53 errors，多为 `tmp_path`） | 中 | 中 | 中 | W1 哈希结论不受影响；W5 前在可写临时目录或非沙箱环境重跑全量 pytest 并留 stdout/stderr | L0 | 新开 |
| R30 | **G1 归档缺陷/L0 误改冻结契约**：`frozen/G1` 清单内四份 M2 `.log` 未跟踪（`.gitignore`）；W1 误改 `docs/INTERFACE_CONTRACTS.md`（工作树 150/151） | **已确认** | 高 | 高 | L0 已恢复契约冻结字面并以原字节补入四份日志（清单未改），工作树与归档均 151/151；G2 契约登记移入 `docs/INTERFACE_CONTRACTS_G2.md`；后续 M1 rebase 删除脚本例外 | L0 | **已关闭** |
| R31 | L0 现场复跑 PR #14 待完成（已解决） | 已解决 | 中 | 低 | 2026-12-23 在 `edebf04` 现场复跑 `g2_m1.py` exit 0；工作树/归档 151/151；exceptions 均为 `[]`；stdout 已留存 | L0 | **已关闭** |
| R32 | **IC-RESULTS-01 v1.0 需对齐事故半径 80 m 上限**：G1 `docs/kernel_api.md` §6 未写上限；M2 代码按冻结 `incident.max_radius_m=80` 实现并通过测试 | 中 | 中 | 中 | M2 在 IC-RESULTS-01 v1.0 正文写入 `hazard_radius` 上限并与 `kernel_api.md`/`metrics_spec.md` 对齐；配置不变；不阻塞 IC-GRAPH-01 | M2 | 新开 |
| R33 | **M3 PR #15 修改 4 个 G1 冻结清单文件被 NCR-G2-01 打回**，IC-GRAPH-01 冻结登记暂缓 | 高 | 高 | 高 | PR #15 恢复 4 文件、G2 增量放新文件、元数据改 G2 续册登记；重新 rebase 并复验 151/151 后再送审 | M3 | 整改中 |
| R34 | **M2 PR #18 修改 2 个 G1 入口脚本被 NCR-G2-02 打回**，PR #18 仍 Draft；NCR-G2-02 已关闭（2026-12-29 L0 复验） | 高 | 高 | 高 | 两文件恢复、G2 新入口、原 G1 入口独立复验均完成；PR #18 仍 Draft，后续需 rebase 到当前 main | M2 | **已关闭（NCR-G2-02）** |
| R35 | **S2/E6、S3/E10 Q2/Q5/Q6 失败，9 个唯一出边区被封**（E6 2050 人、E10 3700 人未吸收），门禁 #4/#6 Blocking；M1 数据/日志复核、M3 PR #19 BFS 复核均完成；现场核验取消，物理备用通道/跨层封边作为已知限制；E6 Q6 见 60 s 4000/10000、240 s 2035/7950 | 高 | 高 | 高 | 不降阈值；Q6 按 30 s 窗口；M3 确认 M3 默认汇点非根因，E6 60 s 4000 为默认门路径被跨层封边切断、六区仍有替代门；缺边/备用通道留 W5；不再等待现场证据 | M1/M2/M3 | 保留 Blocking；现场取消 |
| R36 | **F2/R2、F5/R5、F6/R6 正式供数仍未关闭**：M1 已出具书面降级；联调值 UNVERIFIED/DEGRADED；现场取证已取消；F5/F6 不在 IC-GRAPH-01 冻结范围 | 高 | 中 | 中 | 不再计划现场补数；正式表维持缺失/降级说明；M3 仅用派生输入联调；不升级为正式；如未来补数另开版本 | M1 | 监控中；现场取消 |
| R37 | **M1 PR #17 文档快照滞后**：PR #22 已于 2027-01-02 合并（`4c62067`），最终输入核对和冻结状态已补记 | 低 | 中 | 低 | 已关闭（2027-01-02）；不改变 IC-GRAPH 契约/字典摘要 | M1 | **已关闭（2027-01-02）** |

---

## 4. 决策表

| 决策ID | 日期 | 决策事项 | 决策内容 | 理由 | 影响范围 | 批准人 |
|---|---|---|---|---|---|---|
| D001 | 2026-12-13 | G1 阶段窗口 | 2026-12-14～2026-12-25（10 个工作日）；门禁评审不晚于 12-25，产物齐备可提前 | 与总体排期一致，留出复验缓冲 | 全体 | L0 |
| D002 | 2026-12-13 | 推进方式 | 任务包按依赖顺序推进，不按日期切分；日期只作最晚截止 | 避免为赶日期牺牲验收标准 | 全体 | L0 |
| D003 | 2026-12-13 | 数据真实性口径 | 数据分 A 类可引用 / B 类可推算 / C 类必须实测；C 类未实测一律 `UNVERIFIED`，给假定值、敏感性区间、核实计划；宁缺勿假 | 红线要求，防止 AI 生成值被当实测 | M1 主责，全体遵守 | L0 |
| D004 | 2026-12-13 | 人数总量 | 观众总数固定 10,000，G1 内不许改动；任何变更需 L0 与项目负责人书面批准 | 全项目结论的共同基线 | 全体 | L0 |
| D005 | 2026-12-13 | A 段策略 | A 段 `strategy` 固定 `default` | 保证改造前后与历史结果可比 | M2/M3 | L0 |
| D006 | 2026-12-13 | G1–G3 范围 | 只做二维与数字，不做 3D；2.5D 不进 G1 | 铁律，防止主线被拖垮 | 全体 | L0 |
| D007 | 2026-12-13 | 范围裁剪顺序 | 进度不足时依次砍 B4 → 2.5D → Pareto 前沿；绝不砍 A 段与 Q1–Q12；裁剪须在台账写明影响哪个结论 | 保主线、保答辩核心 | 全体 | L0 |
| D008 | 2026-12-13 | 契约变更 | 契约冻结后变更须 L0 批准并升版本；未批准变更视为无效 | 防止下游返工 | M1/M2/M3 | L0 |
| D009 | 2026-12-13 | 站会机制 | 每日 09:30 前提交四行书面站会（昨日完成/今日计划/当前阻碍/需要谁配合）；缺报按阻塞升级 | 控节奏、早暴露阻塞 | 全体 | L0 |
| D010 | 2026-12-13 | 门禁标准 | 不因进度紧降低 12 项验收标准；只允许降范围并记录影响 | 门禁是 G2 的地基 | 全体 | L0 |
| D011 | 2026-12-13 | 职责边界 | L0 只做管理件、排期、预检、口径评审、门禁签发；M1/M2/M3 的任务由项目部分派，L0 不派子 agent、不代写、不代改其文件，只提 NCR/需求单 | L0 越界会污染他人产物、造成重复劳动与版本分叉 | L0 自身 | L0 |
| D012 | 2026-12-13 | Z02 口径冲突（Q-01） | 门禁"每区 400–900"与设计文档 Z02=300 冲突。处置：M1 于 2026-12-16 18:00 前提交方案——首选把 Z02 调至 ≥400 并从其他区等量扣减（Σ 仍=10,000）；若票务图证明 VIP 实为 300 座，则申请"小分区例外"口径并附票务证据；L0 24h 内裁定并写入门禁附注。**裁定前 M1-W2 不得定稿** | 口径不一致会让门禁第 1 项永远无法 PASS，也会被评委问穿 | M1、门禁 #1 | L0 |
| D013 | 2026-12-13 | 预检触发原则 | 预检一/二只由产物触发（SCHEMA 落盘 / nodes+edges 落盘），不由日期触发；未触发时**不预判、不写结论**，只登记"未触发"；逾期未落盘按 NCR 升级 | 防止用日期制造虚假进度；预检价值在于最早拦住下游返工 | L0/M1/M2/M3 | L0 |
| D014 | 2026-12-13 | 预审与正式评审分离 | 2026-12-13 的判定为**预审**（产物为 0，结论打回），不作处分依据、不计入"连续 2 次 FAIL"；正式评审 2026-12-25 前重跑全部命令、重新判定，预审结论不自动延续 | 阶段尚未开始时的"零产物"不等于质量不合格；但标准必须提前钉死 | 全体 | L0 |
| D015 | 2026-12-13 | 门 ID 命名（Q-02） | 采用 M1 方案：`G_NORTH / G_SOUTH / G_INNER_1 / G_INNER_2`；M2 `run_record.schema.json` 的 `{N,S,G1,G2}` 作废，由 L0 通知 M2 改字段；S0–S3 情景与 `assign` 契约同步使用该命名 | 避开门 ID `G1/G2` 与阶段名 `G1` 的歧义；M1 的 SCHEMA 已按此实现，改动成本最低 | M1/M2/S1–S3 情景/契约 | L0 |
| D016 | 2026-12-13 | Q-01 分区人数 | **批准 A′**：Z02 内场 VIP 300→400、Z03 内场 A 800→700；总量 10,000 与四个组小计（贵宾 400 / 内场 1,800 / 一层 4,200 / 二层 3,600）**全部不变**。定性为"组内情景再分配"，只准改这两个数；`zones.csv` 须写 `derivation_formula`（内场 4:7:7）与真实敏感性区间。保留 300 需三项票务证据（官方座位图 + 运营方书面确认 + 分区平面图）齐两项并由 L0 书面批准，且门禁第 1 项只能判 CONDITIONAL | 门禁第 1 项"每区 400–900"是硬判据；16 区人数本就是情景分配（C1 未核），只改组内切分不动任何聚合口径，不改 D004 | M1 改数，L0 见证 | L0 |
| D017 | 2026-12-13 | Q-03 汇点容量语义 | `capacity` = **同时**可容纳/等候人数（人），不是累计；`service_rate` 人/s；批次类用 `batch_size`（人/批）与 `headway`（s/批）。住宿：capacity=前台同时容纳，床位数为累计上限（写 assumed_value，不进约束）。步行回家：必须计步行时间、吸收只发生在边界节点，`service_rate = 边界有效净宽 × 1.2 人/(m·s)`（敏感性 1.2–1.3），capacity 有限且须写依据。允许 UNVERIFIED 假定值联调，前提：三件套齐全、结果带 `data_status` 与 `config_hash`、`run_id` 带 `-dry` 且不进 A 段正式结论、实测后重跑作废旧 run。IC-RESULTS-01 冻结前新增 `data_status`（必填）与 `draft_of`（可选） | 队列模块约束的是同时容量；累计量是结论解释量，混用会让 M2 算错队列 | M1 填 sinks.csv；M2 改 schema | L0 |
| D018 | 2026-12-13 | 原始资料获取 | L0 无场馆/票务内部联系人，只指定渠道：① 场馆运营方座位台账（经区文旅局或学校体育部转介）；② 大麦/猫眼场馆页官方座位图（公开）；③ 场馆平面图/消防疏散图；④ 现场踏勘兜底。比例尺用 400 m 跑道 / 105×68 m 球场 / 0.28–0.30 m 台阶反推。12-16 18:00 无座位图 → `zones_mapping` 用"分区块数 + 编号推断"标 DERIVED/UNVERIFIED，门禁第 1/2 项只能 CONDITIONAL；12-18 18:00 无平面图 → OSM + 卫星 + 现场照片拼图并标 UNVERIFIED | 公安报道只能证 79 个号牌与 1.5→5.1 m，不能证逐区座位与平面图；不许用像实测的假数字填空（RL-1） | M1 备料，项目负责人对外联络 | L0 |
| D019 | 2026-12-13 | 返工提交方式 | PR #1 关闭不复活；新分支 `g1/m1-data-baseline-v2` 基于 `origin/main`，新开 PR #2（P0 于 12-14 12:00 先开，P1/P2 追加提交）。`tests/` 禁改仍有效，但**合成图例外成立且落点改为 `deliverables/G1/M1/fixtures/`**（README + nodes_120 + edges_480），不放 `tests/fixtures/`；若坚持放 tests/ 须只新增且 M2 在 PR 中书面同意。此前提示词中"提交到 tests/fixtures"一句作废 | tests/ 归 M2，M2 的 mini_graph（100 人/3 门/2 汇点）与 M1 的 build_graph 校验图（120/480）语义不同，混放会互相污染 | M1 建分支与 PR | L0 |
| D020 | 2026-12-13 | 模型图范围与计数口径 | ① 模型图只收"从有效出口沿路网 ≤1,000 m"部分，边界处截断 way 并生成边界节点；500 m 主圈单列，1,250 m 检索范围仅作取数包络；② `--check` 的 120/400 按**裁剪后的模型图**计数，超界节点/边不计数；③ 室内必须按真实建筑粒度分段（看台通道、梯段、环廊转弯/门洞、门洞、广场连接），双向拆两向；④ G2 前抽核 ≥30% B 类边，未抽核前结论加注"依赖 B 类通行假设"；⑤ 平行有向边去重或标 `parallel_of` | 用扩大研究范围凑边数会让 T95/等时圈/汇点分配失真；室内真实粒度才是合规的规模来源 | M1 执行，L0 复验 | L0 |
| D021 | 2026-12-13 | `config_hash` 语义 | `run_sim` 必须加载 `config/config.yaml` 作为参数来源（dt/v0/corridor 比流量/c0），不得在代码里硬编码冻结参数；`config_hash` 定义为**运行所加载 config 文件的字节 SHA-256**，与门禁第 8 项、红线 RL-3 的冻结哈希同源；原"运行配置指纹"改名 `run_fingerprint`（可选）或删除；schema 的 `config_hash` description 写明该定义 | 现行实现哈希的是内存 stub 字典，与 `config.yaml` 脱钩，冻结链在源头就断了 | M2 改，L0 复验 | L0 |
| D022 | 2026-12-13 | 第 4 项规模门槛修订 | 计数口径 = **1,000 m 全层模型图**（户外 + 室内）；`edges ≥400` 修订为 **≥330**，`nodes ≥120` 不变；同时新增四条质量约束：七类齐/isolated=0/四门连通、`width_controlled ≥16`、户外 1,000 m 层 ≥150 边、室内 ≥90 物理段（≈180 边）、500 m 主圈 ≥90 边。依据：户外实测 158 边 + 室内真实粒度 180–210 边 = 338–368 < 400，在 500/1,000 m 缓冲内不可达；扩范围或按长度切段均已被禁 | 400 是自定分辨率代理指标，不是结论本身；修订一个数字同时新增四条质量约束，属按证据校正而非为赶工放松 | M1 执行，L0 复验 | L0 |
| D023 | 2026-12-13 | 不可达区—门组合 | `gate_walktimes.csv` 保留 64 行；新增 `reachable` 列，`false` 时 `distance_m`/`walk_time_s` 留空、`status=UNREACHABLE`、必须附不可达证据与现场复核计划；M3 分配器对 `reachable=false` 直接置 `x=0`，**不得用大 M 罚函数**；M2 的 `qa_group` 遇到 `UNREACHABLE` 跳过而非报错 | 结构完整性不能被"不可达"破坏；大 M 会污染对偶与灵敏度 | M1 出表，M3 改契约 | L0 |
| D024 | 2026-12-14 | 契约总表写入权 | `docs/INTERFACE_CONTRACTS.md` 仍为 L0 唯一可写。成员可在 PR 中**追加式**提交状态更新与本人签字（不改动既有快照段落），由 L0 复核后落盘；直接改写正文、替换整表、或未经 L0 复核自行升版本，一律打回。M3 在 PR #7 的追加（IC-ASSIGN-01 → v1.0-rc1、FR 状态、§5 签字）内容属实、无冲突，**本次接受** | 三人各自改写总表会造成契约状态分裂；但完全禁止又会让签字流程空转 | M1/M2/M3 遵守 | L0 |
| D025 | 2026-12-14 | 文档数字的可追溯性 | 说明文档、验证报告里出现的**统计数字与名单**（区名、边 ID、比例、人·s）必须能追溯到一次脚本输出（stdout / CSV / JSON），且名单应由脚本直接产出，禁止手工抄写；L0 复验时随机抽 3 个数字回跑核对，对不上即打回。本轮 M3 的 §4.6.1 区级名单与代码不符即据此发现 | 手抄名单会随代码迭代静默过期；这份文档要进报告、要答辩逐条问，错区名是硬伤 | M1/M2/M3 遵守，L0 抽查 | L0 |
| D026 | 2026-12-18 | 图纸降级启动（D018 触发） | 12-16 未取得票务座位台账、12-18 未取得可配准平面图 → **按 D018 启用降级**：场馆内部网络用 OSM 轮廓 + 三层标高假定 + 公开图版做几何近似（看台环 16 zone 按方位角、梯段按层间、环廊按层×象限），全部 `UNVERIFIED` + `assumed_value` + `sensitivity_range` + `verification_plan`；门禁 #1/#2 与 #6 按"有假定值与证据链"判 CONDITIONAL，不得判 PASS；G2 拿到图纸后替换坐标、重跑哈希与结论。M1 于 12-19 18:00 前先交 16 zone + 4 gate 骨架，12-20 12:00 前 `--check` 首次 exit 0 | 图纸节点已到，继续等会让 G1 门禁（12-25）失去缓冲；几何近似不违反"宁缺勿假"，只要状态标注正确 | M1 执行，L0 复验 | L0 |
| D027 | 2026-12-18 | 证据入库规则 | 门禁引用的文档/数据必须在仓库内（PR 或 main），微信/本地文件不算证据；文档内引用的相对路径必须在同一 commit 中存在，L0 用 `git cat-file -e <rev>:<path>` 抽查；无法公开的原件须写"存档位置 + SHA-256 + 获取日期"。M1 的两份 12-14 核查文档与 `data/raw/C2/` 证据须在 12-19 12:00 前入库 | 证据在聊天记录里等于没有；死链会在答辩和门禁复核时直接暴露 | M1/M2/M3 遵守 | L0 |
| D028 | 2026-12-19 | 最后补图节点 | 证据类工作视为已足够，此后只认图。① 12-20 18:00 前 M1 须提交"七类节点齐 + 四门连通 + 至少 1 条受控边"的室内骨架（可全 UNVERIFIED、可用 OSM 轮廓+三标高近似）；② 再次错过则第 4 项按门禁规则判 FAIL，24h 内触发范围裁剪评审（D007 顺序）；③ 裁剪救不了第 4 项，若 12-20 仍无图，唯一替代是项目负责人决定把 G1 门禁顺延（顺延时间、不降标准）并同步调整 G2 开工 | 关键路径已被图卡住 6 天；再等会连 config 冻结都来不及 | M1 执行，L0 裁定 | L0 |
| D029 | 2026-12-19 | D026 验收包五项确认（A1–A5） | 经项目负责人授权：**A1** 接受室内降级近似为 G1 基线；**A2** `G_INNER_1` 南偏西 219°、`G_INNER_2` 南偏东 140° 按假定入库，须在 C1/C2 与数据基线说明写明"左右对应待现场确认"；**A3** 16 区受控边全部 5.1 m 作为 E1/E2 情景前提，C3 与门禁附注写"逐边适用性待核"；**A4** 门禁口径：#6 判 PASS（64 格均有推导链）、#1/#2 判 CONDITIONAL（共 2 项），#8 与 #11 必须在门禁前关闭否则按 FAIL；**A5** 先传 draft、再见证 config 冻结、再用冻结 config 重建 graph/矩阵、重跑 S0–S3；`data/processed/graph.json` 入库 | 项目负责人授权 L0 确认 | M1 执行，L0 复验 | L0 |
| D030 | 2026-12-20 | 1#/2# 方位角口径（补充回执） | 采用选项 1：**以已验收包坐标与哈希为准**，不调整坐标、不重建路网、不重跑矩阵与 S0–S3。回执中的 219°/140° 作废；统一采用包内由来：南向长轴为 0、朝东为正，`G_INNER_1 = −41°`、`G_INNER_2 = +42°`（北向表示 221.34°/138.34°，原点 [114.1284901,30.63905575]）。左右对应（1# 南偏西、2# 南偏东）不变；"左右对应为假定、G2 前现场核实"保留 | 方位关系才是受控项，精确度数与 ±15 m 位置敏感性相比不构成返工理由；改坐标需改哈希并重走验收，收益为零 | M1 按此入库与说明 | L0 |
| D031 | 2026-12-21 | 门禁 #8 试运行口径 | 用**合成迷你图** `tests/fixtures/mini_graph.json`（E1、seed 1、duration 600、`--config config/config.yaml`）做冻结绑定试运行，**不用 D026 场馆图**。理由：G1 stub 的 `load_graph` 只接受 `synthetic=true`，场馆图属 G2 真实内核；门禁 #8 要的是 config 哈希被 run 引用，不是 A 段结论。记录须 `data_status=synthetic`、`strategy=default`，只作冻结绑定、不进 E1/E2 对比 | 不改 synthetic 守卫、不把场馆图标成 synthetic（RL-1） | L0 执行、M1 在场 | L0 |
| D032 | 2026-12-21 | D026 JSON 的字节与行尾 | `data/processed/{nodes,edges,graph}.json` 以验收包原始 CRLF 字节保存，`.gitattributes` 为这三条路径加 `-text`，使见证哈希（`58d33a33…`、`2293dcd7…`、`3a82e192…`）不变；**禁止在冻结重建前对这些文件执行 `git add --renormalize` 或 eol 转换**。冻结后重建的 `graph.json` 以新字节登记新哈希 | 门禁哈希证据绑定原始字节；CRLF 规范化会静默改哈希、断证据链 | M1/M2/M3/L0 遵守 | L0 |
| D033 | 2026-12-21 | config 冻结 | **G1 config 冻结生效**：`config/config.yaml`（commit `44e5df8`，`freeze_status=FROZEN`）SHA-256 = `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3`；`config/config.sha256` 与之一致；试运行 `run_id = synthetic_E1_s1_t600_982ada971272` 绑定该哈希。此后 config 任何字节变化 → 图/矩阵/run 全部作废。冻结后必须：用冻结 config 重建 `data/processed/graph.json`、重出 64 格、重跑 S0–S3 并登记新哈希 | 门禁 #8 与 RL-3 要求哈希、config.sha256、run_id、冻结说明四方一致；冻结前旧图为 DRAFT 指纹 `d5b761c4…`，不能再加载 | M1 重建、L0 复验 | L0 |
| D034 | 2026-12-21 | 分配契约 v1.0 冻结 | **IC-ASSIGN-01 由 v1.0-rc4 升为 v1.0 冻结**：M3（12-13）、M1（12-20）、M2（12-21）均已签署，L0 2026-12-21 批准并登记；`docs/assign_contract.md` §9 L0 行已签、`docs/INTERFACE_CONTRACTS.md` §1/§5 状态更新。此后字段名/单位/空值语义变更须走 §7 变更流程 | 门禁 #11 要求 M1/M2 双向签署；冻结前不得作为定稿对外引用 | M1/M2/M3 遵守 | L0 |
| D035 | 2026-12-21 | G1 门禁结论 | 判 **CONDITIONAL PASS**：10 项 PASS（#3–#12）+ 2 项 CONDITIONAL（#1/#2），红线 0；NCR-G1-01/02 48h 补齐（至 2026-12-23 20:40），补齐方式为票务原件或经 L0 认可的降级移交说明（转 G2 遗留 L-01/L-02）；G2 可先行开工；归档在 48h 补齐与 M1/M2/M3 会签后进行（生成 `frozen/G1/SHA256SUMS.txt` 并把 `GATE_STATUS.md` 改写为 FROZEN） | 按 G1 规则"≤2 项非阻塞缺陷 → CONDITIONAL PASS"；#1/#2 为票务证据缺口、不改变已冻结基线字节，故不阻塞 G2 开工 | M1 补齐、全体会签、L0 归档 | L0 |
| D036 | 2026-12-22 | G1 门禁闭环与归档 | **接受 M1 降级移交说明**：NCR-G1-01/02 关闭，两项以 UNVERIFIED 转 G2 遗留 L-01/L-02（需票务原件后复验）；M1/M2/M3 会签完成，门禁单升 **G1-GATE-v1.2**；`frozen/G1/` 归档 FROZEN（151 文件；清单 SHA-256 `0f07e671…`）。门禁结论维持 **CONDITIONAL PASS**。此后 G1 基线只读，任何改动走变更流程 | 补齐渠道为票务原件或经 L0 认可的降级移交说明；M1 已按后者提交、数字经 L0 复核一致，故关闭 NCR；归档条件（判定 + 会签）已满足 | 全体遵守只读基线；G2 接手 L-01/L-02 与 G2-01～06 | L0 |
| D037 | 2026-12-22 | G2 W1 启动接管口径 | **G1 已结项**（CONDITIONAL PASS，`frozen/G1/` 151 文件）；G2 启动自检：清单 151/151（仓库根与归档副本）、config `c6eeff37…` 未变；**无阻塞 W1 的遗留项**；M2 真内核接入是 G2 门禁项 2–9 的硬前置（R26）；不因 W1 开 NCR；W1 完成信号中管理件已落盘、三名成员确认待回收（0/3，L0 不代签） | 启动自检三条逐条执行；冻结基线只读；任务包按依赖无日程 | G2 全体 | L0 |
| D038 | 2026-12-22 | G2 W2 契约冻结前置 | IC-GRAPH-01、IC-RESULTS-01 **不满足 §6 冻结条件，不冻结、不升 v1.0、不代签**；M1/M2/M3 按 `docs/INTERFACE_CONTRACTS_G2.md` §2 补齐后由 L0 逐项打勾；IC-ASSIGN-01 已冻结 v1.0，但 `docs/assign_contract.md` 页首仍写 v1.0-rc4、§6 有“L0 批准并登记（待）”未勾选项，交 M3 同步元数据（非阻塞，不改字段/单位/空值语义） | 冻结需要起草方本人签署 + 消费方书面确认 + 正文变更条款 + 真实样例；L0 不能代签；元数据滞后不改变已冻结效力 | M1/M2/M3 按前置清单执行；G2 门禁 #10 | L0 |
| D039 | 2026-12-22 | G2 门禁建档与 W5 启动条件 | G2 门禁单建立为 **G2-GATE-v0.1（建档稿，未评审）**；W5 须在 W1–W4 完成、成员交付与 12 项证据齐备后开展；**不得以建档稿宣布 PASS/CONDITIONAL PASS/FAIL**；`frozen/G2/` 仅在门禁签发、签字与清单校验完成后创建 | 防止在成员交付缺失时提前判定或伪造通过；建档只提供启动时点事实 | G2 全体 | L0 |
| D040 | 2026-12-22 | G1 归档补全与冻结契约快照更正 | 恢复 `docs/INTERFACE_CONTRACTS.md` 为 G1 冻结字面（SHA `f3318235…`；该文件在 151 清单内）；以原字节强补 `frozen/G1` 四份 M2 `.log`（`demo_run.log`、`pytest_run.log`、`FR-001/evidence/D026.log`、`FR-001/evidence/FR001.log`）；`SHA256SUMS.txt` 与 config 未改；G2 契约登记移入 `docs/INTERFACE_CONTRACTS_G2.md`；门禁 #1 口径为工作树与归档均 151/151、无例外 | W1 误改冻结文件必须恢复；`.gitignore` 导致日志漏归档是 G1 缺陷，补件不改任何字节；避免以“例外”长期绕开门禁 #1；G1 快照与 G2 续册分离 | L0 更正，M1 rebase；G2 全体 | L0 |
| D041 | 2026-12-22 | M1 PR #14 阶段性预审 | PR #14（`9036d7a`，基于 `a4f117b`）材料审阅 **有条件通过**；CR-G2-DATA-01～14 批准为旁路复核件（不切换默认、不关闭 G2-01～05/L-01/L-02/L-17、保持 UNVERIFIED）；CR-15 受理为 IC-GRAPH-01 v1.0 送审稿（不冻结）；M1-REV-01～05 返工；M2/M3 消费方评审待回复；M2 真内核接入仍为联调硬前置；L0 现场复跑待 M1 rebase 后 | 阶段材料可受理但不满足门禁/冻结条件；不因阶段交付降低验证标准 | M1/M2/M3；G2 门禁 #10/#11 | L0 |
| D042 | 2026-12-23 | M1 PR #14 `edebf04` 现场复验与合并申请 | PR #14 最新提交 `edebf04` L0 现场复验通过（`g2_m1.py` exit 0；工作树/归档 151/151；work/archive exceptions 均为 `[]`）；M1 已签 IC-GRAPH-01 v1.0；阶段材料**可申请合并**（PR 保持 Draft，由 M1/项目组操作）；契约仍待 M2/M3 书面确认后由 L0 批准登记冻结；G2-01～05、L-01/L-02、L-17 仍开放；M2_loader 仍拒绝真实图，预检二仍不触发 | 复验以现场命令和留档为准；阶段材料合并不等于门禁通过；契约冻结与消费者确认分离；避免把阶段交付当最终成果 | M1/M2/M3；G2 门禁 #10/#11 | L0 |
| D043 | 2026-12-23 | M2 PR #16：预检一通过 + M2 消费方确认 | PR #16（`d5ba878`）提交 W1–W3 四项机制与边界单测，L0 现场预检一 **通过**（36/36、全量 159 passed、`review_graph.py` exit 0，G1 151/151）；M2 对 IC-GRAPH-01 v1.0 出具“可按此开工”（绑定 `edebf04` 同一对摘要），L0 核对有效并登记；M2 任务包确认（成员确认 2/3）；**IC-GRAPH-01 仍不冻结（待 M3）**；M2 提请 IC-RESULTS-01 v1.0 对齐 80 m 上限 | 预检一按 M2 四项单测触发阈值开检；消费方确认必须绑定同一对摘要；M2 确认不等于 M3，冻结待两位确认后由 L0 批准；W1–W3 通过不等于 Q1–Q7/门禁通过 | M1/M2/M3；G2 门禁 #3/#6/#10 | L0 |
| D044 | 2026-12-24 | 合并 M1 PR #14 | M1 PR #14 已 Ready 且 head 仍为 L0 现场复验通过的 `edebf04`，M2 已确认 IC-GRAPH-01 v1.0；L0 执行本地 merge，合并提交 `74c1077`。M1 的 G2 阶段数据复核包（19 文件）入 main；合并后 `g2_m1.py` exit 0，工作树/归档 151/151，exceptions 均为 `[]`，受保护路径无差异；IC-GRAPH-01 不因合并冻结（待 M3），G2 门禁未评审，G2-01～05/L-01/L-02/L-17 仍开放 | 阶段材料合并不等于门禁/冻结；合并后复查验基线未变；成员产物按 PR 合并，不代写；数据说明旧句为非阻塞文档更新 | M1 已合并；M2/M3 继续契约与联调；L0 登记 | L0 |
| D045 | 2026-12-24 | 合并 M2 PR #16 | GitHub merge commit `859773ad047621b8dc1d5b36fbee3614b5119dfd` 合并 M2 的 W1–W3 四项机制代码、36 项边界测试、`review_graph.py` 与 `IC-GRAPH-01_M2.md` 消费方确认。合并后 L0 现场 36/36、全量 159 passed、`review_graph.py` exit 0、`g2_m1.py` exit 0；工作树/归档 151/151，exceptions 均为 `[]`；受保护路径无差异。IC-GRAPH-01 仍不冻结（待 M3），G2 门禁未评审，G2-01～05/L-01/L-02/L-17 仍开放；W4–W7 等仍待 | 合并后必须现场复跑并保持冻结基线；M2 确认文件入 main 不等于契约冻结；下一阶段是 W4/W5 与 M3 回签 | M2 已合并；M3 继续评审；L0 登记 | L0 |
| D046 | 2026-12-28 | M3 PR #15 预审打回 | M3 PR #15 已 rebase 且 M3 回签有效，但 PR 仍改 4 个 G1 冻结清单文件，现场 `g2_m1.py` exit 1；L0 开 NCR-G2-01 打回。G1 基线在主分支仍 151/151。PR #17 暂缓合并、IC-GRAPH-01 暂不冻结；待 M3 恢复 4 文件、G2 增量放新文件、重新 rebase 并复验后再处理 | 门禁 #1/红线 5 不允许直接改冻结基线；此前 L0 的 assign 契约元数据同步要求与清单冲突，现改为 G2 续册登记；阶段材料未过基线校验不得合并；M3 不得代 L0 决定豁免 | M3 修正；M1 等 PR #15；L0 复验 | L0 已开 NCR；M3 整改 |
| D047 | 2026-12-28 | M2 PR #18 Draft 预审、入口裁定与 Q 失败裁定 | PR #18 保持 Draft；L0 现场 169 passed，`g2_m1.py` exit 1（`scripts/qa_group.py`、`scripts/run_sim.py`），开 NCR-G2-02；独立重跑 E6/E10 复现 E6 Q2/Q5/Q6、E10 Q2/Q5 失败。裁定：不降阈值；Q6 按 30 s 窗口，恰逢边界的强制改道计入，非边界应急仅诊断；同意新增独立 G2 入口版本，不同意原地改 G1 入口，原 G1 入口独立复验；M1 核 9 个唯一出边区/跨层封边，M3 复核备用/默认路径；IC-RESULTS-01 仅送审稿，M2 待签、M3 待确认、L0 未批准 | 阶段草稿不得降低门禁基线或 Q 标准；S2/S3 失败是 Blocking finding，不能把未达标写 0 或移出分母；G1 冻结入口不能被原地重构；IC-RESULTS-01 的 80 m/19 键/空值语义可作为评审输入，但签署链未完整前不批准 | M2 恢复入口并提交独立 G2 版本；M1/M3 复核 9 区与备用路径；L0 复验 | L0 已审，PR #18 仍 Draft |
| D048 | 2026-12-29 | M1 E6/E10 封边复核与 F2/F5/F6 供数降级 | M1 分支 `fae9160` 经 L0 独立复验后 FF 合入 main：E6/E10 封边集合与 PR #18 日志逐项一致；E6 2050、E10 3700 留网；9 区唯一出边；E6 Z05/Z09 70 s 失门路径、75 s 封闭；E10 60 s 仅 Z03；跨层封边/备用通道物理证据仍 UNVERIFIED。F2/F5/F6 接受书面降级，正式表仍缺、R2/R5/R6 未关闭；G2-01/02/05 排期待日期。Q2/Q5/Q6 失败与 R35 保留；PR #17 暂缓；契约未冻结；NCR-G2-01/02 OPEN | 数据/日志复核完成不等于物理结论关闭；不能据此改 Q 阈值或将派生值升级为正式；现场取证/变更需留证并重跑；M1 补正式供数或书面降级风险 | M1 现场取证/供数；M2/M3 按获批数据复算；L0 复核 | L0 已接受 M1 复核并合并证据 |
| D049 | 2026-12-29 | M2 PR #18 入口整改复验与 NCR-G2-02 关闭 | PR #18 head `93162f6`：`g2_m1.py` exit 0、工作树/归档 151/151、244 passed；G1 原入口迷你图 5/0/2、G2 新入口 E1 7/7；新入口脚本摘要与 README 一致。NCR-G2-02 关闭；M2 已签 IC-RESULTS-01 v1.0（三摘要核对一致），M3 待确认、L0 未批准；PR #18 仍 Draft、不合并。Q2/Q5/Q6 失败保留；E6 Q6 60 s 4000/10000、240 s 2035/7950；NCR-G2-01/PR #15 仍 OPEN | 入口整改关闭只覆盖冻结入口问题，不等于 PR 合并或门禁通过；Q 失败是 Blocking；IC-RESULTS-01 签署链未完整前不批准；PR #18 后续 Ready 前须 rebase 到当前 main | M2 继续 Draft 并待 M3；M3 确认 IC-RESULTS-01/回读 B3；L0 复验 | L0 已关闭 NCR-G2-02；PR #18 仍 Draft |
| D050 | 2026-12-29 | 范围降级：取消全部现场实测 | 用户确认本轮不再做现场核验。L0 取消 M1 的全部现场排期（含 G2-01/02/05、九区备用通道、北侧跨层、F2/F5/F6 现场取证）；G2-01/02/05、L-01/L-02、L-17 维持 `UNVERIFIED`/未关闭；现有桌面/模拟派生证据仅作模拟证据，不称现场实测；预检二不触发；Q 阈值、Q 失败记录、R35、NCR-G2-01、PR #17、PR #18 Draft 与契约未冻结均不变 | 只降范围、不降标准；不得伪造日期/人员/许可/照片/场馆签认；G2 门禁 #11 的未核项由 W5 判定，不预判 PASS；此决策不自动关闭数据项或通过门禁 | M1 取消现场计划；M2/M3 继续代码/契约；L0 记录范围降级 | L0 已决定；M1 需按未执行更新排期表 |
| D051 | 2026-12-29 | M3 PR #19 复核合并与 IC-RESULTS-01 签认登记 | PR #19（head `2e3952e`）经 L0 独立复验后 FF 合入 main：`g2_m1.py` exit 0（151/151）、`pytest` 159 passed、B3 独立回读 PASS（单轮 240×335，T95/T100/assign_hash 一致）、E6/E10 BFS 与 M3 报告一致；M3 已确认 IC-RESULTS-01 三摘要，M2 已签；L0 未批准、未冻结；契约正文在 PR #18。NCR-G2-01/PR #15 仍 OPEN；PR #17 暂缓、PR #18 Draft、Q 失败与现场取消不变 | M3 评审交付可合并，不代表 PR #18 放行或 IC-RESULTS 冻结；B3 是单轮验证非 MSA；契约正文进 main 后 L0 才按 §6 批准冻结；B3 证据 zip_label 旧标签非结论问题 | M3 修 PR #15 NCR；M2/M3 继续；L0 待契约正文 | L0 已合并 PR #19，未批准冻结 |
| D052 | 2026-12-29 | 合并 PR #18 与冻结 IC-RESULTS-01 v1.0 | PR #18 本地合并（merge `216c74e`），M2 W4–W7/契约正文进入 main；合并后 `g2_m1.py` exit 0、151/151、244 passed、`review_graph.py` exit 0。M2/M3 已签/确认，L0 §6 检查满足，于 2026-12-29 23:49 冻结 IC-RESULTS-01 v1.0（正文 `b76a24fa…`、schema `ff1283d4…`、metrics `267d3f8d…`、kernel `41b07a3c…`）。PR #18 GitHub 仍 Draft/open（本地合并）；Q2/Q5/Q6 失败与现场取消不变 | 合并与契约冻结不等于 G2 门禁通过或 Q 通过；L0 不改M2/M3已签字节；IC-GRAPH-01/NCR-G2-01、PR #17 仍待；B3 单轮、非 MSA | M2 推送/PR状态；M3 修 PR #15；L0 继续门禁 | L0 已合并并冻结 IC-RESULTS |
| D053 | 2026-12-30 | M2 PR #21 Draft 增量复核 | PR #21（head `4bf4eb7`）经 L0 现场复验：151/151、335 passed、`review_graph.py` exit 0；未改 G1 冻结/G1 入口/IC-RESULTS-01 冻结正文及三附件；新增输入校验/指标/事故日志测试与 R4/R6 证据接受为增量阶段材料。PR #21 仍 Draft，不合并；R6 引用 PR #15 `848f5db` 尚未处理；Q2/Q5/Q6 失败、现场取消、IC-GRAPH/NCR 与冻结状态不变 | 增量测试通过不等于 G2 门禁通过；PR #21 不申请合并；R6 依赖未入库 PR #15；不得修改已冻结 IC-RESULTS-01 字节；B3 单轮非 MSA | M2 待 PR #15 后按最终基线复核；M3 处理 PR #15；L0 继续门禁 | L0 已复核；PR #21 仍 Draft |
| D054 | 2026-12-30 | M3 PR #20 B3 标签修正合并 | PR #20（head `c6aafe6`）只改 B3 证据 `zip_label` 与脚本默认 `--source-label` 为 `93162f6`；L0 核对 diff、`zip_sha256`/`m2_commit`/B3 单轮结论未变，G1 151/151，合并 `6713c57`。B3 标签一致性问题关闭；不代表 MSA 收敛或 G2 门禁通过 | 仅标签修订，不改结果；B3 单轮非 MSA；IC-RESULTS 已冻结；NCR-G2-01/PR #15、PR #21 Draft、Q 失败与现场取消不变 | M3 继续 PR #15；M2 按 PR #15 最终基线复核；L0 继续门禁 | L0 已合并 PR #20 |
| D055 | 2026-12-31 | PR #15 NCR-G2-01 修复合并与关闭 | PR #15 最终 head `cecaf51` 恢复 4 个 G1 冻结文件并迁移 G2 增量；L0 复验 G1 151/151、244 passed；merge `ac6fb05`；NCR-G2-01 于 2026-12-31 00:48 关闭 | 关闭仅覆盖 G1 文件恢复；不关闭 Q2/Q5/Q6、M3 W3、F5/F6 或现场取消限制 | M1/M2/M3 继续 W3/数据缺口；L0 继续门禁 | L0 已关闭 NCR |
| D056 | 2026-12-31 | PR #17 合并与 M1 文档快照 | PR #17 docs-only 合并（merge `85c6d67`）；其 M3 输入核对绑定 PR #15 `2083cc1`，最终 PR #15 输入 SHA 为 `34196b23…`；数据说明中 IC-GRAPH 未冻结状态已被冻结时点取代 | 契约/字典摘要未变，不阻断 IC-GRAPH 冻结；M1 补记最终 head 的输入核对与冻结状态（R37） | M1 补记；L0 记录 | L0 已合并；M1 待补记 |
| D057 | 2026-12-31 | IC-GRAPH-01 v1.0 冻结 | IC-GRAPH-01 v1.0 经 M1 签、M2/M3 确认、L0 批准，于 2026-12-31 00:48 冻结；契约 `6de28d15…`、字典 `8962eec5…`；M3 F5/R6 范围注记保留 | 冻结不等于 Q 失败关闭、数据已核或现场已测；F5/R5、F6/R6 仍属 IC-ASSIGN-01 未关闭数据项；G2 门禁未评审 | 全体；W5 仍需 Q/数据缺口处理 | L0 已冻结 |
| D058 | 2026-12-31 | M2 PR #21 R7 Draft 增量复核 | PR #21 R7.1–R7.4（head `0ece2db`，Draft）经 L0 复核：151/151、410 passed；未改 G1/sim/proto/契约/config/data；B3 单轮交接/兼容性/成本对照接受为阶段材料。PR #21 保持 Draft、不合并；其复验基于 `a7a1031` + PR #15 `848f5db`，未在当前 main 重跑；M3 实际再求解与 M2 回放仍缺，门禁 #9 未满足 | 单轮联调不等于 MSA/门禁；R7.2 夹具不是候选方案；PR #21 未申请 Ready；当前 main 已冻结 IC-GRAPH，后续需 rebase/重跑 | M2 按当前 main 重跑后申请；M3 提供再求解证据；L0 继续门禁 | L0 已复核；PR #21 仍 Draft |
| D059 | 2026-12-31 | M1 PR #22 R37 草案复核 | PR #22（head `e9fc6c6`，Draft）仅改 `G2数据说明.md` 并新增 R37 最终核对；L0 复核 G1 151/151；最终输入 hash `34196b23…` 与 `3759647`/`cecaf51`/`ac6fb05`/`d4ee143` 一致；六源摘要与 F5/F6 行数/标记符合；未改契约/字典。PR #22 保持 Draft、不合并；合并后关闭 R37 | R37 文档补记不等于门禁关闭；F5/R5、F6/R6 正式供数仍开放；Q 失败/现场取消不变 | M1 Ready 后 L0 合并；R37 关闭 | L0 已复核；待合并 |
| D060 | 2027-01-02 | PR #22 合并与 R37 关闭 | PR #22 合并（`4c62067`）；R37 关闭；G1 151/151；未改契约/字典 | 文档补记不关闭 Q/数据缺口；W5 仍未启动 | M1 后续；L0 继续门禁 | L0 已合并；R37 关闭 |
| D061 | 2027-01-02 | M3 PR #23 B3 再求解合并 | PR #23（`34c99c9`）合并（`e6720d9`）；M3 使用首轮 B3 阻抗再求解；候选 check_assign PASS、assign_hash `0e07ac54…`、单轮 `iterations=1/converged=false`；G1 151/151、244 passed | 只完成 M3 侧；M2 独立回放/交接单第三节日仍缺，门禁 #9 未满足；T95=3480 s 晚于首轮 3300 s，不宣称改善；不得称 MSA 收敛或现场数据 | M2 独立回放；L0 再核 #9；M3 继续 W3 | L0 已合并；#9 待 M2 |

---

## 5. 站会与汇报机制

**每日站会四行（书面，09:30 前提交给 L0）**

```
昨日完成：<产物路径 + 验证命令/数字，不写"推进中">
今日计划：<今天要闭合的任务包/完成信号>
当前阻碍：<具体卡点；无则写"无">
需要谁配合：<人名 + 需要的事 + 期望时点；无则写"无">
```

**任务包完成汇报五要素**（缺一不验收）：产物路径 / 验证命令与输出 / 关键数字 / 未解决项 / 需要谁配合。

**升级规则**：同一阻碍连续 2 个站会未消除 → L0 当天介入；关键路径延误 > 1 个工作日 → 触发范围裁剪评估。

---

## 6. 变更与范围裁剪

1. 任何对已公示排期、已冻结契约、已冻结 config 的变更，走"提出 → 影响评估 → L0 批准 → 升版本 → 通知下游"。
2. 范围裁剪只按 D007 顺序，且必须在台账"决策表"与"进度表"各留一条记录，写明：砍了什么、为什么、影响哪个结论/实验组。
3. 禁止以"先把数凑出来"为由降低证据标准；禁止静默修改人数、宽度、比流量等冻结参数。

---

## 7. G1 结项区（已结项）

> 结项条件：门禁 PASS（或 CONDITIONAL PASS 且 48h 内补齐复验）。G1 于 2026-12-22 正式结项：**CONDITIONAL PASS**，NCR-G1-01/02 按降级移交关闭，三方会签完成，`frozen/G1/` 已归档 FROZEN。

| 项 | 结项内容 |
|---|---|
| 门禁结论 | **CONDITIONAL PASS**（10 PASS + 2 CONDITIONAL；0 FAIL；红线 0） |
| 签发日期 | 2026-12-21（正式评审）；2026-12-22 完成 NCR 关闭、会签与归档（G1-GATE-v1.2） |
| 12 项通过/条件/失败计数 | PASS 10 / CONDITIONAL PASS 2（#1、#2） / FAIL 0 |
| NCR 数量与关闭情况 | 12 条（NCR-G1-01～12）全部关闭；NCR-G1-01/02 按降级移交关闭（转 G2 L-01/L-02） |
| `frozen/G1/` 哈希清单 | 151 文件；`SHA256SUMS.txt` 151 行校验 0 错；清单 SHA-256 `0f07e671d49cc73e49f9310389630b23037a7c379d62a0083ed1ee853a1e6bef` |
| 进入 G2 的遗留项 | L-01/L-02、L-17、G2-01～G2-05（见 G1 门禁单 §7）；G2-06 规则全程有效 |
| 范围裁剪记录 | 无 |
| 预审快照（历史） | 2026-12-13 预审 FAIL / 打回（证据缺失 12 项），不构成处分；已由正式评审覆盖 |

---

## 8. G2 阶段区（进行中）

**目标**：把 G1 冻结基线接入真实仿真内核，跑通 S0–S3，产出可复算基线运行记录；补齐 Q4/Q6；推 G2-01～05、L-01/L-02；冻结 IC-GRAPH-01、IC-RESULTS-01。不做 A 段 12 组正式实验（G3）与 B 段实验（G4）。

**门禁**：12 项见 `deliverables/G2/G2_门禁验收单.md`；当前为 G2-GATE-v0.1 建档（未评审）。红线一票 FAIL：伪造/静默填数；改人数总量；config 无哈希或与 run 不匹配；A 段 strategy 非 default；改冻结数据不走变更单。

**2026-12-22 W1 启动自检结果**：
1. 哈希：`frozen/G1` 清单 151/151（仓库根与归档副本均 0 错）；config `c6eeff37…` 未变；证据 `deliverables/G2/L0/evidence/G2-00_W1启动自检_哈希与基线_2026-12-22.txt`。
2. 遗留项：L-01/L-02、L-17、G2-01～05 不阻塞 W1；M2 真内核接入是 G2 门禁项 2–9 硬前置（R26）。
3. 台账/分派表：已更新到 G2；任务分派表、预检记录、变更登记表已建；成员确认 0/3。
4. **2026-12-22 20:55 更新**：M1 PR #14 阶段性预审 **有条件通过（材料层面）**；L0 更正 G1 归档/契约快照（见 P-0041/P-0042、D040/D041）；M1 以交付确认任务包（1/3），M2/M3 待确认；预检二仍因实测率 0 未触发；契约未冻结；G2-01～05、L-01/L-02、L-17 仍开放。
5. **2026-12-23 16:15 更新**：M1 `edebf04` L0 现场复验通过（脚本 exit 0，工作树/归档 151/151，exceptions 均为空）；M1 已签 IC-GRAPH-01 v1.0；M2/M3 消费方评审请求待回复；**阶段材料可申请合并**；契约未冻结；M2_loader 仍 stub；预检二仍不触发。
6. **2026-12-23 21:10 更新**：M2 PR #16 / `d5ba878` 预检一 L0 现场 **通过**（36/36、全量 159 passed、`review_graph.py` exit 0，G1 151/151）；M2 已确认 IC-GRAPH-01 v1.0“可按此开工”；成员确认 2/3（M3 待确认）；IC-GRAPH-01 仍不冻结；W4–W7、Q1–Q7、性能、M3 阻抗闭环仍待。
7. **2026-12-24 15:02 更新**：L0 合并 PR #14（合并提交 `74c1077`，head `edebf04`）；合并后主分支 `g2_m1.py` exit 0，工作树/归档 151/151，exceptions 均为 `[]`；M1 阶段数据复核包入 main；IC-GRAPH-01 仍不冻结（待 M3），G2 门禁未评审，G2-01～05/L-01/L-02/L-17 仍开放。
8. **2026-12-24 15:13 更新**：PR #16 已合并（merge commit `859773a`）；合并后 L0 现场 36/36、全量 159 passed、`review_graph.py` exit 0、`g2_m1.py` exit 0；工作树/归档 151/151，exceptions 均为 `[]`；M2 W1–W3 代码与消费方确认入 main；IC-GRAPH-01 仍未冻结、G2 门禁未评审、G2-01～05/L-01/L-02/L-17 仍开放。
9. **2026-12-28 21:48 更新**：PR #15 已 rebase 但预审发现修改 4 个 G1 冻结清单文件，`g2_m1.py` exit 1；开 NCR-G2-01 打回；PR #17 暂缓；IC-GRAPH-01 仍不冻结。M3 回签内容有效，但待 PR #15 修正合并后再登记冻结。
10. **2026-12-28 21:58 更新**：PR #18 保持 Draft；L0 现场 169 passed、`g2_m1.py` exit 1（2 个 G1 入口脚本），开 NCR-G2-02；E6/E10 Q 失败独立复现；不降阈值、Q6 边界强制改道计入；同意独立 G2 入口、不允许原地改 G1 入口；IC-RESULTS-01 仅送审稿（M2 待签、M3 待确认）；PR #18 不合并。
11. **2026-12-29 13:36 更新**：M1 分支 `fae9160` 已 FF 合入 main；L0 独立复验 `g2_m1.py` exit 0、`review_e6_e10_supply.py` exit 0；E6/E10 封边集合与 PR #18 日志一致；E6 2050、E10 3700 留网；E6 Z05/Z09 70 s 失门路径、75 s 封唯一边；E10 60 s 仅 Z03；跨层封边/备用通道物理证据待现场；F2/F5/F6 接受书面降级、正式供数未关闭；Q 失败与 NCR-G2-01/02 保留；PR #17 暂缓；契约未冻结。
12. **2026-12-29 13:48 更新**：PR #18 新 head `93162f6`；L0 现场 `g2_m1.py` exit 0（151/151）、244 passed、G1 原入口 5/0/2、G2 新入口 E1 7/7；NCR-G2-02 关闭；M2 已签 IC-RESULTS-01 v1.0（三摘要核对），M3 待确认；PR #18 仍 Draft、不合并；Q2/Q5/Q6 失败与 NCR-G2-01 保留；契约未冻结。
13. **2026-12-29 22:15 更新**：用户确认取消全部现场实测。L0 按范围降级记录：M1 的 G2-01/02/05、九区/跨层、F2/F5/F6 现场排期不确认、不填日期人员许可、不勾完成；G2-01/02/05、L-01/L-02、L-17 维持 UNVERIFIED/未关闭；桌面/模拟证据不称现场实测；预检二不触发；Q 失败、NCR-G2-01/PR #15、PR #17、PR #18 Draft、契约未冻结不变。
14. **2026-12-29 23:39 更新**：M3 PR #19 已合并；L0 独立复验 `g2_m1.py` exit 0（151/151）、`pytest` 159 passed、B3 独立回读 PASS（单轮）、E6/E10 BFS 一致；M3 已确认 IC-RESULTS-01 三摘要，M2 已签；L0 未批准/未冻结，契约正文仍在 PR #18；NCR-G2-01/PR #15 仍 OPEN；PR #17、PR #18 Draft、Q 失败与现场取消不变。
15. **2026-12-29 23:49 更新**：PR #18 本地合并入 main（merge `216c74e`）；合并后 `g2_m1.py` exit 0、G1 151/151、244 passed、`review_graph.py` exit 0；IC-RESULTS-01 v1.0 由 L0 批准冻结（正文 `b76a24fa…`、三附件摘要已核）。PR #18 GitHub 仍 Draft/open；IC-GRAPH-01/NCR-G2-01、PR #17、Q 失败与现场取消不变。
16. **2026-12-30 17:45 更新**：M2 PR #21（head `4bf4eb7`，Draft）增量复核通过：`g2_m1.py` exit 0（151/151）、335 passed、`review_graph.py` exit 0；未改 G1/已冻结 IC-RESULTS 字节（摘要一致）；接受阶段增量，PR #21 保持 Draft、不合并；其 R6 引用 PR #15 `848f5db`（未处理）；Q 失败、现场取消与 NCR 状态不变。
17. **2026-12-30 19:29 更新**：M3 PR #20（head `c6aafe6`）B3 标签修正已合并（merge `6713c57`）；G1 151/151，B3 结论不变；标签问题关闭。IC-RESULTS 冻结、PR #21 Draft、PR #15 `848f5db` 待处理、Q 失败与现场取消不变。
18. **2026-12-31 00:48 更新**：PR #15（最终 `cecaf51`）与 PR #17（`7ff6803`）已合并；G1 151/151、244 passed；NCR-G2-01 关闭；IC-GRAPH-01 v1.0 冻结（契约 `6de28d15…`、字典 `8962eec5…`）。三份 G2 契约均 v1.0。PR #17 的 M3 输入核对为 `2083cc1` 历史快照（最终输入 `34196b23…`），M1 待补记（R37）；Q 失败、现场取消与 PR #21 Draft 不变。
19. **2026-12-31 01:08 更新**：PR #21 R7.1–R7.4（head `0ece2db`，Draft）复核通过：G1 151/151、410 passed；R7 增量未改 G1/sim/proto/契约/config/data；已冻结契约摘要不变。接受为阶段材料，PR #21 不合并；未在当前 main 重跑；M3 再求解与 M2 回放仍缺，门禁 #9 未满足。
20. **2026-12-31 16:50 更新**：M1 PR #22（head `e9fc6c6`，Draft）R37 最终输入核对草案复核通过：仅 2 份 M1 文档；G1 151/151；最终输入 `34196b23…` 与 `3759647`/`cecaf51`/`ac6fb05`/`d4ee143` 一致；六源摘要、F4/F5/F6 行数与 UNVERIFIED/DEGRADED 标记一致；未改契约/字典。PR #22 仍 Draft、不合并；合并后关闭 R37。
21. **2027-01-02 20:39 更新**：PR #22（R37）合并（`4c62067`），PR #23（M3 首轮 B3 再求解）合并（`e6720d9`）；G1 151/151、244 passed；R37 关闭；候选 check_assign V1–V15/C1–C4 PASS、assign_hash `0e07ac54…`、单轮 `iterations=1/converged=false`。门禁 #9 仍待 M2 独立回放；Q 失败、现场取消与 W5 未启动不变。

**当前状态（截至 2027-01-02 20:39）**：

| 项 | 状态 |
|---|---|
| W1 | 管理件已落盘；成员确认 2/3（M1 PR #14、M2 PR #16 交付确认）；M3 待确认（L0 不代签） |
| W2 | IC-GRAPH-01 v1.0 已冻结（2026-12-31 00:48；M1/M2/M3/L0 签认齐备；NCR-G2-01 关闭）；IC-RESULTS-01 v1.0 已冻结（2026-12-29 23:49）；IC-ASSIGN-01 v1.0 已冻结；见 `docs/INTERFACE_CONTRACTS_G2.md` §2 |
| W3 | 预检一已触发并 **通过**（L0 现场 36/36、全量 159 passed、`review_graph.py` exit 0）；预检二未触发，且现场实测已取消（M1 实测率 0/64）；见 `deliverables/G2/L0/G2_预检记录.md`、`deliverables/G2/L0/G2_范围降级_取消现场实测_2026-12-29.md` |
| W4 | 默认基线无 config/数据变更；M1 PR #14 v2 已登记为旁路复核件（CR-G2-DATA-01～14），不切换默认 |
| W5 | 未开始（前置未满足）；`frozen/G2/` 未创建 |
| 成员交付 | M1 PR #14 已合并（`74c1077`）；M1 `fae9160` 已合并；M1 PR #17/#22 已合并（`85c6d67`/`4c62067`）；现场实测取消；M2 PR #16 已合并（`859773a`）；M2 PR #18 已本地合并（`216c74e`）；M2 PR #21 Draft 复核通过（未合并）；M3 PR #15/#19/#20/#23 已合并（`ac6fb05`/`e6720d9`）；IC-GRAPH-01、IC-RESULTS-01、IC-ASSIGN-01 已冻结；G2-01～05、L-01/L-02、L-17 仍开放/UNVERIFIED |

**R37 复核证据补充**：`deliverables/G2/L0/G2_M1_PR22_R37草案复核_2026-12-31.md`、`deliverables/G2/L0/evidence/G2-16_M1_PR22_*`。

**剩余缺口摘要（2027-01-02）**：12 项门禁中 8 项证据已到（#1/#2/#3/#5/#7/#8/#10/#12），#9 只差 M2 独立回放，#4 为 Q 硬阻断，#6/#11 受现场取消限制。W5 未启动；M3 任务确认 2/3；M2 PR21 R7 仍 Draft。详见 `deliverables/G2/L0/G2_进度与剩余缺口_2027-01-02.md`。

**证据与文件**：`deliverables/G2/G2_门禁验收单.md`、`deliverables/G2/L0/G2_进度与剩余缺口_2027-01-02.md`、`deliverables/G2/L0/G2_M2_PR21_R7增量复核_2026-12-31.md`、`deliverables/G2/L0/evidence/G2-15_M2_PR21_R7_*`、`deliverables/G2/L0/G2_M3_PR15_PR17_合并与IC-GRAPH冻结_2026-12-31.md`、`deliverables/G2/L0/evidence/G2-13_M3_PR15_*`、`deliverables/G2/L0/evidence/G2-14_M3_PR15_PR17_merge_*`、`deliverables/G2/L0/G2_M3_PR20_B3标签修正_2026-12-30.md`、`deliverables/G2/L0/G2_M2_PR21_增量复核_2026-12-30.md`、`deliverables/G2/L0/evidence/G2-12_M2_PR21_*`、`deliverables/G2/L0/G2_M2_PR18_合并与IC-RESULTS冻结_2026-12-29.md`、`deliverables/G2/L0/evidence/G2-11_M2_PR18_merge_*`、`deliverables/G2/L0/G2_M3_PR19_评审交付复核_2026-12-29.md`、`deliverables/G2/L0/evidence/G2-10_M3_PR19_*`、`deliverables/G2/L0/G2_范围降级_取消现场实测_2026-12-29.md`、`deliverables/G2/L0/G2_M2_PR18_NCR-G2-02复验_2026-12-29.md`、`deliverables/G2/L0/evidence/G2-09_M2_PR18_recheck_*`、`deliverables/G2/L0/G2_M1_E6_E10封边与F2F5F6供数复核_2026-12-29.md`、`deliverables/G2/L0/evidence/G2-08_M1_incident_supply_*`、`deliverables/G2/M1/E6_E10复核与供数结论_2026-12-28.md`、`deliverables/G2/L0/G2_M2_PR18_预审与NCR-G2-02_2026-12-28.md`、`deliverables/G2/L0/evidence/G2-07_M2_PR18_*`、`deliverables/G2/L0/G2_M3_PR15_预审与NCR-G2-01_2026-12-28.md`、`deliverables/G2/L0/evidence/G2-06_M3_PR15_precheck_g1manifest_stderr.txt`、`deliverables/G2/L0/G2_M1_PR14_合并记录_2026-12-24.md`、`deliverables/G2/L0/evidence/G2-04_M1_PR14_merge_postcheck_stdout.txt`、`deliverables/G2/L0/G2_M2_PR16_合并记录_2026-12-24.md`、`deliverables/G2/L0/evidence/G2-05_M2_PR16_*`、`deliverables/G2/L0/G2_M1_PR14_edebf04_现场复验_2026-12-23.md`、`deliverables/G2/L0/evidence/G2-02_M1_PR14_edebf04_g2_m1_stdout.txt`、`deliverables/G2/L0/G2_M2_PR16_评审确认_2026-12-23.md`、`deliverables/G2/L0/G2_预检一_M2_PR16_通过_2026-12-23.md`、`deliverables/G2/L0/evidence/G2-03_M2_PR16_*`、`deliverables/G2/L0/G2_IC-GRAPH-01_v1.0_消费方评审请求_2026-12-23.md`、`deliverables/G2/L0/G2_任务分派表.md`、`deliverables/G2/L0/G2_预检记录.md`、`deliverables/G2/L0/G2_变更登记表.md`、`deliverables/G2/L0/G2_M1_PR14_阶段性预审_2026-12-22.md`、`docs/INTERFACE_CONTRACTS_G2.md` §2/§4。

**环境附注**：L0 现场 `pytest` 受 DSH Windows 沙箱临时目录权限限制（70 passed / 53 errors，多为 tmp_path）；W1 哈希结论不受影响，W5 前须在可写临时目录/非沙箱环境重跑并留证（R29）。

---

*本台账由 L0 维护。任何成员不得直接改写本文件；需要更正时向 L0 提交证据，由 L0 更新并留痕。*
