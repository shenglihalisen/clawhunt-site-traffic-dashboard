# 验收 Rubric · 拾光志 2025 网站流量分析看板（11052）

> 每项均为可判定「是 / 否」的达标条件；复验命令 `python tools/verify.py`。

## 视觉 V1–V5

| ID | 判定条件 | 验证位置 |
|---|---|---|
| V1 | 默认展示 6 张 KPI 卡、4 张图、Top 8 表，标题含「拾光志」 | verify.py DOM checks |
| V2 | 趋势 12 个 `circle.trend-pt` + `polyline.trend-line`；渠道 5 根 `rect.ch-bar`；设备 3 段 `circle.dev-seg`；漏斗 4 根 `rect.fn-bar` | verify.py chart checks |
| V3 | 1440×900 整页截图与 `inputs/design/reference.png` 相似度 ≥ 0.99 | verify.py reference similarity |
| V4 | 390 / 768 / 1440 三档视口无横向溢出 | verify.py viewport checks |
| V5 | 深青主题（bg `#0a141c`、accent `#3dd6c6`、选中渠道 `#f0b35a`）与 spec 一致 | spec.md、evidence/shot_1440.png 目检 |

## 功能 F1–F6

| ID | 判定条件 | 验证位置 |
|---|---|---|
| F1 | 默认状态 `ALL/全部/全部`，`#kpi-sessions` = 全量会话数（千分位），`#kpi-bounce` 1 位小数、`#kpi-sub` 2 位小数、`#kpi-attain` 文案一致 | verify.py default DOM checks |
| F2 | 点 Q2 → `state().quarter == "Q2"` 且 KPI 同步；渠道选「自然搜索」+ 设备选「移动」→ 状态与 KPI 同步 | verify.py interaction checks |
| F3 | 「重置筛选」恢复默认；「导出当前视图 CSV」含 `metric,value` 10 行 + `page,views,share_pct` 8 行，首行 = #1 页面，`#exportStatus` 含「已导出」 | verify.py reset / CSV checks |
| F4 | URL `?quarter=Q3&channel=社交&device=桌面` 初始化正确；`?diag=1` 输出可解析诊断 JSON | verify.py URL / diag checks |
| F5 | 控制台错误 0；资源全部来自 `127.0.0.1` | verify.py console / resource checks |
| F6 | `<html lang="zh-CN">` + viewport meta 存在、无内联 onclick、全部控件 `tabIndex >= 0`、CSS 有 `:focus-visible` 与 `prefers-reduced-motion` | verify.py a11y / markup checks |

## 定量 Q1–Q6

| ID | 判定条件 | 验证位置 |
|---|---|---|
| Q1 | 6 个筛选状态的 `sessions, pageviews, bounces, duration_s, target` 与 Python 独立复算差 ≤ 1e-6；`bounceRate, avgDuration, pagesPerSession, subRate, attain` 同 | verify.py metrics parity checks |
| Q2 | `trend()` 12 点、`channelBars()` 5 项、`deviceBars()` 3 项与 Python 独立复算一致 | verify.py trend / bar parity |
| Q3 | `funnelSteps()` 4 级与 `topPages()` 排序与浏览量均与 Python 独立复算一致 | verify.py funnel / topPages parity |
| Q4 | 数据恒等式：`pages_monthly` 全量 views 之和 = `daily` 全量 pageviews；120 个筛选组合下 `sessions` 有限 | verify.py dataset / stability checks |
| Q5 | 确定性：同一状态两次加载 1440×900 截图 SHA-256 相同 | verify.py determinism check |
| Q6 | `python tools/verify.py` 末行 `ALL CHECKS PASSED (n/n)` | verification-evidence.json |

## 反向检查

- 若任一指标由硬编码常量而非数据计算得出，或口径与 `data_dictionary.md` 不符，判否。
- 若筛选后 KPI、图表、表格未同步重算，判否。
- 若页面依赖外链字体、CDN、图片或外部脚本，判否。
- 若参考图与参考成品截图不一致，或复验脚本以假断言代替独立复算，判否。
