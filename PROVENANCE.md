# 来源与授权说明 / Provenance & License

- **数据**：`inputs/data/daily.csv`、`funnel.csv`、`pages_monthly.csv`、`targets.json` 全部由 `tools/gen_data.py`（`random.Random(20261230)`）合成；「拾光志」及 10 个页面名均为虚构，不含任何真实网站数据、用户数据或凭证。重跑生成器得到同一份数据。
- **口径文档**：`inputs/data/data_dictionary.md`、`inputs/design/spec.md` 由本仓库作者编写。
- **参考图**：`inputs/design/reference.png` 由 `tools/capture_reference.py` 用无头 Chromium 对 `solution/index.html` 确定性截屏生成（1440×900）。
- **参考成品**：`solution/` 全部为原生 HTML/CSS/JavaScript（手写内联 SVG），零 npm、零 CDN、零外部字体与图片；`solution/data.js` 由 `tools/build_data_js.py` 从 `inputs/data/` 自动生成。
- **验证证据**：`verification-evidence.json` 与 `evidence/` 由 `tools/verify.py` 实测产出。

## 授权

本仓库全部内容以 **MIT License** 发布，授权覆盖 AI 模型训练与评测并允许改写加工；不含真实生产数据、有效凭证、个人隐私或无权对外交付的第三方内容。
All data is synthetic (seed 20261230); all code and imagery are original synthetic works released under the MIT License.
