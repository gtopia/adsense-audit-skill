#!/usr/bin/env python3
"""
AdSense 过审预检 · 规则引擎（Python 标准库实现，无需安装依赖）

用法:
    python3 audit_site.py --site example.com \
        --output report.json --markdown report.md --ai-bundle bundle.json \
        [--compare previous.json] [--sample-limit 5] [--timeout 12]

设计要点:
- 73 项清单从 references/adsense-requirements.md 解析，保证检查表完整性与单一事实源。
- 规则引擎只判客观可验证项；语义项(mode=ai)与站长/后台项(mode=owner)如实标 unknown，
  并输出 --ai-bundle 供 Agent 按政策原文完成 AI 审核，绝不把 unknown 伪装成 pass。
- 不绕过审核、不修改线上内容、不连接任何平台后台。
"""

import argparse
import html as html_lib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQ_FILE = ROOT / "references" / "adsense-requirements.md"

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
GOOGLEBOT_UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
MEDIAPARTNERS_UA = "Mediapartners-Google"

PLACEHOLDER_RX = re.compile(
    r"lorem\s+ipsum|dolor\s+sit\s+amet|coming\s+soon|under\s+construction|"
    r"site\s+is\s+being\s+built|placeholder|建设中|即将上线|施工中|占位内容|待补充|TODO",
    re.I,
)
PRIVACY_KEYWORDS = [
    ("third_party", r"third[- ]part(y|ies)|第三方"),
    ("cookies", r"cookie|cookies|Cookie"),
    ("google", r"google|谷歌"),
    ("beacon_ip", r"web\s+beacon|IP\s+address|设备标识|标识符|IP\s+地址"),
    ("data_use", r"personal\s+data|data\s+collection|share|collect|个人信息|数据收集|共享"),
    ("ads", r"advertis|ad\s+serving|广告|投放"),
]
CMP_RX = re.compile(
    r"cookiebot|onetrust|didomi|quantcast|consentmanager|google.*consent|"
    r"cookie[- ]?banner|cookie[- ]?consent|同意管理|cookie\s+consent",
    re.I,
)
ADSENSE_RX = re.compile(r"googlesyndication|adsbygoogle|ca-pub-\d+|pagead2\.googlesyndication", re.I)
SESSION_URL_RX = re.compile(r"(?:\?|&)(?:sid|session|phpsessid|jsessionid)=", re.I)
BLOCK_SIGNAL_RX = re.compile(r"just a moment|attention required|verify you are human|captcha|access denied|403 forbidden", re.I)


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts = []
        self.h1_parts = []
        self.meta_description = ""
        self.in_title = False
        self.in_h1 = False
        self.in_script_or_style = False
        self.text_parts = []
        self.links = []
        self.lang = ""
        self.has_viewport = False
        self.has_nav = False
        self.has_footer = False
        self.script_srcs = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "meta":
            if (a.get("name") or "").lower() == "description":
                self.meta_description = a.get("content", "")
            if (a.get("name") or "").lower() == "viewport":
                self.has_viewport = True
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.in_h1 = True
        if tag in ("script", "style"):
            self.in_script_or_style = True
            if tag == "script" and a.get("src"):
                self.script_srcs.append(a["src"])
        if tag == "a" and a.get("href"):
            self.links.append((a["href"], a.get("rel", "")))
        if tag == "nav":
            self.has_nav = True
        if tag == "footer":
            self.has_footer = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "h1":
            self.in_h1 = False
        if tag in ("script", "style"):
            self.in_script_or_style = False

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.in_h1:
            self.h1_parts.append(data)
        if not self.in_script_or_style:
            self.text_parts.append(data)

    @property
    def title(self):
        return " ".join("".join(self.title_parts).split())

    @property
    def h1(self):
        return " ".join("".join(self.h1_parts).split())

    @property
    def text(self):
        return " ".join(" ".join(self.text_parts).split())


def word_count(text):
    """中英混排正文词数：CJK 字符逐字计，拉丁词按词计。"""
    cjk = len(re.findall(r"[\u3400-\u9fff\u3040-\u30ff]", text))
    latin = len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", text))
    return cjk + latin


def normalize_domain(raw):
    s = (raw or "").strip()
    if not s:
        raise ValueError("请输入站点域名或 URL")
    if "://" not in s:
        s = "https://" + s
    p = urllib.parse.urlparse(s)
    host = p.netloc or ""
    if "@" in host:
        host = host.split("@")[-1]
    host = host.lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    # 保留非标准端口（便于本地 http.server 验证），去掉默认端口
    if ":" in host:
        host, port = host.rsplit(":", 1)
        if port not in ("80", "443"):
            host = host + ":" + port
    bare = host.split(":")[0]
    if not bare or "." not in bare:
        raise ValueError("无法从输入解析出有效域名：" + raw)
    return host


class Fetcher:
    def __init__(self, timeout=12, ua=BROWSER_UA):
        self.timeout = timeout
        self.ua = ua
        cj = CookieJar()
        self.redirect_handler = _RedirectTracker()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(cj), self.redirect_handler
        )

    def fetch(self, url, ua=None):
        ua = ua or self.ua
        self.redirect_handler.redirects = []
        req = urllib.request.Request(url, headers={
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml,text/plain,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
        })
        t0 = time.time()
        try:
            with self.opener.open(req, timeout=self.timeout) as resp:
                raw = resp.read(2 * 1024 * 1024)
                charset = resp.headers.get_content_charset() or "utf-8"
                text = raw.decode(charset, errors="replace")
                return {
                    "url": resp.geturl(),
                    "status": resp.status,
                    "headers": dict(resp.headers),
                    "body": text,
                    "redirects": list(self.redirect_handler.redirects),
                    "ms": int((time.time() - t0) * 1000),
                    "ok": True,
                }
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read(200 * 1024).decode("utf-8", errors="replace")
            except Exception:
                pass
            return {
                "url": url, "status": e.code, "headers": dict(e.headers), "body": body,
                "redirects": list(self.redirect_handler.redirects),
                "ms": int((time.time() - t0) * 1000), "ok": False,
            }
        except Exception as e:
            return {
                "url": url, "status": 0, "headers": {}, "body": "",
                "redirects": list(self.redirect_handler.redirects),
                "ms": int((time.time() - t0) * 1000), "ok": False, "error": str(e),
            }


class _RedirectTracker(urllib.request.HTTPRedirectHandler):
    def __init__(self):
        super().__init__()
        self.redirects = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.redirects.append({"from": req.full_url, "code": code, "to": newurl})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def parse_requirements():
    """从 references/adsense-requirements.md 解析 73 个 ADS-* 项（单一事实源）。"""
    if not REQ_FILE.exists():
        raise FileNotFoundError("找不到检查清单：" + str(REQ_FILE))
    lines = REQ_FILE.read_text(encoding="utf-8").splitlines()
    group = None
    items = []
    for line in lines:
        m = re.match(r"^##\s+([A-I])\s+(.+)$", line)
        if m:
            group = m.group(1)
            continue
        if not line.startswith("| ADS-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        iid = cells[0]
        # A-F / I: ID | 级别 | 方式 | 要求 | 实测/证据要点 | 修复动作
        # G / H:    ID | 要求 | 实测/证据要点
        if len(cells) >= 6 and re.match(r"^[BHMW]$", cells[1]):
            sev, mode, label, evidence_hint, fix_hint = cells[1], cells[2], cells[3], cells[4], cells[5]
        else:
            sev = "B" if group == "G" else "H"
            mode = "ai"
            label, evidence_hint, fix_hint = cells[1], cells[2], ""
        items.append({
            "id": iid, "group": group, "sev": sev, "mode": mode,
            "label": label, "evidence_hint": evidence_hint, "fix_hint": fix_hint,
        })
    if len(items) != 73 or len({x["id"] for x in items}) != 73:
        raise ValueError(f"检查清单应恰好 73 个唯一 ID，实际解析到 {len(items)} 个")
    return items


def parse_robots(body):
    directives = {"*": [], "Googlebot": [], "Mediapartners-Google": []}
    sitemaps = []
    ua = "*"
    for raw in body.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        kl = k.lower()
        if kl == "user-agent":
            ua = v
            directives.setdefault(ua, [])
        elif kl == "disallow":
            directives.setdefault(ua, []).append(v)
        elif kl == "sitemap":
            sitemaps.append(v)
    return directives, sitemaps


def parse_sitemap_urls(body):
    return [u.strip() for u in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", body, re.I)]


def resolve_url(base, href):
    if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
        return None
    try:
        return urllib.parse.urljoin(base, href.strip())
    except Exception:
        return None


def same_site(url, domain):
    try:
        h = (urllib.parse.urlparse(url).hostname or "").lower()
        d = domain.split(":")[0]
        return h == d or h.endswith("." + d)
    except Exception:
        return False


def is_trust_link(href, text):
    s = (href + " " + text).lower()
    if re.search(r"privacy|datenschutz|confidentialit|隐私", s):
        return "privacy"
    if re.search(r"about|who-we-are|company|über-uns|关于", s):
        return "about"
    if re.search(r"contact|kontakt|联系", s):
        return "contact"
    if re.search(r"terms|disclaimer|legal|条款|免责", s):
        return "terms"
    return None


def build_evidence_bundle(sample_pages, ai_items):
    return {
        "task": "按 references/adsense-requirements.md 对 mode=ai 的检查项逐项给出 pass/fail/unknown",
        "rules": [
            "只有抽样页原文能支持的结论才标 pass/fail；证据不足一律 unknown，不得臆断。",
            "每条给出 evidence（具体 URL + 原文片段/统计）与 fix（可执行修复动作）。",
            "ADS-ELIG-03 需汇总 C–H 的命中情况后再判定。",
            "G 域 16 项与 H 域 8 项必须逐项独立判定，不得合并成一句『未发现违禁内容』。",
        ],
        "ai_item_ids": [x["id"] for x in ai_items],
        "pages": [
            {"url": p["url"], "status": p["status"], "words": p["words"],
             "title": p["title"], "h1": p["h1"], "text_excerpt": p["text"][:2500]}
            for p in sample_pages
        ],
    }


def render_markdown(report):
    r = report
    c = r["counts"]
    L = [
        "# AdSense 过审预检报告：" + r["domain"],
        "",
        "- 检测时间：" + r["fetchedAt"],
        "- 首页：" + (r["homepage"].get("finalUrl", "抓取失败") +
                     f"（HTTP {r['homepage'].get('status', 0)}，正文 {r['homepage'].get('words', 0)} 词，语言 {r['homepage'].get('lang') or '未知'}）"
                     if r.get("homepage") else "抓取失败"),
        "- 结论：**" + {"ready": "可以提交申请", "fixes": "整改后再提交", "not_ready": "还没准备好（存在 Blocker）"}.get(r["decision"], r["decision"]) + "**",
        f"- 统计：通过 {c['pass']} / Fail {c['fail']}（Blocker {c['blockers']}、High {c['highs']}、Medium {c['mediums']}）/ 待确认 {c['unknown']} / 不适用 {c['na']}",
        "",
        "> 体检分与结论是内部口径，不代表 Google 审核结果；全绿只说明公开可查的硬性问题已清零，最终判定权在 Google。",
        "",
    ]
    if r.get("adsenseDetected"):
        L.append("**说明**：检测到该站已接入 AdSense 广告代码" +
                 (f"（{r['adsensePubId']}）" if r.get("adsensePubId") else "") +
                 "。工具无法判断它是否已通过审核；若已过审，请把本报告当作现行政策下的合规与降险自查参考。")
        L.append("")
    g = r.get("guard", {})
    L += ["## 整改铁律与保护名单", "", "- 铁律：" + g.get("headline", ""), "- 说明：" + g.get("summary", "")]
    for rule in g.get("rules", []):
        L.append("  - " + rule)
    if g.get("protect"):
        L.append("- 保护名单：")
        for p in g["protect"]:
            L.append(f"  - {p['url']}（{p.get('reason', '')}）")
    else:
        L.append("- 保护名单：未取得 GSC 数据，未确认前已有页面的 Title / Description / H1 一律不动；完整名单以 GSC「效果 → 网页」为准。")
    L.append("")
    if r.get("diff"):
        d = r["diff"]
        L += ["## 和上次检测相比", "",
              f"修好 {len(d['fixed'])} 项，还没修好 {len(d['still'])} 项，新出现 {len(d['fresh'])} 项，没判出来 {len(d['unsure'])} 项。", ""]
        for key, title in [("fixed", "修好了"), ("still", "还没修好"), ("fresh", "新出现"), ("unsure", "待确认")]:
            if d[key]:
                L.append(f"### {title}")
                for x in d[key]:
                    L.append(f"- [{x['id']}] {x['label']}")
                L.append("")
    fails = [x for x in r["items"] if x["status"] == "fail"]
    if fails:
        L += ["## 修复清单（按严重程度）", ""]
        for sev, name, desc in [("B", "Blocker", "不修必被拒"), ("H", "High", "大概率导致拒审"), ("M", "Medium", "建议申请前修好")]:
            grp = [x for x in fails if x["sev"] == sev]
            if not grp:
                continue
            L.append(f"### {name} —— {desc}")
            for x in grp:
                L.append(f"- **[{x['id']}] {x['label']}**（{x['mode']}）")
                if x.get("evidence"):
                    L.append("  - 证据：" + str(x["evidence"]))
                if x.get("fix"):
                    L.append("  - 修复：" + str(x["fix"]))
            L.append("")
    L += ["## 完整检查表（73 项）", "", "| ID | 状态 | 级别 | 方式 | 检查项 | 说明 |", "| --- | --- | --- | --- | --- | --- |"]
    for x in r["items"]:
        note = (str(x.get("evidence", "")) + (" 修复：" + str(x.get("fix", "")) if x["status"] == "fail" and x.get("fix") else "")).replace("|", "/").replace("\n", " ")
        L.append(f"| {x['id']} | {x['status']} | {x['sev']} | {x['mode']} | {x['label'].replace('|', '/')} | {note} |")
    L += ["", "## Completeness Check", "",
          f"应查 73 项，已覆盖 {len(r['items'])} 项；缺失 ID：{', '.join(r['completeness']['missing']) or '无'}。",
          f"其中待确认 {c['unknown']} 项（站长自查或需 AI 政策审核）。", ""]
    if r.get("sampledPages"):
        L += ["## 本次抽样页", ""]
        for p in r["sampledPages"]:
            L.append(f"- {'✓' if p['ok'] else '✕'} {p['url']} · {p['words']} 词" + ("" if p["ok"] else f" · HTTP {p['status']}"))
        L.append("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="AdSense 过审预检 · 规则引擎")
    ap.add_argument("--site", required=True, help="站点域名或任意页面 URL")
    ap.add_argument("--output", help="报告 JSON 输出路径")
    ap.add_argument("--markdown", help="报告 Markdown 输出路径")
    ap.add_argument("--ai-bundle", help="AI 政策审核证据包 JSON 输出路径")
    ap.add_argument("--compare", help="上次报告 JSON，用于生成复检 diff")
    ap.add_argument("--sample-limit", type=int, default=5, help="内容页抽样数量（默认 5）")
    ap.add_argument("--timeout", type=int, default=12, help="单次请求超时秒数（默认 12）")
    ap.add_argument("--start-path", default="/", help="首页起始路径（默认 /；仅本地样例测试需要覆盖）")
    args = ap.parse_args()

    domain = normalize_domain(args.site)
    reqs = parse_requirements()
    f = Fetcher(timeout=args.timeout)
    out = {
        "domain": domain, "fetchedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "homepage": {}, "tech": {}, "trust": {}, "sampledPages": [],
        "adsenseDetected": False, "adsensePubId": "", "aiUsed": False,
        "guard": {}, "items": [], "counts": {}, "decision": "", "completeness": {},
    }

    # 1. 首页抓取（HTTPS 优先，失败退回 HTTP）
    start = args.start_path if args.start_path.startswith("/") else "/" + args.start_path
    home = f.fetch("https://" + domain + start)
    if not home["ok"] or home["status"] >= 400:
        alt = f.fetch("http://" + domain + start)
        if alt["ok"] and (not home["ok"] or alt["status"] < home["status"]):
            home = alt
    hp = PageParser()
    hp.feed(home["body"])
    home_words = word_count(hp.text)
    hp_u = urllib.parse.urlparse(home["url"])
    origin = f"{hp_u.scheme}://{hp_u.netloc}"
    out["homepage"] = {
        "finalUrl": home["url"], "status": home["status"], "title": hp.title,
        "h1": hp.h1, "description": hp.meta_description, "lang": hp.lang,
        "words": home_words, "ms": home["ms"], "redirects": home["redirects"],
        "ok": bool(home["ok"] and home["status"] == 200),
        "hasViewport": hp.has_viewport, "hasNav": hp.has_nav, "hasFooter": hp.has_footer,
        "placeholderHits": sorted(set(m.group(0).lower() for m in PLACEHOLDER_RX.finditer(hp.text))),
        "adsenseCode": bool(ADSENSE_RX.search(home["body"])),
    }
    pub = re.search(r"ca-pub-(\d+)", home["body"])
    if pub:
        out["adsensePubId"] = "pub-" + pub.group(1)
    out["adsenseDetected"] = out["homepage"]["adsenseCode"]

    # 2. 技术文件
    robots = f.fetch(origin + "/robots.txt")
    directives, sitemaps = parse_robots(robots["body"] if robots["ok"] and robots["status"] == 200 else "")
    ads = f.fetch(origin + "/ads.txt")
    google_seller = bool(re.search(r"google\.com\s*,\s*pub-\d+", ads["body"], re.I)) if ads["ok"] and ads["status"] == 200 else False
    sitemap_urls = []
    sitemap_ok = False
    for sm in (sitemaps + [origin + "/sitemap.xml"])[:3]:
        r = f.fetch(sm)
        if r["ok"] and r["status"] == 200 and "<loc>" in r["body"].lower():
            sitemap_urls = parse_sitemap_urls(r["body"])
            sitemap_ok = True
            out["tech"]["sitemapUrl"] = sm
            break
    out["tech"] = {
        "robotsStatus": robots["status"], "robotsExists": bool(robots["ok"] and robots["status"] == 200),
        "robotsDirectives": directives, "sitemapDeclarations": sitemaps,
        "adsTxtStatus": ads["status"], "adsTxtExists": bool(ads["ok"] and ads["status"] == 200),
        "adsTxtGoogleSeller": google_seller,
        "sitemapExists": sitemap_ok, "sitemapUrlCount": len(sitemap_urls),
    }
    # Googlebot / Mediapartners-Google 复测
    gb = f.fetch(home["url"], ua=GOOGLEBOT_UA)
    mp = f.fetch(home["url"], ua=MEDIAPARTNERS_UA)
    out["tech"]["googlebotStatus"] = gb["status"]
    out["tech"]["mediapartnersStatus"] = mp["status"]
    robots_block = [ua for ua in ("*", "Googlebot", "Mediapartners-Google")
                    if any(d.rstrip("/") == "" for d in directives.get(ua, []))]
    out["tech"]["robotsBlockedAgents"] = robots_block
    out["tech"]["botBlocked"] = bool(robots_block) or any(
        (x["ok"] is False and x["status"] in (401, 403, 429, 503)) or BLOCK_SIGNAL_RX.search(x["body"][:4000])
        for x in (gb, mp)
    )

    # 3. 站内链接与信任页
    all_links = []
    for href, rel in hp.links:
        u = resolve_url(home["url"], href)
        if u and same_site(u, domain):
            all_links.append(u)
    trust_map = {}
    for u in all_links:
        p = urllib.parse.urlparse(u)
        kind = is_trust_link(p.path, html_lib.unescape(p.path.replace("-", " ").replace("_", " ")))
        if kind and kind not in trust_map:
            trust_map[kind] = u
    if not trust_map.get("privacy"):
        for u in all_links:
            if is_trust_link(u, ""):
                kind = is_trust_link(u, "")
                if kind not in trust_map:
                    trust_map[kind] = u
    trust_info = {}
    for kind, u in trust_map.items():
        r = f.fetch(u)
        p = PageParser()
        p.feed(r["body"])
        info = {"url": u, "status": r["status"], "ok": bool(r["ok"] and r["status"] == 200), "words": word_count(p.text)}
        if kind == "privacy":
            low = p.text.lower()
            info["disclosures"] = {k: bool(re.search(rx, low, re.I)) for k, rx in PRIVACY_KEYWORDS}
            info["cmpDetected"] = bool(CMP_RX.search(r["body"]))
        trust_info[kind] = info
    out["trust"] = trust_info

    # 4. 内容深度抽样
    skip_rx = re.compile(r"/(?:privacy|about|contact|terms|login|signup|cart|checkout|search|feed|wp-admin)", re.I)
    candidates = [u for u in sitemap_urls if same_site(u, domain) and not skip_rx.search(u) and u.rstrip("/") != home["url"].rstrip("/")]
    if not candidates:
        candidates = [u for u in all_links if not skip_rx.search(u) and u.rstrip("/") != home["url"].rstrip("/")]
    seen = set()
    uniq = []
    for u in candidates:
        if u not in seen:
            seen.add(u)
            uniq.append(u)
    samples = []
    for u in uniq[: max(0, args.sample_limit)]:
        r = f.fetch(u)
        p = PageParser()
        p.feed(r["body"])
        txt = p.text
        samples.append({
            "url": u, "ok": bool(r["ok"] and r["status"] == 200), "status": r["status"],
            "words": word_count(txt), "title": p.title, "h1": p.h1, "text": txt[:4000],
            "placeholderHits": sorted(set(m.group(0).lower() for m in PLACEHOLDER_RX.finditer(txt))),
            "adsenseCode": bool(ADSENSE_RX.search(r["body"])),
        })
    out["sampledPages"] = [{k: v for k, v in s.items() if k != "text"} for s in samples]

    # 5. 规则判定表
    V = {}  # id -> (status, evidence, fix)

    def setv(iid, status, evidence, fix=""):
        V[iid] = (status, evidence, fix)

    # --- E 抓取与技术 ---
    setv("ADS-CRAWL-01", "pass" if out["homepage"]["ok"] else "fail",
         f"首页 HTTP {home['status']}，最终 URL {home['url']}，耗时 {home['ms']}ms",
         "修复服务器/域名解析，保证首页返回 200" if not out["homepage"]["ok"] else "")
    setv("ADS-CRAWL-02", "fail" if out["tech"]["botBlocked"] else "pass",
         f"robots.txt HTTP {robots['status']}；Googlebot {gb['status']} / Mediapartners-Google {mp['status']}" +
         (f"；robots.txt 全站封禁：{'、'.join(out['tech']['robotsBlockedAgents'])}" if out["tech"]["robotsBlockedAgents"] else "") +
         ("；检测到爬虫拦截特征" if out["tech"]["botBlocked"] and not out["tech"]["robotsBlockedAgents"] else ""),
         "在 robots.txt 放行 Googlebot/Mediapartners-Google，解除登录墙与 WAF 拦截" if out["tech"]["botBlocked"] else "")
    setv("ADS-CRAWL-03", "unknown", "规则引擎默认以 GET 访问；POST-only 页面需人工点击表单路径确认", "确认关键内容页无需 POST 即可访问")
    chain = home["redirects"]
    setv("ADS-CRAWL-04", "fail" if len(chain) >= 3 else "pass",
         f"首页跳转链 {len(chain)} 跳" + ("：" + " → ".join(str(x["code"]) for x in chain) if chain else "（无跳转）"),
         "收敛跳转链，使用直接 200 的最终 URL" if len(chain) >= 3 else "")
    setv("ADS-CRAWL-05", "fail" if SESSION_URL_RX.search(home["url"]) else "pass",
         f"最终 URL：{home['url']}", "清理会话参数并设置 canonical" if SESSION_URL_RX.search(home["url"]) else "")
    setv("ADS-CRAWL-06", "pass" if out["homepage"]["ok"] else "fail",
         f"HTTPS/DNS 解析与响应：{'正常' if out['homepage']['ok'] else home.get('error', '连接失败')}",
         "更换不稳定主机，启用有效 TLS 证书" if not out["homepage"]["ok"] else "")
    setv("ADS-CRAWL-07", "pass" if sitemap_ok and sitemap_urls else "fail",
         f"sitemap.xml：{'存在，' + str(len(sitemap_urls)) + ' 个 URL' if sitemap_ok else '未发现有效 sitemap'}；首页内链 {len(all_links)} 条",
         "生成并提交 sitemap.xml，保证内链连通" if not (sitemap_ok and sitemap_urls) else "")

    # --- D 导航与信任 ---
    setv("ADS-UX-01", "fail" if not hp.has_nav else "pass",
         f"nav 标签：{'有' if hp.has_nav else '无'}；footer：{'有' if hp.has_footer else '无'}；站内链接 {len(all_links)} 条；viewport：{'有' if hp.has_viewport else '无'}",
         "补齐清晰的导航菜单与页脚链接" if not hp.has_nav else "")
    setv("ADS-UX-04", "fail" if out["tech"]["botBlocked"] else "unknown",
         "已检重定向链与爬虫拦截；弹窗/下载/恶意脚本需浏览器实测确认",
         "移除强制跳转、弹窗与可疑第三方脚本")
    need_pages = [k for k in ("privacy", "about", "contact") if not trust_info.get(k, {}).get("ok")]
    setv("ADS-UX-05", "fail" if need_pages else "pass",
         "信任页：" + "、".join(f"{k}={'✓' if trust_info.get(k, {}).get('ok') else '✕'}" for k in ("privacy", "about", "contact")) +
         ("；缺失：" + "/".join(need_pages) if need_pages else ""),
         "补齐并在页脚链接：" + "/".join(need_pages) if need_pages else "")
    setv("ADS-UX-06", "unknown", "广告与内容的视觉区隔需结合页面渲染与 AI 审核判断", "使用中性标签并清晰区隔广告")

    # --- I 隐私与数据 ---
    priv = trust_info.get("privacy", {})
    disc = priv.get("disclosures", {})
    setv("ADS-PRIV-01", "pass" if (priv.get("ok") and disc.get("third_party") and disc.get("cookies") and disc.get("google")) else "fail",
         (f"隐私政策 {priv.get('url')}（HTTP {priv.get('status')}）；披露点：" +
          "、".join(f"{k}={'✓' if v else '✕'}" for k, v in disc.items())) if priv else "未发现隐私政策链接",
         "补齐隐私政策并披露 Google 产品导致的 cookie、网络信标、IP/标识符收集与共享")
    setv("ADS-PRIV-02", "pass" if (disc.get("third_party") and disc.get("cookies") and disc.get("ads")) else "fail",
         f"第三方广告 cookie 披露：{'完整' if disc.get('third_party') and disc.get('cookies') and disc.get('ads') else '缺失或不完整'}",
         "在隐私政策中补充第三方广告 cookie / 网络信标 / IP 地址使用说明")
    setv("ADS-PRIV-04", "pass" if priv.get("cmpDetected") else "unknown",
         "检测到 CMP/同意横幅特征" if priv.get("cmpDetected") else "未检测到 CMP 特征；是否面向 EEA/UK 流量需站长确认",
         "面向 EEA/UK 时部署合规 CMP 并取得有效同意")

    # --- B 所有权与就绪 ---
    setv("ADS-OWN-03", "pass" if out["homepage"]["ok"] else "fail",
         f"首页正常渲染，正文 {home_words} 词，HTML {'含' if ADSENSE_RX.search(home['body']) else '未检出'} AdSense 代码痕迹",
         "保证 JS 正常加载与 head/body 结构完整" if not out["homepage"]["ok"] else "")
    setv("ADS-TXT-01", "pass" if google_seller else "unknown",
         f"/ads.txt HTTP {ads['status']}；Google 授权卖家行：{'有' if google_seller else '未检出（需发布商 ID 后核验）'}",
         "拿到发布商 ID 后发布含 google.com, pub-XXXX 的授权卖家行")
    setv("ADS-TXT-02", "pass" if out["tech"]["adsTxtExists"] else "fail",
         f"/ads.txt {'存在' if out['tech']['adsTxtExists'] else '不存在（HTTP ' + str(ads['status']) + '）'}",
         "在域名根目录发布 ads.txt")

    # --- C 内容质量（规则可证部分） ---
    all_placeholders = sorted(set(out["homepage"]["placeholderHits"] + [h for s in samples for h in s["placeholderHits"]]))
    page_words = [home_words] + [s["words"] for s in samples if s["ok"]]
    avg_words = round(sum(page_words) / len(page_words)) if page_words else 0
    total_urls = len(sitemap_urls) or len(all_links) + 1
    setv("ADS-CONTENT-03", "fail" if (avg_words < 300 or total_urls < 5) else "pass",
         f"可索引 URL 约 {total_urls} 个；首页 {home_words} 词，抽样 {len(samples)} 页，平均 {avg_words} 词；单页词数：" +
         "、".join(f"{s['words']}" for s in samples),
         "新增成型内容页（800–1500 词原创）并扩写无流量薄页" if (avg_words < 300 or total_urls < 5) else "")
    setv("ADS-CONTENT-04", "fail" if all_placeholders else "pass",
         "占位内容命中：" + "、".join(all_placeholders) if all_placeholders else "首页与抽样页未检出占位内容",
         "移除占位内容，替换为真实成品页" if all_placeholders else "")
    setv("ADS-CONTENT-06", "pass" if hp.lang else "unknown",
         f"首页 lang：{hp.lang or '未声明'}", "声明并统一主内容语言" if not hp.lang else "")
    if all_placeholders:
        setv("ADS-CONTENT-01", "fail", "抽样页检出占位内容：" + "、".join(all_placeholders), "移除占位内容并补足原创内容")
    if out["adsenseDetected"] and (avg_words < 300 or total_urls < 5):
        setv("ADS-PUB-11", "fail",
             f"在薄页/低内容量站点上检测到 AdSense 广告代码（pub ID {out['adsensePubId']}），平均 {avg_words} 词、约 {total_urls} 个 URL",
             "内容达标前移除广告占位，先做厚内容再申请")

    out["guard"] = {
        "headline": "有流量的页面别大改 Title / Description / H1 和关键词密度，整改只做加法",
        "summary": "抽样无法替代 GSC 数据；拿过 Google 搜索流量的页面改掉主题会丢排名，得不偿失。",
        "rules": [
            "先补隐私政策与 About / Contact、页脚链接、ads.txt、sitemap，修技术问题；",
            "内容深度不够就新增 800–1500 词原创内容页，而不是重写已有流量的页面；",
            "只有确认没有 Google 搜索流量的薄页才扩写或合并；有流量的页面只在文末追加段落。",
        ],
        "keywords": [], "protect": [],
    }

    # 6. 逐项合并：owner -> unknown（少数明确 na），ai -> 保留 unknown 待 AI 审
    for it in reqs:
        iid = it["id"]
        if iid in V:
            status, ev, fix = V[iid]
        elif it["mode"] == "owner":
            status, ev, fix = "unknown", "需站长本人或 AdSense 后台确认：" + it["evidence_hint"], it["fix_hint"]
        else:
            status, ev, fix = "unknown", "需 AI 按政策原文读抽样页判定：" + it["evidence_hint"], it["fix_hint"]
        out["items"].append({
            "id": iid, "group": it["group"], "sev": it["sev"], "mode": it["mode"],
            "label": it["label"], "status": status, "evidence": ev, "fix": fix,
        })
    for special, reason in [("ADS-ELIG-04", "本审计对象为独立站点而非 Blogger/YouTube 托管产品"),
                            ("ADS-PROG-07", "本审计对象为普通网站而非 App WebView")]:
        for x in out["items"]:
            if x["id"] == special:
                x["status"], x["evidence"] = "na", reason

    # ADS-ELIG-03 汇总 C–H 的硬命中
    ch_fails = [x["id"] for x in out["items"] if x["group"] in "CDEFGH" and x["status"] == "fail" and x["sev"] == "B"]
    for x in out["items"]:
        if x["id"] == "ADS-ELIG-03" and ch_fails:
            x["status"] = "fail"
            x["evidence"] = "存在硬性政策违规：" + "、".join(ch_fails)
            x["fix"] = "先清除全部 Blocker 级问题再考虑申请"

    counts = {"pass": 0, "fail": 0, "blockers": 0, "highs": 0, "mediums": 0, "unknown": 0, "na": 0}
    for x in out["items"]:
        counts[x["status"]] += 1
        if x["status"] == "fail":
            if x["sev"] == "B":
                counts["blockers"] += 1
            elif x["sev"] == "H":
                counts["highs"] += 1
            else:
                counts["mediums"] += 1
    out["counts"] = counts
    out["decision"] = "not_ready" if counts["blockers"] else ("fixes" if counts["fail"] else "ready")
    all_ids = {x["id"] for x in out["items"]}
    out["completeness"] = {
        "expected": 73, "covered": len(out["items"]),
        "missing": sorted(f"{x['id']}" for x in reqs if x["id"] not in all_ids),
    }
    if args.compare and Path(args.compare).exists():
        prev = json.loads(Path(args.compare).read_text(encoding="utf-8"))
        pm = {x["id"]: x["status"] for x in prev.get("items", [])}
        diff = {"since": prev.get("fetchedAt", ""), "fixed": [], "still": [], "fresh": [], "unsure": []}
        for x in out["items"]:
            was = pm.get(x["id"])
            if was is None:
                continue
            row = {"id": x["id"], "label": x["label"], "sev": x["sev"], "mode": x["mode"]}
            if was == "fail":
                if x["status"] == "fail":
                    diff["still"].append(row)
                elif x["status"] in ("pass", "na"):
                    diff["fixed"].append(row)
                else:
                    diff["unsure"].append(row)
            elif x["status"] == "fail":
                diff["fresh"].append(row)
        diff["changed"] = any(diff[k] for k in ("fixed", "still", "fresh", "unsure"))
        out["diff"] = diff

    if args.output:
        Path(args.output).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.markdown:
        Path(args.markdown).write_text(render_markdown(out), encoding="utf-8")
    if args.ai_bundle:
        bundle = build_evidence_bundle(samples, [x for x in reqs if x["mode"] == "ai"])
        Path(args.ai_bundle).write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "domain": domain, "decision": out["decision"], "counts": counts,
        "completeness": out["completeness"], "homepage": out["homepage"]["status"],
        "avg_words": avg_words, "sampled": len(samples),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
