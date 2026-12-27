<p align="right">🌐 <a href="README.md"><b>← 简体中文</b></a> · <b>English</b></p>

<div align="center">

# adsense-audit-skill

<p align="center">
  An Agent Skill and offline rule engine for Google AdSense site readiness checks<br/>
  Turning a vague "policy violation" into 73 concrete, evidence-backed, actionable items
</p>

[![skills.sh](https://skills.sh/b/gtopia/adsense-audit-skill)](https://skills.sh/gtopia/adsense-audit-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Standard-green)](https://agentskills.io)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Standard%20Library%20Only-brightgreen)](#quick-start)

</div>

---

## Why this exists

AdSense rejections usually arrive as a single line — "low-value content" or "not in compliance with policy" — leaving site owners to guess whether to add words, publish trust pages, remove ad placeholders, or fix `robots.txt`. This Skill breaks site readiness into **73 unique `ADS-*` checks across nine categories**, evaluated in four layers: **rule-engine verification → content-depth sampling → AI policy review → publisher-only confirmation**.

What you get:

- Per-item evidence (URL, HTTP status, text snippets, word counts) and production-ready fix actions
- A `ready` / `fixes` / `not_ready` decision with a Blocker / High / Medium fix list
- A protection-list rule: don't rewrite Title / Description / H1 on pages that already rank; remediation is additive
- Re-audit `diff` against a previous report (`fixed` / `still` / `fresh` / `unsure`)
- Honest boundaries: roughly a third of checks can only be confirmed by the publisher or inside the AdSense dashboard, so `unknown` is never counted as `pass`

> All scores and conclusions are internal heuristics, not Google's verdict. Google has the final say.

## Key capabilities

| Capability | Details |
|---|---|
| **73-item single source of truth** | `references/adsense-requirements.md` defines 73 unique `ADS-*` IDs in nine categories; used by both the script and the report, with a completeness gate |
| **Zero-dependency rule engine** | `scripts/audit_site.py` uses only the Python standard library to check homepage reachability, redirect chains, `robots.txt` (including `Mediapartners-Google`), `ads.txt`, `sitemap.xml`, trust pages, privacy disclosures, sampled word counts, and placeholder text |
| **AI evidence bundle** | `--ai-bundle` exports sampled page text and pending `mode=ai` items so the Agent can judge them against policy with cited evidence; insufficient evidence stays `unknown` |
| **Rejection-reason mapping** | Maps generic rejection messages ("low-value content", "insufficient content", "site unavailable") to specific checks with a B → H → M remediation order |
| **Re-audit diff** | `--compare previous.json` reports `fixed / still / fresh / unsure` so you only work on what is unresolved or newly introduced |
| **Internal health score** | A 14-item, 130-point quick triage including experience-derived lines such as ≥25 original articles, ≥30 days online, three required trust pages, ≤10% copied content, ≥800 words per article (not official Google thresholds) |

## Quick start

### 1. Install as an Agent Skill

Based on the open [Agent Skills](https://agentskills.io) protocol; runs in Claude Code, Codex, Cursor, Trae, WorkBuddy, Gemini CLI, Cline, OpenCode, and other compatible agents.

**Option A: Ask your agent to install it (simplest, cross-runtime)**

Open the agent you are using and send:

```text
Install this skill for me: https://github.com/gtopia/adsense-audit-skill
```

Or in Chinese (the exact phrase many agents recognize):

```text
帮我安装这个 skill：https://github.com/gtopia/adsense-audit-skill
```

The agent installs it into its own skills directory.

**Option B: `skills` CLI (recommended, targets a specific agent)**

```bash
npx skills add gtopia/adsense-audit-skill
```

By default it detects your current agent. To choose targets explicitly, pass `-a / --agent` (multiple values allowed, `*` for all; add `-g` for user-level and `-y` to skip prompts):

```bash
npx skills add gtopia/adsense-audit-skill -a claude-code
npx skills add gtopia/adsense-audit-skill -a codex cursor
npx skills add gtopia/adsense-audit-skill -a '*' -g -y
```

Common agent IDs and user-level skill paths:

| Agent | `-a` value | User-level path |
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
| Trae (Global) | `trae` | `~/.trae/skills/` |
| Trae CN | `trae-cn` | `~/.trae-cn/skills/` |
| Lingma (Tongyi Lingma) | `lingma` | `~/.lingma/skills/` |
| Qoder CN | `qoder-cn` | `~/.agents/skills/` |
| Kimi Code CLI | `kimi-code-cli` | `~/.agents/skills/` |

For Trae, distinguish the two editions: `-a trae` for Global and `-a trae-cn` for the China edition. Both use `.trae/skills/` at project level, while their user-level paths are `~/.trae/skills/` and `~/.trae-cn/skills/` respectively.

See the [supported agents list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) for more; `--skill` is unnecessary for a single-skill repository.

**Option C: Copy into your skills directory**

Copy this repository into your Agent runtime's skills directory:

```bash
# Generic user-level (available globally)
cp -R adsense-audit-skill ~/.agents/skills/

# Or generic project-level (shared with the team)
cp -R adsense-audit-skill .agents/skills/

# Claude Code user-level example
cp -R adsense-audit-skill ~/.claude/skills/
```

Restart your Agent to pick up the new skill. Then invoke it explicitly with `$adsense-audit-skill` or trigger it in natural language:

> $adsense-audit-skill Pre-check my site example.com before applying for AdSense.  
> $adsense-audit-skill My application was rejected for "low-value content" — find which checks failed and give me a fix order.

The `description` uses narrow triggering: it activates on AdSense pre-check / approval / rejection / `ads.txt` / ad-readiness questions, and stays quiet on generic SEO, web-building, or programming tasks.

### 2. Run the rule engine directly

```bash
python3 scripts/audit_site.py --site example.com \
  --output report.json \
  --markdown report.md \
  --ai-bundle bundle.json
```

Compare against a previous audit:

```bash
python3 scripts/audit_site.py --site example.com \
  --compare report.json \
  --output report-v2.json \
  --markdown report-v2.md
```

Common flags:

| Flag | Purpose |
|---|---|
| `--site` | Domain or homepage URL; any inner-page input is normalized to the homepage domain |
| `--output` | Path to the full 73-item JSON report |
| `--markdown` | Path to the human-readable Markdown report |
| `--ai-bundle` | Export `mode=ai` items plus sampled page text for policy review by the Agent |
| `--compare` | Previous report JSON for re-audit diff |
| `--sample-limit` | Number of sampled content pages (default 5) |
| `--timeout` | Per-request timeout in seconds (default 12) |
| `--start-path` | Starting path (useful for sub-path local test servers) |

### 3. Report structure

The JSON report contains `decision`, `counts`, `items` (73 entries with `id/sev/mode/status/label/evidence/fix`), `tech`, `trust`, `samples`, `fixList`, `diff` (on re-audit), and `completeness`. The Markdown report is sorted Blocker → High → Medium and includes the remediation rules and protection-list guidance.

## Project layout

```text
adsense-audit-skill/
├── SKILL.md                      # Core manual: discipline, moves, mental models, heuristics, boundaries
├── README.md / README_EN.md      # Chinese / English docs
├── LICENSE                       # MIT
├── CONTRIBUTING.md               # Contribution guide
├── VERIFICATION.md               # Validation method and measured results
├── references/
│   ├── adsense-requirements.md   # 73 ADS-* checks + official Google policy links
│   ├── methodology.md            # 4-layer architecture, 8-step pipeline, health score, remediation rules
│   ├── casebook.md               # 8 case cards
│   ├── glossary.md               # Domain glossary
│   ├── report-template.md        # Report template and "copy for AI" prompt
│   └── usage-prompts.md          # Invocation templates
├── scripts/
│   ├── audit_site.py             # Zero-dependency rule engine
│   ├── quality_check.py          # Required files, 73-item completeness, and hygiene checks
│   └── generate_release_notes.py # Generates release notes from commits
├── examples/
│   ├── make_fixtures.py          # Generates a compliant site and a thin site
│   ├── sample-site/              # Compliant fixture
│   └── thin-site/                # Thin-site fixture
└── .github/workflows/
    ├── ci.yml                    # CI: quality check + fixture end-to-end run
    └── release.yml               # Tag push: validate version, generate & publish release notes
```

## Local verification

```bash
# 1. Check required files, 73-item completeness, and public information hygiene
python3 scripts/quality_check.py

# 2. Generate two local fixture sites (compliant / thin) in a temp dir to avoid modifying repo fixtures
python3 examples/make_fixtures.py --out /tmp/adsense-fixtures http://127.0.0.1:8766

# 3. Serve the fixture root and run the rule engine
cd /tmp/adsense-fixtures/sample-site && python3 -m http.server 8766 --bind 127.0.0.1
python3 scripts/audit_site.py --site http://127.0.0.1:8766 --output /tmp/good.json --markdown /tmp/good.md
```

See [VERIFICATION.md](VERIFICATION.md) for measured results and known limitations.

## Policy basis

All policy judgments defer to official Google documentation. Key links are collected in `references/adsense-requirements.md` and the "Policy Basis" section of `SKILL.md`:

- [AdSense eligibility requirements](https://support.google.com/adsense/answer/9724?hl=en)
- [Make sure your site's pages are ready](https://support.google.com/adsense/answer/7299563?hl=en)
- [AdSense Program Policies](https://support.google.com/adsense/answer/48182?hl=en)
- [Google Publisher Policies](https://support.google.com/adsense/answer/10502938?hl=en)
- [Google Publisher Restrictions](https://support.google.com/adsense/answer/10437795?hl=en)

Policies can change; if official documentation conflicts with this repository, Google's documentation wins.

## Boundaries and disclaimer

- No methods for circumventing review; no submitting applications, editing live pages, or accessing dashboards on your behalf.
- The rule engine issues GET requests only — no JS rendering, no click/popup/form interaction tests, no POST-only endpoints; content sampling defaults to 5 pages.
- AI policy review is performed by the Agent from the evidence bundle and may vary across models or runs; use rule-verified items to track deterministic progress.
- Health scores, word-count lines, and article-count lines are internal industry heuristics, not published Google thresholds.
- This tool neither guarantees approval nor predicts account enforcement. Google has the final say.

## Contributing

Issues and PRs are welcome — please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## License

[MIT](LICENSE) © 2026 秋池(https://github.com/gtopia)
