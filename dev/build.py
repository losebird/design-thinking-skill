#!/usr/bin/env python3
"""开发用：把 src/_base.css、src/_base.js 与各页面源码组装成 templates/ 下的单文件模板。
用法: python dev/build.py"""
import json, re, pathlib, sys
root = pathlib.Path(__file__).resolve().parent
ROOT = root.parent
sys.path.insert(0, str(ROOT / "scripts"))
from gates import (
    registry_problems,
    short_name,
    is_delivery,
    delivery_required,
    handoff_warn_specs,
    delivery_core_tools,
)
src, out = root / "src", ROOT / "templates"
css, js = (src / "_base.css").read_text("utf-8"), (src / "_base.js").read_text("utf-8")
REG = json.loads((ROOT / "tools.json").read_text("utf-8"))
TOOLS, PHASES = REG["tools"], REG["phases"]
GATES = REG.get("gates") or {}
reg_js = json.dumps({"phases": PHASES, "deliveryStages": REG.get("deliveryStages") or [], "tools": [{k: t[k] for k in ("phase", "name", "file", "tpl", "path", "check", "core", "desc", "when", "method")} for t in TOOLS]}, ensure_ascii=False, separators=(",", ":"))
assert "/*DT_TOOLS*/null" in js, "_base.js 缺少 /*DT_TOOLS*/null 占位"
js = js.replace("/*DT_TOOLS*/null", reg_js.replace("</", "<\\/"), 1)

# 注册表自检：模板存在、文件名唯一、阶段合法
problems = []
names = {f.stem for f in src.glob("*.html") if not f.name.startswith("_")}
for t in TOOLS:
    if t["tpl"] not in names: problems.append(f"{t['file']}: 模板 {t['tpl']} 不存在")
    if t["phase"] not in {p["k"] for p in PHASES}: problems.append(f"{t['file']}: 未知阶段 {t['phase']}")
    if not t.get("check") or not t.get("path"): problems.append(f"{t['file']}: 缺少 check / path")
dup = {t["file"] for t in TOOLS if [x["file"] for x in TOOLS].count(t["file"]) > 1}
if dup: problems.append(f"文件名重复：{', '.join(sorted(dup))}")
orphan = names - {t["tpl"] for t in TOOLS} - {"overview", "dashboard", "field-check"}
if orphan: problems.append(f"模板未登记到 tools.json：{', '.join(sorted(orphan))}")
problems.extend(registry_problems())
if problems:
    sys.exit("tools.json 有问题：\n  " + "\n  ".join(problems))
SHELL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · 设计思维</title>
<style>
{css}
{pcss}
</style>
</head>
<body data-tpl="{name}">
<div class="wrap">
<header class="dt-head" id="dt-head"></header>
<main id="app"></main>
<div class="foot">设计思维 Skill · 修改会自动保存在本浏览器 · 点「复制给 AI」把结果带回对话</div>
</div>
<script id="dt-data" type="application/json">/*DT_DATA*/</script>
<script>
{js}
{pjs}
</script>
</body>
</html>
"""
out.mkdir(exist_ok=True)
for f in sorted(src.glob("*.html")):
    if f.name.startswith("_"):
        continue
    s = f.read_text("utf-8")
    title = re.search(r"<!--\s*title:\s*(.+?)\s*-->", s).group(1)
    pcss = "\n".join(re.findall(r"<style>(.*?)</style>", s, re.S))
    pjs = "\n".join(re.findall(r"<script>(.*?)</script>", s, re.S))
    html = SHELL.format(title=title, css=css, pcss=pcss.strip(), name=f.stem, js=js, pjs=pjs.strip())
    (out / f.name).write_text(html, "utf-8")
    print("built", f.name)

# 生成 references/tools-index.md 的工具表，并同步 SKILL.md / README 中的工具数
N = len(TOOLS)
PN = {"empathize": "共情", "define": "定义", "ideate": "构思", "prototype": "原型", "test": "测试", "reflect": "反思"}
rows = ["| 全程 | 项目仪表盘（入口） | dashboard / dashboard.html | 整个项目 | SKILL.md |",
        "| 全程 | 项目总览 + 工具速查 | overview / overview.html | 整个项目 | 本文件 |",
        "| 全程 | 现场核对 | field-check / field-check.html | 未知 / 待确认 / 未跑 / 阻塞 | SKILL.md |"]
rows += [f"| {PN[t['phase']]} | {t['name']} | {t['tpl']} / {t['file']} | {'、'.join('`' + p + '`' for p in t['path'])} | {t.get('method', '')} |" for t in TOOLS]
idx = ROOT / "references" / "tools-index.md"
s = idx.read_text("utf-8")
block = "<!-- tools:start（由 dev/build.py 根据 tools.json 生成，请勿手改） -->\n| 阶段 | 工具 | 模板 / 输出文件 | 数据路径 | 方法 |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n<!-- tools:end -->"
s2 = re.sub(r"<!-- tools:start.*?<!-- tools:end -->", lambda m: block, s, flags=re.S)
if s2 != s: idx.write_text(s2, "utf-8"); print("updated references/tools-index.md")
for f in ("SKILL.md", "README.md"):
    p = ROOT / f
    t = p.read_text("utf-8"); t2 = re.sub(r"\d+(?= ?个工具)", str(N), t)
    if t2 != t: p.write_text(t2, "utf-8"); print("updated", f, "→", N, "个工具")


def replace_block(rel, start, end, body):
    p = ROOT / rel
    s = p.read_text("utf-8")
    block = start + "\n" + body.rstrip() + "\n" + end
    s2, n = re.subn(re.escape(start) + r".*?" + re.escape(end), lambda m: block, s, count=1, flags=re.S)
    if n != 1:
        sys.exit("%s 缺少 %s … %s" % (rel, start, end))
    if s2 != s:
        p.write_text(s2, "utf-8")
        print("updated", rel)


def enter_groups(skip):
    groups, seen = [], {}
    for spec in GATES.get("enter") or []:
        if bool(spec.get("skip")) != skip:
            continue
        into = spec["into"]
        if into not in seen:
            seen[into] = []
            groups.append(into)
        seen[into].append(spec)
    return groups, seen


PHN = {p["k"]: p["n"] for p in PHASES}
eg, es = enter_groups(False)
enter_lines = ["| 进入阶段 | 前置条件 |", "|---|---|"]
for into in eg:
    enter_lines.append("| %s | %s |" % (PHN[into], " + ".join(s["skill"] for s in es[into])))
enter_lines += [
    "",
    "交付画布额外入场（同样可「我知道，先继续」；方法见 `references/delivery.md`）：",
    "",
    "| 进入阶段 | 额外条件 |",
    "|---|---|",
]
xg, xs = enter_groups(True)
for into in xg:
    enter_lines.append("| %s | %s |" % (PHN[into], " + ".join(s["skill"] for s in xs[into])))
replace_block("SKILL.md", "<!-- gates:enter:start -->", "<!-- gates:enter:end -->", "\n".join(enter_lines))

by_phase = {p["k"]: [] for p in PHASES}
for t in TOOLS:
    by_phase[t["phase"]].append(t)
core_lines = ["| 阶段 | 核心画布 | 可选工具 | 方法 |", "|---|---|---|---|"]
for p in PHASES:
    k, n = p["k"], p["n"]
    cores = sorted(
        [t for t in by_phase[k] if t.get("core") == 1],
        key=lambda t: 1 if is_delivery(t) else 0,
    )
    opts = [t for t in by_phase[k] if t.get("core") != 1]
    core_s = "、".join(t.get("coreLabel") or short_name(t["name"]) for t in cores) or "—"
    opt_s = "、".join(short_name(t["name"]) for t in opts) or "—"
    mds = []
    for t in by_phase[k]:
        md = (t.get("method") or "").split("§")[0].strip()
        if md and md not in mds:
            mds.append(md)
    method_s = "、".join("`delivery.md`" if m == "delivery.md" else "`references/%s`" % m for m in mds)
    core_lines.append("| %s | %s | %s | %s |" % (n, core_s, opt_s, method_s))
core_lines.append("| 开工（用户确认后） | docs（含 tasks / eval-contract / runbook）+ FastAPI/Vite 空壳 | — | `references/handoff.md` |")
replace_block("SKILL.md", "<!-- gates:cores:start -->", "<!-- gates:cores:end -->", "\n".join(core_lines))

file_to_tool = {t["file"]: t for t in TOOLS}
deliv_lines = ["| 交付阶段 | 挂在 | 新画布（本页） | 复用已有画布 | 数据路径 | 必备 |", "|---|---|---|---|---|---|"]
for item in GATES.get("delivery") or []:
    t = file_to_tool[item["file"]]
    path = (t.get("path") or [""])[0]
    deliv_lines.append("| %s %s | %s | %s | %s | `%s` | %s |" % (
        item["n"], item["title"], item["hang"], short_name(t["name"]), item["reuse"], path, delivery_required(t)))
replace_block("references/delivery.md", "<!-- gates:delivery:start -->", "<!-- gates:delivery:end -->", "\n".join(deliv_lines))

dx_lines = ["| 进入 | 额外交付条件（可「我知道，先继续」） |", "|---|---|"]
for spec in GATES.get("enter") or []:
    if spec.get("skip"):
        dx_lines.append("| %s | %s |" % (PHN[spec["into"]], spec["skill"]))
replace_block("references/delivery.md", "<!-- gates:enter-delivery:start -->", "<!-- gates:enter-delivery:end -->", "\n".join(dx_lines))

warn_brief = "、".join(short_name(t["name"]) for t in delivery_core_tools())
policy = (
    "开工阻断：画像、PoV、选中点子、盒子。"
    "`meta.entry=enterprise` 时另阻断空的切片表与现场调查表（行可全是未知）。"
    "糊需求与未选入口：下列为空只警告、不阻断：%s。" % warn_brief
)
replace_block("references/delivery.md", "<!-- gates:handoff-policy:start -->", "<!-- gates:handoff-policy:end -->", policy)

ho_lines = ["阻断缺口（缺任一则不生成）：", ""]
for spec in GATES.get("handoffBlock") or []:
    ho_lines.append("- " + spec["md"])
ent = GATES.get("handoffBlockEnterprise") or []
if ent:
    ho_lines += ["", "企业入口额外阻断（`meta.entry=enterprise`；行可全是未知，但表不能空）：", ""]
    for spec in ent:
        ho_lines.append("- " + spec["md"])
ho_lines += ["", "降级提醒（仍生成，写入文档）：", ""]
for spec in handoff_warn_specs():
    ho_lines.append("- " + spec["md"])
replace_block("references/handoff.md", "<!-- gates:handoff:start -->", "<!-- gates:handoff:end -->", "\n".join(ho_lines))

print(f"tools.json: {N} 个工具")
