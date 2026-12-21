# frozen/G1 状态声明

| 项 | 内容 |
|---|---|
| 目录用途 | G1 数据基线冻结产物归档区（门禁判定与复验签字完成后写入正式产物） |
| 当前状态 | **CONDITIONAL PASS（尚未归档；等待 48h 补齐、复验签字与归档清单）** |
| 判定依据 | `deliverables/G1/G1_门禁验收单.md`（G1-GATE-v1.1，2026-12-21 正式评审）：10 PASS + 2 CONDITIONAL（#1/#2），红线 0 命中 |
| 已归档文件 | 0（目录内仅本声明） |
| 哈希清单 | `SHA256SUMS.txt` **未生成** |
| 审计证据 | `deliverables/G1/L0/evidence/G1-02_正式评审复跑_2026-12-21.txt`、`docs/config_freeze_note.md` |

## 归档前必须完成（按门禁单 §5/§6 与判定规则）

- [ ] NCR-G1-01/02 在 48h 内补齐（期限 2026-12-23 20:40）：票务对应证据，或经 L0 认可的降级移交说明（转 G2 遗留 L-01/L-02）；
- [ ] M1/M2/M3 在复验签字区会签（L0 已签 2026-12-21，CONDITIONAL PASS）；
- [ ] 生成 `frozen/G1/SHA256SUMS.txt`，并对清单自身再算 SHA-256 记入台账；
- [ ] `sha256sum -c`（Windows `Get-FileHash` 逐项）校验全通过；
- [ ] 本文件改写为 `FROZEN` 状态并附清单哈希。

## 已满足的解冻条件

- [x] 门禁判定为 CONDITIONAL PASS（2026-12-21，可先行进入 G2）；
- [x] `config/config.yaml` 与 `config/config.sha256` 已由 L0 现场重算（`c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3`）并绑定 `run_id = synthetic_E1_s1_t600_982ada971272`；
- [x] `data/`、`config/`、`scripts/`、`results/`、`docs/`、`deliverables/G1/` 的归档证据清单已确定（见门禁单 §6）。

## 归档时的目录约定

```
frozen/G1/
├── SHA256SUMS.txt          # 逐文件哈希（相对 frozen/G1 的路径）
├── GATE_STATUS.md          # 本文件，归档后改写为 FROZEN 并附清单哈希
├── config/                 # config.yaml + config.sha256 + scenarios/
├── data/                   # nodes/edges/graph/sinks/zones/zones_mapping/gate_walktimes/guide_points
├── scripts/                # build_graph.py / load_scenario.py / run_sim.py / qa_group.py 等
├── results/                # run_record.schema.json + 冻结见证 run 记录
└── docs/                   # SCHEMA / DATA_DICTIONARY / 门禁单 / 冻结说明 / 契约
```

> 归档后 `frozen/G1/` 为**只读基线**：任何修改必须走变更流程（升版本 + 重算哈希 + 旧结果作废），并由 L0 在台账留痕。
