# config 冻结见证记录（G1）

> 本文件由 **L0** 在 config 冻结现场填写并签署；M1 提供 `config.yaml` 与试运行，L0 现场**独立重算** SHA-256，不接受只贴哈希。
> 冻结原则：哈希、`config.sha256`、试运行 `run_id`、冻结说明四方必须互相引用得上；任一不符即不得冻结。

## 0. 当前状态（2026-12-21 见证完成）

| 项 | 结论 |
|---|---|
| 是否已冻结 | **是（FROZEN）** |
| 冻结对象提交 | `44e5df8aa6238be0c4c243021552f601579d1ea5`（分支 `g1/m1-config-freeze-prep`） |
| 冻结哈希 | `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3` |
| 试运行绑定 | `run_id = synthetic_E1_s1_t600_982ada971272`（config_hash 与冻结哈希一致） |
| 关联门禁 | 第 8 项 证据链已具备（哈希 + `config.sha256` + run 绑定 + 试运行记录）；红线 RL-3 四方一致 |
| 此后规则 | `config.yaml` 任何字节变化 → 旧图、旧矩阵、旧 run 全部作废；重建与重跑流程见台账 |

> 2026-12-13 预审时本文件为空白模板（当时 `config/` 尚未创建）。本节取代那一段状态。

## 1. 冻结对象

| 项 | 内容 |
|---|---|
| 配置文件 | `config/config.yaml` |
| 版本 | G1-FREEZE v1.0（提交 `44e5df8`） |
| 文件大小 / 行数 | 1105 字节 / 31 行 |
| 冻结时间 | 2026-12-21 19:28（Asia/Shanghai） |
| 见证人（L0） | L0 组长 |
| 提交人（M1） | 古政然 |
| 关联情景 | `config/scenarios/S0.yaml` `f3c4d853ef6ce07f…`；`S1.yaml` `72aa3ff437643c88…`；`S2.yaml` `bd5ad7bfb31f676f…`；`S3.yaml` `055fce98fa4e4cd5…`（SHA-256 前 16 位） |
| 关联契约 | IC-GRAPH-01 v0.1（草稿）；IC-RESULTS-01 v0.1（草稿）；IC-ASSIGN-01 v1.0-rc4（评审中，待 M2 签） |

## 2. SHA-256 现场生成记录

**生成命令（L0 现场执行，PowerShell）**

```powershell
Get-FileHash -Algorithm SHA256 config\config.yaml | Format-List
```

**L0 实测输出**

```
Algorithm : SHA256
Hash      : C6EEFF3752D6E9B429FAF88A00277880223B8BB50A881FDCC83CF8E4901601B3
Path      : <repo>\config\config.yaml
```

**与 M1 提交的 `config/config.sha256` 比对**

| 项 | 值 |
|---|---|
| `config.sha256` 文件内容 | `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3  config/config.yaml` |
| L0 重算哈希 | `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3`（另用 Python `hashlib` 独立复算，一致） |
| 是否一致 | **一致** |
| 生成命令（M1 侧） | 提交中未记录具体命令；`config.sha256` 为 sha256sum 兼容格式（`<hex>  path`），L0 以独立重算为准 |

> 校验命令（供复验）：`python -c "import hashlib;print(hashlib.sha256(open('config/config.yaml','rb').read()).hexdigest())"`

## 3. 试运行绑定（run_id）

| 项 | 内容 |
|---|---|
| 试运行命令 | `python -B scripts/run_sim.py --graph tests/fixtures/mini_graph.json --config config/config.yaml --seed 1 --duration 600` |
| 试运行时间 | 2026-12-21 19:28（Asia/Shanghai） |
| `run_id` | `synthetic_E1_s1_t600_982ada971272` |
| 结果文件 | `results/synthetic/synthetic_E1_s1_t600_982ada971272/run_record.json`（运行产物，`results/synthetic/` 被 `.gitignore` 排除）；**归档副本** `deliverables/G1/L0/evidence/freeze_run_record_synthetic_E1_s1_t600_982ada971272.json` |
| 结果中的 `config_hash` | `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3` |
| 与 §2 哈希是否一致 | **一致** |
| 退出码 | 0 |
| 是否通过 `results/run_record.schema.json` | 通过（`jsonschema.validate` 无异常） |
| 记录属性 | `group=E1`、`strategy=default`、`data_status=synthetic`、`synthetic=true` |

**绑定声明**：本次冻结的 `config.yaml` 哈希为 `c6eeff3752d6e9b429faf88a00277880223b8bb50a881fdcc83cf8e4901601b3`，由 run_id = `synthetic_E1_s1_t600_982ada971272` 的试运行引用；该 run 的结果文件 `config_hash` 字段与之一致。

> 说明：按 D031，门禁 #8 的试运行为**合成迷你图**（G1 stub 只收 `synthetic=true`），只作哈希绑定，不进入 A 段结论。冻结后旧图（`data/processed/graph.json`，`config_sha256=d5b761c4ac06…`）与新 config 不匹配，`load_scenario` 会报 "Config changed. Rebuild the graph before applying a scenario."，须用冻结后的 config 重建 graph 与 64 格矩阵（见台账 D029/A5、R24）。

## 4. 冻结参数逐项核对（L0 现场抽查）

| # | 参数 | 冻结要求 | config 中键名 | 实测值 | 结论 |
|---|---|---|---|---|---|
| 1 | 时间步长 | 5 s | `dt_s` | 5 | 通过 |
| 2 | 总时长 | 7,200 s | `duration_s` | 7200 | 通过 |
| 3 | 自由步速 v0 | 1.34 m/s | `walking_speed_m_s.v0` | 1.34 | 通过 |
| 4 | 比流量·走廊 | 1.3 人/(m·s) | `flow_per_m_s.corridor` | 1.3 | 通过 |
| 5 | 比流量·门 | 1.2 | `flow_per_m_s.door` | 1.2 | 通过 |
| 6 | 比流量·上楼梯 | 1.0 | `flow_per_m_s.stair_up` | 1.0 | 通过 |
| 7 | 比流量·下楼梯 | 0.9 | `flow_per_m_s.stair_down` | 0.9 | 通过 |
| 8 | 密度上限 | 5.4 人/m² | `density_people_per_m2.max` | 5.4 | 通过 |
| 9 | 风险阈值 | 4 人/m² | `density_people_per_m2.risk_threshold` | 4 | 通过 |
| 10 | 地铁发车间隔 | 240–300 s | `metro.headway_s` | [240, 300] | 通过 |
| 11 | 地铁每列人数 | 1,200–1,500 人 | `metro.people_per_train` | [1200, 1500] | 通过 |
| 12 | 出租车服务时间 | 40–60 s/车 | `taxi.headway_s_per_berth` | [40, 60] | 通过 |
| 13 | 出租车载客 | 1.5–2 人/车 | `taxi.people_per_car` | [1.5, 2] | 通过 |
| 14 | 自发服从率 c0 | 0.3 | `guidance.c0` | 0.3（敏感性 [0.1, 0.5]） | 通过 |
| 15 | 引导覆盖半径 | 30 m | `guidance.coverage_radius_m` | 30 | 通过 |
| 16 | 每点位人数 | 2 人 | `guidance.staff_per_point` | 2 | 通过 |
| 17 | 绕行上限 | +20% | `max_detour_fraction` | 0.2 | 通过 |
| 18 | 宽度开关 | 1.5 / 5.1 m | `stand_passage_width_m.variants`（`data_variant`/`active` = `post_2024`） | pre_2024 1.5 / post_2024 5.1 | 通过 |
| 19 | A 段 strategy | `default` | `strategy` | default | 通过 |
| 20 | 观众总量 | 10,000 | `audience`（及 `zone_group_audience`） | 10000（分组 400/400/700/700/4200/3600 合计 10000） | 通过 |

> 任一参数缺失或取值不符，冻结不成立；若确需变更，必须先改 config、重算哈希、重跑试运行，旧 run 全部作废。

## 5. 冻结结论

- **结论**：**允许冻结**（冻结哈希 `c6eeff37…`，见 §2；试运行绑定 `synthetic_E1_s1_t600_982ada971272`，见 §3）。
- **冻结后规则**：
  1. `config.yaml` 任何字节变化 → 哈希变化 → G1 及以后所有旧结果作废，必须重跑并在台账登记。
  2. 变更须走"提出 → 影响评估 → L0 批准 → 升版本 → 重算哈希 → 重跑试运行 → 更新本文件"。
  3. 本文件、`config.sha256`、试运行结果文件三者是 G1 门禁第 8 项与红线 RL-3 的唯一证据链。
  4. 冻结后须用本 config 重建 `data/processed/graph.json` 与 64 格矩阵、重跑 S0–S3；旧图因 `config_sha256` 不匹配不得加载。
- **签署**：L0 组长 **已签**　M1 古政然 **已签**　日期 2026-12-21

## 6. 冻结后重建登记（2026-12-21，L0 复验）

提交 `75bd763`（分支 `g1/m1-config-freeze-prep`，已合入 main `2d6277c`），按冻结配置重建图与矩阵：

| 项 | 值 |
|---|---|
| `data/processed/graph.json` SHA-256 | `1d23e85cd3c87ff4524fabe82ed31dbaaa778ac7d846ea652e0b73c94102a372`（原 `3a82e192…`，旧图作废） |
| `data/processed/gate_walktimes.csv` SHA-256 | `85469d7d9c581754036bb54aa4252c751a8c9ddf4895a402b46200b0fa010007`（原 `3e81f592…`，旧矩阵作废） |
| `nodes.geojson` / `edges.geojson` / `sinks.csv` | 哈希不变（`58d33a33…` / `2293dcd7…` / `2138323e…`，仍为 D026 验收包原始字节） |
| `graph.json` 内 `config_sha256` | `c6eeff3752d6e9b4…`（= 冻结哈希，一致）；`freeze_status=FROZEN` |
| `build_graph.py --check` | **exit 0**：154 节点 / 335 边 / 0 孤点 / 四门连通 / 七类齐 / 室内 97 段 / 受控边 32 |
| `derive_gate_walktimes.py` 复跑 | 64 对、64/64 非空、0 不可达；L0 复跑所得哈希与提交文件**逐字节一致** |
| S0–S3 | 全部 exit 0；S1 `275→273`、北门入边 `1→0`（删 `IND_GATE_APPROACH_G_NORTH_F`、`IND_GATE_G_NORTH_F`） |
| `check_g1_data.py` | 16 区 Σ=10,000、映射 156、`distances_filled=64`、`pending_reachability_pairs=0` |

冻结绑定的试运行不变：`run_id = synthetic_E1_s1_t600_982ada971272`（config_hash = `c6eeff37…`）。重建说明见 `deliverables/G1/M1/G1_冻结后重建复验.md`。
