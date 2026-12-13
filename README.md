# 会员画像卡 P-M2（企业业务与市场负责人）交付包

一张一页 PDF 会员画像卡 + 待验证假设清单。**全部内容为虚构示意**，不含真实人物、真实企业或客户名称；仅使用类别标签描述企业类型。

## 交付物

| 文件 | 内容 |
|---|---|
| `deliverables/persona_card.pdf` | 一页画像卡（由 manifest 单一数据源渲染，含决策链 4 节点、价值衡量 3 指标、顾虑、虚构引语） |
| `deliverables/persona_card.md` | 画像卡 Markdown 源（与 PDF 同内容） |
| `deliverables/hypotheses.md` / `hypotheses.csv` | 待验证假设清单 H1–H7（每条带陈述/验证方法/通过阈值） |
| `data/manifest.json` | 结构化单一数据源（决策链/指标/假设计数可机检） |
| `scripts/build_card.py` | manifest → HTML → 本机 Edge/Chrome headless 打印一页 PDF（页数断言） |
| `scripts/verify.py` | 逐闸 fail-closed 验证（见下） |
| `evidence/verify_output.txt` | 逐闸 pass/fail 真实运行日志 |

## 验证（verification）

```bash
python scripts/build_card.py   # 重建 PDF；输出 PDF built ... pages=1 / PAGE_COUNT_PASS
python scripts/verify.py       # 五闸全过输出 VERIFY: PASS，任一失败 exit 1
```

| 闸 | 断言 |
|---|---|
| G1 | decision_chain 恰 4 节点（initiator / budget_approver / security_review / procurement），各带 role / veto_power / typical_cycle_days |
| G2 | value_measurement 恰 3 指标（partner_sourced_pipeline_ratio / cost_per_qualified_lead / event_roi），formula / measurement_criteria / data_source 全非空 |
| G3 | 假设 ≥5 条（实交 7 条），statement / validation_method / pass_threshold 齐全；CSV 行数与 manifest 一致 |
| G4 | 虚构扫描：工单号/本机路径/密钥形态零命中；「虚构」标记在场；加入目的三项与顾虑两项逐字对齐订单原文 |
| G5 | persona_card.pdf 存在且恰 1 页 |

环境：Python 3.13（Windows）、pypdf（页数断言）、本机 Edge/Chrome headless（离线打印，无第三方 SDK、无网络调用）。

## 与订单范围句的对应

- 企业类型 / 加入目的（拓展合作伙伴、寻找创新供应商、品牌曝光，逐字沿用订单原文）/ 内部决策链 / 预算审批习惯 / 活动与撮合期望 / 价值衡量方式 / 顾虑（信息安全、时间成本，逐字）——全部为卡内独立小节
- 「标注哪些条目需要研究验证」：卡内各节以「（待验证，H#）」标注，并在画像卡底部与 manifest 的 research_flagged_items 汇总

## 虚构数据声明

所有人物、企业、数字（周期天数、规模区间、偏好比例）均为虚构示意；引语为虚构引语并已标注；企业类型仅用类别标签。验证脚本 G4 对交付文本做工单号/本机路径/密钥形态扫描，零命中方可通过。
