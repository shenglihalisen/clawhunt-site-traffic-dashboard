# 打磨记录 / Improvement log

## 首发（2026-12-30，11052）

- 自带 a11y、README 截图 + 已知边界、ACCEPTANCE、120 组合稳定性断言。

## Round 2–4（2026-12-30 22:35）

- 修复转化漏斗后两级柱太短导致「注册 / 订阅」深色标签不可读的问题：步骤名移到柱上方浅色显示，右侧保留人数与相对转化率。
- 修复 390px 窄屏 KPI 副文案被 ellipsis 截断：允许换行。
- README 补 768 / 390 两档截图与 ACCEPTANCE 链接；verify 追加 3 条边界断言（非法 URL 回落、120 组合无 NaN/undefined/null、CSV 表头与行数），84 → 87 项全过。
