# M3 证据目录（G1）

本目录保存 2026-12-13 至 2026-12-20 的实际执行输出，供 L0 复验。所有数字均来自
`python -B proto/*.py` 的真实运行，不是手写。

| 文件 | 对应命令 | 内容 |
|---|---|---|
| `demo_run.txt` | `python proto/assign_proto.py --demo` | LP 状态、320 变量计数、MSA、C1–C4、B 段收益、耗时、取整、assign |
| `infeasible.txt` | `python proto/assign_proto.py --infeasible` | P1/P2 失败、INFEASIBLE、诊断、A/B/C 三策略 |
| `detour_check.txt` | `python proto/detour_check.py --demo` | 三态 + 分段 + self-test |
| `coverage.txt` | `python proto/coverage.py --demo` | 30 m 边界、网格、c0 三档 |
| `sensitivity.csv` | `python proto/sensitivity.py` | 7 个 ±20% case 的数字 |
| `sensitivity.svg` | 同上 | 目标/排队人时图 |
| `assign_demo.json` | `python proto/assign_proto.py --demo --emit-assign ...` | 23 条记录、10,000 人、audit |
| `config_used.yaml` | 与 2026-12-21 冻结的 `config/config.yaml` 同一字节 | D021 实际读取配置的留存样例（SHA-256 `c6eeff3752d6…`） |
| `acceptance_20261220.md` | 回签前复核记录 | config_hash、缺配置退出 2、同图同秒唯一编号、Z02/Z12 服从率 |

说明：

1. `demo_run.txt` 省略了 320 行变量明细；`--demo` 默认会打印 320 行，L0
   复跑即可看到。`assign_demo.json` 的 `audit` 保留变量计数、目标、MSA、
   `assign_hash`；四项自检的逐行数字在 `demo_run.txt` 与报告 §4.1。
2. 本机 Python 3.13 的包索引缺少 OR-Tools 的 `protobuf` 依赖，`--demo` 走
   `builtin-simplex` 后备路径；按 `requirements.txt` 安装 OR-Tools 后自动走
   GLOP。两条路径解同一个 LP，状态与目标一致（见报告 §3.0）。
3. 所有场景标 `synthetic=true`，不参与正式结论。
4. D025：等价最优解可能因求解器退化给出不同区名。§4.6.1 采用 L0 的 GLOP 复跑名单
   （受益 Z01/Z02/Z04/Z14，被迫改道 Z03/Z07/Z14/Z16）；脚本 `[benefit] benefit_ids` /
   `forced_ids` 输出当次名单，不要手抄。
5. D021：`config_hash` 取实际读取的 `config/config.yaml` 文件字节 SHA-256
   （2026-12-21 冻结值 `c6eeff3752d6…`）；内存参数指纹 `c6ccaa37a84a…` 只放在 `audit.param_fingerprint`。
   配置文件缺失时 `--demo` 退出码 2，不再用内存摘要假充 config_hash。
6. 分配编号 `assign_id` 保留 `ASG-SYNTH-{时间}-{8hex}` 格式，8hex 含随机 nonce；
   同图同秒、不同清空时间或重复生成都唯一。`compliance` 由整数 `covered_pop` 先算
   `cov_z` 再算 `c_z`，最后保留 6 位小数（Z02=0.475467、Z12=0.474462）。
