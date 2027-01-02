# G2 · M2 仿真内核

## 当前状态 · 2026-12-31

**PR #18 已合并，G2 尚未放行。** [L0 已关闭 NCR-G2-02](../L0/G2_M2_PR18_NCR-G2-02复验_2026-12-29.md)，并于 2026-12-29 23:49 [批准冻结 IC-RESULTS-01 v1.0](../L0/G2_M2_PR18_合并与IC-RESULTS冻结_2026-12-29.md)。[M3 已独立回读 B3](../M3/B3_独立回读_20261229.md)，仅有单轮结果，尚无 MSA 收敛结论。

[L0 已取消本轮全部现场实测](../L0/G2_范围降级_取消现场实测_2026-12-29.md)。九区备用通道和北侧跨层封边作为已知限制留到 W5。G2-01/02/05、L-01/L-02、L-17 维持 `UNVERIFIED`。现有证据仅来自桌面复算和模拟联调，预检二不触发。

## 复跑与证据

**[R7.4 提交前复验](R7.4/README.md)**　[410 项测试通过](R7.4/pytest.txt)，[场景总检](R7.4/commands.txt)退出 1。E6 的 Q2、Q5、Q6 与 E10 的 Q2、Q5 仍失败。其余五组各 7/7。12 次实图仿真均为 7,200 秒，最慢一次 1.7362 秒。

| 需要做什么 | 从这里开始 |
|---|---|
| M3 核对首份阻抗与成本来源 | [逐边耗时和 84 条分段路径](R7.3/README.md)列出样本数和回退边。仅作对照。 |
| L0 复验旧方案与测试方案能否隔离 | [R7.2 复跑及六个拒绝场景](R7.2/README.md)。测试夹具不进入正式结果。 |
| M2 接收 M3 后续方案 | [独立验证命令](R7.1/README.md)与[交接单](R7.1/M3交接单.md)。门禁 #9 仍缺求解及对应回放证据。 |

[R6 本机复验](evidence/r6/README.md)中，[335 项测试通过](evidence/r6/pytest.txt)，[G1 工作树与归档](evidence/r6/g2_m1.txt)各 151/151。G2 迷你图、E1、E2、E4 和 B3 各通过七项质检。E6 和 E10 仍有滞留，总检退出 1。真实图结果仅作 UNVERIFIED 联调。

先按[内核说明 §1](G2内核说明.md)准备依赖和 PR #15 的独立工作树，再在 M2 仓库根目录运行。即使总检返回 1，也可单独执行最后一条命令复核事故组。

```sh
python -B -X utf8 scripts/g2_m1.py
pytest -q
python deliverables/G2/M2/reproduce.py --m3-root ../m3-readonly
python deliverables/G2/M2/check_closures.py --out results/g2_checks
```

[自查表](G2自查表.md)列出各项证据与限制。[R6 命令日志](evidence/r6/commands.txt)含四类输出的 SHA-256、耗时和退出码。复跑所用的 M3 版本见[内核说明 §1](G2内核说明.md)。

### E1 与 E2 快速核对

以下命令不依赖 M3。安装仓库锁定依赖后，在根目录执行。打开命令打印的 JSON 路径，核对 `T95_s` 和 `bottleneck_top3`。

```sh
python scripts/run_sim_g2.py --graph data/processed/graph.json --group E1 --seed 1 --duration 7200
python scripts/run_sim_g2.py --graph data/processed/graph.json --group E2 --seed 1 --duration 7200
```

| 组别 | 受控宽度 | T95 | 瓶颈边数 | 首位边及人时占比 |
|---|---:|---:|---:|---|
| [E1](evidence/r2/E1_s1.draft.json) | 1.5 m | 3,420 s | 3 | `OSM_W300389370_6_P1_F` · 7.42% |
| [E2](evidence/r2/E2_s1.draft.json) | 5.1 m | 3,600 s | 3 | `OSM_W936347796_1_R` · 10.28% |

这里仅核对种子 1 的可复算性。种子 2 的宽度排序相反，不能据此推断扩宽收益。

## G1 兼容与 G2 入口

G2 使用 [run_sim_g2.py](../../../scripts/run_sim_g2.py) 与 [qa_group_g2.py](../../../scripts/qa_group_g2.py)。[复跑清单](G2内核说明.md)和[自动复验脚本](reproduce.py)已切换至新入口。G1 的两条原命令仍只支持合成图，Q4、Q6 保留未实现状态。M1 的 `g2_m1.py` 读取旧版 `sim.runner`，其中的加载器结果只描述 G1。真实图接入请单独用 G2 命令验证。

### G2 独立入口 · R3（2026-12-29）

从仓库根目录运行。下列 SHA-256 按脚本原始字节计算。先用 `python -B -X utf8 scripts/g2_m1.py` 核对冻结清单，再按下表验证 G2 的 E1 未核联调。

| 复跑命令 | 入口脚本 SHA-256 |
|---|---|
| `python scripts/run_sim_g2.py --graph data/processed/graph.json --group E1 --seed 1 --duration 7200` | `7f8ebe129c1f178640b2c42fc7fc242a87481259a564c427efca3b5377d6558b` |
| `python scripts/qa_group_g2.py --graph data/processed/graph.json --group E1 --seed 1 --duration 7200` | `a2a87006cfccb68ab3dff2366b166539df8a21ddd88b1cb8aaaaeed3955336dc` |

E6 的 Q2、Q5、Q6 和 E10 的 Q2、Q5 仍未通过。E6 的 60 秒与 240 秒两窗换路率超限，见[窗口明细](evidence/r4/q6_exceptions.csv)和[九区及跨层限制](G2事故场景已知限制与复核说明.md)。Q6 仍要求每个有效窗口低于 20%，边界强制改道计入。

## 第二轮 · 未核联调历史记录

从[内核说明与复跑命令](G2内核说明.md)开始。查看[门禁自查表](G2自查表.md)、[原始命令与退出码](evidence/r2/commands.txt)、[测试日志](evidence/r2/pytest.txt)及[结果契约正文](IC-RESULTS-01_v1.0.md)。S2、S3 有未吸收人员，当时的两个入口与 G1 冻结清单有差异。该批结果不进入正式汇总。

## 预检一 · PR #16 历史记录

以下文字与日志对应第一轮提交。复验当时的 151/151 请在合并后的基线 `5f3c9e9` 独立工作树运行。

提交人 M2 刘鑫，2026-12-23。基于 `main@d32b7e2`，确认接收 M2-W1～W7。本次提交范围是 W1–W3，提请 L0 复跑预检一。

**自验结果**　四项机制及关联边界共 36 项通过，全量 159 项通过。G1 工作树与归档均为 151/151。命令、实测耗时与退出码见[预检日志](evidence/precheck.txt)和[完整 pytest 输出](evidence/pytest.txt)。[IC-GRAPH-01 书面评审](IC-GRAPH-01_M2.md)单独绑定指定双摘要。

### 预检一复跑

在本 PR 分支的仓库根目录执行。Python 3.13.17，依赖沿用仓库锁定版本。最后一项复核须在本地 Git 对象库中保有 PR #14 的 `edebf04`。如缺失，先运行下面的 `git fetch`。

```sh
python -m pip install -r requirements.txt
python -m pytest -q -s tests/test_g2_engine.py tests/test_g2_routing.py
pytest -q
git fetch --no-tags https://github.com/Baddddy143/evacuation_project.git edebf044710d818501236cb5fa212b396ab55be1
python -B -X utf8 deliverables/G2/M2/review_graph.py
```

M1 供方检查另在 `edebf04` 独立工作树执行 `python -B -X utf8 scripts/g2_m1.py`，退出码 0。工作树与归档各 151/151，例外列表均空。上面的消费方复核独立读取该提交的 Git 对象，不依赖切换或合并 M1 分支。

### 预检一定位

| 机制 | 复跑要点 |
|---|---|
| W1 · `speed_density` | Weidmann 曲线按内核契约限速。基线密度 0、5.4、5.5 人/m² 对应 1.34、0.1、0.1 m/s。仅严格超过 5.4 时，每条边每步计一次 `density_clip_count`，不按人数累加。 |
| W1 · `edge_capacity` | 从冻结配置读取四类比流量，核对正宽、上下行楼梯和门类型映射。无效值与布尔输入走异常路径。 |
| W2 · `sink_absorb` | 先入队后服务。旧队列加新到者按顺序分成吸收、剩余和受阻三组。连续服务只结转小数，批次使用左开右闭区间。未提供首班偏移时，预检按一个完整班距到首班。测试覆盖整批、跨多班、零容量、重复 ID 与参数冲突。服从分组按个人固定抽样值严格小于区概率判定，刷新沿用原组。 |
| W3 · `route` | 出发和每 30 s 决策。等耗时按完整有向边 ID 序列决胜。A 段锁定 `default`，B2 保持方式，B3/B4 按有效分配。不服从者走默认目标最短路。封边立即避让，失效分配请求重规划。每窗仅比较同一位置的剩余路径，输出 `eligible`、`changed` 供 Q6 使用。 |
| W3 · 快照与事故 | 六个步首密度先限幅再平均，跨窗通行按完成时间计入，零样本均值为 `null`。只在决策侧回退到历史或自由流耗时。事故自 60 s 起算，半径从 10 m 按 1.5 m/s 扩张，依冻结配置和 G2 门禁 #6 封顶 80 m。G1 接口 §6 未写封顶，提请 L0 在 IC-RESULTS-01 送审时对齐。 |

### 预检一真实情景探针与边界

复用 `scripts/load_scenario.py` 加载 500 m 圈。S0 有 275 条有向边，S1 删除北门相连的 2 条后为 273 条。事故点沿用 M1 的未核假定。第 60 秒，S2 封 8 条、S3 封 2 条，中心探针均得到未封闭边目标。空间判定使用场馆附近的二维局部投影，检查整条折线。重定向按最近安全边给出指令，未移动探针、未计为吸收，探针未覆盖人员实际执行。跨层封边局限见[内核说明 §4](G2内核说明.md)。

预检一的换路人数来自单测构造，不能用来判定 Q6。后续真实图的运行证据和未通过项以[自查表](G2自查表.md)为准。
