# M1 PR #1 返工复验

版本日期 2026-12-13。比较基线为 `origin/main` 的 `bbcb8b2`。此稿可供 L0 查看整改进度，B 段与正式 G1 冻结尚未具备条件。

## 产物路径

| 对象 | 本轮产物 |
| --- | --- |
| C-1 范围纠正 | `deliverables/G1/M1/INTERFACE_CONTRACTS_M1预答复.md`，保留 9 条原回复和签字。`docs/INTERFACE_CONTRACTS.md` 取 main 原件 |
| C-2 门 ID | `data/SCHEMA.md`，明确 D015；既有 S1、步行矩阵与需求区默认门字段一致 |
| C-3、C-8 人数 | `data/mapping/zones_mapping.csv`、`data/processed/zones.csv`、`deliverables/G1/M1/数据基线说明.md` |
| C-4 室外图 | `data/raw/C4_OpenStreetMap_20261213.osm`、`data/processed/nodes.geojson`、`data/processed/edges.geojson`、`scripts/prepare_osm_survey.py` |
| C-5 步行矩阵 | `data/processed/gate_walktimes.csv`，64 格逐行记录公式、所缺输入、速度区间与核实计划 |
| C-6、C-7 汇点及引导点 | `data/processed/sinks.csv`、`data/processed/guide_points.csv`，全为 `UNVERIFIED` |
| C-9 证据链接 | `docs/evidence/README.md`、`docs/evidence/C4/C4_交通来源核对_20261213.md`、`docs/evidence/C4/C4_OpenStreetMap_20261213.md` |
| C-10 Git 基线 | `g1/m1-data-baseline-v2` 基于 `bbcb8b2`，P0 先创建草稿 PR #2，P1/P2 在同一分支追加。PR #1 保持关闭 |
| 质量核验 | `scripts/check_g1_data.py`、`docs/C1-C6_核销表.md`、`docs/DATA_DICTIONARY_v1.0.md`、`deliverables/G1/M1/evidence/synthetic_graph.py` |

## 验证命令及关键数字

```powershell
python -B scripts/build_graph.py --check
python -B scripts/check_g1_data.py
git merge-base --is-ancestor origin/main HEAD
git log --oneline origin/main..HEAD
git diff --exit-code origin/main HEAD -- docs/INTERFACE_CONTRACTS.md
```

```text
{"nodes": 35, "edges": 54, "isolated": 0, "exits_connected": false}  exit 1
capacity = width × 比流量     54/54 条相等
mapping_rows=156; mapping_seats=10000; mapping_evidence_refs=156; mapping_verified=0
zone_rows=16; zone_population=10000; zones_outside_400_900=[]
group_populations=400/1800/4200/3600; Z02=400; Z03=700
walktime_rows=64; walktime_formula_rows=64; distances_filled=0; walktimes_filled=0
sink_capacity_filled=5/5; sink_service_rate_filled=5/5; sinks_verified=0
guide_candidates=20; guide_points_verified=0
origin/main 是本地返工 HEAD 的祖先；L0 接口总表无差异，两项 Git 检查退出码均为 0
```

源快照复跑命令 `python -B scripts/prepare_osm_survey.py data/raw/C4_OpenStreetMap_20261213.osm --output-dir <临时输出目录>`。复跑得到 35 个节点、54 条有向边和 20 个踏勘候选点，三个输出与当前产物逐字节相同。

[M1 合成图目录](fixtures/README.md) 提供 120 节点和 480 有向边样例及复跑命令。检查退出码 0，S1 边数 480→472、北门入边 4→0，均为合成软件校验结果。

## C-1–C-10 关闭状态

| 条目 | 状态 | 未解决项与责任方 |
| --- | --- | --- |
| C-1 | M1 已整改 | L0 逐条登记预答复总表，M2/M3 待确认签收 |
| C-2 | M1 已对齐 | L0 通知 M2 按 D015 更新下游门 ID |
| C-3 | 部分，草稿 156 行、真实号牌逐项核销 0 | D016 已执行，用户截图可辨 77 个标签，仍需场馆/票务原件确认编号和 Z 区对应，12-16 18:00 前复核 |
| C-4 | 部分，室外底图可复跑，正式图门禁失败 | 场馆提供带比例尺平面及门、楼梯、受控看台通道定位，M1 完成数字化与现场核对，期望 12-18 18:00 前 |
| C-5 | 部分，64 格有计算口径，数值仍 0/64 | 同 C-4，现场组沿 64 条路线确认可达性、长度、净宽和楼梯。待图纸后可先出有来源的地图量测值 |
| C-6 | 5/5 列有联调值，D017 已执行 | 运营方核对实景容量、可用站台、接待和服务率，期望 12-18 18:00 前。M2 按其契约记录 `-dry`、`draft`、`data_status` 与 `config_hash` |
| C-7 | 20 项室外前置踏勘候选 | 场馆与现场组核对可布设性、实际可站人数，并补场内或门旁候选 |
| C-8 | 两组已知人数比例的数值区间已填写 | 内场 VIP 300–400、内场 A 700–800 联动，物理席位区间随 C-3 核对 |
| C-9 | M1 已整改 | 旧 202 响应标为无有效来源，提供有来源和日期的替换核验摘记，交接文档链接已修 |
| C-10 | P0 已推分支并开草稿 PR #2 | D019 指定的合成图已放 M1 `fixtures/`。L0 审阅 PR #2，PR #1 保持关闭 |

正式 `config.sha256` 和试运行 `run_id` 待 L0 见证及真实数据接入后生成。
