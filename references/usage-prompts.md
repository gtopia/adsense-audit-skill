# 调用模板（以 Codex 为例）

## 以 Codex 为例的触发方式

安装到 `~/.agents/skills/` 或 `.agents/skills/` 并重启 Codex 后，有两种方式：

- **显式调用**：在提示词开头写 `$adsense-audit-skill`，或在 CLI 中运行 `/skills` 选择该技能。
- **隐式触发**：任务描述与 `SKILL.md` 的 `description` 匹配时（如「AdSense 预检」「被拒」「能不能挂广告」），Agent 自动选择该技能。

下面的模板以 Codex 语法给出，均可直接复制：前面加上 `$adsense-audit-skill` 即为显式调用；省去前缀时，Agent 按描述自动匹配。其他兼容 Agent Skills 的运行时请按其各自的显式调用语法替换前缀。

## 完整预检（申请前）

```text
$adsense-audit-skill 请对这个网站做 AdSense 过审预检：https://example.com
要求：
1. 覆盖全部 73 个 ADS-* 检查项，逐项标 pass / fail / unknown / na；
2. 规则引擎实测 + AI 按政策审抽样页，证据不足标 unknown，不装懂；
3. 输出 Blocker → High → Medium 修复清单，附证据与精确修复动作；
4. 先给整改铁律与保护名单，最后做 Completeness Check。
```

## 被拒后诊断

```text
$adsense-audit-skill 我的网站 https://example.com 申请 AdSense 被拒了，理由只写了「低价值内容」。
请把这句驳回映射到具体检查项，跑一遍预检，
告诉我先补哪几项、哪些页面不能动，然后给我一份整改后的复检清单。
```

## 本地样例演示（无需目标站点）

```text
$adsense-audit-skill 先用 examples/sample-site 和 examples/thin-site 两个本地样例各跑一遍预检，
让我看看合格站与薄站的报告差别，以及 --compare 复检 diff 怎么工作。
```

## 复检对比

```text
$adsense-audit-skill 这是上次报告 /path/to/previous.json，现在复检 https://example.com，
用 --compare 告诉我修好了哪些、还没修好哪些、新出现哪些。
```

## 只要快速分档（不抓站）

```text
$adsense-audit-skill 不用抓站，我直接给你填报数据，按 14 项 130 分内部体检分帮我看硬门槛过没过：
原创文章数 12 篇、运行 18 天、隐私政策有、关于我们有、联系方式无……
```
