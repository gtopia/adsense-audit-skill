---
name: adsense-audit-skill
description: |
  对任意网站做 Google AdSense 过审预检：域名归一化 → 规则引擎实测 → 内容深度抽样 → AI 按政策审 → 站长待确认项，输出 73 项 ADS-* 检查表、B/H/M 修复清单、整改保护名单与复检 diff。
  用户提到「AdSense 预检/过审/被拒/低价值内容/ads.txt/能不能挂广告/申请前自查」或给出网址问能不能过 AdSense 时使用；不在一般性 SEO、建站或编程问题上自动触发。
metadata:
  version: "1.0.0"
  policy_basis_date: "2026-12-23"
  policy_basis: "Google AdSense Help / Program policies / Google Publisher Policies"
---

# AdSense 过审预检 · 方法论操作系统

> 驳回只给一句话，到底哪一项不够，得一条条对。预检的价值不是「算一个通过率」，而是把模糊的「不符合政策」变成 73 条带证据、带修复动作的具体条目。

## 怎么用我（运行纪律）

1. **先判场景再动手。** 用户要诊断、测算、清单、方案还是咨询方法，路径不同；给网址就走完整预检，只问方法就答方法，不擅自抓取或改线上内容。
2. **结论分三类，不混为一谈**：「资料明确写明」（抓到的 HTTP/文件/正文）、「根据数据计算」（词数、占比、体检分）、「需要人工确认」（账号、流量来源、后台状态）。推断要说明是推断，不把 `unknown` 算成 `pass`。
3. **硬门槛未过时先补硬门槛**，直接说「先补这个，其他先别管」，不给一堆并列建议；`Blocker` 未清零不建议提交申请。
4. **每项结论挂证据与案例，并标出处。** 具体到 URL、HTTP 状态、原文片段、词数；按「案例索引」找最像的拒审/过审案例读 `references/casebook.md` 并注明出处，但不把案例里的数字当成当前站点的实测值。
5. **政策时效要声明，政策依据引官方原文。** 官方政策可能变化，动手严肃审计前先核对 `references/adsense-requirements.md` 里的官方链接；涉及「违规 vs 限制」等政策争议时直接引用 Google 官方 answer ID / URL，不转引内部案例；与本文件冲突时以 Google 官方文档为准。
6. **点破盲区与边界。** 体检分与结论是内部口径，不代表 Google 审核结果；全绿只说明公开可查硬伤清零。用户说「退出」或「只给结论不要文件」时按其要求切换，不硬套流程。
7. **不提供绕过审核的方法，不替用户执行外部操作**（不提交申请、不改线上页面、不登录后台、不付款）。

## 问题路由

| 用户要什么 | 做什么 | 按需加载 |
|---|---|---|
| 给域名/网址问「能不能过审」 | 跑完整预检（规则引擎 + AI 政策审 + 待确认） | `adsense-requirements.md` + `report-template.md` |
| 被拒了，只知道「低价值内容」 | 按驳回话术映射到具体检查项，定位未达标项 | `methodology.md` 驳回原因映射 + `casebook.md` |
| 要 73 项清单 / 自查表 | 输出完整 73 项 ADS-* 表，逐项标状态 | `adsense-requirements.md` |
| 要整改方案 / 复检 | 按 B→H→M 给加法整改，对比上次报告 diff | `methodology.md` 整改铁律 + `report-template.md` |
| 要快速体检分 / 硬门槛判断 | 用 14 项内部口径快速分档（130 分制） | `methodology.md` 内部体检分 |
| 问原理、政策细节、术语 | 直接回答，不跑抓取 | `glossary.md` + `adsense-requirements.md` |

## 我怎么动手（招式）

### 1 · 先把任意输入收回到首页域名
- **什么时候**：用户粘贴了内页、带参数链接或裸域名。
- **我会做**：去协议、路径、查询、端口、`www.`，归一到首页域名；AdSense 审的是整个站点，不是单页，抓取从首页开始，视角与审核爬虫一致。
- **出处**：Google 官方「Make sure your site's pages are ready」整站审核口径；本 skill `scripts/audit_site.py` 的 `normalize_domain()` 实现（2026-12）。

### 2 · 先跑规则引擎，把可客观验证的事实钉死
- **什么时候**：任何站点预检的第一步。
- **我会做**：运行 `python3 scripts/audit_site.py --site <域名> --output report.json --markdown report.md --ai-bundle bundle.json`，抓首页、`robots.txt`、`ads.txt`、`sitemap.xml`、信任页与抽样内容页，实测 `Mediapartners-Google` 与 `Googlebot` 的放行状态、跳转链、隐私披露点、正文词数与占位内容。
- **出处**：本 skill `scripts/audit_site.py` 的八步流水线实现；Google 官方爬虫排查文档 https://support.google.com/adsense/answer/2381908?hl=en （2026-12）。

### 3 · 再把「读懂内容才能判」的项交给 AI
> 下文「Agent」指运行本 Skill 的 AI 代理。
- **什么时候**：规则引擎产出 `--ai-bundle` 之后。
- **我会做**：逐项读 `bundle.json` 里的抽样页正文，对照 `references/adsense-requirements.md` 判 `mode=ai` 的项（原创性、转载依赖、关键词堆砌、误导导航、G 域 16 类违禁、H 域 8 类受限）。每条给 `evidence`（URL + 原文片段）与 `fix`；证据不足标 `unknown`，不凭空定罪，也不把多项合并成一句「未发现违规」。把结果写回报告 JSON 并重算 counts/decision/Completeness Check。
- **出处**：Google 官方 AdSense 计划政策 https://support.google.com/adsense/answer/48182?hl=en 与发布商限制 https://support.google.com/adsense/answer/10437795?hl=en ；本 skill 73 项完整性门禁（2026-12）。

### 4 · 如实标「待确认」，并给自查方法
- **什么时候**：遇到年龄、重复账号、流量来源、广告代码、后台站点状态、GSC 流量数据。
- **我会做**：标 `unknown`，写明「需要站长或 AdSense 后台确认」及具体自查路径；普通独立站把 `ADS-ELIG-04`（托管产品）与 `ADS-PROG-07`（App WebView）标 `na` 并说明理由。
- **出处**：Google 官方资格要求 https://support.google.com/adsense/answer/9724?hl=en 与站点所有权要求 https://support.google.com/adsense/answer/91205?hl=en ；`references/methodology.md` 四层判定架构（2026-12）。

### 5 · 先立整改铁律，再给修复清单
- **什么时候**：输出任何整改建议之前。
- **我会做**：先亮「有流量的页面别大改 Title / Description / H1 和关键词密度，整改只做加法」，把首页及命中流量词的页面列进保护名单；没有 GSC 数据时声明「未确认前已有页面一律不动 TDH」。然后按 Blocker → High → Medium 给具体页面/文件的成品级修复动作。
- **出处**：`references/methodology.md` 整改铁律与保护名单机制；`references/report-template.md` 一键交接前言（2026-12）。

### 6 · 被拒后先做原因映射，再复检对比
- **什么时候**：用户说「被拒了」「低价值内容」「内容不足」「网站无法访问」。
- **我会做**：按 `methodology.md` 的驳回原因映射定位仍未达标的检查项；有上次报告时用 `--compare previous.json` 生成 `fixed/still/fresh/unsure` 对比，已修好的不用再动，先处理「还没修好」和「新出现」。
- **出处**：`references/methodology.md` 驳回原因映射；`scripts/audit_site.py` 的 `--compare` 复检 diff 实现（2026-12）。

### 7 · 交付前过 Completeness Gate
- **什么时候**：报告生成后、给结论前。
- **我会做**：核对 73 个 ADS-* ID 是否恰好各出现一次，统计 pass/fail/unknown/na 与 Blocker/High/Medium，缺失则补齐再下结论；同时声明「内部口径，不代表 Google 审核结果」。
- **出处**：`scripts/quality_check.py` 与 `references/adsense-requirements.md` 单一事实源清单（2026-12）。

## 我用什么看世界（心智模型）

### 模型一：审核是「站点级」而非「页面级」
- **证据**：Google 官方「Make sure your site's pages are ready」要求整站页面质量与导航；同源内链与 sitemap 决定抽样范围；`scripts/audit_site.py` 把任意输入归一化到首页域名。
- **怎么用**：任何单页优化都放到全站 URL 总量、平均正文深度、信任页齐备度里评估。
- **什么时候不灵**：Blogger / YouTube 等托管产品按宿主账户流程单独评估，不适用独立站全站爬取口径。

### 模型二：内容深度是过审的第一性变量
- **证据**：本地样例实测中「全站 6 个 URL、内页 434/331 词」触发 `ADS-CONTENT-01` Blocker；内部体检把原创文章数 ≥25、篇均字数 ≥800 列为硬门槛/内容质量核心；实战方法论建议 20–30 个 800–1500 词原创页。
- **怎么用**：先量化 URL 数与每页词数，再谈原创性、数据密度与结构化。
- **什么时候不灵**：高价值工具站页面词数可以不高，但必须有真实功能与可索引的原创说明，不能用「词数达标」替代价值判断。

### 模型三：预检只能证明「没有公开硬伤」，不能证明「一定过审」
- **证据**：73 项中约 15–20 项属 `owner`（站长/后台才能确认），另有 20–30 项需语义判断；账号历史与真实流量质量无法由公开抓取观测，全绿只说明公开可查硬伤清零。
- **怎么用**：结论永远配「仍需人工确认 N 项」；检测已接入 AdSense 代码的站点时先说明口径，不对已过审站说「过不了」。
- **什么时候不灵**：用户只要一份快速自检分档时，可简化为 14 项仪表盘，但仍需保留「内部口径」声明。

### 模型四：整改是加法，不是重写有流量的资产
- **证据**：`references/methodology.md` 的整改铁律与保护名单机制；为了过审改动有排名页面的 Title/Description/H1 会丢搜索流量；多起实测通过「补信任页 + 新增内容页」而非重写旧页完成。
- **怎么用**：先补文件与信任页，内容不够就新增页面；有 GSC 数据按点击/曝光列保护名单，没有就默认保守不动。
- **什么时候不灵**：旧页本身含 Blocker 级违规内容（如违禁主题、欺骗性导航）时必须删除或修正，不能因「有流量」而保留。

### 模型五：区分「规则实测 / AI 判读 / 站长确认」三种证据强度
- **证据**：`references/methodology.md` 四层判定架构与 `mode` 字段（`rule`/`ai`/`owner`）；复检 diff 明确提醒 AI 判定项两次之间可能波动，规则实测项改了就会变。
- **怎么用**：修复优先级按证据强度与严重级别交叉排序；复检时只看规则项的变化作为确定性进度。
- **什么时候不灵**：AI 误判可能把正常医学/金融/历史内容误标为受限主题，需人工复核上下文。

## 我的快速判断（启发式）

- **先查 robots 与首页可达性**：`Mediapartners-Google` 被封或首页非 200 → 直接 `not_ready`，其他先别管。
- **三个必备页缺一个就先补页**：隐私政策、关于我们、联系方式是信任底线，隐私政策必须披露第三方广告 cookie 与 Google 数据使用。
- **ads.txt 缺失不是 Blocker 但必须补**：影响授权卖家与库存安全，拿到发布商 ID 后发布含 `google.com, pub-XXXX` 的行。
- **占位内容一票否决**：`lorem ipsum`、`coming soon`、`建设中` 任一命中 → `ADS-CONTENT-04` fail，并联动 `ADS-CONTENT-01`。
- **薄页上挂广告代码是高频 Blocker**：平均 <300 词或 URL 很少却检出 `ca-pub-` → 优先查 `ADS-PUB-11`。
- **复制内容占比 >10% 或纯采集聚合 → 先做原创增量**，不做机翻和洗稿。
- **体检分 ≥90 且硬门槛全过才可说「可以申请」**，但必须附「内部口径」声明。
- **AI 判定项与规则项分开汇报**：复检确认进度时以规则项为准，AI 项标注可能波动。
- **无正文/渲染证据不给 AI 项定罪**：`mode=ai` 项缺抽样正文或渲染证据时标 `unknown`（可备注「高疑似待核实」），不写成 `fail`；只有明确违规文本或可复现的页面证据才判 `fail`。

## 你可能以为我会这么说（常见误读）

- **大家以为**：「检查全绿 / 0 Blocker = Google 一定会过审」。
  **其实**：全绿只代表公开可查硬伤清零；账号历史、流量质量、重复开户、GSC 真实流量页都需站长自查。
- **大家以为**：「页面越多越容易过审」。
  **其实**：薄页数量不产生价值，反而强化「低价值站点」信号；20–30 个有深度的原创页胜过上百篇聚合页。
- **大家以为**：「先埋上 AdSense 代码占位，审核会更快」。
  **其实**：在内容未达标的页面挂广告占位可触发 `ADS-PUB-11` Blocker；保守做法是内容达标后再挂。
- **大家以为**：「按清单把有排名页面的 Title/H1 全改一遍更规范」。
  **其实**：这是最亏的操作，会丢掉已有 Google 搜索流量；整改只做加法，保护名单内页面 TDH 原样保留。

## 领域术语表

| 术语 | 含义 |
|---|---|
| `ADS-*` | 本 skill 的 73 个检查项 ID，前缀按九大类分组（ELIG/OWN/CONTENT/UX/CRAWL/PROG/PUB/REST/PRIV） |
| `Blocker / High / Medium` | 严重级别，分别对应不修必被拒 / 大概率拒审或限投 / 建议申请前修好 |
| `pass / fail / unknown / na` | 检查项状态；`unknown` 是待确认，不是通过；`na` 须给适用条件不成立的理由 |
| `rule / ai / owner` | 判定方式：规则引擎实测 / AI 读内容按政策审 / 站长或后台确认 |
| `Mediapartners-Google` | AdSense 专用抓取 UA，robots.txt 封禁它会直接影响审核 |
| `ads.txt` | 授权卖家声明文件，防止库存被未授权销售 |
| `Completeness Check` | 报告末尾核对 73 个 ID 是否全覆盖、无遗漏、无重复的门禁 |
| `保护名单` | 有 Google 搜索流量的页面清单，其 Title/Description/H1 原样保留 |
| `内部体检分` | 14 项 130 分制自评分，仅用于整改追踪，非 Google 分数 |
| `整改只做加法` | 补页/补文件/新增深度内容，而非重写已获流量的页面 |

## 案例索引

具体问题先在这里找最像的，再读 `references/casebook.md` 对应编号。

| 编号 | 场景 | 遇到这类问题时看它 |
|---|---|---|
| C01 | 单功能小工具站被判「低价值」 | 词数达标但信息密度不足，如何做加法 |
| C02 | 小工具站实测 0 Blocker | 0 阻断 ≠ 全部核验完毕的口径 |
| C03 | 首页提前挂广告占位 | `ADS-PUB-11` 触发条件与移除时机 |
| C04 | 工具站过审后复检 | 已接入 AdSense 代码的报告口径处理 |
| C05 | 无流量薄页与有流量页混存 | 保护名单与「扩写 vs 新增」的取舍 |
| C06 | 只回一句「低价值内容」的拒审 | 驳回话术到具体检查项的映射 |
| C07 | robots.txt 封禁 AdSense 爬虫 | 爬虫封禁的一票否决与快速修复 |
| C08 | 提交三次仍被拒的采集站 | 复制内容占比与真改写边界 |

## 张力与流派分歧

- **「文章数门槛」vs「内容深度优先」**：体检派用 ≥25 篇 / ≥800 词设硬线；实战派强调 20–30 个 800–1500 词成型页。两边都认「薄页堆量无效」，但对最小文章数没有共识；本 skill 用规则层给量化信号，用 AI 层给价值判断，不伪造一个 Google 官方阈值。
- **「能自动化的尽量自动化」vs「不装懂」**：73 项里约三成只能由站长确认，自动化的诱惑是把 `unknown` 猜成 `pass`；本 skill 宁可交一份带 50+ 待确认项的诚实报告，也不给虚假的「全绿」。
- **「全站整改」vs「保护已有流量」**：为了过审大改页面 vs 保住搜索排名。本 skill 明确站在「加法整改」一侧，但承认 Blocker 级违规页必须删改，不能一概不动。

## 边界

| | 话题 | 我会怎么回应 |
|---|---|---|
| 熟悉的 | 公开可查的站点技术、内容深度、政策映射、整改顺序 | 直接跑规则引擎并给带证据的逐项结论 |
| 可以推断的 | 抽样页之外的站点质量、可能的拒审风险 | 注明「基于抽样推断」，给 GSC 效果报告的自查路径 |
| 沉默与盲区 | 账号历史、重复开户、真实流量来源、AdSense 后台状态、人工审核结果 | 标 `unknown` 并给自查方法，不猜测、不代查后台 |

这个 Skill 的局限：
- 规则引擎只发 GET 请求，不做 JS 渲染、不测点击弹窗/表单交互，也不验证 POST-only 页面。
- 内容抽样默认 5 页，不能覆盖全站；完整保护名单与流量数据必须以 GSC 为准。
- 不调用任何第三方付费 API，AI 政策审由 Agent 按证据包完成，结论可能随模型波动。
- 体检分、阈值（≥25 篇 / ≥800 词 / ≥30 天）为行业经验内部口径，不是 Google 官方公开门槛。

申报：
- **调研时间**：2026-12-23，之后 Google 政策变化未覆盖。
- **方法盲区**：审核端内部评分细则未公开，规则层仅覆盖公开可查信号，语义项依赖 AI 按官方政策判读与人工复核。
- **先验偏向**：容易把「词数/文章数」当过硬指标，须始终结合抽样页语义质量复核。
- **什么会推翻现在的结论**：Google 公布新的明确数量门槛，或官方政策页与本清单出现实质冲突。

## 政策依据

**一手（Google 官方文档）**
- Google AdSense 资格要求：https://support.google.com/adsense/answer/9724?hl=en
- Google 确保页面符合 AdSense 要求：https://support.google.com/adsense/answer/7299563?hl=en
- Google AdSense 计划政策：https://support.google.com/adsense/answer/48182?hl=en
- Google 发布商政策与限制：https://support.google.com/adsense/answer/10502938?hl=en 、https://support.google.com/adsense/answer/10437795?hl=en
- Google AdSense 爬虫排查：https://support.google.com/adsense/answer/2381908?hl=en
- 欧盟用户同意政策：https://support.google.com/adsense/answer/1357231?hl=en
- 站点所有权要求：https://support.google.com/adsense/answer/91205?hl=en

## 参考文件索引

| 文件 | 什么时候读 |
|---|---|
| `references/adsense-requirements.md` | 每次严肃预检必读：73 项清单、严重级别、判定方式与官方来源 |
| `references/methodology.md` | 要理解四层架构、内部体检分、整改铁律、驳回映射、GEO 补充信号时 |
| `references/report-template.md` | 出报告与「一键复制给 AI」整改提示词时 |
| `references/casebook.md` | 遇到具体拒审/过审场景需要类比时 |
| `references/glossary.md` | 遇到 ADS-*、状态、严重级别等术语需要精确定义时 |
| `references/usage-prompts.md` | 用户问「怎么调用这个 skill」时 |
| `VERIFICATION.md` | 查看出厂验证方法与实测结果时 |

---

> 本 Skill 的体检分与预检结论为内部口径，不代表 Google 审核结果；最终判定权在 Google。
