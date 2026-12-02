#!/usr/bin/env python3
"""tools.json 门禁：阶段入场、开工阻断/警告。validate.py 与 handoff.py 共用。

口径（不要合成一张表）：
- core:1 = 仪表盘下一步 / SKILL 核心画布（设计 5 + 交付 7）
- gates.enter = 进入下一阶段的 ⚠️（含可跳过的 3 张交付表）
- gates.handoffBlock = 开工 ❌（画像 / PoV / 选中点子 / 盒子）
- gates.handoffBlockEnterprise = 企业入口额外 ❌（切片表、现场调查表；行可全是未知）
- handoff ⚠️ = gates.handoffWarnExtra + 7 张交付核心（空表不阻断；企业入口已阻断的不再警告）
"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
_REG = None


def registry():
    global _REG
    if _REG is None:
        _REG = json.loads((ROOT / "tools.json").read_text("utf-8"))
    return _REG


def phases():
    return registry()["phases"]


def delivery_stages():
    return registry().get("deliveryStages") or []


def tools():
    return registry()["tools"]


def gates():
    g = registry().get("gates")
    if not isinstance(g, dict):
        raise SystemExit("tools.json 缺少 gates")
    return g


def phase_order():
    return [p["k"] for p in phases()]


def phase_cn(k):
    for p in phases():
        if p["k"] == k:
            return p["n"]
    return k


def has(o):
    if o is None or o is False:
        return False
    if isinstance(o, list):
        return len(o) > 0
    if isinstance(o, dict):
        return any(k != "id" and has(v) for k, v in o.items())
    if isinstance(o, (int, float)):
        return o != 0
    return str(o).strip() not in ("", "false", "False")


def txt(o):
    if o is None:
        return ""
    if isinstance(o, str):
        return o.strip()
    if isinstance(o, (int, float)):
        return str(o)
    if isinstance(o, dict):
        return str(o.get("text") or o.get("name") or o.get("title") or o.get("action") or "").strip()
    return str(o).strip()


def at(d, path, default=None):
    o = d
    for k in path.split("."):
        if not isinstance(o, dict):
            return default
        o = o.get(k)
    return default if o is None else o


def nonempty(d, path):
    o = at(d, path, default=None)
    if path == "prototype.plan" and isinstance(o, dict) and "fidelity" in o:
        return True
    return has(o)


def table_rows(tables, key):
    t = (tables or {}).get(key) if isinstance(tables, dict) else None
    if isinstance(t, dict):
        rows = t.get("rows") or []
    elif isinstance(t, list):
        rows = t
    else:
        rows = []
    return [r for r in rows if isinstance(r, dict)]


def rows_have_content(tables, key):
    """表是否有实质行（只有 columns 或只有 id 的空壳不算）。"""
    return any(
        any(k != "id" and has(v) for k, v in r.items())
        for r in table_rows(tables, key)
    )


def selected_items(d, path="ideate.matrix"):
    mx = at(d, path) or {}
    items = mx.get("items") if isinstance(mx, dict) else mx
    out = []
    for x in items or []:
        if isinstance(x, dict) and x.get("selected"):
            out.append(x)
    return out


def filled(d, spec):
    kind = spec.get("kind") or "path"
    if kind == "path":
        return nonempty(d, spec["path"])
    if kind == "table":
        return rows_have_content(d.get("tables"), spec["path"])
    if kind == "selected":
        return bool(selected_items(d, spec.get("path") or "ideate.matrix"))
    if kind == "any":
        return any(nonempty(d, p) for p in spec.get("paths") or [])
    if kind == "box":
        box = at(d, spec.get("path") or "prototype.box") or {}
        return bool(txt(box.get("name")) or txt(box.get("slogan")) or has(box))
    raise ValueError("unknown gate kind: %s" % kind)


def is_delivery(t):
    return str(t.get("method") or "").startswith("delivery.md")


def delivery_section(t):
    m = re.search(r"§(\d+)", t.get("method") or "")
    return int(m.group(1)) if m else 99


def core_tools():
    return [t for t in tools() if t.get("core") == 1]


def delivery_core_tools():
    return sorted(
        [t for t in tools() if t.get("core") == 1 and is_delivery(t)],
        key=delivery_section,
    )


def short_name(name):
    """中文名后的拉丁后缀剥掉：用户画像 Persona → 用户画像；JTBD → PoV → HMW 保持原样。"""
    m = re.match(r"^(.+?)\s+[A-Za-z].*$", name or "")
    if m and re.search(r"[\u4e00-\u9fff]", m.group(1)):
        return m.group(1)
    return name


def tool_by_file(file):
    for t in tools():
        if t.get("file") == file:
            return t
    return None


def delivery_required(t):
    """delivery.md 总表「必备」列：由 core / enter.skip / 阶段推导，不手写。"""
    for spec in gates().get("enter") or []:
        if spec.get("skip") and spec.get("file") == t.get("file"):
            into = spec.get("into")
            return "进入%s前" % phase_cn(into).replace("视角", "")
    if t.get("core") != 1:
        return "否"
    if t.get("phase") == "reflect":
        return "开工建议"
    return "是"


def handoff_warn_specs():
    """开工警告：移情图 / 故事板 + 7 张交付核心。"""
    specs = list(gates().get("handoffWarnExtra") or [])
    for t in delivery_core_tools():
        key = (t.get("path") or [""])[0]
        label = "%s %s" % (short_name(t["name"]), key)
        md = "%s `%s`" % (short_name(t["name"]), key)
        if key.startswith("tables."):
            specs.append({"kind": "table", "path": key.split(".", 1)[1], "label": label, "md": md, "file": t["file"]})
        else:
            specs.append({"kind": "path", "path": key, "label": label, "md": md, "file": t["file"]})
    return specs


def check_enter(d):
    """若 meta.phase 已越过某入场点，返回 ⚠️ 文案列表。"""
    order = phase_order()
    meta = d.get("meta") or {}
    phase = meta.get("phase", "empathize")
    out = []
    if phase not in order:
        out.append("meta.phase 值 %r 不合法，应为 %s" % (phase, order))
        return out
    pi = order.index(phase)
    last = order[-1]
    for spec in gates().get("enter") or []:
        into = spec.get("into")
        if into not in order or pi < order.index(into):
            continue
        if filled(d, spec):
            continue
        empty = spec.get("empty") or ((spec.get("path") or "") + " 为空")
        hint = spec.get("hint") or ""
        if into == last:
            head = "meta.phase 已是 %s，但 %s" % (into, empty)
        else:
            head = "meta.phase 已是 %s 或更后阶段，但 %s" % (into, empty)
        out.append("%s；%s" % (head, hint) if hint else head)
    return out


def handoff_gaps(d):
    """返回 (阻断缺口, 降级提醒)。阻断缺口在未加 --continue 时使脚本退出且不写文件。"""
    block, warn = [], []
    blocked_paths = set()
    for spec in gates().get("handoffBlock") or []:
        if not filled(d, spec):
            block.append(spec["label"])
            blocked_paths.add(spec.get("path"))
    if (d.get("meta") or {}).get("entry") == "enterprise":
        for spec in gates().get("handoffBlockEnterprise") or []:
            if not filled(d, spec):
                block.append(spec["label"])
                blocked_paths.add(spec.get("path"))
    for spec in handoff_warn_specs():
        if not filled(d, spec):
            if spec.get("path") in blocked_paths:
                continue
            warn.append(spec["label"])
    return block, warn


def registry_problems():
    """给 build.py / --selftest 用的登记一致性。"""
    problems = []
    try:
        g = gates()
    except SystemExit as e:
        return [str(e)]
    order = phase_order()
    files = {t["file"] for t in tools()}
    cores = core_tools()
    dcores = delivery_core_tools()
    design_cores = [t for t in cores if not is_delivery(t)]
    if len(cores) != 12:
        problems.append("core:1 应为 12 个，当前 %d" % len(cores))
    if len(design_cores) != 5:
        problems.append("设计核心应为 5 个，当前 %d" % len(design_cores))
    if len(dcores) != 7:
        problems.append("交付核心应为 7 个，当前 %d" % len(dcores))
    block = g.get("handoffBlock") or []
    if len(block) != 4:
        problems.append("handoffBlock 应为 4 条，当前 %d" % len(block))
    ent = g.get("handoffBlockEnterprise") or []
    if len(ent) != 2:
        problems.append("handoffBlockEnterprise 应为 2 条，当前 %d" % len(ent))
    ent_paths = {s.get("path") for s in ent}
    if ent and ent_paths != {"slice", "environment"}:
        problems.append("handoffBlockEnterprise 路径应为 slice 与 environment，当前 %s" % sorted(ent_paths))
    for spec in (g.get("enter") or []) + block + (g.get("handoffWarnExtra") or []) + list(ent):
        into = spec.get("into")
        if into and into not in order:
            problems.append("gates 未知 into %s" % into)
        if spec.get("file") and spec["file"] not in files:
            problems.append("gates 未知 file %s" % spec["file"])
        for f in spec.get("files") or []:
            if f not in files:
                problems.append("gates 未知 file %s" % f)
        kind = spec.get("kind")
        if kind not in ("path", "table", "selected", "any", "box"):
            problems.append("gates 未知 kind %s" % kind)
    skip_files = {s.get("file") for s in g.get("enter") or [] if s.get("skip")}
    if skip_files != {"table-environment.html", "table-slice.html", "table-evalMetrics.html"}:
        problems.append("可跳过入场应为 environment / slice / evalMetrics，当前 %s" % sorted(skip_files))
    delivery_files = {t["file"] for t in tools() if is_delivery(t)}
    noted = {x.get("file") for x in g.get("delivery") or []}
    if noted != delivery_files:
        problems.append("gates.delivery 与 delivery.md 工具不一致")
    keys = [s.get("k") for s in delivery_stages()]
    if len(keys) != 8 or len(set(keys)) != 8:
        problems.append("deliveryStages 应为 8 个互异 k，当前 %s" % keys)
    for st in delivery_stages():
        for f in st.get("files") or []:
            if f not in files:
                problems.append("deliveryStages.%s 未知文件 %s" % (st.get("k"), f))
        if not st.get("ask"):
            problems.append("deliveryStages.%s 缺少 ask" % st.get("k"))
    return problems
