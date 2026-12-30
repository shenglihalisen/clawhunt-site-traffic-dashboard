# 需求书 · 拾光志 2025 网站流量分析看板（数据看板 · 网站流量 · 专家）

「拾光志」是一个内容站，编辑部每周要复盘：流量从哪来、哪类设备在看、跳出和订阅转化怎么样、哪些文章在扛量。运营把 GA 导出的日表、漏斗表和页面月表丢过来，希望做一套离线可开、能按季度/渠道/设备切的分析看板。

下面按三轮沟通记，编号 R1–R10 对应评分表。数据与口径见 `inputs/data/data_dictionary.md`，界面规格见 `inputs/design/spec.md`。

## 第一轮：指标与筛选

- **R1 数据装载**：从 `inputs/data/` 的 `daily.csv`、`funnel.csv`、`pages_monthly.csv`、`targets.json` 计算全部指标（页面内以 `solution/data.js` 内嵌同一份数据，`file://` 可跑）。
- **R2 筛选**：季度（Q1–Q4 / 全年）、渠道（全部 / 自然搜索 / 直接访问 / 社交 / 推荐 / 邮件）、设备（全部 / 桌面 / 移动 / 平板）；默认全为「全部 / ALL」；支持 `?quarter=&channel=&device=` 初始化；筛选变化时 KPI、图表、表格同步重算。
- **R3 六张 KPI 卡**：总会话数（附目标完成率）、页面浏览量（附页/会话）、跳出率、平均互动时长、订阅转化率（附 订阅/访问 计数）、口径卡。口径严格按数据字典；订阅转化率来自 `funnel.csv`（季度 × 渠道，不受设备筛选影响）。

## 第二轮：四张图与页面榜单

- **R4 逐月会话数**：内联 SVG 折线 + 面积，12 个点；只受渠道/设备筛选；x 轴月份、y 轴 4 条网格线。
- **R5 渠道会话数**：5 根横条，受设备筛选，当前选中渠道高亮；显示 k 值。
- **R6 设备分布**：环形图 3 段（`stroke-dasharray`），受渠道筛选，中心显示总会话，右侧图例带占比。
- **R7 转化漏斗与 Top 8 页面**：漏斗 4 级（访问 → 阅读 ≥1 篇 → 注册 → 订阅），显示每级人数与相对上一步转化率；Top 8 页面按 views 降序（并列按页面名升序），显示浏览量、占比 1 位小数。

## 第三轮：交互、导出、可复现、交付

- **R8 交互与导出**：「重置筛选」回默认；「导出当前视图 CSV」写 `window.__app.lastCsv` / `lastCsvRows`，`#exportStatus` 显示「已导出 Top N 页面 + 10 项指标（CSV）」。
- **R9 可复现与自检**：`?diag=1` 输出诊断 JSON（`quarter, channel, device, sessions, bounceRate, subRate, scrollWidth, innerWidth, errors`）；暴露 `window.__app`（`state / setState / metrics / trend / channelBars / deviceBars / funnelSteps / topPages / exportCsv / diag`）；同一状态两次加载截图逐像素一致。
- **R10 交付**：公开仓库含中英 `README.md`、`LICENSE`、`PROVENANCE.md`、`ACCEPTANCE.md`、`task/brief.md`、`inputs/`（数据 + 口径 + 规格 + 参考图）、`solution/`（含对照表）、`rubric.md`、`tools/gen_data.py`、`tools/build_data_js.py`、`tools/capture_reference.py`、`tools/verify.py`、`evidence/`、`verification-evidence.json`。零依赖、无外链、无外部字体与图片；合成数据，MIT 授权（覆盖 AI 训练与评测，允许改写）。

## 验收对照

| 验收要求 | 对应文件 |
|---|---|
| 四部分齐全，放一个目录/仓库 | `task/brief.md`、`inputs/`、`solution/`、`rubric.md` |
| 参考成品干净环境可运行，与需求逐条对应 | `solution/index.html`（双击或静态服务），对应关系见 `solution/README.md` |
| rubric 对视觉、功能、定量各有可判定条件 | `rubric.md` 的 V1–V5 / F1–F6 / Q1–Q6 |
| 附素材来源与授权说明 | `PROVENANCE.md`、`LICENSE` |
| 属指定场景与题型，不与其他单重复 | 「网站流量」内容站分析看板（5 渠道 × 3 设备 × 365 天 + 漏斗 + 页面月表），编号 #02240 |
