# 回签前三项修正复核（2026-12-20）

> 本文件是 2026-12-20 的历史复核记录，当时配置哈希为 `d5b761c4…`。配置已于
> 2026-12-21 冻结为 `c6eeff37…`；当前自验见 `deliverables/G1/M3/NCR-G1-11-12_自验_20261221.md`
> 与更新后的 `demo_run.txt`/`assign_demo.json`。

对应 M1 在 PR #8 的回签前意见：① config_hash 取实际配置文件字节；② assign_id 同图同秒唯一；
③ 服从率由整数覆盖人数计算。

## 1. 配置来源（D021）

- `config/config.yaml` 原始字节 SHA-256：`d5b761c4ac06263ceadd4b7138ad220c751b7a9fb527f94a23c5ca4e583aef1e`
- 同字节留存：`proto/sample_config.yaml`、`deliverables/G1/M3/evidence/config_used.yaml`
- `--demo` 输出：`[config] file=config/config.yaml sha256=d5b761c4ac06… param_fingerprint=c6ccaa37a84a…`
- 配置文件不存在时 `--demo` 退出码 **2**（`E_CONFIG_MISSING`），不再用内存参数摘要冒充 `config_hash`
- `audit.param_fingerprint` 才保存内存参数指纹 `c6ccaa37a84a…`

## 2. assign_id 唯一性（保留 `ASG-{scenario}-{时间}-{8hex}` 格式）

同一进程、同一图（graph_hash 相同）、同一秒、`T=1800` 与 `T=1900` 两次生成：

```
id_1800 = ASG-SYNTH-20261220T222650-9930bbe2
id_1900 = ASG-SYNTH-20261220T222650-dc239bec
unique  = True
assign_hash 前缀：1800 → 92544cad58f2；1900 → d5adda390ce4
```

规则：`8hex = sha256(assign_hash:随机 nonce)[:8]`，并在进程内去重；同一秒同图不会覆盖同名。
`audit.assign_id_rule` 记录该规则。

## 3. 服从率取整（按 §3.9）

先取整数 `covered_pop`，再算 `cov_z=covered_pop/pop`、`c_z=c0+(1-c0)·cov_z`，最后保留 6 位：

| 区 | covered_pop/pop | cov_z | compliance |
|---|---:|---:|---:|
| Z02 | 188/750 | 0.250666666667 | **0.475467** |
| Z12 | 162/650 | 0.249230769231 | **0.474462** |

对照旧实现：两者均被写成 `0.475`，已修正。V9 区内一致性仍由 `build_assign` 保证。

## 4. 全量复跑

`/demo=0 infeasible=0 detour=0 coverage=0 sensitivity=0`；320 变量、Σflow=10,000、C1–C4 PASS、
耗时 6.0–6.5 ms。演示输出与全量证据见 `demo_run.txt`、`assign_demo.json`。
