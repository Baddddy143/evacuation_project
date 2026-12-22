# 接口契约总表（INTERFACE_CONTRACTS）

| 项 | 内容 |
|---|---|
| 版本 | **v0.2（G2 启动审计版；契约状态未变）** |
| 建立日期 | 2026-12-13 |
| 最近更新 | 2026-12-22（G2 W1 契约冻结前置审计） |
| 维护人 | L0 组长（唯一可写人） |
| 适用范围 | G1 已结项（2026-12-22）至 G2；G2 结束时 IC-GRAPH-01、IC-RESULTS-01 必须冻结为 v1.0（IC-ASSIGN-01 已冻结） |
| 关联门禁 | 第 4、5、6、7、10、11、12 项 |

> 本文件是**契约登记与变更控制**的总表，不是契约正文。契约正文由起草人维护；L0 只登记责任人、冻结时点、状态与变更审批。
> 规则：**谁起草、谁维护正文；谁冻结、谁批准变更**。冻结后字段名、单位、空值语义不得改名。

---

## 0. 登记状态审计（2026-12-13，L0）

| 检查 | 结果 | 证据 |
|---|---|---|
| IC-GRAPH-01 正文 | **未落盘**（`data/SCHEMA.md` 不存在） | `G1-00_产物存在性审计.txt` §1 |
| IC-RESULTS-01 正文 | **未落盘**（`results/run_record.schema.json`、`docs/metrics_spec.md`、`docs/kernel_api.md` 均不存在） | 同上 |
| IC-ASSIGN-01 正文 | **未落盘**（`docs/assign_contract.md` 等均不存在） | 同上 |
| 需求单 FR-001～FR-004 | **均为"待回复"**，无一条有供方回复 | 本文件 §4 |
| 签署区 | **0 签字**（三份契约起草人/消费者/冻结签署全部〔待签〕） | 本文件 §5 |

**结论**：三份契约全部停留在 **v0.1 草稿**，不具备冻结条件；门禁第 11 项因此判 **FAIL**（预审）。
**L0 已规定的口径冲突（待起草人落笔前解决）**：门 ID 编码 `{N,S,G1,G2}` 中的 `G1/G2` 与阶段名"G1"同名，须在 IC-RESULTS-01 冻结前按 Q-02 裁定（见 `deliverables/G1/L0/G1_口径评审记录.md` §2）。

> **2026-12-13 22:xx 更新（M3 落盘，不改上文预审快照）**：IC-ASSIGN-01 正文
> `docs/assign_contract.md`、`docs/assign_model.md`、`docs/assign_feasibility.md` 已落盘，
> 分配 JSON 格式 v1.0 见 `docs/assign_contract.md` §5；M3 已在 §5 签署，待 M1/M2 会签、L0 批准。
> 上一段"三份契约全部停留在 v0.1 草稿"是 2026-12-13 11:44 预审时点的事实，保留不改。

---

### 0.1 G2 W1 契约冻结前置审计（2026-12-22，L0）

> 结论：**IC-GRAPH-01、IC-RESULTS-01 均不具备冻结条件；本期不批准冻结、不升 v1.0、不代签。** 以下按 §6 逐项核对（截至 2026-12-22 16:30）。

| §6 检查项 | IC-GRAPH-01（M1 起草；M2/M3 消费） | IC-RESULTS-01（M2 起草；M3/L0 消费） |
|---|---|---|
| 字段名/类型/单位/必填齐全，无“待定” | **未满足**：`data/SCHEMA.md` 仍为 v0.1/G1 工作稿；`edges.type` 分类、节点 `capacity`、汇点连续/批量导出编码等仍有“待 M2/L0 确认/定义” | **未满足**：schema 与 `docs/kernel_api.md`/`docs/metrics_spec.md` 仍为 G1 版本；G2 新增观测（Q4 队列、Q6 换路、事故封边/重定向等）的字段与必填性待 M2 G2 交付确认 |
| 空值/未知值语义明确（`UNVERIFIED` + 假定值，非留空） | **基本具备**：SCHEMA 已写空值/`UNVERIFIED`+四件套语义；但须在 v1.0 正文定稿并由 M1 确认 | **部分**：schema 已有 null/未达标写法，但 G2 新指标与缺测原因的 null 语义须在 v1.0 明确 |
| 至少一个真实样例可被 schema/解析器接受 | **满足（G1 基线）**：154/335 冻结图通过 `build_graph.py --check`；G2 数据修订后须重新留样例 | **部分满足**：G1 合成 demo 记录可过 schema；**G2 真实图 E1/E2 记录尚未产出**，缺 G2 真实样例 |
| 消费方书面确认“可按此开工” | **未满足**：§5 待签；未见 M2、M3 对 IC-GRAPH-01 的书面确认 | **未满足**：§5 待签；M2 起草方签署与 M3 消费方确认均未见（FR-003 只是阻抗交换，不等同于本契约确认） |
| 变更控制条款已写入正文 | **未满足**：`data/SCHEMA.md` 正文未见变更控制条款（总表 §3 有总规则，但未写入契约正文） | **未满足**：`docs/kernel_api.md`、`docs/metrics_spec.md` 正文未见变更控制条款；须 M2 补入 |
| 本表“状态”改为冻结、版本 v1.0、冻结时点填写实际时间 | **未满足**：当前 v0.1/草稿；冻结时点列已改为“未冻结（G2 W2 待定）” | **未满足**：当前 v0.1/草稿；冻结时点列已改为“未冻结（G2 W2 待定）” |
| 冻结版本哈希记录 | **未满足** | **未满足** |

**W2 冻结前置（由 L0 验收、成员本人签署）**：
1. **M1**：输出 IC-GRAPH-01 v1.0 正文（字段/类型/单位/必填/空值语义/样例/变更条款），消除“待确认”；取得 M2、M3 书面确认；M1 本人签署；提交冻结哈希与冻结时点。
2. **M2**：输出 IC-RESULTS-01 v1.0 正文（schema + `kernel_api.md` + `metrics_spec.md` 对齐），含 G2 真实样例、null 语义与变更条款；取得 M3 书面确认；M2 本人签署；提交冻结哈希与冻结时点。
3. **L0**：收到上述证据后按 §6 七项逐项打勾，更新 §1 状态/版本/冻结时点、§5 签署与 §3 变更登记，通知下游。
4. 已知**非阻塞**元数据滞后：IC-ASSIGN-01 v1.0 已冻结（2026-12-21），但 `docs/assign_contract.md` 页首仍写“v1.0-rc4（待 L0 批准并登记）”且 §6 有“L0 批准并登记 v1.0（待）”未勾选项；该处属于冻结后文内元数据同步，不改字段/单位/空值语义，不影响冻结效力。请 M3 在 G2 文档整理时同步（不触发契约变更流程）。

---

## 1. 契约总表

| 契约ID | 契约名称 | 起草人 | 消费者 | 冻结时点 | 当前版本 | 状态 | 变更审批 | 载体文件 | 关联门禁项 |
|---|---|---|---|---|---|---|---|---|---|
| **IC-GRAPH-01** | 图数据契约（graph） | M1 古政然 | M2、M3 | 未冻结（G2 W2 待定） | v0.1 | 草稿 | L0 批准；数据字段变更需 M1 会签 + M2/M3 影响评估 | `data/SCHEMA.md`、`data/processed/nodes.geojson`、`data/processed/edges.geojson`、`data/processed/sinks.csv`、`data/processed/gate_walktimes.csv` | 4、5、6、7、12 |
| **IC-RESULTS-01** | 运行记录契约（results） | M2 刘鑫 | M3、L0 | 未冻结（G2 W2 待定） | v0.1 | 草稿 | L0 批准；字段变更需 M2 起草 + M3 会签 | `results/run_record.schema.json`、`docs/metrics_spec.md`、`docs/kernel_api.md` | 10、12 |
| **IC-ASSIGN-01** | 分配契约（assign） | M3 邓佩 | M2、L0 | 2026-12-21（实际冻结） | **v1.0** | **冻结**（M3 12-13、M1 12-20、M2 12-21 已签；L0 2026-12-21 批准） | L0 批准；字段变更需 M3 起草 + M1/M2 会签 | `docs/assign_contract.md`、`docs/assign_model.md`、`docs/assign_feasibility.md` | 11、12 |

**状态取值**：草稿 → 评审中 → 冻结（v1.0）→ 变更中（v1.x）。当前 IC-GRAPH-01、IC-RESULTS-01 仍为**草稿**（G2 冻结前置审计见 §0.1，未满足冻结条件，不冻结）；**IC-ASSIGN-01 已冻结（v1.0，2026-12-21，L0 批准）**，此后字段名/单位/空值语义变更须走变更流程。

---

## 2. 契约登记卡

### 2.1 IC-GRAPH-01 图数据契约

| 项 | 内容 |
|---|---|
| 目的 | 定义 M2 仿真内核与 M3 分配器读取的图、需求区、汇点、步行时间数据 |
| 供方 | M1 |
| 需方 | M2（边/节点/汇点字段）、M3（门能力、汇点容量与服务率、门到汇点步行时间） |
| 正文位置 | `data/SCHEMA.md`（v0.1）；数据字典 `docs/DATA_DICTIONARY_v1.0.md` |
| L0 规定的**最低内容下限** | ① 节点：`id,type,x,y,level,is_exit`；② 边：`id,from,to,width,length,type,slope,direction,capacity`；③ 汇点：`sink_id,type,x,y,capacity,service_rate,batch_size,headway,status`；④ 需求区：`zone_id,pop,level,default_gate`；⑤ 步行时间：`gate_id,zone_id,distance_m,stairs_up,stairs_down,stair_width_m,slope,walk_time_s,status` |
| 单位与空值 | 长度 m、时间 s、容量 人/s 或 人、比流量 人/(m·s)；**必填字段不得为空**，未知值用 `UNVERIFIED` + 假定值表达，不得留空 |
| 冻结判据 | 字段名/类型/单位/必填性经 M2、M3 确认；`build_graph.py --check` 通过；M1 在本文档签署 |
| 变更影响 | 字段增删或改名 → M2 解析、M3 分配输入同时返工；G1 冻结后一律走变更流程 |

### 2.2 IC-RESULTS-01 运行记录契约

| 项 | 内容 |
|---|---|
| 目的 | 定义一次仿真的结构化运行记录，使 A 段结论可追溯、可复算 |
| 供方 | M2 |
| 需方 | M3（MSA 迭代取实测阻抗与 T95）、L0（门禁与结论核验） |
| 正文位置 | `results/run_record.schema.json`（JSON Schema）；`docs/metrics_spec.md`；`docs/kernel_api.md` |
| L0 规定的**最低内容下限** | `run_id, group, strategy, assign_hash, assign_file, iterations, converged, T95_s, peak_density, gate_gini, guide_coverage, effective_compliance, served_by_gate{N,S,G1,G2}, served_by_mode{metro,bus,taxi,lodging,home}, config_hash` |
| 单位与空值 | 时间 s、密度 人/m²、比例 0–1；`config_hash` 必填且为 64 位十六进制 |
| 冻结判据 | schema 能校验 demo 输出；字段与 `metrics_spec.md` 一一对应；A 段 `strategy=default`；M2 在本文档签署 |
| 变更影响 | 字段改名 → M3 迭代与历史结果对比失效；`config_hash` 语义变化 → 红线 RL-3 |

### 2.3 IC-ASSIGN-01 分配契约

| 项 | 内容 |
|---|---|
| 目的 | 定义分配器输入（谁供、何时有、缺了怎么办）与输出分配方案 JSON，供 M2 做带方案仿真 |
| 供方 | M3（正文）；M1（数据字段）、M2（实测阻抗格式） |
| 需方 | M2（按 assign 方案仿真）、L0（答辩口径） |
| 正文位置 | `docs/assign_contract.md`（输入 + assign JSON）、`docs/assign_model.md`（数学模型）、`docs/assign_feasibility.md`（可行性/降级） |
| L0 规定的**最低内容下限** | 输入：分区人口、分区默认出口、门通行能力、汇点容量与服务率、门到汇点步行时间、区到门步行时间、默认路径步行时间；输出：`zone_id,gate_id,route_id,mode,flow,guide_point,guide_count,compliance` |
| 单位与空值 | 人数 人、时间 s、能力 人/s；缺失字段必须有**显式降级分支**，不得静默默认 |
| 冻结判据 | 每个字段可指到供方与时点；M1、M2、M3 三方签署；G1 后字段名冻结 |
| 变更影响 | 输出字段变更 → M2 带方案仿真与 G4 结论返工；输入字段变更 → 上游 M1 返工 |

---

## 3. 变更控制流程（冻结后适用）

```
提出（任何人） → 填《契约变更单》 → 影响评估（受影响方 1 个工作日内）
→ L0 批准/驳回 → 版本 +0.1（草稿期）/ +1（冻结后大改）→ 更新本表 → 通知下游 → 旧版本留档
```

- **草稿期（v0.x）**：起草人可自行升版本，但每次升版须在本表"当前版本"列更新并通知消费者。
- **冻结后（v1.0+）**：任何字段名、单位、空值语义变更均须 L0 批准；未批准变更视为无效，下游有权拒接。
- **紧急变更**：允许先口头（站会）同步、24 小时内补书面；未补书面按未批准处理。
- **变更单编号**：`RFC-IC-{契约编号}-{NN}`；在下方登记。

### 变更登记表

| 变更单号 | 契约ID | 提出人 | 变更内容 | 影响评估 | 批准人 | 批准日期 | 新版本 |
|---|---|---|---|---|---|---|---|
| 〔暂无〕 | — | — | — | — | — | — | — |

---

## 4. 字段需求单登记

> 需求单是"消费方要字段、供方回复能否提供"的凭据；门禁第 11 项要求分配器输入契约与字段需求单有 M1、M2（及起草方 M3）签字行。

| 需求单号 | 提出人 | 接收人 | 需求内容 | 回复（能/不能/替代） | 状态 | 证据 |
|---|---|---|---|---|---|---|
| FR-001 | M2 | M1 | 边 `width/length/type/slope/direction/capacity`；节点 `type/level/coordinate/is_exit`；汇点 `capacity/service_rate/batch_size/headway`；需求区人口与层 | 〔待回复〕 | 待回复 | `docs/data_requirements_M1.md` |
| FR-002 | M3 | M1 | 出口通行能力表、汇点容量与服务率、门到汇点步行时间、区到门步行时间、默认路径步行时间 | M3 已提交 7 项字段需求（见 `assign_contract.md` §8.1）；M1 预答复"能提供/替代方案"见 `deliverables/G1/M1/INTERFACE_CONTRACTS_M1预答复.md`；正式逐条回复与签署待 M1 | 已提交，待 M1 正式回复 | `docs/assign_contract.md` §8.1 |
| FR-003 | M3 | M2 | 每 30 s 实测阻抗快照：`edge_id, mean_travel_time_s, density, sample_count` | M2 已于 2026-12-13 签署发送端；M3 已于 2026-12-13 回签接收端（`edge_time_exchange.md` §6） | 已双向签署 | `docs/edge_time_exchange.md` §6 |
| FR-004 | M2 | M3 | assign JSON 输出格式（`zone_id,gate_id,route_id,mode,flow,guide_point,guide_count,compliance`） | M3 已交付 v1.0 格式（`assign_contract.md` §5，8 字段 + 顶层 envelope + V1–V15 校验）；待 M2 回签"可按此开工" | 已交付，待 M2 回签 | `docs/assign_contract.md` §5 |

---

## 5. 签署区

> 签署即表示：已读本契约总表、认领对应契约的起草/消费责任、同意变更控制规则。签署行必须有姓名与日期。

| 契约ID | 起草人签署 | 消费者签署 | L0 登记 | 冻结签署（v1.0） |
|---|---|---|---|---|
| IC-GRAPH-01 | M1 古政然：〔待签〕 日期：〔待填〕 | M2 刘鑫：〔待签〕 M3 邓佩：〔待签〕 | L0：〔待签〕 | 〔待填〕 |
| IC-RESULTS-01 | M2 刘鑫：〔待签〕 日期：〔待填〕 | M3 邓佩：〔待签〕 | L0：〔待签〕 | 〔待填〕 |
| IC-ASSIGN-01 | M3 邓佩：已签 日期：2026-12-13 | M1 古政然：已签 日期：2026-12-20　M2 刘鑫：已签 日期：2026-12-21 | L0：已批准 2026-12-21 | **v1.0 冻结（2026-12-21）** |

---

## 6. L0 冻结检查清单（每份契约冻结时逐项打勾）

- [ ] 字段名、类型、单位、必填性齐全，无"待定"
- [ ] 空值/未知值语义明确（`UNVERIFIED` + 假定值，非留空）
- [ ] 至少一个真实样例（demo 输出或手工样例）可被 schema/解析器接受
- [ ] 消费方（M2/M3）书面确认"可按此开工"
- [ ] 变更控制条款已写入正文
- [ ] 本表"状态"改为「冻结」、版本改为 v1.0、冻结时点填写实际时间
- [ ] 冻结版本哈希记入 `docs/config_freeze_note.md` 或本表附注

> 2026-12-22 G2 W1 审计：上述两份契约的七项均未全部满足（详见 §0.1），故均未冻结；§6 勾选留在冻结时逐项打勾。
