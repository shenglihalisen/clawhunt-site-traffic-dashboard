# 拾光志 · 2025 网站流量分析看板

给内容站「拾光志」做的年度流量看板：5 个渠道 × 3 类设备 × 365 天的访问数据，加上季度漏斗与页面月表。按季度、渠道、设备随意切，看会话、跳出、互动时长、订阅转化和页面榜单。

![首屏截图](evidence/shot_1440.png)

![768px](evidence/shot_768.png) · ![390px](evidence/shot_390.png)

> 逐条验收自查：[ACCEPTANCE.md](ACCEPTANCE.md)

## 怎么跑

双击 `solution/index.html`，或 `cd solution && python -m http.server 8000`。

- `?quarter=Q2&channel=自然搜索&device=移动`：设定初始筛选
- `?diag=1`：页脚输出诊断 JSON

## 里面有什么

- `task/brief.md` —— 需求书（三轮：指标与筛选 → 四张图与榜单 → 交互与交付）
- `inputs/data/` —— `daily.csv`（5,475 行）、`funnel.csv`（80 行）、`pages_monthly.csv`（600 行）、`targets.json`、`data_dictionary.md`
- `inputs/design/spec.md` 与 `reference.png` —— 界面规格与 1440×900 参考截图
- `solution/` —— `index.html`、`styles.css`、`data.js`、`app.js`
- `rubric.md`、`ACCEPTANCE.md`、`tools/verify.py`

## 实测

| 项 | 结果 |
|---|---|
| `python tools/verify.py` | 全部断言通过（见 `verification-evidence.json`） |
| 6 个筛选状态与 Python 复算 | 差 ≤ 1e-6 |
| 120 个筛选组合 | 数值全有限 |
| 视口 | 390 / 768 / 1440 无横向滚动 |

## 说明

- 数据由 `tools/gen_data.py`（seed 20261230）合成，站名、页面名均为虚构。
- 全部指标从 CSV 算出来，`solution/data.js` 由 `tools/build_data_js.py` 打包，保证 `file://` 也能跑。
- 漏斗只按季度 × 渠道（不受设备筛选影响），趋势只看渠道 × 设备（不受季度影响），口径写在 `data_dictionary.md`。

## 已知边界

- 数据为固定种子合成的示例数据，不代表真实站点。
- 只验证 Chromium 内核；未覆盖移动端触控手势。
- 数据集 5,475 行，未针对更大规模（百万行）做性能测试。

## 授权

MIT。合成数据，无真实网站/用户数据。详见 `PROVENANCE.md`。

---

**English.** A 2025 traffic dashboard for a fictional content site 「拾光志」: 5 channels × 3 device types × 365 days, plus a quarterly funnel and a monthly page table. Filter by quarter / channel / device; read sessions, bounce rate, average engaged time, subscription conversion and a Top-8 page list. Four hand-written inline SVG charts (12-point trend, 5-bar channel chart, donut device split, 4-step funnel), CSV export and a `window.__app` self-check API. `python tools/verify.py` recomputes everything independently from the CSV inputs. All data is synthetic (seed 20261230). MIT.
