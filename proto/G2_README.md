# G2 M3 真实图联调脚本（2026-12-22；2026-12-27 边界更新）

G2 脚本只读 `data/processed/` 与 `config/config.yaml`，结果写入
`deliverables/G2/M3/`，不改 G1 冻结清单中的四个文件，也不改 `data/`、`config/`、`sim/`。

| 文件 | 作用 |
|---|---|
| `g2_build_inputs.py` | 从冻结区/门/汇点/图构造输入；F5/R5 正式表缺失时标明派生/UNVERIFIED/DEGRADED |
| `g2_input_check.py` | 输入与 M1 冻结文件 5 条抽样核对 |
| `g2_assign.py` | 真实图静态 LP，输出 `assign_S0.json`；G2 真实信封在脚本内覆盖 |
| `check_assign.py` | assign 的 V1–V15 + C1–C4 独立检查 |
| `g2_feasibility.py` | Σ出口/Σ汇点能力与 T 触发条件 |

复现：

```powershell
python -B proto/g2_build_inputs.py
python -B proto/g2_input_check.py
python -B proto/g2_assign.py
python -B proto/check_assign.py
python -B proto/g2_feasibility.py
```

G2 输入仍标注 `UNVERIFIED`；F5/R5 `gate_sink_walktimes.csv`、F6/R6
`default_paths.csv` 和 `T=1800` 是联调输入/假设（派生项另标 DEGRADED），
边界见 `deliverables/G2/M3/G2_联调派生输入登记_20261227.md` 和
`deliverables/G2/M3/G2分配器真实图联调报告.md`。

W3 需要 M2 的真实内核/`--assign` 消费和阻抗快照，当前 `sim` 仍是 G1 stub 时不得伪造闭环。
