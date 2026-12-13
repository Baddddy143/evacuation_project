# frozen/G1 状态声明

| 项 | 内容 |
|---|---|
| 目录用途 | G1 数据基线冻结产物归档区（门禁 PASS 后才允许写入正式产物） |
| 当前状态 | **未冻结（NOT FROZEN）** |
| 判定依据 | `deliverables/G1/G1_门禁验收单.md`：2026-12-13 预审 **FAIL / 打回**，12 项全部"证据缺失" |
| 已归档文件 | 0（本目录除本声明外为空） |
| 哈希清单 | `SHA256SUMS.txt` **未生成** |
| 审计证据 | `deliverables/G1/L0/evidence/G1-00_产物存在性审计.txt` |

## 为什么这里不能放东西

1. **门禁规则**：只有 12 项全过（或 ≤2 项非阻塞且 48h 补齐复验）才把产物收进 `frozen/G1/` 并生成哈希清单。预审打回时归档，等于把未验收的数据伪装成基线，后续所有结论都会建立在流沙上。
2. **红线约束**：`frozen/G1/` 一旦有产物，下游会默认"config 已冻结、哈希可信"。当前 `config/config.yaml` 不存在，放入任何数据都会误导 G2。
3. **可追溯性**：归档必须与 `docs/config_freeze_note.md` 的哈希、试运行 `run_id` 三方互引；当前三者均不存在（见该文件 §0）。

## 解冻条件（全部满足才允许写入）

- [ ] 门禁判定为 `PASS` 或 `CONDITIONAL PASS` 且复验签字完成；
- [ ] `config/config.yaml` 与 `config.sha256` 已由 L0 现场重算并绑定 `run_id`；
- [ ] `data/`、`config/`、`scripts/`、`results/`、`docs/`、`deliverables/G1/` 的证据文件清单确定；
- [ ] 生成 `frozen/G1/SHA256SUMS.txt`，并对清单自身再算一次 SHA-256 记入台账；
- [ ] `sha256sum -c`（Windows `Get-FileHash` 逐项）校验全通过。

## 归档时的目录约定

```
frozen/G1/
├── SHA256SUMS.txt          # 逐文件哈希（相对 frozen/G1 的路径）
├── GATE_STATUS.md          # 本文件，归档后改写为 FROZEN 并附清单哈希
├── config/                 # config.yaml + config.sha256 + scenarios/
├── data/                   # nodes/edges/sinks/zones_mapping/gate_walktimes
├── scripts/                # build_graph.py / load_scenario.py / run_sim.py / qa_group.py
├── results/                # run_record.schema.json + demo 输出
└── docs/                   # SCHEMA / DATA_DICTIONARY / 门禁单 / 冻结说明
```

> 归档后 `frozen/G1/` 为**只读基线**：任何修改必须走变更流程（升版本 + 重算哈希 + 旧结果作废），并由 L0 在台账留痕。
