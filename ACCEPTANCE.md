# 验收自查 / Acceptance checklist · 拾光志 2025 网站流量分析看板

场景：数据看板 · 网站流量 · 专家（#02240） · 参考成品入口：`solution/index.html`

## 五条验收标准逐条对照

| 验收标准 | 对应物 | 自检方式 |
|---|---|---|
| 1. 四部分齐全，放一个目录/仓库 | `task/brief.md` · `inputs/` · `solution/` · `rubric.md` | 见 README 结构说明 |
| 2. 参考成品干净环境可运行、与需求逐条对应 | `solution/index.html`（零依赖、无外链、无外部字体/图片） | 双击打开，或 `cd solution && python -m http.server 8000` |
| 3. rubric 视觉/功能/定量各有可判定条件 | `rubric.md` 的 V1–V5 / F1–F6 / Q1–Q6 + 反向检查 | 每条对应 verify.py 断言名 |
| 4. 素材来源与授权（覆盖训练、允许改写） | `PROVENANCE.md` · `LICENSE`（MIT） | 合成数据（seed 20261230） |
| 5. 属指定场景与题型、不与其他单重复 | `task/brief.md` 首段写明场景与编号 | 与 SaaS 收入 / 零售复盘看板指标与数据不重 |

## 一键复验

```bash
python tools/verify.py    # 末行必须是 ALL CHECKS PASSED (n/n)
```

## 内容深度（可核对的事实）

- 5,475 行日级（365 天 × 5 渠道 × 3 设备）+ 80 行漏斗 + 600 行页面月表；全量约 373 万会话
- Python 读原始 CSV 独立复算 6 个筛选状态与 5 类聚合，与页面差 ≤ 1e-6；120 个筛选组合稳定性扫描
- 恒等式：pages_monthly views 之和 = daily pageviews；渠道 5 项 / 设备 3 项会话之和 = 总会话
- 4 张手写内联 SVG：折线面积（12 点）、渠道横条（5）、设备环形（3 段 stroke-dasharray）、转化漏斗（4 级）
- 一页 CSV 导出（10 项指标 + Top 8 页面）；`?quarter&channel&device&diag` URL 状态
