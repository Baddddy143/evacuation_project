# G1 优化层原型（M3）

本目录是 `docs/assign_model.md` 的可执行对照实现，只使用合成数据（`synthetic=true`），不读 `data/`、`sim/`，也不写 `results/`。按 D021 读取 `config/config.yaml` 的文件字节作为 `config_hash`；示例配置留存为 `proto/sample_config.yaml`，可用 `--config proto/sample_config.yaml` 复现。

| 文件 | 对应任务包 | 作用 |
|---|---|---|
| `assign_proto.py` | W3 / W6 | 合成 16×4×5 场景，OR-Tools 解 LP，输出 320 个流量、目标值、四项自检、耗时；另含 MSA、不可行用例与降级分支 |
| `detour_check.py` | W4 | 绕行上限 1.2 的硬判定；超限时给出“缩放到上限 / 拆为两段”两种处理 |
| `coverage.py` | W5 | 30 m 覆盖 → `cov_z` → `c_z`，含 `c0` 三档对照 |
| `sensitivity.py` | W6 | 门能力、汇点能力各 ±20% 的灵敏度实验，输出 CSV 与 SVG 图 |

依赖：`ortools==9.14.6206`（见仓库根 `requirements.txt`）。图形输出用标准库生成 SVG，不强制依赖 matplotlib。

`assign_proto.py --demo` 默认读取 `config/config.yaml`；配置文件缺失时退出码 2，不用内存参数摘要替代 D021 的 `config_hash`。`audit.param_fingerprint` 另存内存参数指纹。

运行方式见 `deliverables/G1/M3/优化层契约与原型验证报告.md` 的“复现命令”一节。

## G2 真实图联调（2026-12-22）

G2 新增只读真实冻结图的脚本，结果写入 `deliverables/G2/M3/`，不改 `data/`、`config/`、`sim/`：

| 文件 | 作用 |
|---|---|
| `g2_build_inputs.py` | 从冻结区/门/汇点/图构造输入；F5/R5 正式表缺失时标明派生/UNVERIFIED/DEGRADED |
| `g2_input_check.py` | 输入与 M1 冻结文件 5 条抽样核对 |
| `g2_assign.py` | 真实图静态 LP，输出 `assign_S0.json` |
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

G2 输入仍标注 `UNVERIFIED`；F5/R5 `gate_sink_walktimes.csv`、F6/R6 `default_paths.csv`
和 `T=1800` 是联调输入/假设（派生项另标 DEGRADED），
详见 `deliverables/G2/M3/G2分配器真实图联调报告.md`。W3 需要 M2 的真实内核/`--assign`
消费和阻抗快照，当前主干 `sim` 仍是 G1 stub，未伪造闭环。
