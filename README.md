<p align="right">🌐 <b>简体中文</b> · <a href="README_EN.md"><b>English →</b></a></p>

<div align="center">

# adsense-audit-skill

<p align="center">
  Google AdSense 过审预检的 Agent Skill 与离线规则引擎<br/>
  把模糊的「不符合政策」拆成 73 条带证据、带修复动作的具体条目
</p>

[![skills.sh](https://skills.sh/b/gtopia/adsense-audit-skill)](https://skills.sh/gtopia/adsense-audit-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Standard-green)](https://agentskills.io)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Standard%20Library%20Only-brightgreen)](#快速开始)

</div>

---

## 为什么需要它

AdSense 驳回通常只给一句「低价值内容」或「不符合政策」，站长不知道该改字数、补信任页、清广告占位，还是修 `robots.txt`。本 Skill 把审核要求拆成 **73 个唯一 `ADS-*` 检查项（九大类）**，按「规则引擎实测 → 内容深度抽样 → AI 按政策审 → 站长待确认」四层判定，给出：

- 逐项证据（URL、HTTP 状态、原文片段、词数）与成品级修复动作
- `ready` / `fixes` / `not_ready` 结论与 B/H/M 修复清单
- 整改保护名单铁律：有流量的页面不轻动 Title / Description / H1，整改只做加法
- 复检 `diff`：对比上次报告，区分 `fixed` / `still` / `fresh` / `unsure`
- 诚实边界：约三成检查项只能由站长或 AdSense 后台确认，不把 `unknown` 猜成 `pass`

> 体检分与预检结论均为内部口径，不代表 Google 审核结果；最终判定权在 Google。

## 核心能力

| 能力 | 说明 |
|---|---|
| **73 项单一事实源** | `references/adsense-requirements.md` 定义九大类 73 个唯一 `ADS-*` ID，脚本与报告共用，出厂门禁校验无遗漏无重复 |
| **零依赖规则引擎** | `scripts/audit_site.py` 仅用 Python 标准库，实测首页可达性、跳转链、`robots.txt`（含 `Mediapartners-Google`）、`ads.txt`、`sitemap.xml`、信任页、隐私披露点、抽样页词数与占位内容 |
| **AI 证据包交接** | `--ai-bundle` 输出抽样正文与待判 `mode=ai` 项；Agent 按政策逐项判读并附证据，证据不足不定罪 |
| **驳回原因映射** | 把「低价值内容」「内容不足」「网站无法访问」等笼统话术映射到具体检查项，给出 B→H→M 整改顺序 |
| **复检对比** | `--compare previous.json` 输出 `fixed/still/fresh/unsure`，只处理未修好与新增项 |
| **内部体检分** | 14 项 130 分制快速分档，含原创文章数 ≥25、运行 ≥30 天、三必备页、复制占比 ≤10%、篇均 ≥800 词等经验线（非官方门槛） |

## 快速开始

### 1. 安装为 Agent Skill

本 Skill 基于开放的 [Agent Skills](https://agentskills.io) 协议，可在 Claude Code、Codex、Cursor、Trae、WorkBuddy、Gemini CLI、Cline、OpenCode 等兼容 Agent 中运行。

**方式一：直接让 Agent 安装（最省事，跨 runtime）**

打开你正在用的 Agent，把下面这句发给它：

```text
帮我安装这个 skill：https://github.com/gtopia/adsense-audit-skill
```

Agent 会按自身技能目录约定完成安装。

**方式二：用 `skills` CLI 安装（推荐，可精确指定 Agent）**

```bash
npx skills add gtopia/adsense-audit-skill
```

默认自动识别当前 Agent；需要指定目标时加 `-a / --agent` 参数（可一次传多个，`*` 表示全部；配合 `-g` 装到用户级、`-y` 免交互）：

```bash
npx skills add gtopia/adsense-audit-skill -a claude-code
npx skills add gtopia/adsense-audit-skill -a codex cursor
npx skills add gtopia/adsense-audit-skill -a '*' -g -y
```

常用 Agent 的 `-a` 标识与用户级技能目录：

| Agent | `-a` 参数 | 用户级技能目录 |
|---|---|---|
| Claude Code | `claude-code` | `~/.claude/skills/` |
| Codex | `codex` | `~/.agents/skills/` |
| Cursor | `cursor` | `~/.agents/skills/` |
| Gemini CLI | `gemini-cli` | `~/.agents/skills/` |
| GitHub Copilot | `github-copilot` | `~/.agents/skills/` |
| Cline | `cline` | `~/.agents/skills/` |
| Windsurf | `windsurf` | `~/.agents/skills/` |
| OpenCode | `opencode` | `~/.agents/skills/` |
| OpenClaw | `openclaw` | `~/.openclaw/skills/` |
| Trae（国际版） | `trae` | `~/.trae/skills/` |
| Trae CN（国内版） | `trae-cn` | `~/.trae-cn/skills/` |
| 通义灵码 Lingma | `lingma` | `~/.lingma/skills/` |
| Qoder CN | `qoder-cn` | `~/.agents/skills/` |
| Kimi Code CLI | `kimi-code-cli` | `~/.agents/skills/` |

Trae 用户注意区分版本：国际版用 `-a trae`，国内版用 `-a trae-cn`；两者的项目级技能目录都是 `.trae/skills/`，用户级目录则分别是 `~/.trae/skills/` 与 `~/.trae-cn/skills/`。

更多 Agent 见 [skills CLI 支持列表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)；单 Skill 仓库无需再加 `--skill`。

**方式三：手动复制到技能目录**

把整个仓库目录复制到所用 Agent 运行时的技能目录：

```bash
# 通用用户级技能（全局可用）
cp -R adsense-audit-skill ~/.agents/skills/

# 或通用项目级技能（随仓库共享给团队）
cp -R adsense-audit-skill .agents/skills/

# Claude Code 用户级示例
cp -R adsense-audit-skill ~/.claude/skills/
```

重启所用 Agent 使新技能生效。之后可显式调用 `$adsense-audit-skill`，或直接用自然语言触发：

> $adsense-audit-skill 我的站 example.com 准备申请 AdSense，帮我做一次过审预检。  
> $adsense-audit-skill 申请被拒了，理由只有「低价值内容」，帮我定位是哪几项没过，并给整改顺序。

`description` 采用窄触发设计：只在 AdSense 预检 / 过审 / 被拒 / `ads.txt` / 能否挂广告等场景激活，不在一般 SEO、建站或编程问题上自动触发。

### 2. 直接运行规则引擎

```bash
python3 scripts/audit_site.py --site example.com \
  --output report.json \
  --markdown report.md \
  --ai-bundle bundle.json
```

复检时对比上次结果：

```bash
python3 scripts/audit_site.py --site example.com \
  --compare report.json \
  --output report-v2.json \
  --markdown report-v2.md
```

常用参数：

| 参数 | 说明 |
|---|---|
| `--site` | 域名或首页 URL，任意内页输入都会归一到首页域名 |
| `--output` | 完整 73 项报告 JSON 路径 |
| `--markdown` | 人类可读 Markdown 报告路径 |
| `--ai-bundle` | 导出 `mode=ai` 项与抽样页正文，供 Agent 按政策判读 |
| `--compare` | 上次报告 JSON，生成复检 diff |
| `--sample-limit` | 内容页抽样数量（默认 5） |
| `--timeout` | 单次请求超时秒数（默认 12） |
| `--start-path` | 指定起始路径（用于子路径部署的本地测试） |

### 3. 报告结构

JSON 报告包含 `decision`、`counts`、`items`（73 项，每项含 `id/sev/mode/status/label/evidence/fix`）、`tech`、`trust`、`samples`、`fixList`、`diff`（复检时）与 `completeness`。Markdown 报告按 Blocker → High → Medium 排序，附整改铁律与保护名单口径。

## 项目结构

```text
adsense-audit-skill/
├── SKILL.md                      # 核心运行手册：运行纪律、招式、心智模型、启发式、边界
├── README.md / README_EN.md      # 中英文说明
├── LICENSE                       # MIT
├── CONTRIBUTING.md               # 贡献指南
├── VERIFICATION.md               # 出厂验证方法与实测摘要
├── references/
│   ├── adsense-requirements.md   # 73 项 ADS-* 清单 + Google 官方政策链接
│   ├── methodology.md            # 四层架构、八步流水线、内部体检分、整改铁律、驳回映射
│   ├── casebook.md               # 8 张案例卡
│   ├── glossary.md               # 领域术语表
│   ├── report-template.md        # 报告模板与「一键复制给 AI」提示词
│   └── usage-prompts.md          # 调用模板
├── scripts/
│   ├── audit_site.py             # 零依赖规则引擎
│   ├── quality_check.py          # 必备件、73 项完整性与公开信息机检
│   └── generate_release_notes.py # 按 commit 生成 Release Notes
├── examples/
│   ├── make_fixtures.py          # 生成合规站 / 薄站两个本地测试样例
│   ├── sample-site/              # 合规样例站
│   └── thin-site/                # 薄站样例
└── .github/workflows/
    ├── ci.yml                    # CI：机检 + 样例站端到端验证
    └── release.yml               # 标签触发：校验版本、生成并发布 Release Notes
```

## 本地验证

```bash
# 1. 必备件、73 项完整性与公开信息检查
python3 scripts/quality_check.py

# 2. 生成两个本地样例站（合规站 / 薄站）到临时目录，避免改动仓库内样例
python3 examples/make_fixtures.py --out /tmp/adsense-fixtures http://127.0.0.1:8766

# 3. 启动静态服务并运行规则引擎
cd /tmp/adsense-fixtures/sample-site && python3 -m http.server 8766 --bind 127.0.0.1
python3 scripts/audit_site.py --site http://127.0.0.1:8766 --output /tmp/good.json --markdown /tmp/good.md
```

详细验证结果与已知局限见 [VERIFICATION.md](VERIFICATION.md)。

## 政策依据

所有政策判断以 Google 官方文档为准，关键链接集中列在 `references/adsense-requirements.md` 与 `SKILL.md` 的「政策依据」一节：

- [AdSense 资格要求](https://support.google.com/adsense/answer/9724?hl=en)
- [确保网站页面符合 AdSense 要求](https://support.google.com/adsense/answer/7299563?hl=en)
- [AdSense 计划政策](https://support.google.com/adsense/answer/48182?hl=en)
- [Google 发布商政策](https://support.google.com/adsense/answer/10502938?hl=en)
- [Google 发布商限制](https://support.google.com/adsense/answer/10437795?hl=en)

官方政策可能变化；如与本仓库内容冲突，以 Google 官方文档为准。

## 边界与免责

- 不提供绕过审核的方法，不代提交申请、不改线上页面、不登录后台。
- 规则引擎只发 GET 请求，不做 JS 渲染、不测点击弹窗/表单交互，也不验证 POST-only 页面；内容默认抽样 5 页。
- AI 政策审由 Agent 按证据包完成，结论可能随模型波动；复检进度以规则实测项为准。
- 体检分、篇均字数、文章数等阈值是行业经验内部口径，不是 Google 官方公开门槛。
- 本工具不保证过审，也不预测账号处置；最终判定权在 Google。

## 贡献

欢迎 Issue 与 PR，请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可

[MIT](LICENSE) © 2026 秋池(https://github.com/gtopia)
