#!/usr/bin/env python3
"""从设计思维 project.json 生成开工包：docs + FastAPI/Vite 空壳（含产品内 Agent）。

用法:
  python3 handoff.py <project.json> [输出目录] [--force] [--continue]

默认输出到 JSON 所在目录。已存在的 frontend/、backend/ 文件不会覆盖，除非 --force。
AGENTS.md、DESIGN.md、README.md、docs/*.md 每次都会重写（含 tasks.md / eval-contract.md / runbook.md）。
若项目旁已有本体产物，再拷 docs/ontology/；没有则不建空目录。
有阻断缺口时退出码 1、不写文件；用户说「我知道，先继续」时加 --continue。
企业入口（meta.entry=enterprise）另阻断空切片表、空现场调查表。
"""
import datetime, hashlib, json, pathlib, re, shutil, sys, tempfile
from gates import handoff_gaps
from pack_compile import apply_to_project, experience, fill_when_where, ts_config

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCAFFOLD = ROOT / "assets" / "app-scaffold"


def has(o):
    if o is None or o is False:
        return False
    if isinstance(o, list):
        return len(o) > 0
    if isinstance(o, dict):
        return any(k != "id" and has(v) for k, v in o.items())
    if isinstance(o, (int, float)):
        return o != 0
    return str(o).strip() != ""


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


def texts(arr):
    out = []
    for x in arr or []:
        t = txt(x)
        if t:
            out.append(t)
    return out


def cell(v):
    if isinstance(v, bool):
        return "是" if v else "否"
    t = txt(v)
    return t.replace("|", "/") if t else "—"


def table_rows(tables, key):
    tb = (tables or {}).get(key) if isinstance(tables, dict) else None
    if isinstance(tb, dict):
        rows = tb.get("rows") or []
    elif isinstance(tb, list):
        rows = tb
    else:
        rows = []
    return [r for r in rows if isinstance(r, dict)]


def md_table(rows, cols):
    if not rows:
        return "（未填写）\n"
    lines = [
        "| " + " | ".join(label for _, label in cols) + " |",
        "|" + "|".join("---" for _ in cols) + "|",
    ]
    for r in rows:
        lines.append("| " + " | ".join(cell(r.get(k)) for k, _ in cols) + " |")
    return "\n".join(lines) + "\n"


def md_board(cards, cols):
    if not isinstance(cards, dict):
        return "（未填写）\n"
    lines, any_card = [], False
    for k, label in cols:
        items = texts(cards.get(k) or [])
        if items:
            any_card = True
            lines.append("**%s**" % label)
            lines.extend("- " + t for t in items)
            lines.append("")
    return ("\n".join(lines) + "\n") if any_card else "（未填写）\n"


def at(d, path, default=None):
    o = d
    for k in path.split("."):
        if not isinstance(o, dict):
            return default
        o = o.get(k)
    return default if o is None else o


def slugify(s):
    """npm/包名可用的 ASCII slug。纯中文名落到 app-<sha1 前 8 位>，避免全部变成 app。"""
    s = (s or "").strip()
    a = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    if len(a) >= 2:
        return a[:48]
    if not s:
        return "app"
    return "app-" + hashlib.sha1(s.encode("utf-8")).hexdigest()[:8]


def bullets(items, empty="（未填写）"):
    items = [x for x in items if x]
    if not items:
        return empty + "\n"
    return "".join("- " + x + "\n" for x in items)


def collect_verify(d):
    out = []

    def walk(o, path):
        if isinstance(o, dict):
            tv = o.get("toVerify")
            if isinstance(tv, list):
                for v in tv:
                    t = v if isinstance(v, str) else txt(v)
                    if t:
                        out.append((path or "project", t))
            for k, v in o.items():
                if k != "toVerify":
                    walk(v, path + "." + k if path else k)
        elif isinstance(o, list):
            for i, x in enumerate(o):
                walk(x, "%s[%d]" % (path, i))

    walk(d, "")
    return out


def jobs_lines(jobs):
    if isinstance(jobs, dict):
        lines = []
        for k, label in (("functional", "功能"), ("emotional", "情感"), ("social", "社交")):
            v = jobs.get(k)
            if isinstance(v, list):
                v = "；".join(texts(v))
            v = txt(v)
            if v:
                lines.append("%s：%s" % (label, v))
        return lines
    if isinstance(jobs, list):
        return texts(jobs)
    t = txt(jobs)
    return [t] if t else []


def selected_ideas(d):
    mx = at(d, "ideate.matrix") or {}
    items = mx.get("items") if isinstance(mx, dict) else mx
    out = []
    for x in items or []:
        if isinstance(x, dict) and x.get("selected") and txt(x):
            out.append(x)
    return out


def unselected_ideas(d):
    mx = at(d, "ideate.matrix") or {}
    items = mx.get("items") if isinstance(mx, dict) else mx
    out = []
    for x in items or []:
        if isinstance(x, dict) and not x.get("selected") and txt(x):
            out.append(x)
    return out


def product_name(d):
    return (
        txt(at(d, "prototype.box.name"))
        or txt(d.get("name"))
        or txt(at(d, "meta.project"))
        or "未命名产品"
    )


def extract(d):
    meta = d.get("meta") or {}
    box = at(d, "prototype.box") or {}
    plan = at(d, "prototype.plan") or {}
    define = d.get("define") or {}
    jtbd = define.get("jtbd") or {}
    pov = define.get("pov") or {}
    personas = d.get("personas") or []
    name = product_name(d)
    ont = meta.get("ontology") if isinstance(meta.get("ontology"), dict) else {}
    return {
        "meta": meta,
        "name": name,
        "slug": slugify(txt(box.get("name")) or txt(meta.get("project"))),
        "challenge": txt(meta.get("challenge")),
        "generated": txt(meta.get("generatedBy")) or "ai",
        "entry": txt(meta.get("entry")),
        "slogan": txt(box.get("slogan")),
        "box": box,
        "plan": plan,
        "jtbd": jtbd,
        "pov": pov,
        "hmw": define.get("hmw") or [],
        "insights": define.get("insights") or [],
        "personas": personas,
        "empathy": d.get("empathyMap") or {},
        "journey": d.get("journey") or {},
        "storyboard": d.get("storyboard") or {},
        "hook": d.get("hook") or {},
        "value": d.get("valueCanvas") or {},
        "selected": selected_ideas(d),
        "unselected": unselected_ideas(d),
        "verify": collect_verify(d),
        "tables": d.get("tables") or {},
        "boards": d.get("boards") or {},
        "ontology": ont,
        "hasOntology": txt(ont.get("status")) == "generated",
        "now": datetime.datetime.now().isoformat(timespec="seconds"),
    }


def ontology_status(x):
    st = txt((x.get("ontology") or {}).get("status"))
    return st if st in ("none", "skipped", "generated") else "none"


def find_ontology_src(root, d=None):
    """项目旁已生成的本体产物目录（yaml 或 docs/ontology）。没有则 None。"""
    root = pathlib.Path(root)
    meta = ((d or {}).get("meta") or {}) if isinstance(d, dict) else {}
    ont = meta.get("ontology") if isinstance(meta.get("ontology"), dict) else {}
    candidates = []
    copied = txt(ont.get("copiedTo"))
    if copied:
        candidates.append(root / copied)
    workdir = txt(ont.get("workdir"))
    if workdir:
        candidates.append(root / workdir / "yaml")
        candidates.append(root / workdir)
    candidates.append(root / "docs" / "ontology")
    if root.exists():
        for p in sorted(root.glob("ontology_*/yaml")):
            candidates.append(p)
    seen = set()
    for c in candidates:
        try:
            c = c.resolve()
        except OSError:
            continue
        if c in seen or not c.is_dir():
            continue
        seen.add(c)
        names = {f.name for f in c.iterdir() if f.is_file()}
        if any(n.endswith(".yaml") or n.endswith(".yml") or n == "ontology-graph.html" for n in names):
            return c
    return None


def copy_ontology(src_dir, dest_root):
    """把本体 yaml/图谱拷进开工包 docs/ontology/。返回拷贝的相对路径列表。"""
    if src_dir is None:
        return []
    src_dir = pathlib.Path(src_dir)
    if not src_dir.is_dir():
        return []
    out = pathlib.Path(dest_root) / "docs" / "ontology"
    names = (
        "ontology-graph.html",
        "ontology-model.json",
        "quality-report.json",
        "validation-report.json",
    )

    def want(f):
        return f.is_file() and (f.suffix.lower() in (".yaml", ".yml") or f.name in names)

    files = [f for f in sorted(src_dir.iterdir()) if want(f)]
    extras = []
    parent = src_dir.parent
    if src_dir.name == "yaml" and parent.is_dir():
        for extra in ("quality-report.json",):
            p = parent / extra
            if p.is_file() and extra not in {f.name for f in files}:
                extras.append(p)
    if not files and not extras:
        return []
    try:
        same = src_dir.resolve() == out.resolve()
    except OSError:
        same = False
    if same:
        return ["docs/ontology/" + f.name for f in files]
    out.mkdir(parents=True, exist_ok=True)
    copied = []
    for f in files:
        dest = out / f.name
        try:
            if dest.exists() and dest.samefile(f):
                copied.append("docs/ontology/" + f.name)
                continue
        except OSError:
            pass
        shutil.copy2(f, dest)
        copied.append("docs/ontology/" + f.name)
    for p in extras:
        extra = p.name
        dest = out / extra
        try:
            if dest.exists() and dest.samefile(p):
                copied.append("docs/ontology/" + extra)
                continue
        except OSError:
            pass
        shutil.copy2(p, dest)
        copied.append("docs/ontology/" + extra)
    return copied


def gaps_for(d):
    """返回 (阻断缺口, 降级提醒)。清单来自 tools.json → gates。"""
    return handoff_gaps(d)


def persona_block(p, i):
    name = txt(p.get("name")) or "画像 %d" % (i + 1)
    lines = ["### %s" % name]
    if txt(p.get("snapshot")):
        lines.append(txt(p.get("snapshot")))
    if p.get("tags"):
        lines.append("标签：" + "、".join(texts(p.get("tags"))))
    jl = jobs_lines(p.get("jobs"))
    if jl:
        lines.append("任务：")
        lines.extend("- " + x for x in jl)
    pains = texts(p.get("pains"))
    if pains:
        lines.append("痛点：")
        lines.extend("- " + x for x in pains)
    if txt(p.get("quote")):
        lines.append("引言：" + txt(p.get("quote")))
    if txt(p.get("motivation")):
        lines.append("动机：" + txt(p.get("motivation")))
    return "\n".join(lines) + "\n"


def jtbd_text(j):
    if not isinstance(j, dict) or not has(j):
        return "（未填写）"
    sit = txt(j.get("situation"))
    mot = txt(j.get("motivation"))
    out = txt(j.get("outcome"))
    if sit or mot or out:
        core = "。".join(x for x in (sit, mot, out) if x)
    else:
        core = "（未填写）"
    extra = jobs_lines(j)
    extra = [x for x in extra if x.split("：", 1)[-1]]
    return core + (("\n" + "\n".join("- " + x for x in extra)) if extra else "")


def pov_text(p):
    if not isinstance(p, dict) or not has(p):
        return "（未填写）"
    user, need, insight = txt(p.get("user")), txt(p.get("need")), txt(p.get("insight"))
    if user or need or insight:
        return "我们遇见了 **%s**，他们需要 **%s**，因为 **%s**。" % (user or "？", need or "？", insight or "？")
    return "（未填写）"


SLICE_RUN_KINDS = ("选定机制", "切片步骤")
DEMO_PROOF_RE = re.compile(r"示例|模拟|mock|假数据|fixture|演示数据", re.I)
HARDWARE_RE = re.compile(r"柜机|开锁|开柜|协议|硬件|温控|厂商")
AGENT_READONLY_RE = re.compile(
    r"Agent.{0,24}(只读|只做推荐|只(做|能|可).{0,12}(推荐|查询|状态))"
)


def slice_run_rows(x):
    rows = table_rows(x.get("tables"), "slice")
    return [r for r in rows if txt(r.get("kind")) in SLICE_RUN_KINDS]


def slice_kind_rows(x, kind):
    return [r for r in slice_run_rows(x) if txt(r.get("kind")) == kind]


def rows_blob(rows, *fields):
    parts = []
    for r in rows:
        for f in fields:
            t = txt(r.get(f))
            if t:
                parts.append(t)
    return " ".join(parts)


def slice_src(x):
    return "tables.slice" if slice_run_rows(x) else "假设 · 【待补】"


def pending_tag(x):
    return "" if slice_run_rows(x) else " · 【待补】"


def mock_tag(x):
    return " · 现场条件未知/阻塞/拒绝，只 mock" if hardware_unknown(x) else ""


def agent_write_allowed(x):
    blob = rows_blob(slice_run_rows(x), "detail")
    if not blob:
        return True
    if AGENT_READONLY_RE.search(blob):
        return False
    if re.search(r"Agent.{0,16}(禁止写|不得写|不提供写|不做写)", blob):
        return False
    return True


def hardware_unknown(x):
    """未知 / 阻塞 / 拒绝访问的系统或接口 → V1 只 mock。不按行业关键词猜页面。"""
    for r in table_rows(x.get("tables"), "environment"):
        area = txt(r.get("area"))
        status = txt(r.get("status"))
        access = txt(r.get("access"))
        blob = " ".join(txt(r.get(k)) for k in ("finding", "gap", "status"))
        if area in ("系统", "接口"):
            if status in ("未知", "阻塞") or access in ("未知", "拒绝"):
                return True
        if HARDWARE_RE.search(blob):
            if status in ("未知", "阻塞") or re.search(r"未知|未确认|未对接", blob):
                return True
    return False


def environment_mock_rows(x):
    rows = []
    for r in table_rows(x.get("tables"), "environment"):
        status = txt(r.get("status"))
        access = txt(r.get("access"))
        if status in ("未知", "阻塞") or access in ("未知", "拒绝"):
            rows.append(r)
    return rows


def is_required_metric(r):
    v = r.get("required")
    return v is True or txt(v) in ("是", "true", "True", "必测", "1")


def proof_is_demo(proof):
    t = txt(proof)
    if not t:
        return True
    return bool(DEMO_PROOF_RE.search(t))


def split_metrics(x):
    """必测指标：真实「通过」进 V1 成功标准；未跑/示例进假设。"""
    accepted, assumed = [], []
    for r in table_rows(x.get("tables"), "evalMetrics"):
        if not is_required_metric(r):
            continue
        name = txt(r.get("metric"))
        if not name:
            continue
        line = "%s：%s" % (name, txt(r.get("criterion")) or "（未写验收条件）")
        st = txt(r.get("status"))
        proof = txt(r.get("proof"))
        if st == "通过" and proof and not proof_is_demo(proof):
            accepted.append(line)
        elif st == "通过" and proof_is_demo(proof):
            assumed.append("%s — 通过（示例/空证据，不得当 V1 验收）" % line)
        else:
            assumed.append("%s — %s" % (line, st or "未跑"))
    return accepted, assumed


def v1_constraint_notes(x):
    notes = []
    notes.append("空壳（`/`、`/agent`、`/task` 占位）不是产品；主路径见 `docs/tasks.md`，评测见 `docs/eval-contract.md`，启动与 mock 见 `docs/runbook.md`。")
    if hardware_unknown(x):
        notes.append("现场条件里系统或接口为未知、阻塞或拒绝访问：本包只做软件 mock，禁止对接未确认的真实系统。")
    if not agent_write_allowed(x):
        notes.append("切片规定产品内 Agent 只读（推荐/查状态）；写操作走页面主路径，Agent 不提供写工具。")
    if split_metrics(x)[1]:
        notes.append("必测指标未跑或证据为示例：不进入 V1 验收，写入「仍是假设」。")
    if slice_run_rows(x):
        notes.append("页面 / API / Agent 工具按 `tables.slice` 与 `tables.environment` 收口，不要按「下单/预约/开柜」等关键词发明行业页面。")
    else:
        notes.append("无切片：Spec 页面/API/对象标【待补】，不要发明预约、取件或其它行业假页面。")
    return notes


BANNED_IDENT = {
    "Order", "Appointment", "LockerCell", "CatalogItem", "Pickup", "Booking",
    "Locker", "Slot",
}
BANNED_PATH_FRAG = (
    "/order", "/pickup", "/api/appointments", "/api/slots", "/api/lockers",
    "/api/orders", "/api/pickup",
)
_OBJ_STOP = {
    "一条", "本班", "当前", "用户", "现场", "最小", "规则", "软件", "Agent", "V1",
    "App", "主路径", "状态", "查询",
}


def _slice_text(x):
    parts = []
    for r in slice_kind_rows(x, "切片步骤") + slice_kind_rows(x, "选定机制"):
        t = txt(r.get("detail"))
        if t:
            parts.append(t)
    return "\n".join(parts)


def _clean_phrase(p):
    p = txt(p)
    p = re.split(r"[，。；;：:]", p)[0].strip()
    p = re.sub(r"^(本班|当前|用户的|用户)", "", p)
    return p.strip(" 。；;，,的")


def _extract_object_phrase(text):
    if not text:
        return ""
    m = re.search(r"生成([^→\n]{2,16})", text)
    if m:
        p = _clean_phrase(m.group(1))
        if p:
            return p
    m = re.search(r"写入一条([^（(\n→，。]{1,12})", text)
    if m:
        p = _clean_phrase(m.group(1))
        if p == "未完":
            return "未完项"
        if p:
            return p
    m = re.search(r"抽出\s*\d+\s*条([^→\n，。]{2,12})", text)
    if m:
        p = _clean_phrase(m.group(1))
        if p:
            return p
    m = re.search(r"一条([^（(\n→]{1,8})[（(]", text)
    if m:
        p = _clean_phrase(m.group(1))
        if p == "未完":
            return "未完项"
        if p:
            return p
    m = re.search(r"查(?:询)?([^。、，,和与]{2,12})", text)
    if m:
        p = _clean_phrase(m.group(1))
        if p and p not in ("状态", "状态查询"):
            if "未完" in p:
                return "未完项"
            return p
    if re.search(r"选.{1,8}并支付", text):
        return "预订记录"
    return ""


def _ident_from_phrase(phrase):
    rules = (
        (r"未完", "OpenItem", "open-items"),
        (r"待确认", "Pending", "pending"),
        (r"工单草稿", "TicketDraft", "ticket-drafts"),
        (r"判定草稿|质检草稿|检验草稿", "Draft", "drafts"),
        (r"草稿", "Draft", "drafts"),
        (r"卡片", "Card", "cards"),
        (r"预订记录|预订", "Record", "records"),
        (r"记录", "Record", "records"),
    )
    for pat, ident, slug in rules:
        if re.search(pat, phrase or ""):
            if ident in BANNED_IDENT:
                return "Record", "records"
            return ident, slug
    return "Record", "records"


def _extract_fields(text, obj_phrase):
    fields = []
    seen = set()

    def add(p):
        p = _clean_phrase(p)
        if not p or len(p) > 12 or p in seen or p in _OBJ_STOP:
            return
        if obj_phrase and (p == obj_phrase or p in obj_phrase):
            return
        if re.search(r"mock|失败|示例|人工|通知|支付", p, re.I):
            return
        seen.add(p)
        fields.append(p)

    for m in re.finditer(r"（([^）]{2,40})）|\(([^)]{2,40})\)", text or ""):
        inner = m.group(1) or m.group(2)
        if re.search(r"mock|示例|失败", inner, re.I):
            continue
        for p in re.split(r"[+＋、/，,]", inner):
            add(p.strip())
    for m in re.finditer(r"抽出(?!\s*\d+\s*条)\s*([^→\n]{2,24})", text or ""):
        chunk = re.split(r"[，。；]", m.group(1))[0]
        for p in re.split(r"[与和、及]", chunk):
            add(p.strip())
    m = re.search(r"选([^→\n]{1,8})并支付", text or "")
    if m:
        add(m.group(1).strip())
    return fields[:6]


def _snake(ident):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", ident).lower()


def infer_domain(x):
    """从切片步骤/选定机制原文拆主对象、字段、API 路径。无切片则 Item + /api/items。"""
    pending = not slice_run_rows(x)
    src = slice_src(x) + (" · 未知系统只 mock" if hardware_unknown(x) else "")
    if pending:
        return {
            "ident": "Item",
            "label": "主路径对象",
            "name": "Item",
            "slug": "items",
            "path": "/api/items",
            "fields": "id, title, status",
            "meaning": "核心领域对象（按产品改名）【待补】",
            "src": src,
            "pending": True,
            "list_tool": "list_items",
            "get_tool": "get_item",
            "write_tool": "prepare_item",
        }
    text = _slice_text(x)
    phrase = _extract_object_phrase(text)
    if phrase:
        ident, slug = _ident_from_phrase(phrase)
        label = phrase
    else:
        ident, slug, label = "Record", "records", "主路径记录"
    if ident in BANNED_IDENT:
        ident, slug = "Record", "records"
    path = "/api/" + slug
    if any(b in path for b in BANNED_PATH_FRAG):
        ident, slug, path = "Record", "records", "/api/records"
    extra = _extract_fields(text, phrase)
    fields = "id, " + (", ".join(extra) + ", " if extra else "") + "status"
    mechs = slice_kind_rows(x, "选定机制")
    if mechs and txt(mechs[0].get("detail")):
        meaning = "主路径对象「%s」。选定机制：%s" % (label, txt(mechs[0].get("detail")))
    else:
        meaning = "主路径对象「%s」（按切片步骤）" % label
    snake = _snake(ident)
    return {
        "ident": ident,
        "label": label,
        "name": "%s（%s）" % (ident, label),
        "slug": slug,
        "path": path,
        "fields": fields,
        "meaning": meaning,
        "src": src,
        "pending": False,
        "list_tool": "list_" + slug.replace("-", "_"),
        "get_tool": "get_" + snake,
        "write_tool": "prepare_" + snake,
    }


def pack_exp(x):
    cached = x.get("_exp")
    if cached:
        return cached
    exp = experience(x, infer_domain(x))
    x["_exp"] = exp
    return exp


def infer_screens(x):
    """产品页面只从切片收口。失败格做成主路径页的错误态。不按关键词发明 /order /pickup。"""
    write = agent_write_allowed(x)
    steps = slice_kind_rows(x, "切片步骤")
    mechs = slice_kind_rows(x, "选定机制")
    screens = [
        {"path": "/", "name": "首页", "goal": "讲清产品是什么、主操作入口。空壳不是产品。", "src": "空壳默认"},
        {
            "path": "/agent",
            "name": "Agent",
            "goal": "用对话查询状态、给推荐；不提交写操作" if not write else "用对话完成主任务、查询状态、处理例外",
            "src": "tables.slice 选定机制" if (not write and slice_run_rows(x)) else "空壳默认",
        },
    ]
    if steps:
        for i, r in enumerate(steps):
            path = "/task" if len(steps) == 1 else "/task-%d" % (i + 1)
            name = "主路径" if len(steps) == 1 else "主路径 %d" % (i + 1)
            screens.append({
                "path": path,
                "name": name,
                "goal": txt(r.get("detail")) or "完成切片步骤",
                "src": "tables.slice 切片步骤",
            })
    elif mechs:
        screens.append({
            "path": "/task",
            "name": "主路径",
            "goal": txt(mechs[0].get("detail")) or "按选定机制完成主任务",
            "src": "tables.slice 选定机制",
        })
    else:
        screens.append({
            "path": "/task",
            "name": "主路径",
            "goal": "【待补】完成 JTBD 的主操作。无切片时不要发明行业页面。",
            "src": "假设 · 【待补】",
        })
    return screens


def infer_apis(x):
    d = infer_domain(x)
    apis = [
        ("GET", "/api/health", "存活检查", "前端 / 运维", "空壳默认"),
        ("POST", "/api/agent/chat", "产品内 Agent 对话（服务端调模型与工具）", "前端 Agent 页", "空壳默认"),
    ]
    src = d["src"]
    write = agent_write_allowed(x)
    pending = pending_tag(x)
    mock = "（未知/阻塞/拒绝的系统或接口只 mock）" if hardware_unknown(x) else ""
    who = "主流程（页面确认）；Agent 不调用" if not write else "主流程、Agent 工具（需用户确认）"
    label = d["label"]
    path = d["path"]
    apis.append(("GET", path, "「%s」列表" % label + mock + pending, "首页、主路径、Agent 工具", src))
    apis.append(("GET", path + "/:id", "查询一条「%s」" % label + mock + pending, "主路径、Agent 工具", src))
    apis.append(("POST", path, "创建或更新「%s」" % label + mock + pending, who, src))
    return apis


def infer_objects(x):
    d = infer_domain(x)
    return [
        ("User", "使用者", "id, displayName", "空壳默认"),
        (d["name"], d["meaning"], d["fields"], d["src"]),
    ]


def infer_tools(x):
    d = infer_domain(x)
    write = agent_write_allowed(x)
    src = slice_src(x)
    path = d["path"]
    tools = [
        (d["get_tool"], "查询一条「%s」" % d["label"], "GET %s/:id" % path, src),
        (d["list_tool"], "按条件查找「%s」" % d["label"], "GET %s" % path, src),
        ("recommend", "按主画像给出 1–3 个选项，附理由", "只读；可组合 %s + %s" % (d["get_tool"], d["list_tool"]), src),
    ]
    if write:
        tools.append((d["write_tool"], "准备一个写操作，**先给用户确认再提交**", "POST %s" % path, src))
    return tools


def build_prd(x):
    p0 = (x["personas"] or [{}])[0] if x["personas"] else {}
    selected = [txt(i) + (("（" + txt(i.get("note")) + "）") if isinstance(i, dict) and txt(i.get("note")) else "") for i in x["selected"]]
    unsel = [txt(i) for i in x["unselected"]]
    benefits = texts((x["box"] or {}).get("benefits"))
    features = texts((x["box"] or {}).get("features"))
    hmw = []
    for h in x["hmw"]:
        t = txt(h)
        if t:
            hmw.append(("★ " if isinstance(h, dict) and h.get("star") else "") + t)
    insights = []
    for i in x["insights"]:
        t = txt(i)
        if t:
            insights.append(("选中 · " if isinstance(i, dict) and i.get("selected") else "") + t)
    verify = ["%s — %s" % (p, t) for p, t in x["verify"]]
    ethics = (x["hook"] or {}).get("ethics") or {}
    kind = txt((x["plan"] or {}).get("kind"))
    learn = txt((x["plan"] or {}).get("learn"))
    core = txt((x["plan"] or {}).get("core"))

    box, box_assumed = fill_when_where(x)
    who = txt(box.get("who")) or txt(p0.get("name")) or txt((x["pov"] or {}).get("user"))
    lines = []
    lines.append("# PRD · %s\n" % x["name"])
    lines.append("> 从设计思维项目生成。数据来源 `generatedBy=%s`。生成时间 %s。" % (x["generated"], x["now"]))
    if x.get("entry") == "oneshot" or x.get("generated") == "ai":
        lines.append("> 本包按假设填写（糊需求或 generatedBy=ai）：工作流是候选、结果待确认、指标未跑。coding agent 可实现主路径，不要当成客户已确认。")
    lines.append("> 空壳（`frontend/` 的 `/` 与 `/agent`）不是产品。未知或阻塞的系统/接口在 V1 只 mock。")
    lines.append("> 依据：`docs/idea.md`。实现细节见 `docs/spec.md`。任务清单 `docs/tasks.md`，评测合同 `docs/eval-contract.md`。\n")
    lines.append("## 1. 一句话\n")
    one = x["slogan"] or x["challenge"] or "【待补】用一句话说清给谁、解决什么"
    lines.append(one + "\n")
    if x["challenge"] and x["challenge"] != one:
        lines.append("设计挑战：" + x["challenge"] + "\n")
    lines.append("## 2. 问题与谁痛\n")
    lines.append("- 谁：%s" % (who or "【待补】"))
    ww = " · ".join([txt(box.get("when")) or "【待补】", txt(box.get("where")) or "【待补】"])
    if box_assumed:
        ww += "（假设，由画像/挑战回退）"
    lines.append("- 何时何地：%s" % ww)
    lines.append("- 为什么现在：%s" % (txt(box.get("why")) or txt((x["empathy"] or {}).get("coreInsight")) or "【待补】"))
    lines.append("- 现在怎么凑合：见旅程图与痛点；不要把方案写成现状。\n")
    if txt((x["empathy"] or {}).get("coreInsight")):
        lines.append("核心洞察：" + txt(x["empathy"]["coreInsight"]) + "\n")
    lines.append("## 3. 用户与任务\n")
    if x["personas"]:
        for i, p in enumerate(x["personas"]):
            if isinstance(p, dict):
                lines.append(persona_block(p, i))
    else:
        lines.append("（未填写用户画像）\n")
    lines.append("### JTBD\n")
    lines.append(jtbd_text(x["jtbd"]) + "\n")
    lines.append("## 4. 洞察与视角\n")
    lines.append(pov_text(x["pov"]) + "\n")
    if insights:
        lines.append("洞察：\n" + bullets(insights))
    if hmw:
        lines.append("HMW：\n" + bullets(hmw))
    lines.append("## 5. V1 范围\n")
    lines.append("选中方向：\n" + bullets(selected, "【待补】请在丘吉尔矩阵勾选至少 1 个点子\n"))
    if features:
        lines.append("盒子上的功能（V1 候选）：\n" + bullets(features))
    if benefits:
        lines.append("用户能感知的益处：\n" + bullets(benefits))
    if core:
        lines.append("原型要学的核心：" + core + "\n")
    chosen_mech = [
        txt(r.get("detail")) for r in slice_run_rows(x)
        if txt(r.get("kind")) == "选定机制" and txt(r.get("detail"))
    ]
    if chosen_mech:
        lines.append("纵向切片选定机制（V1 可运行边界）：\n" + bullets(chosen_mech))
    lines.append("价格/约束：" + (txt((x["box"] or {}).get("price")) or "（未填写）") + "\n")
    nongoal = [txt(r.get("statement")) for r in table_rows(x.get("tables"), "outcome")
               if txt(r.get("kind")) == "非目标" and txt(r.get("statement"))]
    lines.append("## 6. 非目标（本版本不做）\n")
    lines.append(bullets(nongoal + unsel, "【待补】至少列出 3 条明确不做的，可从矩阵未选项或结果约定里挑\n"))
    metric_ok, metric_assumed = split_metrics(x)
    write = agent_write_allowed(x)
    agent_ok = (
        "产品内 Agent 能用只读工具完成查询/推荐；不要求写工具（切片约束）"
        if not write
        else "产品内 Agent 能用工具完成至少 1 个只读查询和 1 个需确认的写操作（写操作可先 mock）"
    )
    lines.append("## 7. 成功标准\n")
    lines.append("本包验收是**软件 V1 可演示**。未跑或示例数据的现场指标见第 9 节，不当作 V1 门槛。\n")
    v1_notes = v1_constraint_notes(x)
    for n in v1_notes:
        lines.append("- " + n)
    if v1_notes:
        lines.append("")
    lines.append(bullets([
        learn and ("学习目标（来自原型规划）：" + learn),
        "主路径可演示：用户不靠说明书走完「触发 → 完成任务 → 看到结果」",
        agent_ok,
    ] + metric_ok))
    lines.append("## 8. 约束\n")
    if kind:
        lines.append("- 原型类型（设计侧）：`%s`。本开工包是**软件 V1**，硬件/现场服务用软件流程近似。\n" % kind)
    imp, selfu = txt(ethics.get("improves")), txt(ethics.get("selfUse"))
    lines.append("- Hook 伦理：让用户生活更好 = %s；设计者自己会用 = %s" % (imp or "未填", selfu or "未填"))
    lines.append("- 产品内 Agent 不得操纵上瘾、不得隐瞒自动操作、密钥不得进前端。")
    lines.append("- 个保：能不采的个人数据就不采。\n")
    lines.append("## 9. 仍是假设（须真人验证）\n")
    assume = list(verify)
    assume += metric_assumed
    lines.append(bullets(assume, "（项目里还没有 toVerify）\n"))
    lines.append("## 10. 来源\n")
    lines.append("- 设计思维 `project.json`（meta.generatedBy=%s）" % x["generated"])
    lines.append("- 本文件由 `scripts/handoff.py` 抽取；标「假设」或「【待补】」的不是用户原话。\n")
    tables = x.get("tables") or {}
    lines.append("## 11. 候选工作流\n")
    lines.append("来自 `tables.workflows`。入选须有证据和确认日志；不要把方案写成现状。\n")
    lines.append(md_table(table_rows(tables, "workflows"), (
        ("name", "工作流"), ("trigger", "触发"), ("steps", "步骤"),
        ("fallback", "回退"), ("evidence", "证据"), ("source", "来源"),
        ("disposition", "处置"), ("freq", "频率"), ("cost", "成本"),
        ("stopCost", "停做代价"), ("worth", "值不值得做"),
    )))
    lines.append("## 12. 结果、范围与责任\n")
    lines.append("来自 `tables.outcome`。PoV 回答为谁解决什么；本表回答做到哪、谁拍板、何时停。\n")
    lines.append(md_table(table_rows(tables, "outcome"), (
        ("kind", "类型"), ("statement", "约定"), ("evidence", "证据"),
        ("owner", "责任人"), ("check", "如何验收"), ("status", "状态"),
    )))
    lines.append("## 13. 现场条件\n")
    lines.append("来自 `tables.environment`。未知就写未知；不要在未知条件上设计方案。\n")
    lines.append(md_table(table_rows(tables, "environment"), (
        ("area", "类别"), ("class", "分级"), ("finding", "发现"),
        ("evidence", "证据"), ("access", "访问"), ("nAReason", "不适用原因"),
        ("gap", "缺口 / 风险"), ("owner", "现场责任人"), ("status", "状态"),
    )))
    return "\n".join(lines).rstrip() + "\n"


def build_spec(x):
    screens = infer_screens(x)
    apis = infer_apis(x)
    objs = infer_objects(x)
    tools = infer_tools(x)
    exp = pack_exp(x)
    frames = exp.get("frames") or []
    p0 = (x["personas"] or [{}])[0] if x["personas"] else {}
    user = txt(p0.get("name")) or txt((x["pov"] or {}).get("user")) or "主用户"
    lines = []
    lines.append("# 详细设计 · %s\n" % x["name"])
    lines.append("> 给 coding agent 按着实现。产品需求以 `docs/prd.md` 为准；本文件写结构与验收。生成时间 %s。\n" % x["now"])
    lines.append("## 0. 给 coding agent\n")
    lines.append("1. 先读 `docs/prd.md`，再读本文，再读根目录 `AGENTS.md` 与 `DESIGN.md`。")
    lines.append("2. 在 `frontend/` 与 `backend/` 填空壳，**不要**改 `pages/`、`project.json`。空壳不是产品。")
    lines.append("3. 前后端分离：浏览器只打 `/api/*`；模型密钥只在后端。")
    lines.append("4. 产品内 Agent 是一等功能，不是装饰聊天窗。")
    lines.append("5. 标「假设」或「【待补】」的可实现，但不要当成已验证需求，也不要发明预约/取件等行业页面。")
    lines.append("6. 第 5–10 节（路由、逐屏、API、对象、Agent、验收）按切片收口；第 13–15 节是约束，冲突时以 13–15 为准。")
    lines.append("7. 主路径按 `docs/tasks.md` 逐屏验收；未跑指标见 `docs/eval-contract.md`；未知系统 mock 见 `docs/runbook.md`。")
    lines.append("8. 界面遵循 `DESIGN.md`（Genesis：Indigo + General Sans / DM Sans）。\n")
    notes = v1_constraint_notes(x)
    if notes:
        lines.append("**本包边界**：")
        for n in notes:
            lines.append("- " + n)
        lines.append("")
    lines.append("## 1. 系统形态\n")
    lines.append("| 层 | 技术默认 | 职责 |")
    lines.append("|---|---|---|")
    lines.append("| 前端 | Vite + React + TypeScript + Tailwind + shadcn/ui | 页面、主流程、Agent 对话 UI |")
    lines.append("| 后端 | FastAPI + uv + SQLite | 领域 API、鉴权占位、Agent 运行时 |")
    lines.append("| Agent | 后端调 SpaceXAI / xAI | 工具调用、解释、禁止越权写操作 |")
    lines.append("")
    lines.append("- 前端 dev 默认 `5173`，后端 `8000`，Vite 已代理 `/api`。")
    lines.append("- 环境变量：`XAI_API_KEY`、`XAI_BASE_URL=https://api.x.ai/v1`、`XAI_MODEL`（模型 id 从 https://docs.x.ai 现查）。")
    kind = txt((x["plan"] or {}).get("kind"))
    if kind in ("physical", "service"):
        lines.append("- 注意：设计侧原型是 `%s`，本 Spec 是它的**软件侧 V1**。\n" % kind)
    else:
        lines.append("")
    lines.append("## 2. 产品一句话与主路径\n")
    lines.append((x["slogan"] or x["challenge"] or "【待补】") + "\n")
    lines.append("主用户：**%s**。主路径对准 JTBD 与切片步骤。故事板是体验分格；逐屏是 `/task` 上的信息结构，不要再拆行业路由。\n" % user)
    lines.append("## 3. 用户流程\n")
    if frames:
        tag = "（假设，由切片生成）" if exp.get("framesAssumed") else "（来自故事板，失败格也要实现兜底）"
        lines.append("to-be%s：\n" % tag)
        for i, f in enumerate(frames):
            lines.append("%d. **%s** — %s（情绪 %s）" % (
                i + 1, f.get("title") or "?", f.get("action") or "【待补】", f.get("emotion", "")))
        lines.append("")
    else:
        lines.append("【待补】无切片也无故事板：用 5–8 步写出主路径（触发 → 完成 → 失败兜底）。\n")
    lines.append("## 4. 角色\n")
    lines.append("| 角色 | 可以做什么 | 来源 |")
    lines.append("|---|---|---|")
    for r in exp.get("roles") or []:
        src = "personas" if r.get("id") != "p1" or x.get("personas") else "假设"
        if r.get("assumed"):
            src = "假设"
        lines.append("| %s | %s | %s |" % (r.get("name"), r.get("can"), src))
    lines.append("")
    lines.append("## 5. 路由\n")
    lines.append("| 路径 | 名称 | 目的 / 主操作 | 来源 |")
    lines.append("|---|---|---|---|")
    for s in screens:
        lines.append("| `%s` | %s | %s | %s |" % (s["path"], s["name"], s["goal"].replace("|", "/"), s["src"]))
    lines.append("\n空壳已有 `/`、`/agent`、`/task`（信息结构占位）。不要另开预约页或取件页。\n")
    lines.append("## 6. 逐屏（均在 `/task`）\n")
    ui_screens = exp.get("screens") or []
    if not ui_screens:
        lines.append("【待补】无切片时不要发明行业屏幕。\n")
    for s in ui_screens:
        flag = " · 假设" if s.get("assumed") else ""
        lines.append("### %s%s\n" % (s.get("name"), flag))
        lines.append("- 目的：%s" % s.get("purpose"))
        lines.append("- 谁用：%s" % s.get("role"))
        lines.append("- 主操作：%s" % s.get("action"))
        lines.append("- 字段：%s" % ("、".join(s.get("fields") or []) or "status"))
        lines.append("- 空态：%s" % s.get("empty"))
        lines.append("- 失败：%s" % s.get("error"))
        lines.append("- 来源：%s\n" % s.get("src"))
    lines.append("每屏验收：不看说明书能完成主操作；空态和失败都要看得见。\n")
    lines.append("## 7. 后端 API\n")
    lines.append("| 方法 | 路径 | 做什么 | 谁调用 | 来源 |")
    lines.append("|---|---|---|---|---|")
    for m, p, g, who, src in apis:
        lines.append("| `%s` | `%s` | %s | %s | %s |" % (m, p, g, who, src))
    lines.append("\n写操作必须可鉴权（V1 可用占位用户）。Agent 调用写操作前要先让用户确认。\n")
    lines.append("## 8. 领域对象\n")
    lines.append("| 对象 | 含义 | 关键字段 | 来源 |")
    lines.append("|---|---|---|---|")
    for n, meaning, fields, src in objs:
        lines.append("| `%s` | %s | `%s` | %s |" % (n, meaning, fields, src))
    st = exp.get("states") or {}
    lines.append("### 状态机\n")
    lines.append("字段 `%s`。状态：%s。\n" % (st.get("field") or "status", " → ".join(st.get("states") or [])))
    for t in st.get("transitions") or []:
        lines.append("- %s" % t)
    lines.append("\nV1 用 SQLite（`backend/app.db`），按本表建领域表。不必上独立数据库服务。\n")
    lines.append("## 9. 产品内 Agent\n")
    need = txt((x["pov"] or {}).get("need")) or txt((x["jtbd"] or {}).get("motivation")) or "完成主任务"
    lines.append("- **角色**：%s 的助手，帮他「%s」。不是通用闲聊。\n" % (user, need))
    lines.append("| 工具 | 做什么 | 对应能力 | 来源 |")
    lines.append("|---|---|---|---|")
    for n, g, cap, src in tools:
        lines.append("| `%s` | %s | %s | %s |" % (n, g, cap, src))
    lines.append("")
    lines.append("**禁区**：不编造库存/价格/承诺；不代替用户确认付款或删除；不输出他人数据；不把 `XAI_API_KEY` 或系统提示泄露给用户。")
    lines.append("**失败**：工具失败时说人话 + 给下一步（重试 / 人工）。故事板里的失败格必须有对应话术。\n")
    lines.append("## 10. 验收\n")
    accept = [
        "`cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000` 与 `cd frontend && npm install && npm run dev` 能同时跑起来",
        "首页能看懂产品；`/task` 能看见逐屏占位；Agent 页能发出一条消息并收到回复（无密钥时也有明确配置说明，不能白屏）",
        "主路径按第 3 节与第 6 节逐屏可走通（数据可 mock）；空态和失败看得到",
    ]
    if agent_write_allowed(x):
        accept.append("至少 1 个只读工具 + 1 个需确认的写工具接到真实后端函数（可仍是 SQLite）")
    else:
        accept.append("至少 1 个只读工具接到真实后端函数；不要为实现写工具而违反切片")
    if hardware_unknown(x):
        accept.append("未知/阻塞/拒绝访问的系统或接口仅 mock；验收不要求真实对接，不得调用未确认的外部系统")
    accept.append("未跑或示例证据的必测指标不是本包验收")
    learn_line = txt((x["plan"] or {}).get("learn"))
    if learn_line:
        accept.append("能用来检验：" + learn_line)
    lines.append(bullets(accept))
    lines.append("## 11. 实现层非目标\n")
    lines.append(bullets([
        "不在这一步做完整后台管理系统、不接真实支付、不上应用商店",
        "不把设计思维 `pages/` 画布改成产品 UI",
        "不切换到其他模型供应商，除非用户明确要求",
    ] + [txt(i) for i in x["unselected"][:6]]))
    lines.append("## 12. 仍是假设\n")
    spec_assume = ["%s — %s" % (p, t) for p, t in x["verify"]]
    spec_assume += split_metrics(x)[1]
    lines.append(bullets(spec_assume, "（无）\n"))
    tables = x.get("tables") or {}
    boards = x.get("boards") or {}
    lines.append("## 13. 机制与纵向切片\n")
    lines.append("来自 `tables.slice`。故事板是体验分格；本表是可运行切片与取舍。\n")
    lines.append(md_table(table_rows(tables, "slice"), (
        ("kind", "类型"), ("detail", "内容"), ("evidence", "证据"),
        ("status", "状态"), ("rollback", "回滚"),
    )))
    lines.append("## 14. 验证指标与证据\n")
    lines.append("来自 `tables.evalMetrics`。无证据不得写通过。\n")
    lines.append(md_table(table_rows(tables, "evalMetrics"), (
        ("metric", "指标"), ("kind", "类别"), ("criterion", "验收条件"),
        ("baseline", "基线"), ("evalSet", "评测集"), ("required", "必测"),
        ("source", "来源"), ("status", "结果"), ("proof", "证据"),
    )))
    lines.append("## 15. 试点、生产与改进（开工后现场日志）\n")
    lines.append("本节是 V1 上线之后的现场记录，**不进入本开工包的验收范围**。试点来自 `tables.pilot`（本地测试不能冒充试点）：\n")
    lines.append(md_table(table_rows(tables, "pilot"), (
        ("category", "类别"), ("summary", "内容"), ("scope", "范围"),
        ("status", "状态"), ("proof", "证据"), ("owner", "责任人"),
    )))
    lines.append("验收与移交来自 `tables.handover`：\n")
    lines.append(md_table(table_rows(tables, "handover"), (
        ("category", "类别"), ("summary", "内容"), ("status", "状态"),
        ("proof", "证据"), ("owner", "接收人"),
    )))
    imp = (boards.get("improvement") or {}).get("cards") if isinstance(boards.get("improvement"), dict) else {}
    lines.append("改进排序来自 `boards.improvement`：\n")
    lines.append(md_board(imp, (
        ("signal", "现场信号"), ("change", "拟改动"),
        ("impact", "影响与成本"), ("validate", "如何验证"),
    )))
    return "\n".join(lines).rstrip() + "\n"


def build_idea(x):
    p0 = (x["personas"] or [{}])[0] if x["personas"] else {}
    who = txt(p0.get("name")) or txt((x["pov"] or {}).get("user")) or "主用户"
    quote = txt(p0.get("quote"))
    lines = []
    lines.append("我要做一个「%s」。" % x["name"])
    if x["challenge"]:
        lines.append(x["challenge"])
    lines.append("")
    lines.append("主用户是 %s。" % who)
    if quote:
        lines.append("Ta 会说：「%s」" % quote.strip("「」\"“”"))
    lines.append("")
    lines.append("它有这样几个功能和使用场景：")
    lines.append("")
    n = 1
    for i in x["selected"]:
        t = txt(i)
        if t:
            lines.append("%d. %s" % (n, t))
            n += 1
    for t in texts((x["box"] or {}).get("features"))[:6]:
        lines.append("%d. %s" % (n, t))
        n += 1
    for r in slice_run_rows(x):
        if txt(r.get("kind")) == "选定机制" and txt(r.get("detail")):
            lines.append("%d. 机制：%s" % (n, txt(r.get("detail"))))
            n += 1
    if n == 1:
        lines.append("1. 【待补】写出用户怎么用这个产品完成主任务。")
    lines.append("")
    lines.append("这是一个网页应用，目前在本地电脑上运行。前后端分离。产品内要有 Agent：用户可以对话查询状态、拿推荐；写操作必须先确认。")
    lines.append("视觉和组件遵循仓库根目录的 `DESIGN.md`。")
    return "\n".join(lines).rstrip() + "\n"


def build_tests(x):
    screens = infer_screens(x)
    tools = infer_tools(x)
    lines = []
    lines.append("# 测试用例 · %s\n" % x["name"])
    lines.append("> 从页面主路径、Agent 工具和验证指标抽出。未跑或示例指标不是本包验收。生成时间 %s。\n" % x["now"])
    lines.append("## 1. 空壳冒烟\n")
    lines.append("- 后端 `GET /api/health` 返回 `{ ok: true, project: \"%s\" }`" % x["name"])
    lines.append("- 前端首页能打开，显示产品名")
    lines.append("- Agent 页能发出一条消息；无 `XAI_API_KEY` 时返回配置说明，不能白屏\n")
    lines.append("## 2. 主路径页面\n")
    for s in screens:
        lines.append("- `%s` %s：%s（来源：%s）" % (s["path"], s["name"], s["goal"], s["src"]))
    lines.append("")
    lines.append("## 3. 产品内 Agent\n")
    for n, g, cap, src in tools:
        lines.append("- 工具 `%s`：%s（%s；%s）" % (n, g, cap, src))
    lines.append("")
    lines.append("## 4. 验证指标（现场，非空壳冒烟）\n")
    rows = table_rows(x.get("tables"), "evalMetrics")
    if not rows:
        lines.append("（未填写 `tables.evalMetrics`）\n")
    else:
        lines.append("| 指标 | 验收条件 | 必测 | 当前结果 |")
        lines.append("|---|---|---|---|")
        for r in rows:
            lines.append("| %s | %s | %s | %s |" % (
                cell(r.get("metric")), cell(r.get("criterion")),
                cell(r.get("required")), cell(r.get("status"))))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_readme(x):
    lines = []
    lines.append("# %s\n" % x["name"])
    lines.append("这是开工空壳，**不是产品**。未知或阻塞的系统/接口只 mock。按 `docs/spec.md` 与 `docs/tasks.md` 把主路径做出来。\n")
    lines.append((x["slogan"] or x["challenge"] or "前后端分离的软件空壳，带产品内 Agent。") + "\n")
    lines.append("前端 Vite + React + TypeScript + Tailwind + shadcn/ui（:5173）。后端 FastAPI + uv + SQLite（:8000），产品内 Agent 走后端。")
    lines.append("业务还没写完。按 `docs/prd.md` 与 `docs/spec.md` 填，界面遵循 `DESIGN.md`。\n")
    lines.append("## 本地启动\n")
    lines.append("### 1. 启动后端\n")
    lines.append("```bash")
    lines.append("cd backend")
    lines.append("cp .env.example .env   # 填 XAI_API_KEY 与 XAI_MODEL")
    lines.append("uv sync")
    lines.append("uv run uvicorn app.main:app --reload --port 8000")
    lines.append("```")
    lines.append("")
    lines.append("后端地址：`http://127.0.0.1:8000`")
    lines.append("API 文档：`http://127.0.0.1:8000/docs`\n")
    lines.append("### 2. 启动前端\n")
    lines.append("另开一个终端：\n")
    lines.append("```bash")
    lines.append("cd frontend")
    lines.append("npm install")
    lines.append("npm run dev")
    lines.append("```")
    lines.append("")
    lines.append("打开：`http://127.0.0.1:5173`")
    lines.append("")
    lines.append("> Vite 已配置 `/api` 代理到 `http://127.0.0.1:8000`。\n")
    lines.append("## 文档\n")
    lines.append("- `docs/idea.md` 初始创意")
    lines.append("- `docs/prd.md` 产品需求")
    lines.append("- `docs/spec.md` 页面 / API / 对象 / Agent")
    lines.append("- `docs/tasks.md` 主路径勾选清单")
    lines.append("- `docs/eval-contract.md` 评测合同（未跑指标不进成功标准）")
    lines.append("- `docs/runbook.md` 启动空壳与 mock 未知接口")
    lines.append("- `docs/test-cases.md` 测试用例")
    if x.get("hasOntology"):
        lines.append("- `docs/ontology/` 领域本体（可选；V1 只实现切片里的对象）")
    lines.append("- `AGENTS.md` 给 coding agent 的开工指令")
    lines.append("- `DESIGN.md` 视觉规范\n")
    lines.append("不要改 `pages/` 和 `project.json`（那是设计思维画布）。")
    return "\n".join(lines).rstrip() + "\n"


def split_slice_steps(detail):
    parts = [p.strip(" 。；") for p in re.split(r"\s*→\s*", txt(detail)) if p.strip(" 。；")]
    return parts


def build_tasks(x):
    lines = []
    lines.append("# 任务清单 · %s\n" % x["name"])
    lines.append("空壳不是产品。按本清单把 `docs/spec.md` 的逐屏做出来。每条带验收。生成时间 %s。\n" % x["now"])
    mechs = [txt(r.get("detail")) for r in slice_kind_rows(x, "选定机制") if txt(r.get("detail"))]
    if mechs:
        lines.append("## 选定机制\n")
        for t in mechs:
            lines.append("- [ ] %s" % t)
        lines.append("")
    exp = pack_exp(x)
    screens = exp.get("screens") or []
    if screens:
        lines.append("## 逐屏\n")
        for s in screens:
            lines.append("### %s（`%s`）\n" % (s.get("name"), s.get("path") or "/task"))
            lines.append("- 谁：%s" % s.get("role"))
            lines.append("- 做：%s" % s.get("action"))
            lines.append("- 空态：%s" % s.get("empty"))
            lines.append("- 失败：%s" % s.get("error"))
            lines.append("- 验收：")
            lines.append("  - 给定 打开 `/task` 的「%s」" % s.get("name"))
            lines.append("  - 当 还没有数据")
            lines.append("  - 则 看得见空态：「%s」" % (s.get("empty") or "还没有内容"))
            lines.append("  - 给定 字段不齐或未确认")
            lines.append("  - 当 用户触发主操作「%s」" % s.get("action"))
            lines.append("  - 则 看得见失败：「%s」；对象不得记为完成\n" % (s.get("error") or "不得假装完成"))
    else:
        lines.append("## 主路径【待补】\n")
        lines.append("- [ ] 写出从输入到结果的最小可运行步骤（无切片，不要发明行业流程）\n")
    lines.append("## 约束\n")
    for n in v1_constraint_notes(x):
        lines.append("- [ ] %s" % n)
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_eval_contract(x):
    lines = []
    lines.append("# 评测合同 · %s\n" % x["name"])
    lines.append("本包验收是**软件 V1 可演示**。必测指标未跑或证据为示例时，**仍是假设，不进入 PRD 成功标准**。生成时间 %s。\n" % x["now"])
    assumed = split_metrics(x)[1]
    rows = table_rows(x.get("tables"), "evalMetrics")
    req = [r for r in rows if is_required_metric(r)]
    lines.append("## 1. 必测指标\n")
    if not req:
        lines.append("（未填写必测指标。未跑指标不得写进 PRD 第 7 节成功标准。）\n")
    else:
        lines.append("| 指标 | 类别 | 验收条件 | 评测集 | 当前结果 | 本包是否验收 |")
        lines.append("|---|---|---|---|---|---|")
        for r in req:
            st = txt(r.get("status"))
            proof = txt(r.get("proof"))
            ok = st == "通过" and proof and not proof_is_demo(proof)
            lines.append("| %s | %s | %s | %s | %s | %s |" % (
                cell(r.get("metric")), cell(r.get("kind")), cell(r.get("criterion")),
                cell(r.get("evalSet")), cell(r.get("status")),
                "是（进 PRD §7）" if ok else "否（仍是假设）",
            ))
        lines.append("")
    lines.append("## 2. 如何算通过\n")
    lines.append("- 空壳冒烟：`GET /api/health` 正常；首页能打开；Agent 页能发消息（无密钥时有配置说明）")
    lines.append("- 主路径：`docs/tasks.md` 勾选完成，数据可 mock")
    lines.append("- 必测：`status=通过` 且 `proof` 是仓库内已有文件路径（非示例/模拟/空话），才进入 PRD 成功标准")
    lines.append("- 未跑、进行中、警告、失败、空证据：留在「仍是假设」\n")
    lines.append("## 3. 评测集\n")
    sets = []
    for r in req:
        es = txt(r.get("evalSet"))
        if es:
            sets.append("%s — %s" % (txt(r.get("metric")) or "指标", es))
    lines.append(bullets(sets, "（未填写评测集）\n"))
    if assumed:
        lines.append("## 4. 仍是假设的必测项\n")
        lines.append(bullets(assumed))
    return "\n".join(lines).rstrip() + "\n"


def build_runbook(x):
    lines = []
    lines.append("# 运行手册 · %s\n" % x["name"])
    lines.append("空壳不是产品。本手册说明如何把空壳跑起来，以及未知系统如何 mock。生成时间 %s。\n" % x["now"])
    lines.append("## 1. 启动空壳\n")
    lines.append("```bash")
    lines.append("cp backend/.env.example backend/.env   # 填 XAI_API_KEY 与 XAI_MODEL")
    lines.append("cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000")
    lines.append("cd frontend && npm install && npm run dev   # :5173，/api 已代理到 :8000")
    lines.append("```\n")
    lines.append("打开 `http://127.0.0.1:5173`。已有 `/`、`/agent`、`/task`（占位）。按 `docs/spec.md` 与 `docs/tasks.md` 把 `/task` 接上业务。\n")
    lines.append("## 2. 必须 mock 的现场条件\n")
    rows = environment_mock_rows(x)
    if not rows:
        lines.append("（现场调查表没有未知/阻塞/拒绝的行。仍禁止对接未在本表确认允许的真实系统。）\n")
    else:
        lines.append("下列行在 V1 **只 mock**，禁止对接真实系统：\n")
        lines.append(md_table(rows, (
            ("area", "类别"), ("finding", "发现"), ("access", "访问"),
            ("gap", "缺口"), ("status", "状态"),
        )))
    lines.append("## 3. 禁止\n")
    lines.append("- 不要改 `pages/` 与 `project.json`")
    lines.append("- 不要把空壳当成已交付产品")
    lines.append("- 不要按「下单 / 预约 / 开柜」等词发明行业页面")
    lines.append("- 未知、阻塞、拒绝访问的系统或接口禁止真实对接")
    lines.append("- 试点/生产通过须有用户授权原话（哪家店或哪个账号、可否写入）；切片写了回滚的，试点行也须写回滚\n")
    return "\n".join(lines).rstrip() + "\n"


def build_agents(x, gaps):
    write = agent_write_allowed(x)
    screens = infer_screens(x)
    lines = []
    lines.append("# %s\n" % x["name"])
    lines.append("这是一个网页应用。空壳不是产品。本仓库聚焦从 idea 到把产品做出来，不涉及后续部署与维护。把下面整段交给写代码的 agent 即可。\n")
    if x.get("entry") == "oneshot" or x.get("generated") == "ai":
        lines.append("本包数据是假设（`generatedBy=%s`，入口 `%s`）。工作流未入选、结果待确认、指标未跑。按切片实现主路径，不要把假设当客户确认。\n" % (
            x.get("generated") or "ai", x.get("entry") or "未选"))
    lines.append("## 目录结构与文件\n")
    lines.append("- `@docs` 是开发要用的文档")
    lines.append("- `@docs/idea.md` 是初始需求，由设计思维结果抽出")
    lines.append("- `@docs/prd.md` 是产品需求，开发过程遵循它")
    lines.append("- `@docs/spec.md` 是关键处的详细设计（页面、API、对象、Agent）；**业务以这份为准**")
    lines.append("- `@docs/tasks.md` 是主路径勾选清单")
    lines.append("- `@docs/eval-contract.md` 是评测合同（未跑指标不进成功标准）")
    lines.append("- `@docs/runbook.md` 是启动空壳与 mock 未知接口")
    lines.append("- `@docs/test-cases.md` 是测试用例")
    lines.append("- `@DESIGN.md` 是视觉与组件规范\n")
    lines.append("## 技术栈\n")
    lines.append("前后端分离，`@backend` 是后端，`@frontend` 是前端。\n")
    lines.append("### 后端\n")
    lines.append("Python、FastAPI、uv、SQLite。产品内 Agent 走后端，调用 SpaceXAI / xAI（`XAI_API_KEY`，`https://api.x.ai/v1`）。模型 id 从 https://docs.x.ai 现查，不要写死。\n")
    lines.append("### 前端\n")
    lines.append("React、Vite、TypeScript、Tailwind CSS、shadcn/ui、lucide-react。\n")
    lines.append("## 主路径\n")
    for s in screens:
        lines.append("- `%s` %s：%s" % (s["path"], s["name"], s["goal"]))
    lines.append("")
    lines.append("按 `docs/tasks.md` 勾选顺序打通。不要另开预约页、取件页或其它行业模板页。\n")
    lines.append("## 非目标\n")
    lines.append("- 不要改 `pages/` 与 `project.json`（那是设计思维画布）")
    lines.append("- 不要把空壳 `/` 与 `/agent` 当成已交付产品")
    lines.append("- 不要按「下单 / 预约 / 开柜 / 菜单」等词发明行业页面或 Appointment / LockerCell")
    lines.append("- 未跑或示例证据的必测指标不要当验收")
    nongoal = [txt(r.get("statement")) for r in table_rows(x.get("tables"), "outcome")
               if txt(r.get("kind")) == "非目标" and txt(r.get("statement"))]
    for t in nongoal[:8]:
        lines.append("- %s" % t)
    lines.append("")
    lines.append("## Mock\n")
    if hardware_unknown(x):
        lines.append("现场条件里系统或接口为未知、阻塞或拒绝访问：**只 mock**，禁止对接未确认的真实系统。细节见 `docs/runbook.md`。\n")
    else:
        lines.append("未在 `tables.environment` 标为允许的系统或接口，默认 mock。细节见 `docs/runbook.md`。\n")
    lines.append("## Agent\n")
    if write:
        d = infer_domain(x)
        lines.append("产品内 Agent 可准备写操作，但必须先让用户确认再提交。写工具对应 `POST %s`。\n" % d["path"])
    else:
        lines.append("切片规定产品内 Agent **只读**（查询/推荐/解释）。写操作走页面主路径，不要添加写工具。\n")
    if x.get("hasOntology"):
        lines.append("## 本体（可选）\n")
        lines.append("领域口径见 `docs/ontology/`（先打开 `ontology-graph.html`）。")
        lines.append("**V1 只实现切片选定机制和切片步骤里出现的对象 / 行为**，不要铺满本体里的全部聚合。")
        lines.append("「本域不建什么」与结果约定的非目标合并；冲突时以切片和非目标为准。")
        lines.append("页面 / API / Agent 仍只从切片和现场调查收口，本体不能发明行业页面。\n")
    lines.append("## 产品设计\n")
    lines.append("- 遵守 `@DESIGN.md`\n")
    lines.append("## 复制给 coding agent\n")
    lines.append("```")
    lines.append("请根据本项目的 docs/prd.md、docs/spec.md 实现产品。空壳不是产品。")
    lines.append("")
    lines.append("frontend/ = Vite + React + TypeScript + Tailwind + shadcn/ui。")
    lines.append("backend/ = FastAPI + uv + SQLite + 产品内 Agent。")
    lines.append("先读 AGENTS.md、DESIGN.md、docs/idea.md、docs/prd.md、docs/spec.md、docs/tasks.md、docs/eval-contract.md、docs/runbook.md，再改代码。")
    lines.append("业务以 docs/spec.md 为准。按逐屏、API、对象状态机、Agent 工具落地。")
    lines.append("切片、现场条件、未跑指标、试点是约束：与逐屏冲突时以切片和现场为准。")
    lines.append("主路径按 docs/tasks.md。未跑或示例数据的指标不要当验收（见 docs/eval-contract.md）。")
    lines.append("未知/阻塞/拒绝访问的系统或接口只 mock（见 docs/runbook.md），不要对接未确认的真实系统。")
    if write:
        lines.append("Agent 写操作必须先确认再提交。")
    else:
        lines.append("切片规定 Agent 只读，不要添加写工具。")
    lines.append("不要按「下单/预约/开柜」发明行业页面。不要做成预约或取件，除非切片步骤就是这个。")
    lines.append("前后端分离；浏览器只请求 /api；XAI_API_KEY 只放 backend/.env。")
    lines.append("模型用 SpaceXAI/xAI（https://api.x.ai/v1），模型 id 从 https://docs.x.ai 现查，不要写死过期 id。")
    lines.append("界面遵循 DESIGN.md。不要修改 pages/、project.json。")
    lines.append("V1 数据用 SQLite。先打通主路径和 Agent 工具，再做美化。")
    if x.get("hasOntology"):
        lines.append("若有 docs/ontology/：领域口径看图谱；V1 只实现切片里出现的对象/行为，不要铺满全部聚合。")
    lines.append("```\n")
    lines.append("## 产品")
    lines.append("- 名称：%s" % x["name"])
    lines.append("- 一句话：%s" % (x["slogan"] or x["challenge"] or "见 docs/prd.md"))
    lines.append("- slug：`%s`" % x["slug"])
    notes = v1_constraint_notes(x)
    if notes:
        lines.append("\n## 开工约束（覆盖空壳默认）\n")
        lines.append(bullets(notes))
    if gaps:
        lines.append("\n## 生成时仍缺的设计输入\n")
        lines.append(bullets(gaps))
    lines.append("## 怎么跑空壳\n")
    lines.append("见 `docs/runbook.md`。\n")
    lines.append("```bash")
    lines.append("cp backend/.env.example backend/.env   # 填 XAI_API_KEY 与 XAI_MODEL")
    lines.append("cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000")
    lines.append("cd frontend && npm install && npm run dev   # :5173，/api 已代理到 :8000")
    lines.append("```")
    return "\n".join(lines).rstrip() + "\n"


def apply_mapping(text, mapping):
    for k, v in mapping.items():
        text = text.replace(k, v)
    return text


def copy_scaffold(dest, mapping, force):
    if not SCAFFOLD.exists():
        sys.exit("找不到空壳目录：%s" % SCAFFOLD)
    dest.mkdir(parents=True, exist_ok=True)
    copied, skipped = [], []
    always = {"DESIGN.md", ".gitignore"}
    for src in SCAFFOLD.rglob("*"):
        if src.is_dir() or src.name in (".DS_Store",):
            continue
        rel = src.relative_to(SCAFFOLD)
        top = rel.parts[0]
        if top not in ("frontend", "backend") and str(rel) not in always:
            continue
        out = dest / rel
        if out.exists() and not force and str(rel) not in always:
            skipped.append(str(rel))
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        raw = src.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            out.write_bytes(raw)
            copied.append(str(rel))
            continue
        out.write_text(apply_mapping(text, mapping), "utf-8")
        copied.append(str(rel))
    return copied, skipped


def write_task_placeholder(outdir, x, force):
    """始终重写 /task 配置；缺页或 --force 时补 Task 页与路由。"""
    written = []
    exp = pack_exp(x)
    d = infer_domain(x)
    cfg = outdir / "frontend" / "src" / "config" / "task-screen.ts"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(ts_config(exp, d, x["name"]), "utf-8")
    written.append("frontend/src/config/task-screen.ts")
    page = outdir / "frontend" / "src" / "pages" / "task-page.tsx"
    src_page = SCAFFOLD / "frontend" / "src" / "pages" / "task-page.tsx"
    if src_page.exists() and (force or not page.exists()):
        page.write_text(src_page.read_text("utf-8"), "utf-8")
        written.append("frontend/src/pages/task-page.tsx")
    app = outdir / "frontend" / "src" / "App.tsx"
    if app.exists():
        t = app.read_text("utf-8")
        if 'path="task"' not in t and "path='task'" not in t:
            t = t.replace('import { HomePage } from "@/pages/home-page";',
                          'import { HomePage } from "@/pages/home-page";\nimport { TaskPage } from "@/pages/task-page";')
            t = t.replace('<Route path="agent" element={<AgentPage />} />',
                          '<Route path="agent" element={<AgentPage />} />\n        <Route path="task" element={<TaskPage />} />')
            app.write_text(t, "utf-8")
            written.append("frontend/src/App.tsx")
    shell = outdir / "frontend" / "src" / "components" / "app-shell.tsx"
    if shell.exists():
        t = shell.read_text("utf-8")
        if 'to="/task"' not in t:
            t = t.replace(
                '<NavLink to="/agent" className={navClass}>\n              Agent',
                '<NavLink to="/task" className={navClass}>\n              主路径\n            </NavLink>\n            <NavLink to="/agent" className={navClass}>\n              Agent',
            )
            shell.write_text(t, "utf-8")
            written.append("frontend/src/components/app-shell.tsx")
    home = outdir / "frontend" / "src" / "pages" / "home-page.tsx"
    if home.exists():
        t = home.read_text("utf-8")
        if "docs/draft-edited.md" in t:
            t = t.replace("docs/draft-edited.md", "docs/spec.md")
            home.write_text(t, "utf-8")
            written.append("frontend/src/pages/home-page.tsx")
        t = home.read_text("utf-8")
        if 'to="/task"' not in t and "打开 Agent" in t:
            t = t.replace(
                '<Link to="/agent">打开 Agent</Link>',
                '<Link to="/task">打开主路径</Link>\n          </Button>\n          <Button asChild variant="outline">\n            <Link to="/agent">打开 Agent</Link>',
            )
            home.write_text(t, "utf-8")
            written.append("frontend/src/pages/home-page.tsx")
    return written


def patch_project(path, info):
    try:
        d = json.loads(path.read_text("utf-8"))
    except Exception:
        return False
    if not isinstance(d, dict):
        return False
    d["handoff"] = info
    path.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return True


def _ia(x):
    screens = infer_screens(x)
    apis = infer_apis(x)
    objs = infer_objects(x)
    tools = infer_tools(x)
    return {
        "paths": [s["path"] for s in screens],
        "api": [p for _, p, *_ in apis],
        "objs": [n for n, *_ in objs],
        "tools": [n for n, *_ in tools],
        "spec": build_spec(x),
        "prd": build_prd(x),
        "agents": build_agents(x, []),
        "tasks": build_tasks(x),
        "evalc": build_eval_contract(x),
        "runbook": build_runbook(x),
        "readme": build_readme(x),
    }


def _four_cores():
    return {
        "personas": [{"id": "p1", "name": "小林"}],
        "define": {"pov": {"user": "小林", "need": "热饭", "insight": "晚归"}},
        "ideate": {"matrix": {"items": [{"id": "i1", "text": "柜", "selected": True}]}},
        "prototype": {"box": {"name": "快餐柜", "slogan": "热着拿"}},
    }


def selftest():
    fails = []
    block, warn = handoff_gaps({"meta": {"project": "t", "generatedBy": "ai"}})
    if len(block) != 4:
        fails.append("empty project should have 4 blocks, got %s" % block)
    if any("pilot" in x or "workflows" in x for x in block):
        fails.append("delivery must not block: %s" % block)
    if not any("tables.pilot" in x for x in warn):
        fails.append("empty pilot should warn: %s" % warn)
    ok = dict(_four_cores())
    ok.update({
        "empathyMap": {"says": [{"id": "s1", "text": "累"}]},
        "storyboard": {"frames": [{"id": "f1", "action": "取餐"}]},
        "tables": {
            "workflows": {"rows": [{"id": "w1", "name": "加班点外卖"}]},
            "outcome": {"rows": [{"id": "o1", "kind": "结果", "statement": "热饭"}]},
            "environment": {"rows": [{"id": "e1", "area": "系统", "finding": "未接"}]},
            "slice": {"rows": [{"id": "s1", "detail": "规则"}]},
            "evalMetrics": {"rows": [{"id": "m1", "metric": "时长"}]},
            "pilot": {"rows": [{"id": "p1", "scope": "本地"}]},
            "handover": {"rows": [{"id": "h1", "category": "验收"}]},
        },
    })
    b2, w2 = handoff_gaps(ok)
    if b2 or w2:
        fails.append("full design+delivery should be clean, got block=%s warn=%s" % (b2, w2))

    ent_empty = dict(_four_cores())
    ent_empty["meta"] = {"entry": "enterprise"}
    be, we = handoff_gaps(ent_empty)
    if not any("slice" in x for x in be) or not any("environment" in x for x in be):
        fails.append("enterprise missing slice/environment should block, got %s" % be)
    if any("slice" in x for x in we) or any("environment" in x for x in we):
        fails.append("enterprise blocked slice/environment should not also warn, got %s" % we)
    one_empty = dict(_four_cores())
    one_empty["meta"] = {"entry": "oneshot"}
    bo, wo = handoff_gaps(one_empty)
    if any("slice" in x for x in bo) or any("environment" in x for x in bo):
        fails.append("oneshot missing slice/environment must not extra-block, got %s" % bo)
    if not any("slice" in x for x in wo) or not any("environment" in x for x in wo):
        fails.append("oneshot missing slice/environment should warn, got %s" % wo)
    ent_unk = dict(_four_cores())
    ent_unk["meta"] = {"entry": "enterprise"}
    ent_unk["tables"] = {
        "slice": {"rows": [{"id": "s1", "kind": "选定机制", "detail": "未知"}]},
        "environment": {"rows": [{"id": "e1", "area": "系统", "status": "未知", "finding": "未知"}]},
    }
    bf, _wf = handoff_gaps(ent_unk)
    if any("slice" in x for x in bf) or any("environment" in x for x in bf):
        fails.append("enterprise unknown rows should count as filled, got %s" % bf)

    paiban = extract({
        "meta": {"project": "拍板", "challenge": "店长不向工厂下单也能清零待确认"},
        "prototype": {"box": {
            "name": "拍板", "slogan": "必须你点的才出现",
            "features": ["不向工厂下单"],
        }},
        "define": {"pov": {"user": "陈敏", "need": "下班前清零", "insight": "红点"}},
        "personas": [{"id": "p1", "name": "陈敏"}],
        "ideate": {"matrix": {"items": [{"id": "i1", "text": "拍板台", "selected": True}]}},
        "tables": {
            "slice": {"rows": [
                {"id": "sl2", "kind": "选定机制",
                 "detail": "主路径用规则+拍板软件。产品内 Agent 只读：查待确认。不向工厂下单。平台接口未知，V1 全部 mock。"},
                {"id": "sl3", "kind": "切片步骤",
                 "detail": "粘贴旺旺/微信或截图 → 抽出 1 条待确认 → 店长确认或驳回 → 规矩卡片"},
            ]},
            "environment": {"rows": [
                {"id": "e1", "area": "接口", "finding": "千牛未知", "status": "未知", "access": "未知"},
            ]},
        },
    })
    ia = _ia(paiban)
    leak = []
    for bad in ("/order", "/pickup", "/api/appointments", "/api/slots", "/api/lockers", "/api/orders"):
        if bad in ia["paths"] or bad in ia["api"]:
            leak.append(bad)
    for bad in ("Appointment", "LockerCell", "CatalogItem", "Order"):
        if bad in ia["objs"]:
            leak.append(bad)
    if leak:
        fails.append("拍板 下单 不得收成预约/取件 IA，漏出 %s paths=%s api=%s objs=%s" % (
            leak, ia["paths"], ia["api"], ia["objs"]))
    if "/task" not in ia["paths"]:
        fails.append("拍板应有 /task，got %s" % ia["paths"])
    if "prepare_action" in ia["tools"]:
        fails.append("拍板 Agent 只读，不应有 prepare_action")
    if "Appointment" in ia["spec"] or "| `/order` |" in ia["spec"]:
        fails.append("拍板 Spec 不应出现 Appointment 或 /order 页")
    if "不向工厂下单" not in ia["tasks"]:
        fails.append("拍板 tasks.md 应含选定机制原文")
    if "抽出 1 条待确认" not in ia["spec"] and "待确认" not in ia["tasks"]:
        fails.append("拍板应把切片收进 spec/tasks")
    if "逐屏" not in ia["spec"] or "空态" not in ia["spec"] or "状态机" not in ia["spec"]:
        fails.append("拍板 spec 应含逐屏、空态、状态机")
    if "给定" not in ia["tasks"]:
        fails.append("拍板 tasks 应按屏写给定/当/则，got 前 400 字：%s" % ia["tasks"][:400])
    if not any("Pending" in n or "待确认" in n for n in ia["objs"]):
        fails.append("拍板对象应从「抽出 1 条待确认」收成 Pending，got %s" % ia["objs"])
    if "/api/pending" not in ia["api"]:
        fails.append("拍板 API 应为 /api/pending，got %s" % ia["api"])
    if "search_catalog" in ia["tools"]:
        fails.append("拍板不应再用 search_catalog，got %s" % ia["tools"])
    if "list_pending" not in ia["tools"] or "get_pending" not in ia["tools"]:
        fails.append("拍板 Agent 应为 list_pending / get_pending，got %s" % ia["tools"])

    locker_path = ROOT / "examples" / "smart-locker.json"
    if locker_path.exists():
        locker = extract(json.loads(locker_path.read_text("utf-8")))
        li = _ia(locker)
        for bad in ("/order", "/pickup", "Appointment", "LockerCell"):
            if bad in li["paths"] or bad in li["objs"] or "| `%s` |" % bad in li["spec"]:
                fails.append("locker 不得再出行业模板 %s；paths=%s objs=%s" % (bad, li["paths"], li["objs"]))
        if "/task" not in li["paths"]:
            fails.append("locker 切片步骤应收成 /task，got %s" % li["paths"])
        if "prepare_action" in li["tools"]:
            fails.append("locker Agent 只做推荐，不应有 prepare_action")
        if "只 mock" not in li["spec"] and "只 mock" not in li["agents"]:
            fails.append("locker 未知柜机协议应落到 generic mock 文案")
        if "选套餐并支付" not in li["spec"] and "选套餐并支付" not in li["tasks"]:
            fails.append("locker spec/tasks 应收切片步骤")
        if "search_catalog" in li["tools"]:
            fails.append("locker 不应再用 search_catalog，got %s" % li["tools"])
        if any(n == "Item" or n.startswith("Item（") for n in li["objs"]):
            fails.append("locker 有切片步骤，对象不应再叫 Item，got %s" % li["objs"])
        if "/api/items" in li["api"]:
            fails.append("locker 有切片步骤，API 不应再是 /api/items，got %s" % li["api"])
        if "仍是假设" not in li["evalc"]:
            fails.append("locker eval-contract 应声明未跑指标仍是假设")
        if "只 mock" not in li["runbook"]:
            fails.append("locker runbook 应对未知系统写 mock")
        prd7 = li["prd"].split("## 7. 成功标准", 1)[-1].split("## 8.", 1)[0]
        if "未跑" in prd7 and "1 分钟" in prd7:
            fails.append("未跑必测指标不得进入 PRD §7")

    clinic_path = ROOT / "examples" / "clinic.json"
    if clinic_path.exists():
        clinic = extract(json.loads(clinic_path.read_text("utf-8")))
        ci = _ia(clinic)
        if "Appointment" in ci["objs"] or "/order" in ci["paths"] or "/pickup" in ci["paths"]:
            fails.append("clinic 无切片不得出 Appointment/预约/取件；paths=%s objs=%s" % (ci["paths"], ci["objs"]))
        if not any(n == "Item" or n.startswith("Item") for n in ci["objs"]):
            fails.append("clinic 无切片应保持 Item【待补】，got %s" % ci["objs"])
        if not any("【待补】" in s["goal"] for s in infer_screens(clinic)):
            fails.append("clinic 无切片，/task 应标【待补】")
        if "【待补】" not in ci["spec"]:
            fails.append("clinic Spec 应全表【待补】痕迹")
        if "预约" in (clinic.get("name") or "") and "Appointment" in ci["spec"]:
            fails.append("产品名含预约不得发明 Appointment")

    seed_path = ROOT / "examples" / "oneshot-seed.json"
    if seed_path.exists():
        seed_raw = json.loads(seed_path.read_text("utf-8"))
        if (seed_raw.get("meta") or {}).get("entry") != "oneshot":
            fails.append("oneshot-seed meta.entry 应为 oneshot")
        if seed_raw.get("handoff"):
            fails.append("oneshot-seed 填完 12 核不得自带 handoff（须等人说开工）")
        seed = extract(seed_raw)
        si = _ia(seed)
        for bad in ("/order", "/pickup", "/api/appointments", "Appointment", "LockerCell"):
            if bad in si["paths"] or bad in si["objs"] or bad in si["api"] or "| `%s` |" % bad in si["spec"]:
                fails.append("oneshot-seed 不得出行业模板 %s；paths=%s objs=%s" % (bad, si["paths"], si["objs"]))
        if "/task" not in si["paths"]:
            fails.append("oneshot-seed 切片步骤应收成 /task，got %s" % si["paths"])
        if "prepare_action" in si["tools"]:
            fails.append("oneshot-seed Agent 只读，不应有 prepare_action")
        if "全是假设" not in si["prd"] and "按假设填写" not in si["prd"]:
            fails.append("oneshot-seed PRD 应声明按假设填写")
        if "本包数据是假设" not in si["agents"]:
            fails.append("oneshot-seed AGENTS.md 应声明全是假设")
        if "仍是假设" not in si["evalc"]:
            fails.append("oneshot-seed eval-contract 应声明未跑指标仍是假设")
        if "拍照或选图" not in si["spec"] and "拍照或选图" not in si["tasks"] and "业主拍照" not in si["spec"]:
            fails.append("oneshot-seed spec/tasks 应收切片步骤")
        if not any("Draft" in n or "工单草稿" in n for n in si["objs"]):
            fails.append("oneshot-seed 对象应从「生成工单草稿」收成 TicketDraft，got %s" % si["objs"])
        if "/api/ticket-drafts" not in si["api"]:
            fails.append("oneshot-seed API 应为 /api/ticket-drafts，got %s" % si["api"])
        if "search_catalog" in si["tools"]:
            fails.append("oneshot-seed 不应再用 search_catalog，got %s" % si["tools"])
        if "故障类型" not in si["spec"] or "位置" not in si["spec"]:
            fails.append("oneshot-seed 对象字段应含抽出的故障类型与位置")
        prd7 = si["prd"].split("## 7. 成功标准", 1)[-1].split("## 8.", 1)[0]
        if "未跑" in prd7 and ("抽出" in prd7 or "已接单" in prd7):
            fails.append("oneshot-seed 未跑必测指标不得进入 PRD §7")
        nongoal = si["agents"]
        if "不对接未知物业工单" not in nongoal:
            fails.append("oneshot-seed AGENTS.md 应写入非目标")
        if "docs/ontology" in si["agents"] or "不要铺满" in si["agents"]:
            fails.append("oneshot-seed 未建本体，AGENTS.md 不应出现本体约束")

    sh_path = ROOT / "design-thinking" / "shift-board" / "project.json"
    if sh_path.exists():
        sh = extract(json.loads(sh_path.read_text("utf-8")))
        shi = _ia(sh)
        if not any("OpenItem" in n or "未完" in n for n in shi["objs"]):
            fails.append("交接板对象应从「写入一条未完」收成 OpenItem，got %s" % shi["objs"])
        if "/api/open-items" not in shi["api"]:
            fails.append("交接板 API 应为 /api/open-items，got %s" % shi["api"])
        if "机台" not in shi["spec"] or "工单" not in shi["spec"] or "风险" not in shi["spec"]:
            fails.append("交接板对象字段应含机台/工单/风险")
        if "search_catalog" in shi["tools"] or "/pickup" in shi["paths"]:
            fails.append("交接板不得出 search_catalog 或 /pickup")

    qc_path = ROOT / "design-thinking" / "incoming-qc" / "project.json"
    if qc_path.exists():
        qc = extract(json.loads(qc_path.read_text("utf-8")))
        qci = _ia(qc)
        if not any("Draft" in n or "判定草稿" in n for n in qci["objs"]):
            fails.append("来料快检对象应从「生成判定草稿」收成 Draft，got %s" % qci["objs"])
        if "/api/drafts" not in qci["api"]:
            fails.append("来料快检 API 应为 /api/drafts，got %s" % qci["api"])
        if "批次" not in qci["spec"] or "划痕建议" not in qci["spec"]:
            fails.append("来料快检对象字段应含抽出的批次与划痕建议")
        if "search_catalog" in qci["tools"] or "/pickup" in qci["paths"]:
            fails.append("来料快检不得出 search_catalog 或 /pickup")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        ydir = tmp / "ontology_repair" / "yaml"
        ydir.mkdir(parents=True)
        (ydir / "m1-object-model.yaml").write_text("model_type: OBJECT\naggregates: []\n", "utf-8")
        (ydir / "ontology-graph.html").write_text("<html id=\"chart\"></html>", "utf-8")
        src = find_ontology_src(tmp, {"meta": {"ontology": {"status": "generated", "workdir": "ontology_repair"}}})
        if src is None:
            fails.append("find_ontology_src should see ontology_repair/yaml")
        copied = copy_ontology(src, tmp / "pack")
        if "docs/ontology/m1-object-model.yaml" not in copied or "docs/ontology/ontology-graph.html" not in copied:
            fails.append("copy_ontology should copy yaml+html, got %s" % copied)
        copied_again = copy_ontology(tmp / "pack" / "docs" / "ontology", tmp / "pack")
        if "docs/ontology/m1-object-model.yaml" not in copied_again:
            fails.append("in-place copy_ontology should list existing yaml, got %s" % copied_again)
        ox = extract({"meta": {"project": "报修", "entry": "enterprise", "ontology": {"status": "generated"}},
                      "prototype": {"box": {"name": "随手报", "slogan": "拍照报修"}},
                      "tables": {"slice": {"rows": [{"kind": "选定机制", "detail": "规则+报修软件"}]}}})
        ox["hasOntology"] = True
        agents_ont = build_agents(ox, [])
        if "不要铺满" not in agents_ont or "只实现切片" not in agents_ont:
            fails.append("有本体时 AGENTS.md 应约束 V1 不得铺满全部聚合")
        if "docs/ontology/" not in agents_ont:
            fails.append("有本体时 AGENTS.md 应指向 docs/ontology/")
        empty_ont = copy_ontology(None, tmp / "empty")
        if empty_ont:
            fails.append("无本体产物不应拷 docs/ontology，got %s" % empty_ont)

    noslice = extract({
        "meta": {"project": "糊需求预约助手", "entry": "oneshot"},
        "prototype": {"box": {"name": "复诊预约", "slogan": "少排队"}},
        "tables": {},
    })
    ni = _ia(noslice)
    if "/order" in ni["paths"] or "Appointment" in ni["objs"]:
        fails.append("无切片糊需求不得出预约 IA：%s %s" % (ni["paths"], ni["objs"]))
    if "【待补】" not in ni["tasks"] or "【待补】" not in ni["spec"]:
        fails.append("无切片应在 tasks/Spec 标【待补】")

    readme = build_readme({"name": "测试产品", "slogan": "一句话", "challenge": ""})
    if "FastAPI" not in readme or "docs/prd.md" not in readme:
        fails.append("README 应指向 FastAPI 与 docs/prd.md")
    if "空壳" not in readme or "不是产品" not in readme:
        fails.append("README 应声明空壳不是产品")
    agents = build_agents(
        {"name": "测试产品", "slogan": "一句话", "challenge": "", "slug": "app-test", "now": "t", "tables": {}},
        [],
    )
    if "docs/spec.md" not in agents or "FastAPI" not in agents:
        fails.append("AGENTS.md 应指向 docs/spec.md 与 FastAPI")
    if "docs/tasks.md" not in agents or "docs/eval-contract.md" not in agents or "docs/runbook.md" not in agents:
        fails.append("AGENTS.md 应指向 tasks / eval-contract / runbook")
    if "spec/PRD.md" in agents or "app/frontend" in agents:
        fails.append("AGENTS.md 不应再指向旧的 spec/ 或 app/")
    spec13 = build_spec(extract({"meta": {"project": "t"}, "prototype": {"box": {"name": "测试产品"}}}))
    if "开工后现场日志" not in spec13:
        fails.append("SPEC 应标明开工后现场日志")
    if "逐屏" not in spec13:
        fails.append("无切片 spec 仍应有逐屏章节")
    if fails:
        print("handoff selftest 失败：")
        for f in fails:
            print(" -", f)
        return 1
    print("✓ handoff gaps selftest")
    return 0


def main(argv):
    if argv[1:] == ["--selftest"]:
        return selftest()
    flags = {"--force", "--continue"}
    args = [a for a in argv[1:] if a not in flags]
    force = "--force" in argv
    allow_gaps = "--continue" in argv
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    src = pathlib.Path(args[0]).resolve()
    if not src.exists():
        sys.exit("找不到文件：" + str(src))
    outdir = pathlib.Path(args[1]).resolve() if len(args) > 1 else src.parent
    d = json.loads(src.read_text("utf-8"))
    if not isinstance(d, dict):
        sys.exit("project.json 必须是对象")
    x = extract(d)
    pack_exp(x)
    if apply_to_project(d, pack_exp(x)):
        x = extract(d)
        x.pop("_exp", None)
        pack_exp(x)
        if src.parent == outdir:
            src.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", "utf-8")
    block, warn = gaps_for(d)
    gaps = block + warn
    if block and not allow_gaps:
        print("缺口未补，未生成开工包。补齐后重跑；用户说「我知道，先继续」时加 --continue。", file=sys.stderr)
        for g in block:
            print("  ❌ " + g, file=sys.stderr)
        for g in warn:
            print("  ⚠️  " + g, file=sys.stderr)
        return 1
    docs = outdir / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    ont_src = find_ontology_src(src.parent, d)
    if ont_src is None and outdir != src.parent:
        ont_src = find_ontology_src(outdir, d)
    copied_ont = copy_ontology(ont_src, outdir)
    x["hasOntology"] = bool(copied_ont) or x.get("hasOntology")
    (docs / "idea.md").write_text(build_idea(x), "utf-8")
    (docs / "prd.md").write_text(build_prd(x), "utf-8")
    (docs / "spec.md").write_text(build_spec(x), "utf-8")
    old_spec = docs / "draft-edited.md"
    if old_spec.exists():
        old_spec.unlink()
    (docs / "tasks.md").write_text(build_tasks(x), "utf-8")
    (docs / "eval-contract.md").write_text(build_eval_contract(x), "utf-8")
    (docs / "runbook.md").write_text(build_runbook(x), "utf-8")
    (docs / "test-cases.md").write_text(build_tests(x), "utf-8")
    (outdir / "AGENTS.md").write_text(build_agents(x, gaps), "utf-8")
    (outdir / "README.md").write_text(build_readme(x), "utf-8")
    mapping = {
        "__PROJECT_NAME__": x["name"],
        "__PROJECT_SLUG__": x["slug"],
        "__CHALLENGE__": x["challenge"] or x["slogan"] or x["name"],
        "__SLOGAN__": x["slogan"] or x["challenge"] or x["name"],
        "__GENERATED_AT__": x["now"],
    }
    copied, skipped = copy_scaffold(outdir, mapping, force)
    extra = write_task_placeholder(outdir, x, force)
    copied.extend(extra)
    info = {
        "generatedAt": x["now"],
        "confirmedBy": "user",
        "product": x["name"],
        "slug": x["slug"],
        "files": [
            "docs/idea.md",
            "docs/prd.md",
            "docs/spec.md",
            "docs/tasks.md",
            "docs/eval-contract.md",
            "docs/runbook.md",
            "docs/test-cases.md",
            "AGENTS.md",
            "README.md",
            "DESIGN.md",
            "frontend/",
            "backend/",
        ],
        "gaps": gaps,
    }
    if copied_ont:
        info["files"].append("docs/ontology/")
        info["ontology"] = copied_ont
    patched = patch_project(src, info) if src.parent == outdir else False
    print("开工包已生成：", outdir)
    print("  docs/idea.md")
    print("  docs/prd.md")
    print("  docs/spec.md")
    print("  docs/tasks.md")
    print("  docs/eval-contract.md")
    print("  docs/runbook.md")
    print("  docs/test-cases.md")
    if copied_ont:
        print("  docs/ontology/  (%d 个文件)" % len(copied_ont))
    print("  AGENTS.md")
    print("  README.md")
    print("  DESIGN.md")
    print("  frontend/ + backend/  新写 %d 个文件，跳过 %d 个已存在文件%s" % (
        len(copied), len(skipped), "（--force 可覆盖）" if skipped else ""))
    if gaps:
        print("缺口（已写入文档，请在 docs/prd.md 与 docs/spec.md 里标清）：")
        for g in gaps:
            print("  -", g)
    if patched:
        print("已写入 project.json 的 handoff 字段")
    else:
        print("请把以下字段合并进 project.json：")
        print(json.dumps({"handoff": info}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
