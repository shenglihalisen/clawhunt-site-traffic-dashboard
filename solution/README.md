# 参考成品实现对照 / Reference Implementation Map

| 原始需求 | 实现位置 |
|---|---|
| R1 数据装载 | `data.js` `window.TRAFFIC_DATA`；`app.js` `DAILY/FUNNEL/PAGES/TARGETS` |
| R2 三维筛选与 URL 初始化 | `app.js` `S`、`setState()`、`URLSearchParams`、`#qBtns` / `#selChannel` / `#selDevice` |
| R3 六张 KPI 卡 | `metrics()`、`render()` → `#kpi-sessions` `#kpi-pv` `#kpi-bounce` `#kpi-dur` `#kpi-sub` |
| R4 逐月会话数（12 点） | `trend()`、`chartTrend()` → `#chart-trend` |
| R5 渠道会话数（5 条） | `channelBars()`、`chartChannels()` → `#chart-channel` |
| R6 设备分布（环形 3 段） | `deviceBars()`、`chartDevices()` → `#chart-device` |
| R7 漏斗与 Top 8 页面 | `funnelSteps()` / `topPages()`、`chartFunnel()`、`#pageRows` |
| R8 重置与 CSV 导出 | `#btn-reset`、`exportCsv()`、`#exportStatus`、`window.__app.lastCsv` |
| R9 诊断与自检接口 | `diag()`、`#diagFlag`、`window.__app` |
| R10 交付结构 / 授权 | 仓库根 `README.md`、`rubric.md`、`PROVENANCE.md`、`LICENSE`、`ACCEPTANCE.md`、`tools/`、`evidence/` |

## 运行
直接双击打开 `index.html`，或在 `solution/` 下 `python -m http.server 8000`。
URL：`?quarter=Q2&channel=自然搜索&device=移动` 初始化筛选；`?diag=1` 页脚输出诊断 JSON。
