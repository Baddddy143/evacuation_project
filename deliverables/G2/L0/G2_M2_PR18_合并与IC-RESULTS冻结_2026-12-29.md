# M2 PR #18 合并与 IC-RESULTS-01 v1.0 冻结登记

日期：2026-12-29 23:49（Asia/Shanghai）
执行人：L0 组长

## 1. PR #18 合并

| 项 | 内容 |
|---|---|
| PR | #18，head `93162f6e2680348f453c471cdd02f51411fa5501`，base `5f3c9e9` |
| 处理 | L0 在 main `eb46c26` 上执行 merge，**合并提交 `216c74e`**（parents `eb46c26` + `93162f6`） |
| L0 合并后复验 | `g2_m1.py` exit 0；工作树/归档 **151/151**；全量 `pytest -q` **244 passed**；`deliverables/G2/M2/review_graph.py` exit 0 |
| 合并内容 | M2 W4–W7 真实图/未核联调、G2 独立入口、Q/B3 证据、IC-RESULTS-01 v1.0 及 G2 接口/指标附件、B3 未核包 |
| GitHub 状态 | **PR #18 在 GitHub 仍为 Draft/open**；本项目为 L0 本地合并，需项目组标记 Ready/推送后由 GitHub 记录合并状态 |

本合并为阶段材料入库；E6/E10 的 Q2/Q5/Q6 失败仍在，不能据此宣布 G2 门禁通过或 Q1–Q7 全绿。

## 2. IC-RESULTS-01 v1.0 冻结

**冻结时点：2026-12-29 23:49（L0 批准登记）。**

| 对象 | SHA-256 |
|---|---|
| `deliverables/G2/M2/IC-RESULTS-01_v1.0.md`（契约正文） | `b76a24fa2c010ea7dc21bad1cba0646f7f1e69afa724500f6ddf7617ceb3a85d` |
| `results/run_record.schema.json` | `ff1283d478279c3a7fadb0a3b3de84f1fed341abb678bbb935f0910fb68f0680` |
| `deliverables/G2/M2/contracts/metrics_spec.md` | `267d3f8d71559dd15e33a4eaa2032ef3d5a4abea9224a2313b8c8d63fbe9b40a` |
| `deliverables/G2/M2/contracts/kernel_api.md` | `41b07a3c499a5ab17419a85db26c35de8e597a4c74be04012bde96777cc7cbd4` |
| `deliverables/G2/M3/IC-RESULTS-01_v1.0_M3确认_20261229.md` | `689bfc738e52e67a5e2972551b96e66ab98bf90513eed93d875c130d704618b1` |

签署链：

- M2 起草方：**已签 2026-12-29**（PR #18 / `93162f6` 的契约正文 §4）。
- M3 消费方：**已确认 2026-12-29**（PR #19 / `2e3952e`，绑定上述三份附件摘要；“可按此开工”）。
- L0：**2026-12-29 23:49 批准并登记冻结**；L0 不修改 M2/M3 已绑定的正文/附件字节。

### L0 §6 冻结检查

- [x] 字段名、类型、单位、必填性齐全，无“待定”。
- [x] 空值/未知值语义明确；`UNVERIFIED`、无分配/未达标/null 语义在送审稿与附件中明确。
- [x] 至少一个真实样例可被 schema/解析器接受；E1/E2 等 G2 记录与 B3 包已由 M2 提交、M3 独立回读。
- [x] 消费方（M3）书面确认“可按此开工”；M2 已签。
- [x] 变更控制条款已写入正文。
- [x] 状态改为「冻结」、版本 v1.0、冻结时点填写 2026-12-29 23:49。
- [x] 冻结版本哈希记入本续册附注及本记录。

契约正文中的 M2 签名、M3 确认与 L0 批准分别保留在契约正文、M3 确认文件和本续册/本记录中；为保持 M2 已签字节不变，L0 未回写正文的签署表。

## 3. 仍未关闭

- **IC-GRAPH-01 v1.0 未冻结**：PR #15 被 NCR-G2-01 打回，待 M3 恢复 4 个 G1 冻结文件后重新送审。
- **NCR-G2-01 仍 OPEN**；NCR-G2-02 已关闭。
- **PR #17 仍暂缓**；**G2 门禁未评审**；`frozen/G2/` 未创建。
- E6 的 Q2/Q5/Q6、E10 的 Q2/Q5 失败继续保留（E6 Q6 60 s 4000/10000、240 s 2035/7950）；不降阈值。
- 全部现场实测已取消（范围降级）；G2-01/02/05、L-01/L-02、L-17 仍 `UNVERIFIED`/未关闭，预检二不触发。
- B3 独立回读为单轮验证，不是 MSA 收敛；M3 证据 `zip_label` 仍标 `6222d508`（`m2_commit=93162f6`），为标签一致性问题，非结论问题。

*本记录由 L0 维护。IC-RESULTS-01 冻结不解除任何 Q 失败、数据未核项或 NCR。*
