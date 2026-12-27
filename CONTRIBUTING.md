# 贡献指南 · Contributing

欢迎提交 Issue 与 Pull Request，共同维护这份 AdSense 过审预检 Skill。

## 贡献前须知

- 所有政策判断以 [Google 官方文档](references/adsense-requirements.md) 为准；内部体检分、字数/篇数阈值属于经验口径，不得写成「Google 官方要求」。
- 不接收任何绕过审核、伪造流量、规避政策检测的内容。
- 报告与 Skill 正文保持「不装懂」原则：证据不足标 `unknown`，不把 `unknown` 算成 `pass`，不预测账号处置。
- 提交内容不要包含私有站点数据、账号信息或第三方非官方来源标识。

## 开发环境

无需安装第三方依赖，Python 3.9+ 即可：

```bash
python3 scripts/quality_check.py
```

机检覆盖：frontmatter 与触发语、篇幅与本机绝对路径、运行纪律、招式/心智模型/启发式/案例索引齐备度、73 项唯一 ID 完整性、开源必备件与公开信息 hygiene。有 `✗` 时退出码为 1。

## 端到端验证

```bash
# 生成合规站与薄站样例到临时目录（不改动仓库内样例文件）
python3 examples/make_fixtures.py --out /tmp/adsense-fixtures http://127.0.0.1:8766

# 分别在两个样例根目录起静态服务
cd /tmp/adsense-fixtures/sample-site && python3 -m http.server 8766 --bind 127.0.0.1
cd /tmp/adsense-fixtures/thin-site && python3 -m http.server 8767 --bind 127.0.0.1

# 运行规则引擎（在仓库根目录）
python3 scripts/audit_site.py --site http://127.0.0.1:8766 --output /tmp/good.json --markdown /tmp/good.md
python3 scripts/audit_site.py --site http://127.0.0.1:8767 --output /tmp/thin.json --markdown /tmp/thin.md
python3 scripts/audit_site.py --site http://127.0.0.1:8766 --compare /tmp/thin.json --output /tmp/good2.json
```

预期：合规站 `ready`、薄站 `not_ready`（含 Blocker），复检 diff 正确识别已修复项。

## 常见改动怎么落点

| 改动 | 文件 |
|---|---|
| 新增/修改检查项、级别、判定方式 | `references/adsense-requirements.md`（唯一事实源，脚本会自动解析）；保持 73 个唯一 ID |
| 调整流程、阈值、整改铁律 | `references/methodology.md`，必要时同步 `SKILL.md` 的启发式 |
| 增加规则可测信号 | `scripts/audit_site.py`，并补充 `examples/make_fixtures.py` 的样例页 |
| 新增案例 | `references/casebook.md`，同时在 `SKILL.md`「案例索引」登记编号 |
| 修正官方政策链接 | `references/adsense-requirements.md` 与 `SKILL.md`「政策依据」 |

## PR 检查清单

- [ ] `python3 scripts/quality_check.py` 为 `0 ✗ / 0 !`
- [ ] 73 个 `ADS-*` ID 仍唯一且无遗漏
- [ ] 新规则在样例站或你自建的本地测试站上验证过
- [ ] 改动了中文文档时，同步更新 `README_EN.md` 对应段落
- [ ] 所有政策引用指向 Google 官方页面，内部口径明确标注为「内部口径」

## 提交信息与发布

`commit subject` 直接用于 GitHub Release Notes 的分类与生成（详见 `scripts/generate_release_notes.py`）。推荐用动词开头、一句话说清改了什么：

- 可选 Conventional Commits 前缀：`feat:` / `fix:` / `docs:` / `perf:` / `refactor:` / `ci:` / `chore:` / `test:`
- 也支持中英文自然语言，例如 `Update .gitignore`、`新增 ADS-CONT-01 检查项`、`修复复检 diff 误报`
- 发布说明按「新增能力 / 规则与检查项 / 问题修复 / 改进与统一 / 文档 / 质量与工程 / 其他变更」分组，并附 `CHANGELOG.md` 中对应版本的亮点段落；`Initial commit` 与成对 Revert 会被剔除

本地预览某个标签的发布说明：

```bash
python3 scripts/generate_release_notes.py --tag v1.0.0 --ref HEAD
python3 scripts/generate_release_notes.py --self-test
```

发布流程（无需 npm / 第三方依赖）：

1. 更新 `SKILL.md` frontmatter 的 `version` 与 `CHANGELOG.md` 的版本条目，提交至 `main`。
2. 打稳定 semver 标签并推送：`git tag v1.0.0 && git push origin v1.0.0`。
3. `release.yml` 校验标签版本与 `SKILL.md` 一致、标签提交在 `main` 上并通过机检，然后自动生成/发布 GitHub Release。
4. 需要刷新已有标签的发布说明时，可在 Actions 手动触发 `Release` 并填写 `tag`；已人工改写（不含自动生成标记）的 Release 不会被覆盖。
