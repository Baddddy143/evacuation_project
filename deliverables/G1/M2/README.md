# 散场 · M2 仿真内核与实验

**G1 提供接口契约、合成迷你图仿真和 Q1–Q7 质检。** [迷你图](../../../tests/fixtures/mini_graph.json)含 100 人、3 扇门、2 个汇点和一段下行楼梯。输出仅用于核对数据流和指标，不能据此判断武汉五环体育中心的实际疏散能力。

该 fixture 只用于 `run_sim` 回归，不用于 `build_graph.py --check`。请使用 M1 提供的建图校验样例检查图结构。

## G1 交付材料

先看[门禁自查表](G1自查表.md)了解第 10、11 项的证据与待办，再按[验收运行记录](验收运行记录.md)逐条复跑。算法范围与待实现事项见[内核设计说明](内核设计说明.md)，上游数据映射见 [M1 字段需求单](../../../docs/data_requirements_M1.md)。

本版已按 D015、D017 和 PR #5 复验要求 D021 对齐。`served_by_gate` 使用 `G_NORTH`、`G_SOUTH`、`G_INNER_1` 和 `G_INNER_2`。`data_status` 必填，允许 `verified`、`unverified` 或 `synthetic`，`draft_of` 可选。本阶段仅执行合成图，不接受真实或未核数据作为输入。

## 一次复现

在仓库根目录打开 PowerShell。首次使用时创建虚拟环境并安装[六个固定版本的直接依赖](../../../requirements.txt)。已在 Windows x64、Python 3.13.17 验证。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

每次打开新终端后，先让当前窗口使用项目的 Python，再运行验收命令。以下路径设置只在当前窗口生效。

```powershell
$env:Path = (Resolve-Path .\.venv\Scripts).Path + [IO.Path]::PathSeparator + $env:Path
python scripts/run_sim.py --graph tests/fixtures/mini_graph.json --seed 1 --duration 600
pytest -q
```

成功时 `run_sim.py` 返回 0，并在终端打印结果文件的绝对路径。追加 `--dry` 可执行同样的计算和格式校验而不写文件。需要查看结构化结果时，可将命令输出存入变量。

```powershell
$record = python scripts/run_sim.py --graph tests/fixtures/mini_graph.json --seed 1 --duration 600
if ($LASTEXITCODE -ne 0) { throw "迷你图运行失败" }
Get-Content -LiteralPath $record -Raw -Encoding utf8 | ConvertFrom-Json | Format-List
```

## 结果与复核

- `results/synthetic/<run_id>/run_record.json` 通过 [W3 Schema](../../../results/run_record.schema.json) 校验后才会写入。合成记录写入 `data_status="synthetic"` 和 `synthetic=true`，不填 `draft_of`。相同组别、种子、时长和配置再次运行会更新同一路径。
- 同目录的 `trace.jsonl` 每行保存一个时刻的累计吸收人数、在网人数、排队人数、各边人数、峰值密度和当步截断次数。包含 0 秒与终点快照，终点不额外计时。两个输出均由 Git 忽略。
- `config_hash` 是本次加载文件的原始字节 SHA-256。默认使用仓库的 `config/config.yaml`，可用 `--config` 指定其他 JSON 兼容的配置。步长、自由步速、走廊比流量和自发服从率均从文件读取。自定义测试仍须满足 W3 对时间和有效服从率的约束。
- `run_fingerprint` 取有效图、`config_hash` 与 `source=stub` 的规范化 JSON 的 SHA-256。组别、种子、时长及该指纹前 12 位组成合成运行编号。同一配置下改变图会生成不同的记录目录。

**D021 复查记录**　[demo 与 QA](demo_run.log) · [pytest 日志](pytest_run.log)。　上方的 600 s 命令以退出码 0 完成，复跑耗时约 0.3186 s。运行编号为 `synthetic_E1_s1_t600_c96fce03361c`。从 0 至 600 s 共记录 121 个时刻，末时刻吸收 100 人，网络中与排队均为 0。显式种子 1 与默认种子的 E1 记录相同，E1 和 E2 的轨迹各自与首版一致。`pip check` 未发现冲突，`pytest -q` 通过 122 项测试。

| 合成记录中的指标 | 本次结果 |
| --- | --- |
| T95 / T100 | 115 s / 130 s |
| 峰值密度 / 高危时长 | 4.444 人/m² / 20 s |
| 瓶颈前三条边及人时占比 | `aisle` 42.71%、`n_bus` 25.03%、`s_home` 13.35% |
| 出口基尼系数 | 0.2，三门人数分别为 50、30、20，补零的 `G_INNER_2` 不参与计算 |
| 引导覆盖率 / 有效服从率 | 0 / 0.3，后者是模型期望 |

旧版存档由 M2 本地保留，未随代码提交。使用新夹具重新运行即可生成新版记录，运行指纹和运行编号随图中门 ID 变化，配置哈希只随配置文件字节变化。不要直接编辑旧记录来补字段。新增的未核数据约束见[运行身份与数据来源](../../../docs/metrics_spec.md)，命令行的 `--dry` 仍只校验、不写文件。

## G1 简化范围

[合成仿真模块](../../../sim/synthetic.py)标记为 `stub`。种子只影响共同通道上的人员先后次序。观众以 1.34 m/s 沿图中固定的有向路径行走，每条边的耗时向上取至整步，步长 5 s。只有共同入口按净宽和 1.3 人/(m·s) 的比流量限制离边人数。终点到达即吸收，轨迹中排队人数为零。未清空时保留实际吸收人数，未达到的时间指标写 `null`。

默认组 E1 使用图中 1.5 m 的入口。E2 与 B1 在内存中将入口改为 5.1 m，原始夹具保持不变。三个组均固定使用 `strategy=default`。未标记为合成的图、其他实验情景和 B 段分配执行尚未接入。正式速度模型、楼梯容量、汇点排队、动态重路由和事故响应留到 G2。

## Q1–Q7 质检

在上面设置好 Python 的同一终端中，可直接对[迷你图](../../../tests/fixtures/mini_graph.json)执行下列命令。`--group` 在内存中复跑，不写仿真文件。省略 `--graph` 时使用仓库自带的合成图。

```powershell
python scripts/qa_group.py --group E1 --seed 1 --duration 600
```

复查已保存的运行时，用 `--record` 指向 `run_record.json`，同目录须有 `trace.jsonl`。种子和时长从 G1 合成运行编号还原。若曾指定 `--graph` 或 `--config`，复查时传入相同的图和配置。脚本会核对配置哈希、运行身份和按配置步长采样的完整时间序列，原始记录与轨迹不会被改写。

```powershell
python scripts/qa_group.py --record results/synthetic/synthetic_E1_s1_t600_c96fce03361c/run_record.json
```

两个入口均向标准输出写 JSON。`checks` 逐项给出 `status` 和 `detail`。`schema_errors` 单列 W3 格式问题，`width_comparison` 给出对照运行编号、实际宽度与 T95。退出码 0 表示没有失败项和格式错误，仍须查看 `not_implemented` 的数量。退出码 1 表示质检失败或格式错误，2 表示参数或证据文件无效。

### 合成图复查结果

上面两条命令均返回 0，结果为 **5 项通过、0 项失败、2 项暂未实现**。每个时刻均使用合成图声明的 100 人，正式场景的守恒基准仍为 10,000 人。当前命令只接收合成运行。

| 编号 | 判据 | 本次状态 | E1 核对依据 |
| --- | --- | --- | --- |
| Q1 | 已吸收、在网和排队人数之和保持不变 | `pass` | 121 个时刻均为 100 人 |
| Q2 | T95 和 T100 首次达标时间有序且不晚于截止时间 | `pass` | 115 s ≤ 130 s ≤ 600 s |
| Q3 | 逐步峰值不超过 5.4 人/m²，截断次数与原始密度相符 | `pass` | 峰值 4.444 人/m²，截断 0 次 |
| Q4 | 各汇点队列全程非负 | `not_implemented` | 到达即吸收，仅记录排队总数，缺少逐汇点观测 |
| Q5 | 截止时没有未吸收者 | `pass` | 在网与排队人数都为 0 |
| Q6 | 每个完整 30 s 窗口的换路比例严格小于 20% | `not_implemented` | 固定路径没有动态换路观测 |
| Q7 | 仅改变共同入口宽度后，两个 T95 均有值且不同 | `pass` | E1 为 1.5 m、115 s，E2 为 5.1 m、90 s |

Q7 在两种入口下都用同一张合成图、同一种子、同一时长和 `default` 策略，在内存中重新计算 E1 与 E2。其他六项在 `--record` 模式下读取已保存的轨迹。本对照只验证宽度确实影响了简化通行模型。

**反向复核**　运行 `python scripts/qa_group.py --group E1 --duration 5` 会返回 1。本次短时运行未吸收任何人，Q2 和 Q7 缺少达标时间，Q5 尚有 100 人未吸收。W3 允许未清空时间为 `null`，但完整疏散验收要求达到门槛。

**后续观测约定**　Q4 预留逐时刻的 `queue_by_sink`，按汇点 ID 记录排队人数并与总量核对。Q6 预留各 30 s 窗口末的 `reroute.eligible` 和 `reroute.changed`，分别表示本窗可参与换路决策的人数和实际换路人数，按人去重。人数比例等于 20% 判失败。分母为零且没有人换路时跳过该窗，所有窗口都没有有效分母时不判通过。

## 契约与测试

| 检查内容 | 依据 | 复查位置 |
| --- | --- | --- |
| 七个函数签名与实验组策略 | [内核接口](../../../docs/kernel_api.md) | [接口测试](../../../tests/test_contracts.py) |
| 八项指标、必填字段与缺测值 | [指标规范](../../../docs/metrics_spec.md) | [格式测试](../../../tests/test_schema.py) |
| 迷你图、实跑记录及轨迹 | [运行器](../../../sim/runner.py) | [闭环测试](../../../tests/test_runner.py) |
| 参数与非法输入 | [命令行脚本](../../../scripts/) | [命令行测试](../../../tests/test_cli.py) |
| Q1–Q7、缺测与失败判定 | [质检入口](../../../scripts/qa_group.py) | [质检测试](../../../tests/test_qa.py) |
| M2 与 M3 每 30 秒的快照 | [阻抗交换规范](../../../docs/edge_time_exchange.md) | M2 已确认，M3 待签。合成轨迹不作为正式 MSA 输入 |

四个脚本均支持 `--help`。当前 `aggregate.py` 和 `check_config.py` 仅提供参数入口。
