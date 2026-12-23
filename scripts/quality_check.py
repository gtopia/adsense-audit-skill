#!/usr/bin/env python3
"""
机检 adsense-audit-skill 的必备件、73 项完整性与公开信息 hygiene。

用法:
    python3 scripts/quality_check.py [skill目录]

每一项输出 ✓ / ! / ✗ 与原因；✗ 必须修。有 ✗ 时退出码为 1。
机检查的是「有没有」，不是「好不好」——好不好由 VERIFICATION.md 的出厂验证回答。
"""

import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

OK, WARN, BAD = "✓", "!", "✗"
ROOT = Path(__file__).resolve().parent.parent

DESC_SOFT, DESC_HARD = 300, 1024
LINES_SOFT, LINES_HARD = 350, 500
ABS_PATH = re.compile(r"(/Users/[^\s/`)]+/|/home/[^\s/`)]+/|\b[A-Za-z]:\\\\?[A-Za-z])")


def split_frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not m:
        return {}, text
    fm, body = m.group(1), text[m.end():]
    data, key = {}, None
    for line in fm.split("\n"):
        km = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if km and not line.startswith(" "):
            key = km.group(1)
            val = km.group(2).strip()
            data[key] = "" if val in ("|", ">", "|-", ">-") else val.strip("\"'")
        elif key and line.startswith(" "):
            data[key] = (data[key] + " " + line.strip()).strip()
    return data, body


def sections(body, level=2):
    out, title, buf, fence = [], None, [], False
    mark = "#" * level + " "
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith(mark):
            if title is not None:
                out.append((title, "\n".join(buf)))
            title, buf = line[len(mark):].strip(), []
        else:
            buf.append(line)
    if title is not None:
        out.append((title, "\n".join(buf)))
    return out


def find(secs, pattern):
    rx = re.compile(pattern, re.IGNORECASE)
    for title, text in secs:
        if rx.search(title):
            return title, text
    return None, None


def list_items(text):
    return re.findall(r"^(?:[-*+]|\d+[.、)])\s+\S", text, re.MULTILINE)


def has_source(text):
    return bool(re.search(r"——|—\s*\S|出处|https?://|《[^》]+》|\b(19|20)\d{2}\b", text))


def is_local_hidden(path):
    """排除 .git、本地工具数据与本地临时备份目录 tmp/，但保留 .github 工作流文件。"""
    parts = path.parts
    return "tmp" in parts or any(p.startswith(".") and p != ".github" for p in parts)


class Report:
    def __init__(self):
        self.rows = []

    def add(self, mark, name, msg, fix=""):
        self.rows.append((mark, name, msg, fix))

    def dump(self):
        for mark, name, msg, fix in self.rows:
            print(f"  {mark} {name}：{msg}")
            if fix and mark != OK:
                print("      → " + fix)
        bad = sum(1 for r in self.rows if r[0] == BAD)
        warn = sum(1 for r in self.rows if r[0] == WARN)
        print("-" * 56)
        if bad:
            print(f"{bad} 项必须修（✗），{warn} 项提醒（!）。")
        elif warn:
            print(f"必备件齐了，有 {warn} 项提醒。")
        else:
            print("必备件齐了，可以进入出厂验证（VERIFICATION.md）。")
        return 1 if bad else 0


def main():
    skill = ROOT / "SKILL.md"
    rep = Report()
    text = skill.read_text(encoding="utf-8")
    fm, body = split_frontmatter(text)
    secs = sections(body, 2)

    # 1. frontmatter
    name, desc = fm.get("name", ""), " ".join(fm.get("description", "").split())
    if not name or not desc:
        rep.add(BAD, "frontmatter", "缺 name 或 description", "文件开头用 --- 包住 name 与 description")
    else:
        if name != ROOT.name:
            rep.add(WARN, "name", f"name={name}，目录名={ROOT.name}", "建议与目录名保持一致")
        if len(desc) > DESC_HARD:
            rep.add(BAD, "description", f"{len(desc)} 字，超过运行时上限", "压到 300 字内")
        elif len(desc) > DESC_SOFT:
            rep.add(WARN, "description", f"{len(desc)} 字，建议 300 字内", "删掉长尾关键词")
        else:
            rep.add(OK, "description", f"{len(desc)} 字")
        if not re.search(r"AdSense|过审|预检", desc, re.I):
            rep.add(BAD, "触发语", "description 没有明确触发语", "加入「AdSense 预检/过审/被拒」等")
        elif not re.search(r"不在|不自动触发", desc):
            rep.add(WARN, "触发语", "缺少「不在一般性问题上自动触发」声明", "补一句窄触发边界声明")
        else:
            rep.add(OK, "触发语", "明确")

    # 2. 篇幅与绝对路径
    n_lines = text.count("\n") + 1
    if n_lines > LINES_HARD:
        rep.add(BAD, "篇幅", f"SKILL.md {n_lines} 行，超过 {LINES_HARD}", "把细节下沉到 references/")
    elif n_lines > LINES_SOFT:
        rep.add(WARN, "篇幅", f"SKILL.md {n_lines} 行，建议 {LINES_SOFT} 内", "核心文件每次激活都占上下文")
    else:
        rep.add(OK, "篇幅", f"{n_lines} 行")

    hits = []
    for f in ROOT.rglob("*.md"):
        if is_local_hidden(f.relative_to(ROOT)):
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
            if ABS_PATH.search(line):
                hits.append(f"{f.relative_to(ROOT)}:{i}")
    if hits:
        rep.add(BAD, "绝对路径", "出现本机绝对路径：" + "、".join(hits[:5]), "改为相对本 Skill 目录的路径")
    else:
        rep.add(OK, "绝对路径", "没有")

    # 3. 运行纪律（主题 Skill 第三人称）
    _, t = find(secs, r"怎么用我|运行纪律|使用说明")
    if not t:
        rep.add(BAD, "运行纪律", "缺「怎么用我」一节", "保留主题 Skill 的运行纪律")
    else:
        need = {"推断说明": r"推断", "案例": r"案例", "退出": r"退出", "出处": r"出处", "盲区": r"盲区"}
        miss = [k for k, rx in need.items() if not re.search(rx, t)]
        if miss:
            rep.add(BAD, "运行纪律", "缺：" + "、".join(miss), "补齐对应纪律要点")
        else:
            rep.add(OK, "运行纪律", "要点齐")

    # 4. 招式
    _, t = find(secs, r"怎么动手|招式")
    subs = sections(t, 3) if t else []
    nosrc = [s for s, b in subs if not has_source(b)]
    if len(subs) < 5:
        rep.add(BAD, "招式", f"{len(subs)} 个，至少 5 个", "补齐可照做的动作")
    elif nosrc:
        rep.add(WARN, "招式", "没带出处的：" + "、".join(nosrc[:4]), "每个招式配可追溯出处")
    else:
        rep.add(OK, "招式", f"{len(subs)} 个，都带出处")

    # 5. 心智模型
    _, t = find(secs, r"心智模型|看世界")
    subs = sections(t, 3) if t else []
    nolimit = [s for s, b in subs if not re.search(r"不灵|失效|局限|不适用", b)]
    noevid = [s for s, b in subs if not re.search(r"证据", b)]
    if not 3 <= len(subs) <= 7:
        rep.add(BAD, "心智模型", f"{len(subs)} 个，应为 3–7 个", "筛掉不是模型的条目")
    elif nolimit or noevid:
        rep.add(BAD, "心智模型", f"缺证据：{noevid[:3]}；缺失效条件：{nolimit[:3]}", "每个模型写证据与失效条件")
    else:
        rep.add(OK, "心智模型", f"{len(subs)} 个，证据与失效条件齐")

    # 6. 启发式与常见误读
    _, t = find(secs, r"启发式")
    n = len(list_items(t)) if t else 0
    rep.add(OK if n >= 5 else BAD, "启发式", f"{n} 条" + ("" if n >= 5 else "，至少 5 条"), "补充快速判断规则")
    _, t = find(secs, r"误读|以为")
    n = max(len(re.findall(r"其实|实际上", t or "")), len(list_items(t or "")) // 2)
    rep.add(OK if n >= 2 else BAD, "常见误读", f"{n} 条" + ("" if n >= 2 else "，至少 2 条"), "补推翻先验的条目")

    # 7. 术语表（主题 Skill 变体）
    _, t = find(secs, r"术语表|领域术语")
    rep.add(OK if t and "| `ADS-" in t else BAD, "领域术语表", "有" if t and "| `ADS-" in t else "缺主题 Skill 的术语表", "补 ADS-* 与状态/严重级别术语定义")

    # 8. 案例索引与案例库
    _, t = find(secs, r"案例索引")
    cb = ROOT / "references" / "casebook.md"
    if not t or not cb.exists():
        rep.add(BAD, "案例库", "缺案例索引或 references/casebook.md", "按 casebook.md 格式补案例卡与索引")
    else:
        cards = sections(cb.read_text(encoding="utf-8"), 2)
        ids = {m.group(1) for s, _ in cards for m in [re.match(r"(C\d+)", s)] if m}
        idx = set(re.findall(r"\bC\d+\b", t))
        nosrc = [s for s, b in cards if re.match(r"C\d+", s) and not has_source(b)]
        if len(ids) < 6:
            rep.add(BAD, "案例库", f"{len(ids)} 张，至少 6 张", "补真实/公开案例卡")
        elif idx - ids:
            rep.add(BAD, "案例索引", "索引里有、案例库没有：" + "、".join(sorted(idx - ids)), "对齐编号")
        elif nosrc:
            rep.add(BAD, "案例库", "没出处的：" + "、".join(nosrc[:5]), "每张卡补出处")
        else:
            rep.add(OK, "案例库", f"{len(ids)} 张，索引对齐，都有出处")

    # 9. 张力与边界
    _, t = find(secs, r"张力|分歧")
    n = len(list_items(t or "")) or len([p for p in re.split(r"\n\s*\n", (t or "").strip()) if p.strip()])
    rep.add(OK if n >= 2 else BAD, "张力与分歧", f"{n} 处" if n >= 2 else "不足 2 处", "补流派分歧，不替两边调和")
    _, t = find(secs, r"边界")
    grid = [k for k, rx in (("熟悉", r"熟悉"), ("可以推断", r"推断"), ("沉默与盲区", r"沉默与盲区")) if not re.search(rx, t or "")]
    if grid:
        rep.add(BAD, "边界三格", "缺：" + "、".join(grid), "补齐三格")
    else:
        rep.add(OK, "边界三格", "齐")
    n = len(list_items(t or ""))
    rep.add(OK if n >= 3 else BAD, "局限", f"{n} 条" + ("" if n >= 3 else "，至少 3 条"), "补具体局限")
    if not re.search(r"调研时间", t or ""):
        rep.add(BAD, "调研时间", "缺", "加一行「调研时间：YYYY-MM-DD」")
    else:
        rep.add(OK, "调研时间", "有")
    decl = [k for k, rx in (("盲区", r"盲区"), ("先验偏向", r"先验偏向"), ("推翻", r"推翻")) if not re.search(rx, t or "")]
    rep.add(WARN if decl else OK, "申报", "缺：" + "、".join(decl) if decl else "三条齐", "补齐三条申报")

    # 10. 政策依据（官方一手来源占比）
    _, t = find(secs, r"政策依据|来源")
    mode, p, s = None, 0, 0
    for line in (t or "").split("\n"):
        if re.match(r"^\*\*(一手|二手)", line.strip()):
            mode = "p" if "一手" in line else "s"
            continue
        if re.match(r"^\s*[-*+]\s+\S", line):
            if mode == "p":
                p += 1
            elif mode == "s":
                s += 1
    if p + s == 0 or p / (p + s) <= 0.5:
        rep.add(BAD, "一手来源占比", f"{p}/{p+s}，未过半", "用「**一手**」「**二手**」分组，一手过半")
    else:
        rep.add(OK, "一手来源占比", f"{p}/{p+s}")

    # 11. 开源仓库必备件
    needed = [
        "README.md", "README_EN.md", "LICENSE", ".gitignore",
        "CONTRIBUTING.md", ".github/workflows/ci.yml", "VERIFICATION.md",
    ]
    missing = [p for p in needed if not (ROOT / p).exists()]
    if missing:
        rep.add(BAD, "开源必备件", "缺：" + "、".join(missing), "补齐仓库根文件与 CI 配置")
    else:
        rep.add(OK, "开源必备件", f"{len(needed)} 件齐")

    # 12. 73 项清单与脚本
    req = (ROOT / "references" / "adsense-requirements.md").read_text(encoding="utf-8")
    ids = re.findall(r"^\| (ADS-[A-Z]+-\d+)", req, re.M)
    if len(ids) == 73 and len(set(ids)) == 73:
        rep.add(OK, "73 项清单", "73 个唯一 ADS-* ID")
    else:
        rep.add(BAD, "73 项清单", f"{len(ids)} 个（唯一 {len(set(ids))}），应为 73", "补齐或去重 ADS-* 检查项")
    if (ROOT / "scripts" / "audit_site.py").exists():
        rep.add(OK, "规则引擎脚本", "scripts/audit_site.py 存在")
    else:
        rep.add(BAD, "规则引擎脚本", "缺 scripts/audit_site.py", "补可执行规则引擎")
    if (ROOT / "VERIFICATION.md").exists():
        rep.add(OK, "出厂验证报告", "VERIFICATION.md 存在")
    else:
        rep.add(WARN, "出厂验证报告", "缺 VERIFICATION.md", "补公开验证方法与实测摘要")

    # 13. 公开信息 hygiene：不得出现非官方第三方来源标识
    banned = [
        "seo" + "." + "web" + ".cafe", "nu" + "wa", "女" + "娲",
        "adsense-site-" + "auditor", "feng" + "jun8", "alchain" + "cyf",
        "wayne" + "talk", "yan-" + "labs",
    ]
    banned_rx = re.compile("|".join(re.escape(b) for b in banned), re.I)
    allowed_ext = {".md", ".py", ".json", ".yml", ".yaml", ".txt", ".html", ".xml"}
    leaks = []
    for f in sorted(ROOT.rglob("*")):
        if not f.is_file() or is_local_hidden(f.relative_to(ROOT)) or "__pycache__" in f.parts:
            continue
        if f.suffix.lower() not in allowed_ext and f.name not in ("LICENSE", ".gitignore"):
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
            if banned_rx.search(line):
                leaks.append(f"{f.relative_to(ROOT)}:{i}")
    if leaks:
        rep.add(BAD, "公开信息", "出现非官方第三方来源标识：" + "、".join(leaks[:8]), "删除或改写为中性表述")
    else:
        rep.add(OK, "公开信息", "无非官方第三方来源标识")

    return rep.dump()


if __name__ == "__main__":
    sys.exit(main())
