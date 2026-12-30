# 数据说明 · 拾光志 2025 网站流量数据集

| 文件 | 行数 | 字段 |
|---|---|---|
| `daily.csv` | 5,475 | `date, channel, device, sessions, pageviews, bounces, engaged_sessions, duration_s`（365 天 × 5 渠道 × 3 设备） |
| `funnel.csv` | 80 | `quarter, channel, step, users`；`step ∈ {visit, read, signup, subscribe}`（4 季度 × 5 渠道 × 4 步） |
| `pages_monthly.csv` | 600 | `month, page, channel, views`（12 月 × 10 页面 × 5 渠道；每月每渠道的页面 views 之和 = 当月该渠道 pageviews） |
| `targets.json` | — | 季度会话目标 `targets = {Q1, Q2, Q3, Q4, ALL}`（`ALL` 为四个季度之和） |

## 口径
- 筛选：`quarter ∈ {Q1,Q2,Q3,Q4,ALL}`、`channel ∈ {全部,自然搜索,直接访问,社交,推荐,邮件}`、`device ∈ {全部,桌面,移动,平板}`。
- **KPI（受全部三个筛选影响）**：会话数 = Σsessions；浏览量 = Σpageviews；跳出率 = Σbounces / Σsessions × 100%；平均互动时长 = Σduration_s / Σsessions；页/会话 = Σpageviews / Σsessions。
- **订阅转化率** = 订阅用户 / 访问用户 × 100%，来自 `funnel.csv`，按季度（ALL=四季合计）× 渠道筛选，**不受设备筛选影响**。
- **目标完成率** = 会话数 / `targets[quarter]` × 100%（ALL 取 `targets.ALL`）。
- **逐月趋势**：12 个月会话数，只受渠道 / 设备筛选（不受季度筛选）。
- **渠道条形图**：5 个渠道在所选区间的会话数，受设备筛选（不受渠道筛选），高亮当前选中渠道。
- **设备环形图**：3 个设备在所选区间的会话数占比，受渠道筛选（不受设备筛选）。
- **转化漏斗**：`visit → read → signup → subscribe` 四级用户数（季度 × 渠道）。
- **Top 8 页面**：所选月份区间（季度对应 3 个月 / ALL 为 12 个月）与渠道筛选下，按 `views` 汇总降序（并列按页面名升序），占比 = 该页 views / 该作用域全部页面 views × 100%。
- 金额类不涉及；整数计数不带千分位，显示时 `3,729,063` 加千分位；百分比保留 1 位小数（订阅转化率 2 位）。
