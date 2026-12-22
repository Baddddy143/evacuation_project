# frozen/G1 状态声明

| 项 | 内容 |
|---|---|
| 目录用途 | G1 数据基线冻结产物归档区（只读基线） |
| 当前状态 | **FROZEN（冻结）｜G1-GATE-v1.2｜CONDITIONAL PASS** |
| 冻结时间 | 2026-12-22（Asia/Shanghai） |
| 判定依据 | `deliverables/G1/G1_门禁验收单.md`（G1-GATE-v1.2）：10 项 PASS + 2 项 CONDITIONAL（#1/#2，已按降级移交关闭），0 项 FAIL，红线 0 命中；NCR-G1-01～12 全部关闭 |
| 归档文件数 | **151**（不含本声明与 `SHA256SUMS.txt`） |
| 清单文件 | `SHA256SUMS.txt`（151 行；逐文件 SHA-256，路径相对 `frozen/G1/`） |
| 清单自身 SHA-256 | `0f07e671d49cc73e49f9310389630b23037a7c379d62a0083ed1ee853a1e6bef` |
| 校验命令 | `sha256sum -c frozen/G1/SHA256SUMS.txt`（Windows：`Get-FileHash` 逐项或 L0 校验脚本） |
| 配置指纹 | `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3`（`config/config.yaml`，run_id `synthetic_E1_s1_t600_982ada971272`） |
| 审计证据 | `deliverables/G1/G1_门禁验收单.md`、`deliverables/G1/L0/evidence/G1-02_正式评审复跑_2026-12-21.txt`、`docs/config_freeze_note.md` |

## 归档范围（本次）

`config/`（冻结三件套 + scenarios）；`data/`；`scripts/`；`proto/`；`docs/`（不含 `PROJECT_LEDGER.md`）；`deliverables/G1/`（含门禁单、三方说明、降级移交说明、自验记录与 L0 证据）；`results/run_record.schema.json`；`README.md`、`requirements.txt`、`pytest.ini`、`.gitattributes`。共 151 个文件，外加本声明与 `SHA256SUMS.txt`。

## 归档后规则

1. 本目录为**只读基线**：任何修改必须走变更流程（升版本 + 重算哈希 + 旧结果作废），并在 `docs/PROJECT_LEDGER.md` 留痕。
2. `config.yaml` 任何字节变化 → 本基线、旧图、旧矩阵、旧 run 全部作废，需重跑并按流程登记。
3. G2 遗留项见门禁单 §7（L-01/L-02 票务证据；G2-01 B 类边抽核 ≥30%；G2-02 64 格实测替换；G2-03 S2/S3 事故中心；G2-04 D026 室内几何与 1#/2# 左右；G2-05 改造宽度逐边抽测；G2-06 config 变更流程）。
4. 本声明、`SHA256SUMS.txt`、`deliverables/G1/G1_门禁验收单.md`、`docs/config_freeze_note.md` 共同构成 G1 门禁证据链。
