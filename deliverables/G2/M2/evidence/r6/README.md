# G2 M2 · R6 本机复验

2026-12-30 · Windows AMD64 · CPython 3.13.17 · AMD Family 25 Model 97，32 个逻辑处理器。使用仓库锁定依赖。仿真从迁移提交 `68d9276` 的独立副本启动，测试及交叉核对在 `36cb4e7` 执行。两者之间仅修改 M2 文档。分配方案取自 PR #15 的 `848f5db`。所有真实图结果为 `UNVERIFIED`，不进入正式汇总。

**结论**　测试通过，仿真总检退出 1。E6 的 Q2、Q5、Q6 与 E10 的 Q2、Q5 仍失败。[九区和跨层复核](../../G2事故场景已知限制与复核说明.md)只依据冻结图，不推断场馆实体条件。现场核验本轮取消。

## 1. 复跑

按[内核说明 §1](../../G2内核说明.md)准备独立副本和 M3 工作树。下表均从 M2 副本根目录执行。G1 夹具另用相同版本的空结果副本运行。命令日志用 `<PR15>` 代指 `../m3-readonly`。文本日志按 LF 保存，文件摘要按原输出字节计算。

| 命令 | 退出码 | 核对内容 |
|---|---:|---|
| `python -B -X utf8 scripts/g2_m1.py` | 0 | [工作树、归档各 151/151](g2_m1.txt)。末行加载器提示只适用于 G1。 |
| `pytest -q` | 0 | [335 项通过，用时 11.90 秒](pytest.txt) |
| `python scripts/run_sim.py --graph tests/fixtures/mini_graph.json --seed 1 --duration 600` | 0 | G1 夹具单列 |
| `python scripts/qa_group.py` | 0 | [G1 合成图](qa_g1_mini.json)通过 5 项、失败 0 项、未实现 2 项 |
| `python deliverables/G2/M2/reproduce.py --m3-root ../m3-readonly` | 1 | [仿真、重复运行摘要、分配反例、B3 与 QA](commands.txt)，末行只列 E6 和 E10 |
| `python deliverables/G2/M2/check_closures.py --out results/g2_checks` | 0 | [逐区留网人数与封边](closures.txt) |

## 2. 运行与轨迹

- 将每次仿真进程的启动、读取、推进、Schema 校验和磁盘写入计入墙钟时间。排除 QA 和合成图，12 次 7,200 秒仿真最慢 1.6919 秒。计时只代表这台机器。
- E1、E2、E6、E10 的种子 1 各跑两次，记录、轨迹、阻抗和日志逐组逐字节一致。E1、E2 另跑种子 2，E4、B3 各跑一次。八份不同的未核记录和七份 QA 均与 [R2 归档](../r2/commands.txt)相同。
- [逐项复算结果](metrics.csv)按运行标识区分 8 份实图记录和 1 份 G2 合成夹具。共 11,649 个轨迹时点、1,940 个快照、643,360 条有向边观测。每次核对八项指标，72 个结果一致，含未达标空值。逐个去掉 19 个必填字段、另加一个额外字段，20 个无效样本均被拒绝。
- [事故核对结果](incident_audit.json)列出删边后首次无门可达的秒数、唯一出边封闭时刻、截止人数和超限窗口。每条超限记录依次为窗口末秒、换路人数和有资格人数。两组 Q6 均检查 240 个整窗，分母为零的窗口不计算比例。

## 3. B3 证据对账

[M3 独立报告](../../../M3/B3_独立回读_20261229.md)由 M3 出具。下列命令是 M2 使用同一读包程序补做的核对。输出显式指定到本地副本根目录，避免覆盖 M3 原有证据。请使用不存在同名文件的独立副本。

```sh
python proto/g2_b3_readback.py --zip deliverables/G2/M2/evidence/r2/B3-UNVERIFIED.zip --assign ../m3-readonly/deliverables/G2/M3/assign_S0.json --source-label "PR #18 93162f6:deliverables/G2/M2/evidence/r2/B3-UNVERIFIED.zip" --out b3_recheck.json
```

命令退出 0。[对账明细](b3_comparison.json)记录五个包内文件的 SHA-256，均与 R6 输出相同。主线记录中的 `source.zip_label` 沿用旧标签，`source.m2_commit` 已是 `93162f6`。[PR #20](https://github.com/Baddddy143/evacuation_project/pull/20) 的 `c6aafe6` 修正标签，排除机器路径后，补验与修正稿的读包结果一致。未修改 M3 文件。

B3 的 `assign_hash` 对账一致，共 240 窗 × 335 边。T95 为 3,300 秒，T100 为 3,600 秒，吸收 10,000 人。`iterations=1`、`converged=false`，尚无使用本轮阻抗再次求解的证据。
