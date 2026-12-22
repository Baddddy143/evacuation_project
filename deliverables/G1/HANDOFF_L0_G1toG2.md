# HANDOFF · L0 组长 · G1 → G2 阶段交接卡

> 填写人：G1 的 L0 组长。接收人：G2 的 L0。
> 归档位置：`deliverables/G1/HANDOFF_L0_G1toG2.md`（**归档后新增，未纳入 `frozen/G1/SHA256SUMS.txt`**；冻结件以 `frozen/G1/` 清单为准）。

## 0　交换信息

| 项 | 内容 |
|---|---|
| 阶段 | G1 数据基线冻结期 |
| 门禁结论 | **CONDITIONAL PASS**（10 项 PASS + 2 项 CONDITIONAL #1/#2 已按降级移交关闭；红线 0） |
| 门禁单路径 | `deliverables/G1/G1_门禁验收单.md`（G1-GATE-v1.2） |
| 签发日期 | 2026-12-21（2026-12-22 完成 NCR 关闭、三方会签、归档 FROZEN） |
| 台账状态 | `docs/PROJECT_LEDGER.md` 已更新到 G1 结项：**是** |
| 下一阶段 | G2 内核打通期 |

## 1　本阶段一句话结论

底座已冻结：154 节点/335 边、config `c6eeff3752d6`；2 项票务证据按降级移交转 G2，G2 可开工。

## 2　冻结件与哈希（下一阶段只能用这些，不得使用旧版本）

全部冻结件已归档在 **`frozen/G1/`（151 文件）**；逐文件清单 `frozen/G1/SHA256SUMS.txt`，清单 SHA-256 = `0f07e671d49c73e…`（校验：`sha256sum -c frozen/G1/SHA256SUMS.txt`）。

| 冻结件 | 路径 | SHA-256（前 12 位） | 用途 |
|---|---|---|---|
| config | `config/config.yaml`（`config.sha256` 为配对清单） | `c6eeff3752d6` | 全部冻结参数，`freeze_status=FROZEN` |
| graph（节点/边） | `data/processed/nodes.geojson` + `edges.geojson` | `58d33a3328b2` / `2293dcd72ff4` | 仿真输入；154 节点 / 335 边 |
| 导出图（带配置指纹） | `data/processed/graph.json` | `1d23e85cd3c8` | `config_sha256=c6eeff37…`；加载器据此校验 |
| zones | `data/processed/zones.csv` | `845e74da2a58` | 16 需求区，Σ=10,000 |
| sinks | `data/processed/sinks.csv` | `2138323ee673` | 5 类汇点 |
| walktimes | `data/processed/gate_walktimes.csv` | `85469d7d9c58` | 64 格阻抗初值（全 `UNVERIFIED`，`DERIVED`） |
| 契约 | `docs/INTERFACE_CONTRACTS.md` | —（文档不哈希） | IC-ASSIGN-01 **v1.0 冻结**；IC-GRAPH-01、IC-RESULTS-01 仍为草稿 |
| 冻结说明 | `docs/config_freeze_note.md` | —（文档不哈希） | L0/M1 已签；run_id `synthetic_E1_s1_t600_982ada971272` |
| 接口约定 | `results/run_record.schema.json` | `ff1283d47827` | 运行记录 schema（Draft 2020-12） |

## 3　已裁定、下一阶段不得再讨论的口径

| # | 事项 | 裁定 | 理由（一句） | 裁定人 |
|---|---|---|---|---|
| 1 | A 段 strategy | 固定 `default` | 与历史结果可比 | L0 |
| 2 | 待核项未补齐时 | 允许以假定值推进，但必须标 `UNVERIFIED` 并带四件套 | 进度不能被单点数据卡死 | L0 |
| 3 | config 冻结后 | `c6eeff37…` 任何字节变化 → 旧图/旧矩阵/旧 run 全部作废，变更走流程 | 保证所有结果可比 | L0（D033） |
| 4 | G1 室内网络 | 接受 D026 降级近似（方位均分；1F/2F/3F = 6.55/10.75/15.0 m）作为 G1 基线 | 项目负责人已确认降级（回执 A1） | L0（D029 A1） |
| 5 | 1#/2# 方位 | 南向 0°、朝东为正：`G_INNER_1 = −41°`、`G_INNER_2 = +42°`（1# 南偏西、2# 南偏东）；**左右对应为假定，G2 前现场确认** | 论文图 13 与导引只支持"均经南广场" | L0（D030） |
| 6 | 16 区看台通道宽度 | 全部按 5.1 m（32 条受控边）作为 E1/E2 情景前提；改造覆盖范围逐边待核 | D029 A3 已确认该情景前提 | L0 |
| 7 | 观众总量与分区 | 10,000 与 D016（Z02 400、Z03 700；组小计 400/1,800/4,200/3,600）不得再改 | 总人数是红线 RL-2 | L0（D016） |
| 8 | 票务对应 / 真实号牌 | NCR-G1-01/02 已按 M1 降级移交关闭；C1 保持 `UNVERIFIED`，转 G2 遗留 **L-01/L-02** | 拿不到票务原件，只能降级移交 | L0（D036） |
| 9 | 分配契约 | IC-ASSIGN-01 **v1.0 冻结**；字段名/单位/空值语义变更走 §7 | 接口已三签 + L0 批准 | L0（D034） |

## 4　未关闭项与风险 Top3

| # | 内容 | 类型 | 责任人 | 期限 | 关不掉会影响哪个结论 |
|---|---|---|---|---|---|
| 1 | **L-01/L-02** 票务座位图逐项对应、真实原始号牌映射 | 缺陷 | M1 | G2 内（拿到票务原件后） | A 段人口基数/分区归属的"实测"成色；#1/#2 |
| 2 | **G2-02** 64 格步行矩阵由 `DERIVED/UNVERIFIED` 替换为实测 | 欠账 | M1 | G2 内 | A 段步行时间输入；全部 A 段结论 |
| 3 | **G2-01/G2-05** B 类边抽核 ≥30%（134/438）+ 改造宽度逐边抽测（C3） | 欠账 | M1 | G2 内 | E1/E2 宽度差值成色、路网 B 类假定 |
| 4 | 其他：G2-03 S2/S3 事故中心（`G_NORTH`/`Z03`）；G2-04 D026 室内几何与 1#/2#；C1–C6 转 VERIFIED（G2 前至少 C1/C2/C4）；M2 真内核未接入 | 欠账 | M1/M2 | G2 | 详见门禁单 §7 |
| 5 | **风险**：G1 内核只是 stub，`run_sim` 只接受 `synthetic=true` 的图；真实图在 G2 跑不动 | 风险 | M2 | G2 开工即办 | A 段无法启动 |
| 6 | 流程欠账：预检一/二（L0-W3）未单独开立，正式评审已覆盖 | 欠账 | G2 的 L0 | G2 开工 | 流程瑕疵，不影响结果 |

## 5　下一阶段（G2）任务包与门禁预判

- **G2 目标**：把 G1 冻结基线接入真实仿真内核，跑通 S0–S3 与分配器，形成可复算的 A 段结果（补齐 Q4/Q6、64 格实测、B 类边抽核）。
- **任务包清单**：W1 → W5，指向 `deliverables/G2/G2_任务提示词_四人.md`（由 G2 的 L0 依本卡创建，当前尚未落盘）。
- **最高风险的 3 个技术点**（G1 已埋好的对策）：
  1. **真实图接入**：G1 stub 只收 `synthetic=true` 图，G2 必须让真实内核读冻结图与 config。对策：`graph.json` 内已写 `config_sha256`、`load_scenario` S0–S3、`run_record.schema.json`、迷你图回归（123 tests）。
  2. **队列与动态换路仍 `not_implemented`**（Q4/Q6 各自记录，QA 5 pass / 2 n/i）：G1 留有 schema 字段与固定路线基线（E1 T95 115 s、E2 90 s，宽度生效已验证）。
  3. **数据成色**：64 格 `DERIVED`、C1–C6 全 `UNVERIFIED`、B 类边与宽度覆盖为假定。对策：每条都带 `assumed_value` / `sensitivity_range` / `verification_plan` / `evidence_ref`，按核实计划替换即可。
- **G2 门禁最可能挂在**：真实内核接入后的**可复算性与运行记录**（config 指纹、schema、测试）。防：先用冻结 config + 冻结图做最小端到端，schema 与 Q4/Q6 观测一起验，全量 `pytest` 绿后再开 A 段。

## 6　人员与协作状态

| 角色 | 姓名 | 状态 | 本阶段实际产出（路径） | 需要 L0 介入的事 |
|---|---|---|---|---|
| M1 | 古政然 | 正常（收尾阶段集中补图/冻结/重建，有返工） | `data/processed/`、`config/`、`docs/C1-C6_核销表.md`、`deliverables/G1/M1/`（含 D026 验收包、数据基线说明、降级移交说明、冻结后重建复验） | 催票务原件（L-01/L-02）；G2 实测抽核（G2-01/02/05） |
| M2 | 刘鑫 | 正常 | `sim/`（stub 内核）、`tests/`（123 passed）、`results/run_record.schema.json`、`scripts/run_sim.py`、`qa_group.py`、`docs/data_requirements_M1.md`、FR-004 回签 | G2 真实内核、Q4/Q6、schema 升级 |
| M3 | 邓佩 | 正常 | `docs/assign_contract.md`（v1.0 冻结）、`docs/assign_model.md`、`docs/assign_feasibility.md`、`proto/`（LP 原型、coverage、detour_check、sensitivity）、`deliverables/G1/M3/` | G2 分配器接入真实图联调 |

## 7　本阶段被砍掉或降级的范围

| 被砍 / 降级项 | 原定标准 | 实际做法 | 影响的结论 | 何时补 |
|---|---|---|---|---|
| 室内网络几何（D026） | 可配准的首层/相邻层建筑图实测坐标 | OSM 轮廓 + 方位角均分 + 论文标高假定（全 `UNVERIFIED`） | 室内路径、64 格、A 段全部结论的精度 | G2 前用图纸替换（G2-04） |
| 票务对应 / 原始号牌（C1） | 票务座位图逐项对应、真实区号映射 | 156 个 `DRAFT_*` 候选键 + 77 个可辨标签；降级移交 | #1/#2 只能 CONDITIONAL；人口/分区是情景分配 | G2 拿票务原件后（L-01/L-02） |
| 1#/2# 左右对应 | 现场/图纸确认 | −41°/+42°，1# 西 / 2# 东（假定） | S1 与 B 段分流 | G2 前现场确认（G2-04） |
| 看台通道宽度覆盖 | 逐边确认 2024 改造范围 | 16 区全部 5.1 m 作为情景前提 | E1→E2 的 T95 差值可能被放大 | G2 抽测（G2-05） |
| 64 格步行矩阵 | 现场复走实测 | 最短路线 `DERIVED`（`walk_time_s=d/1.34`） | A 段输入成色 | G2 重走（G2-02） |
| B 类边宽度/坡度 | 抽核 ≥30% | 联合假设（`synthetic=false` 但 `UNVERIFIED`） | 路网精度与 T95 | G2 抽核（G2-01） |
| S2/S3 事故中心 | 与活动方确认 | `G_NORTH` / `Z03` 假定（`UNVERIFIED`） | 事故情景结论 | G2 核实（G2-03） |
| 汇点坐标/容量/服务率 | 运营方/现场实测 | 站表与联调值（`UNVERIFIED`） | B 段调度收益 | G2 前核实（C4/C5） |
| 合成内核（sim） | 真实 kernel | G1 stub：只接受 `synthetic=true` 图、Q4/Q6 `not_implemented` | A 段结论尚未产生 | G2 实现（当前最大风险） |
| 预检一/二（L0 流程） | 产物落盘后 24h 内书面预检 | 未单独开立，检查项并入正式评审复跑 | 无结果影响，流程瑕疵 | 不补（记为 L0 欠账） |

---

## 接收人（G2 的 L0）启动自检三条

1. 用第 2 节的哈希逐个比对 `frozen/G1/SHA256SUMS.txt`，不一致 → 立即停止，向交付人追溯。
2. 读第 4 节，确认没有"会阻塞 G2 W1"的未关闭项；若有，先出 NCR 再开工。**当前唯一硬前置：M2 真内核接入（风险 #5）**。
3. 读完本卡与第 5 节指定的提示词后，更新 `docs/PROJECT_LEDGER.md`，并把第 5、6 节转成 G2 的任务分派表。
