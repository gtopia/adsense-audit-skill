#!/usr/bin/env python3
"""生成两个本地测试站点样例：合规内容站(sample-site) 与 典型薄站(thin-site)。
用于离线验证 scripts/audit_site.py 的 pass/fail 判定，不联网、不触碰线上站点。
"""

import argparse
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE
SITE_BASE = "https://example.com"


def words(text, n):
    out = []
    while len(" ".join(out)) < n:
        out.append(text)
    return " ".join(out)[:n]


def page(title, body, nav=True, footer=True, lang="en"):
    n = "" if not nav else """<nav><a href="/">Home</a> <a href="/articles/1.html">Articles</a> <a href="/about.html">About</a> <a href="/contact.html">Contact</a> <a href="/privacy.html">Privacy</a></nav>"""
    f = "" if not footer else """<footer><a href="/privacy.html">Privacy Policy</a> | <a href="/about.html">About Us</a> | <a href="/contact.html">Contact Us</a></footer>"""
    return f"""<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="description" content="{title} — original field notes and measured data.">
</head><body><header>{n}</header><main><h1>{title}</h1>{body}</main>{f}</body></html>"""


def make_good():
    root = OUT / "sample-site"
    (root / "articles").mkdir(parents=True, exist_ok=True)
    para = (
        "<p>We measured three different setups across 120 days and recorded the exact "
        "temperature, latency and error rate for every run. The table below summarises "
        "the raw observations, followed by our interpretation of why the variance appears "
        "and what a reader should check before repeating the experiment at home.</p>"
        "<h2>Method and raw observations</h2>"
        "<ul><li>Setup A: 214 ms median, 1.2% error rate</li>"
        "<li>Setup B: 188 ms median, 0.7% error rate</li>"
        "<li>Setup C: 253 ms median, 2.1% error rate</li></ul>"
        "<table><tr><th>Setup</th><th>Median</th><th>Errors</th></tr>"
        "<tr><td>A</td><td>214 ms</td><td>1.2%</td></tr></table>"
    )
    body = (para * 4)
    (root / "index.html").write_text(page("Field Notes Lab — original measurements and guides", body), encoding="utf-8")
    for i in range(1, 5):
        (root / "articles" / f"{i}.html").write_text(
            page(f"Experiment {i}: measured setup comparison and practical notes", body), encoding="utf-8"
        )
    (root / "about.html").write_text(
        page("About Field Notes Lab", "<p>Field Notes Lab is an independent publication by our editorial team. We publish original measurements, methodology notes and practical guides.</p>"),
        encoding="utf-8",
    )
    (root / "contact.html").write_text(
        page("Contact Us", "<p>Reach the editor at editor@example.com. We reply within two business days.</p>"),
        encoding="utf-8",
    )
    (root / "privacy.html").write_text(
        page("Privacy Policy",
             "<p>We collect personal data only when you voluntarily contact us. Third-party vendors, including Google, use cookies to serve ads based on a user's prior visits. "
             "Google's use of advertising cookies enables it and its partners to serve ads to users based on their visit to our site and/or other sites on the Internet. "
             "Third-party ad servers or ad networks use technologies like cookies, JavaScript, or web beacons in their respective advertisements and links that appear on our site, "
             "which are sent directly to users' browsers. They automatically receive your IP address when this occurs. We share aggregated, non-identifiable data with partners.</p>"),
        encoding="utf-8",
    )
    (root / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nUser-agent: Googlebot\nAllow: /\n\nUser-agent: Mediapartners-Google\nAllow: /\n\nSitemap: {SITE_BASE}/sitemap.xml\n",
        encoding="utf-8",
    )
    (root / "ads.txt").write_text("google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    urls = [SITE_BASE + "/"] + [f"{SITE_BASE}/articles/{i}.html" for i in range(1, 5)]
    (root / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>", encoding="utf-8"
    )


def make_thin():
    root = OUT / "thin-site"
    root.mkdir(parents=True, exist_ok=True)
    (root / "index.html").write_text(
        page("My New Site", "<p>Coming soon! Under construction. Lorem ipsum dolor sit amet. Placeholder content TODO.</p>", nav=False, footer=False, lang=""),
        encoding="utf-8",
    )
    (root / "robots.txt").write_text(
        "User-agent: *\nDisallow: /\n\nUser-agent: Mediapartners-Google\nDisallow: /\n", encoding="utf-8"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="生成合规站与薄站两个本地测试样例")
    ap.add_argument("site_base", nargs="?", default="https://example.com",
                    help="样例站点 URL 基址，写入 robots.txt / sitemap.xml")
    ap.add_argument("--out", default=str(BASE),
                    help="输出目录（默认写入脚本所在 examples/ 目录；测试时可指向临时目录避免改动仓库样例）")
    args = ap.parse_args()
    OUT = Path(args.out)
    SITE_BASE = args.site_base.rstrip("/")
    make_good()
    make_thin()
    print("fixtures ready:", OUT / "sample-site", OUT / "thin-site")
