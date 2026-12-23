# 更新日志

本项目的重要变更记录如下。

## 1.0.0（2026-12-23）

### 新增

- 九大类共 73 项 `ADS-*` 检查清单，以 `references/adsense-requirements.md` 为单一事实源，附 Google 官方政策链接。
- 零依赖 Python 规则引擎 `scripts/audit_site.py`：域名归一化、`robots.txt` / `ads.txt` / `sitemap.xml` 核验、信任页与隐私披露点检查、内容抽样、AI 证据包导出（`--ai-bundle`）与复检对比（`--compare`）。
- 核心 `SKILL.md`：运行纪律、7 个招式、5 个心智模型、启发式、常见误读、术语表、案例索引、张力与边界声明。
- 参考资料集：方法论、案例库（8 张案例卡）、术语表、报告模板、调用提示词。
- 本地测试样例（`examples/make_fixtures.py`、合规站与薄站）与机检脚本 `scripts/quality_check.py`。
- 中英文文档（`README.md`、`README_EN.md`）、MIT `LICENSE`、`.gitignore`、`CONTRIBUTING.md`、`VERIFICATION.md` 与 GitHub Actions CI。

