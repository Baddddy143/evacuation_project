# R7.4 提交前复验 · M2

2026-12-31 · 基线 `a7a1031` · M2 `6d3a538` · M3 `848f5db` · Windows AMD64 / CPython 3.13.17

**[自动化测试](pytest.txt)全部通过，[场景总检](commands.txt)退出 1。** E6 的 Q2、Q5、Q6 和 E10 的 Q2、Q5 仍失败。首份 B3 可以复算，门禁 #9 仍缺 M3 使用阻抗再求解的证据及相应的 M2 回放。本轮现场实测取消，真实图的结果均为 UNVERIFIED。

## 在干净副本中复跑

从仓库根目录执行。按[内核说明第 1 节](../G2内核说明.md)安装锁定依赖，并准备 PR #15 的独立工作树。第一个检查使用 G1 的加载器，其结尾的合成图提示只描述 G1。日志中的 `<PR15>` 代表 M3 工作树。下列总检会写入副本的 `results/`，请在独立副本运行。

~~~powershell
git -C ../m3-readonly rev-parse HEAD
python -B -X utf8 scripts/g2_m1.py
pytest -q
python -B -X utf8 deliverables/G2/M2/reproduce.py --m3-root ../m3-readonly
~~~

逐项查看总检末尾的失败原因。以下三条命令独立执行。后两条的输出目录须尚不存在，重复验证时更换目录名。

~~~powershell
python -B -X utf8 deliverables/G2/M2/check_closures.py --out results/g2_checks
python -B -X utf8 deliverables/G2/M2/R7.2/check_compat.py --m3-root ../m3-readonly --out ../B3-TEST-ONLY
python -B -X utf8 deliverables/G2/M2/R7.3/audit_costs.py --m3-root ../m3-readonly --out ../B3-audit
~~~

| 实际执行 | 退出码 | 核对结果 |
|---|---:|---|
| G1 复核 | 0 | 工作树及归档各 151/151。两份例外列表为空，输出与 [R6 留档](../evidence/r6/g2_m1.txt)按行一致。 |
| pytest | 0 | [410 项通过](pytest.txt)，含 R7.2 的 71 项和 R7.3 的 4 项。 |
| 场景总检 | 1 | [12 次 7,200 秒实图仿真](commands.txt)最慢 1.7362 秒。计时覆盖启动至写盘，QA 另计。G2 迷你图、E1、E2、E4、B3 各 7/7。 |
| 事故复核 | 0 | 输出与 [R6 明细](../evidence/r6/closures.txt)按行一致。E6 留网 2,050 人，E10 留网 3,700 人。 |
| 兼容性试验 | 0 | 首包和测试夹具各 7/7，六个预期拒绝各退出 2。输出与 [R7.2 记录](../R7.2/compatibility.txt)按行一致。 |
| 首包成本核对 | 0 | [335 条边](../R7.3/B3_edges_UNVERIFIED.csv)和 [84 条分段路径](../R7.3/B3_segments_UNVERIFIED.csv)两表与 R7.3 留档逐字节一致。 |

## 如何判读

- E1、E2、E6、E10 各用种子 1 运行两次。每组的记录、轨迹、阻抗和运行日志逐字节相同。本次八份实图记录和七份 QA 分别与[原归档](../evidence/r2/)一致。原始轨迹中 E6 的 60 秒窗口有 4,000/10,000 人换路，240 秒窗口有 2,035/7,950 人换路。按 30 秒窗口计入边界强制改道，失败保留。
- [首份 B3 包](../evidence/r2/B3-UNVERIFIED.zip)五个文件与此次回放一致。M3 原方案改变了出行方式，B2 干跑按预期退出 2，B3 仿真退出 0。B3 记录的 `assign_hash` 与首份方案相符，`iterations=1`、`converged=false`。测试用的 Z11 名额调整没有进入场景总检。
- 31 条分段路径部分使用首轮自由流回退，53 条全程有完成样本。复核表只用于逐键对照。请按[交接单](../R7.1/M3交接单.md)确认实际采用的成本、保留的约束、求解器命令和日志，再以[独立验证工具](../R7.1/README.md)检查收到的原件。即使候选分配与首份相同，也要留存真实求解证据。
