# M3 · 使用首轮 B3 阻抗再求解

2027-01-01 · M3 · S0/B3 未核联调 · 单轮

本目录回应 M2 PR #21 / `0ece2db` 的 `R7.1/M3交接单.md`：使用首份
B3 的 `iter_1/realized_edge_times.json` 重新求一次静态分配，并交给 M2 做
独立回放。**本目录不表示 MSA 收敛、门禁 #9 通过或正式结果。**

## 来源与身份

| 对象 | 值 |
|---|---|
| 首轮运行 | `S0_B3_s1_t7200_e311677153bc-dry` |
| 首轮阻抗 | 包内 `iter_1/realized_edge_times.json`，SHA-256 `5e79ea921947d762b637eb1c5a3fc198dda77016042cfceb4ca1fe5bac6c48c1` |
| B3 包 | `deliverables/G2/M2/evidence/r2/B3-UNVERIFIED.zip`，SHA-256 `5302c00a696b053f06e33eec74be1ffad45833ba76a1dce34e20eb86340cc049` |
| 基线输入 | `deliverables/G2/M3/inputs/assign_inputs_S0.json`，SHA-256 `34196b23db5681f02869948aeb0a0a67e2b39129b0019da6491d8672ffa8bb94` |
| 首轮分配 `records` SHA-256 | `1459217837e10d822b27d27053b7c83c2fa93eb27722a10f580aa7bed8037cb6` |
| 候选 `records` SHA-256 | `0e07ac54285a76dba6a85037851e4a1324714d0f0931262f4bc19c97b23c0e36` |
| 候选文件 SHA-256 | `45d44f5fa986e0a5d23781c04ed79f47f0d6d84e1654fe0a45bedea574cbd4ae` |

## 转换口径

1. 对每个有向边按 `Σ(sample_count × mean_travel_time_s) / Σ(sample_count)` 聚合，
   只计正样本窗口；整轮零样本的 198 条边按 `length / 1.34` 自由流回退，137 条边
   有样本。零样本在原件中仍为 `null`，未被写成 0。
2. 用新的边权在有向图上求 64 个 F4（区→门）和 20 个 F5（门→汇点）最短路径耗时。
   与 M2 R7.3 的 84 条 `首轮复核最短秒` 逐键核对，差异数为 0；逐边/逐段明细见
   `b3_edge_weights.csv`、`b3_segment_costs.json`。
3. **只替换 LP 目标成本**；C1–C4、允许 OD 和默认路径分母继续使用基线输入中的
   F4/F5/default paths。没有把新成本写回约束表，也没有改 F5/F6 的 UNVERIFIED
   状态或引导假设。
4. 目标中的汇点等待成本取 0：首轮静态 x 同样以 W=0 求解，队列项只是首轮审计代理。
   本目录不据此计算收敛或队列最优。

## 求解与结果

- 求解器：G1 `assign_proto.build_lp` 的基线约束 + 新目标成本向量，内置两阶段单纯形，
  状态 `OPTIMAL`；目标值 `20,530,904.697`（人·秒，仅行走成本）。
- 候选 `ASG-S0-20270101T225738-9ecfa663`，记录摘要为上面的 `0e07ac54…`，与首轮
  分配不同（24 个 `(区,门,方式)` 键发生变化，`Σ|Δflow|/2 = 5683`）。
- G1 `round_solution` 在该目标下把 `PENDING_METRO` 留成 7201/7200；M3 在 G2 新脚本
  中做了一次同区容量修复：`Z05` 从 `G_INNER_1/metro` 移到 `G_NORTH/home` 1 人。
  修复后 C1–C4 全过。该修复是整数容量边界处理，不是修改阈值或流量。
- `check_assign`（基线输入）exit 0：V1–V15 PASS、C1–C4 全过、总量 10,000。

## 回放与交接边界

M3 使用 M2 PR #21 / `0ece2db` 的 `R7.1/run_once.py` 对候选做了本地预检，五步
`check_assign`、`dry`、`simulation`、`qa`、`readback` 均 exit 0，候选运行
`S0_B3_s1_t7200_90cf23d9489b-dry`，QA 7/7，T95=3480 s、T100=3600 s；与首轮
T95=3300 s 相比晚 180 s，不能据此宣称改善。预检摘要见 `m2_replay_precheck/`。

**该预检是 M3 使用 M2 工具做的本地验证，不是 M2 的独立签署。** M2 仍须按 R7.1
用独立环境回放并填写交接单第三节；门禁 #9 的 Q 失败、现场取消、G2-01/02/05、
L-01/L-02、L-17 等状态均未改变。
