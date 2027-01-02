# R7.1 · B3 再求解联调准备

2026-12-30 · M2 · S0 未核联调。**目前只有首份方案及其回读。** M3 如使用首份阻抗重新求解，M2 可对其输出再做一次独立 B3 验证。两次均保留单轮标记。门禁 #9 尚缺再求解及其回放证据。

## 1. 接口核对

M2 以 [PR #21 的 4bf4eb7](https://github.com/Baddddy143/evacuation_project/commit/4bf4eb752a4ffa5d159c310e015521375cd0f184) 为基线，M3 按 [PR #15 的 848f5db](https://github.com/Baddddy143/evacuation_project/commit/848f5db6162d69e7057dd0788effef76e4be61d6) 核对。版本与判定依据见 [IC-ASSIGN-01 §5](../../../../docs/assign_contract.md)、[IC-RESULTS-01 §2](../IC-RESULTS-01_v1.0.md)和[阻抗规范 §4](../../../../docs/edge_time_exchange.md)。

| 交接环节 | 本次核对 | 影响 |
|---|---|---|
| M2 → M3 | [首份 B3 包](../evidence/r2/B3-UNVERIFIED.zip)中有运行记录、轨迹、日志、QA 与 `iter_1/realized_edge_times.json`。M3 已[独立回读](../../M3/B3_独立回读_20261229.md)。 | 回读说明数据可用。还须记录求解器实际采用的成本和运行命令。 |
| M3 接收阻抗 | `proto/g2_assign.py` 通过 `--input` 读取分配输入，按 `zone_gate_walktimes` 和 `gate_sink_walktimes` 建 64、20 个分段成本键。此版本没有直接读取 M2 阻抗的 CLI 参数。 | 单纯设置 `--rounds 2` 无法证明使用过阻抗。M3 负责转换、求解及留证，M2 不代填新方案。 |
| M3 → M2 | `proto/check_assign.py` 可显式传入 `--input`、`--assign` 和 `--config`。[M2 加载器](../../../../sim/assignment.py)独立依据图、配置与现有默认路径检查方案。 | M3 四约束与 M2 图上准入都要过。V15 在 M3 侧要求声明摘要。M2 单独运行虽然允许缺省，不能据此跳过 M3 检查。 |
| 运行身份 | [运行器](../../../../sim/runner_g2.py)用图及旁表摘要、宽度、配置、方案摘要、轮次等生成运行标识。仅改文件名、编号或日期，可能得到相同的 `run_id`。 | 先分离输出目录，再核对完整摘要。相同分配也允许有真实的再求解过程，不应伪造差异。 |
| M2 阻抗回读 | [现有读包脚本](../verify_exchange.py)保留首包默认路径。自 [R7.2](../R7.2/README.md) 起，也可成对指定 `--assign` 和 `--input`。 | 独立验证始终传入本次原件和 `--manifest`。回读时对照 `inputs.sha256` 检查文件名与原始字节。 |

### 固定比较条件

S0，B3，`strategy=route+mode`，种子 1，10,000 人，5 秒步长，7,200 秒，5.1 m 受控宽度。1,800 秒是分配能力窗，仿真截止仍为 7,200 秒。保留 `synthetic=false` 与 `data_status=unverified`。派生 F5/F6 仅限联调。所有现场实测本轮取消，九区与跨层问题仍按[已知限制](../G2事故场景已知限制与复核说明.md)处理。

| 首份对象 | SHA-256 |
|---|---|
| 配置原始字节 | `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3` |
| 冻结图原始字节 | `1d23e85cd3c87ff4524fabe82ed31dbaaa778ac7d846ea652e0b73c94102a372` |
| 首份 M3 输入表文件 | `34196b23db5681f02869948aeb0a0a67e2b39129b0019da6491d8672ffa8bb94` |
| 首份 M3 方案文件 | `c1eb1b4c1fa6dca37f47d908e0228fbfc347aab7c150d9b9a10826ca53b8e28f` |
| 首份方案的 `records` 规范摘要 | `1459217837e10d822b27d27053b7c83c2fa93eb27722a10f580aa7bed8037cb6` |
| B3 未核包 | `5302c00a696b053f06e33eec74be1ffad45833ba76a1dce34e20eb86340cc049` |
| 首份 30 秒阻抗文件 | `5e79ea921947d762b637eb1c5a3fc198dda77016042cfceb4ca1fe5bac6c48c1` |

首份运行 `S0_B3_s1_t7200_e311677153bc-dry`。文件摘要用于锁定原件，`assign_hash` 仅对已排序的 `records` 数组按契约规范序列化后计算，两者分别登记。

## 2. 接收与差异判定

先按[接收规则](接收规则.md)检查版本、约束、候选原件及 M3 的成本传递证据。再按[对比方法](对比方法.md)对照两份独立结果。[空白对照表](对照模板.csv)已填入首份原值，[M3 交接单](M3交接单.md)用于登记转换与求解证据。表格和本地辅助输出不属于冻结 JSON。

## 3. 一次独立验证的命令

从 M2 根目录运行，使用项目虚拟环境和已复核的 M3 工作树。先阅读 [M2 依赖说明](../G2内核说明.md)。以下命令在 Windows PowerShell 可直接使用。已有 `../m3-readonly` 且版本一致时，跳过前两条。

```powershell
git fetch --no-tags https://github.com/Baddddy143/evacuation_project.git 848f5db6162d69e7057dd0788effef76e4be61d6
git worktree add --detach ../m3-readonly 848f5db6162d69e7057dd0788effef76e4be61d6
git -C ../m3-readonly rev-parse HEAD
```

### 首份回放

```powershell
python -B -X utf8 deliverables/G2/M2/R7.1/run_once.py --m3-root ../m3-readonly --assign ../m3-readonly/deliverables/G2/M3/assign_S0.json --input ../m3-readonly/deliverables/G2/M3/inputs/assign_inputs_S0.json --out ../B3-baseline-replay
```

### M3 实际交付后才使用的候选命令

下例假定候选文件放在 `../M3-next/`。按收到的真实路径和文件名替换，不要将旧方案改名充当新方案。`--input` 应为本次对应且能由 M3 校验器解析的分配输入。若 M3 更新成本的文件另存，还要单列其摘要和求解命令。使用新版检查器前先核对其版本和兼容性。

```powershell
python -B -X utf8 deliverables/G2/M2/R7.1/run_once.py --m3-root ../m3-readonly --assign ../M3-next/assign_S0.json --input ../M3-next/assign_inputs_S0.json --out ../B3-candidate-review
```

[验证工具](run_once.py)依次调用 M3 的 `proto/check_assign.py`、M2 的 `run_sim_g2.py --dry`、实际仿真、`qa_group_g2.py --record` 与 `verify_exchange.py`。工具执行 M3 工作树中的 Python 代码，须使用已核对的代码副本。仿真使用临时目录中的 M2 文件副本，回读时直接传入本次留档的方案、分配输入及摘要清单。两份仓库内的结果与原件均不覆盖。

每次选择仓库外**尚不存在**的输出目录。命令以 `0` 表示本次检查成功，`1` 表示 QA 仍有未通过项，`2` 表示输入、执行或回读失败。发生错误时先看终端与各检查步骤的日志，改用新目录重试。只要输出目录已建立，失败时也要保留已有材料。检查通过不能代替 M3 的再求解证明。

| 输出 | 用途 |
|---|---|
| `input/`、`costs/`、`inputs.sha256` | 原始方案、输入和文件摘要 |
| `commands.txt`、各步骤的 `stdout.txt` 与 `stderr.txt` | 按步骤复核退出码。临时路径只对当次执行有效，对外分享前移除本机路径。 |
| `results/<run_id>/` | 原始运行记录、轨迹、日志和 `iter_1/realized_edge_times.json` |
| `qa_B3.json`、`comparison.csv` | QA 按原包 LF 格式保存。对照表的本次列只代表实际传入的方案。 |

## 4. 首份回放验证

2026-12-30，在 M2 本地独立分支用首份方案执行上述流程，仅将输出目录指向本轮留档目录。V1–V15 与 C1–C4 通过，干跑、仿真、QA 和阻抗回读退出码均为 0。Q1–Q7 为 7/7。T95 为 3,300 秒，T100 为 3,600 秒，吸收 10,000 人。240 窗 × 335 边中，78,102 行没有完成样本，198 条边整轮无样本。记录、轨迹、日志、阻抗及 QA 均与首包逐字节一致。重复使用输出目录时退出 2，目录内原文件保持不变。

另将同一份输入按原字节复制到不同文件名，在新目录重放。运行记录仅 `assign_file` 改变，运行编号、分配摘要、指标和 QA 相同。该检查使用同一份方案。

本次只重放首份输入。**候选方案和再求解证据尚未收到**，因此没有候选指标、改善幅度或收敛结论。
