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
| M2 阻抗回读 | [现有读包脚本](../verify_exchange.py)固定从 M3 工作树相对路径读取 `assign_S0.json` 和 `inputs/assign_inputs_S0.json`。 | 若直接指向旧工作树，核对的是旧方案。每次须给出实际输入，并核对被读取文件的原始字节。 |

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
