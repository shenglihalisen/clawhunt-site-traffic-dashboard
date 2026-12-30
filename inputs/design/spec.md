# 设计规范 · 拾光志 2025 网站流量分析看板（11052）

## 1. 数据与口径

见 `inputs/data/data_dictionary.md`。核心恒等式：`渠道 5 项会话之和 = 总会话数`、`设备 3 项会话之和 = 总会话数`、`pages_monthly 每月每渠道 views 之和 = 当月该渠道 pageviews`。

## 2. 筛选与 URL

- 状态：`quarter ∈ {Q1,Q2,Q3,Q4,ALL}`（默认 ALL）、`channel ∈ {全部,自然搜索,直接访问,社交,推荐,邮件}`（默认 全部）、`device ∈ {全部,桌面,移动,平板}`（默认 全部）。
- URL 初始化：`?quarter=Q2&channel=自然搜索&device=移动`；非法值回落默认；`?diag=1` 页脚输出诊断 JSON。

## 3. 六张 KPI 卡

| 卡 | id | 格式 | 副文案 |
|---|---|---|---|
| 总会话数 | `#kpi-sessions` | 千分位整数 | `#kpi-attain`：`目标完成 92.5%` |
| 页面浏览量 | `#kpi-pv` | 千分位整数 | `#kpi-pps`：`页 / 会话 1.79` |
| 跳出率 | `#kpi-bounce` | 1 位小数 `%` | 固定 `bounces / sessions` |
| 平均互动时长 | `#kpi-dur` | `X 分 SS 秒` | 固定 `duration_s / sessions` |
| 订阅转化率 | `#kpi-sub` | 2 位小数 `%` | `#kpi-subnote`：`订阅 / 访问（x / y）` |
| 口径 | — | `5 渠道 × 3 设备` | 固定 `漏斗仅按季度 × 渠道` |

## 4. 四张内联 SVG 图

| 图 | 容器 | 规格 |
|---|---|---|
| 逐月会话数 | `#chart-trend` | `viewBox 0 0 1160 250`；12 个 `circle.trend-pt` + `polyline.trend-line` + 面积；4 条水平网格线；仅受渠道/设备筛选 |
| 渠道会话数 | `#chart-channel` | `viewBox 0 0 360 230`；5 根 `rect.ch-bar[data-channel]` 横条；选中渠道 `#f0b35a`、其余 `#3dd6c6`；受设备筛选 |
| 设备分布 | `#chart-device` | `viewBox 0 0 360 230`；3 段 `circle.dev-seg[data-device]`（r=62、stroke-width 22、`stroke-dasharray` 弧长占比、rotate(-90)）；中心显示总会话；右侧图例 |
| 转化漏斗 | `#chart-funnel` | `viewBox 0 0 360 230`；4 根 `rect.fn-bar[data-step]`（visit / read / signup / subscribe）；条内左标步骤名、右标人数与相对上一步转化率 |

## 5. 表格与导出

- `#pageRows`：Top 8 页面（`# / 页面 / 浏览量 / 占比`，占比 1 位小数）；无数据时一行「当前筛选下没有数据」。
- `#btn-csv`：写入 `window.__app.lastCsv`（10 行 `metric,value` + 空行 + `page,views,share_pct` + 8 行）与 `lastCsvRows`，`#exportStatus` 显示 `已导出 Top N 页面 + 10 项指标（CSV）`。

## 6. 颜色 / 布局

| Token | 值 |
|---|---|
| bg / panel / panel2 / line | `#0a141c` / `#101d28` / `#162a36` / `#223250` |
| text / muted | `#e6f1fb` / `#8aa0b8` |
| accent（主）| `#3dd6c6` |
| 次强调（选中渠道、漏斗末级）| `#f0b35a` |

桌面：KPI 6 列、图表 3 列（趋势图整行）；≤1100：KPI 3 列、图表 2 列；≤760：KPI 2 列、图表 1 列；三档视口无横向滚动。

## 7. 自检接口（`window.__app`）

`state()`、`setState(patch)`、`metrics(st?)`、`trend(st?)`、`channelBars(st?)`、`deviceBars(st?)`、`funnelSteps(st?)`、`topPages(st?)`、`exportCsv()`、`diag()`、`lastCsv`、`lastCsvRows`。
