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
- 安装与调用文档：中英 README 补充 `skills` CLI 推荐安装方式与 Codex 手动安装/调用示例，加入 `skills.sh` 收录徽章与版权信息，统一 `Agent` 术语口径。
- 开源工程化：机检排除本地会话数据与 `tmp/` 临时目录；CI 覆盖 73 项完整性检查与合规站/薄站端到端断言。
- 发布自动化：`.github/workflows/release.yml` 与 `scripts/generate_release_notes.py` 按 commit 信息生成并维护 GitHub Release Notes，自动剔除 `Initial commit` 与成对 Revert，保留人工撰写的发布说明。

