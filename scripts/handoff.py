#!/usr/bin/env python3
"""从设计思维 project.json 生成开工包：docs + FastAPI/Vite 空壳（含产品内 Agent）。

用法:
  python3 handoff.py <project.json> [输出目录] [--force] [--continue]

默认输出到 JSON 所在目录。已存在的 frontend/、backend/ 文件不会覆盖，除非 --force。
AGENTS.md、DESIGN.md、README.md、docs/*.md 每次都会重写。
有阻断缺口时退出码 1、不写文件；用户说「我知道，先继续」时加 --continue。
"""
import datetime, hashlib, json, pathlib, re, sys
from gates import handoff_gaps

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
    return {
        "meta": meta,
        "name": name,
        "slug": slugify(txt(box.get("name")) or txt(meta.get("project"))),
        "challenge": txt(meta.get("challenge")),
        "generated": txt(meta.get("generatedBy")) or "ai",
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
        "now": datetime.datetime.now().isoformat(timespec="seconds"),
    }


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
LOCKERISH_RE = re.compile(r"餐柜|柜机|开柜|取餐|套餐|保温柜|快餐柜|取件码")
BOOKING_RE = re.compile(r"订|预约|下单|续约|选餐|菜单")
PICKUP_RE = re.compile(r"开柜|取件|取餐|核销|扫码开|柜格|柜机|取餐码")
ORDER_RE = re.compile(r"订|预约|下单|菜单|套餐|选餐|续约")
SETTINGS_RE = re.compile(r"偏好|常用|设置")


def slice_run_rows(x):
    rows = table_rows(x.get("tables"), "slice")
    return [r for r in rows if txt(r.get("kind")) in SLICE_RUN_KINDS]


def rows_blob(rows, *fields):
    parts = []
    for r in rows:
        for f in fields:
            t = txt(r.get(f))
            if t:
                parts.append(t)
    return " ".join(parts)


def product_blob(x):
    """产品能力文本：切片可运行链路 + 盒子/选中点子。故事板分格不参与推断。"""
    parts = [
        x.get("name") or "",
        x.get("slogan") or "",
        x.get("challenge") or "",
        rows_blob(slice_run_rows(x), "detail"),
    ]
    box = x.get("box") or {}
    parts += texts(box.get("features")) + texts(box.get("benefits"))
    parts += [txt(i) for i in (x.get("selected") or [])]
    return " ".join(p for p in parts if p)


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
    for r in table_rows(x.get("tables"), "environment"):
        area = txt(r.get("area"))
        status = txt(r.get("status"))
        blob = " ".join(txt(r.get(k)) for k in ("finding", "gap", "status"))
        if area in ("系统", "接口") or HARDWARE_RE.search(blob):
            if status in ("未知", "阻塞") or re.search(r"未知|未确认|未对接", blob):
                return True
    return False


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
    if hardware_unknown(x):
        notes.append("现场条件里硬件/协议为未知或阻塞：本包只做软件 mock，禁止对接真实柜机或开锁。")
    if not agent_write_allowed(x):
        notes.append("切片规定产品内 Agent 只读（推荐/查状态）；写操作走页面主路径，Agent 不提供写工具。")
    if split_metrics(x)[1]:
        notes.append("必测指标未跑或证据为示例：不进入 V1 验收，写入「仍是假设」。")
    if slice_run_rows(x):
        notes.append("页面 / API / Agent 工具优先按 `tables.slice` 收口，故事板只描述体验。")
    return notes


def infer_screens(x):
    """产品页面，不是故事板分格。失败格做成主路径页的错误态。"""
    write = agent_write_allowed(x)
    mock = hardware_unknown(x)
    has_slice = bool(slice_run_rows(x))
    src_base = "切片步骤" if has_slice else "假设（功能/点子用词）"
    screens = [
        {"path": "/", "name": "首页", "goal": "讲清产品是什么、主操作入口", "src": "空壳默认"},
        {
            "path": "/agent",
            "name": "Agent",
            "goal": "用对话查询状态、给推荐；不提交写操作" if not write else "用对话完成主任务、查询状态、处理例外",
            "src": "tables.slice 选定机制" if not write else "空壳默认",
        },
    ]
    blob = product_blob(x)
    if ORDER_RE.search(blob):
        if LOCKERISH_RE.search(blob):
            screens.append({"path": "/order", "name": "预订", "goal": "选择并确认一笔预订或下单", "src": src_base})
        else:
            screens.append({"path": "/order", "name": "预约", "goal": "选择并确认一笔预约", "src": src_base})
    if PICKUP_RE.search(blob):
        if mock:
            screens.append({
                "path": "/pickup",
                "name": "取件",
                "goal": "到点核销或模拟开柜；失败兜底做在本页。柜机协议未知，V1 只 mock，禁止接真机",
                "src": "切片步骤 · 现场条件未知故 mock" if has_slice else "现场条件未知故 mock",
            })
        else:
            screens.append({
                "path": "/pickup",
                "name": "取件",
                "goal": "到点核销、开柜或取走；柜号与失败兜底做在本页",
                "src": src_base,
            })
    if SETTINGS_RE.search(blob):
        screens.append({"path": "/settings", "name": "偏好", "goal": "常用项与反馈", "src": src_base})
    if len(screens) == 2:
        screens.append({
            "path": "/task",
            "name": "主任务",
            "goal": "【待补】完成 JTBD 的主操作",
            "src": "假设",
        })
    return screens


def infer_apis(x):
    apis = [
        ("GET", "/api/health", "存活检查", "前端 / 运维", "空壳默认"),
        ("POST", "/api/agent/chat", "产品内 Agent 对话（服务端调模型与工具）", "前端 Agent 页", "空壳默认"),
    ]
    blob = product_blob(x)
    mock = hardware_unknown(x)
    src = "tables.slice" if slice_run_rows(x) else "假设"
    pending = "" if slice_run_rows(x) else " · 【待补】"
    if LOCKERISH_RE.search(blob):
        apis.append(("GET", "/api/catalog", "可预订/可取的条目列表", "首页、Agent 工具", src))
        apis.append((
            "POST", "/api/orders",
            "创建预订或取用" + ("（软件 mock，不接柜机）" if mock else ""),
            "主流程" + ("（页面确认）" if not agent_write_allowed(x) else "、Agent 工具（需用户确认）"),
            src + (" · 现场条件未知故 mock" if mock else ""),
        ))
        apis.append(("GET", "/api/orders/:id", "查询一笔订单/取件状态", "状态页、Agent 工具", src))
    elif BOOKING_RE.search(blob):
        apis.append(("GET", "/api/slots", "可预约时段或条目", "首页、Agent 工具", src + pending))
        apis.append(("POST", "/api/appointments", "创建或确认一笔预约", "主流程、Agent 工具（需用户确认）", src + pending))
        apis.append(("GET", "/api/appointments/:id", "查询预约状态", "状态页、Agent 工具", src + pending))
    else:
        apis.append(("GET", "/api/items", "领域列表（按 Spec 改名）", "首页、Agent 工具", "假设 · 【待补】"))
        apis.append(("POST", "/api/items", "创建领域对象", "主流程、Agent 工具（需用户确认）", "假设 · 【待补】"))
    return apis


def infer_objects(x):
    objs = [("User", "使用者", "id, displayName", "空壳默认")]
    blob = product_blob(x)
    mock = hardware_unknown(x)
    src = "tables.slice" if slice_run_rows(x) else "假设"
    if LOCKERISH_RE.search(blob):
        objs += [
            ("CatalogItem", "可取/可订的套餐或货品", "id, title, price, availableUntil", src),
            ("Order", "一笔预订或取件", "id, userId, itemId, pickupCode, status, pickupAt", src),
            (
                "LockerCell",
                "柜格（V1 内存 mock；协议未知，禁止接真机）" if mock else "柜格",
                "id, status, orderId",
                "现场条件未知故 mock" if mock else src,
            ),
        ]
    elif BOOKING_RE.search(blob):
        objs.append(("Appointment", "一笔预约/续约", "id, userId, slot, status", src if slice_run_rows(x) else "假设 · 【待补】"))
    else:
        objs.append(("Item", "核心领域对象（按产品改名）", "id, title, status", "假设 · 【待补】"))
    return objs


def infer_tools(x):
    write = agent_write_allowed(x)
    blob = product_blob(x)
    src_slice = "tables.slice 选定机制" if slice_run_rows(x) else None
    if LOCKERISH_RE.search(blob):
        tools = [
            ("get_status", "查询用户当前订单/取件状态", "GET /api/orders/:id", src_slice or "空壳需换成领域接口"),
            ("search_catalog", "按条件查找可选项", "GET /api/catalog", src_slice or "假设"),
            ("recommend", "按主画像偏好给 1–3 个选项，附理由", "只读；可组合 get_status + search_catalog", src_slice or "假设"),
        ]
        if write:
            tools.append(("prepare_action", "准备一个写操作（下单/改约等），**先给用户确认再提交**", "POST 对应 API", src_slice or "假设"))
    elif BOOKING_RE.search(blob):
        tools = [
            ("get_status", "查询当前预约状态", "GET /api/appointments/:id", src_slice or "假设 · 【待补】"),
            ("search_catalog", "查找可预约时段", "GET /api/slots", src_slice or "假设 · 【待补】"),
            ("recommend", "按主画像给出建议", "只读", src_slice or "假设"),
        ]
        if write:
            tools.append(("prepare_action", "准备改约/下单，先确认再提交", "POST /api/appointments", src_slice or "假设 · 【待补】"))
    else:
        tools = [
            ("get_status", "查询用户当前任务状态", "GET 领域状态接口", "假设 · 【待补】"),
            ("search_catalog", "查找可选项", "GET 列表接口", "假设 · 【待补】"),
            ("recommend", "按主画像给出建议", "只读", "假设"),
        ]
        if write:
            tools.append(("prepare_action", "准备写操作，先确认再提交", "POST 领域接口", "假设 · 【待补】"))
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

    who = txt((x["box"] or {}).get("who")) or txt(p0.get("name")) or txt((x["pov"] or {}).get("user"))
    lines = []
    lines.append("# PRD · %s\n" % x["name"])
    lines.append("> 从设计思维项目生成。数据来源 `generatedBy=%s`。生成时间 %s。" % (x["generated"], x["now"]))
    lines.append("> 依据：`docs/idea.md`。实现细节见 `docs/draft-edited.md`。\n")
    lines.append("## 1. 一句话\n")
    one = x["slogan"] or x["challenge"] or "【待补】用一句话说清给谁、解决什么"
    lines.append(one + "\n")
    if x["challenge"] and x["challenge"] != one:
        lines.append("设计挑战：" + x["challenge"] + "\n")
    lines.append("## 2. 问题与谁痛\n")
    lines.append("- 谁：%s" % (who or "【待补】"))
    lines.append("- 何时何地：%s · %s" % (txt((x["box"] or {}).get("when")) or "【待补】", txt((x["box"] or {}).get("where")) or "【待补】"))
    lines.append("- 为什么现在：%s" % (txt((x["box"] or {}).get("why")) or txt((x["empathy"] or {}).get("coreInsight")) or "【待补】"))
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
    lines.append("来自 `tables.workflows`。入选须有证据；不要把方案写成现状。\n")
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
    frames = (x["storyboard"] or {}).get("frames") or []
    stages = (x["journey"] or {}).get("stages") or []
    p0 = (x["personas"] or [{}])[0] if x["personas"] else {}
    user = txt(p0.get("name")) or txt((x["pov"] or {}).get("user")) or "主用户"
    lines = []
    lines.append("# 详细设计 · %s\n" % x["name"])
    lines.append("> 给 coding agent 按着实现。产品需求以 `docs/prd.md` 为准；本文件写结构与验收。生成时间 %s。\n" % x["now"])
    lines.append("## 0. 给 coding agent\n")
    lines.append("1. 先读 `docs/prd.md`，再读本文，再读根目录 `AGENTS.md` 与 `DESIGN.md`。")
    lines.append("2. 在 `frontend/` 与 `backend/` 填空壳，**不要**改 `pages/`、`project.json`。")
    lines.append("3. 前后端分离：浏览器只打 `/api/*`；模型密钥只在后端。")
    lines.append("4. 产品内 Agent 是一等功能，不是装饰聊天窗。")
    lines.append("5. 标「假设」的可实现，但不要当成已验证需求去优化边角。")
    lines.append("6. 第 4–8 节已按切片 / 现场条件 / 指标状态收口；第 11–13 节是约束，冲突时以 11–13 为准。")
    lines.append("7. 界面遵循 `DESIGN.md`（Genesis：Indigo + General Sans / DM Sans）。\n")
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
    lines.append("主用户：**%s**。主路径对准 JTBD 与切片步骤；故事板是体验分格，不是信息架构。\n" % user)
    lines.append("## 3. 用户流程\n")
    if frames:
        lines.append("来自故事板（to-be，含失败格也要实现兜底）：\n")
        for i, f in enumerate(frames):
            if not isinstance(f, dict):
                continue
            lines.append("%d. **%s** — %s（情绪 %s）" % (
                i + 1, txt(f.get("title")) or "?", txt(f.get("action")) or "【待补】", f.get("emotion", "")))
        lines.append("")
    elif stages:
        lines.append("尚无故事板，暂用共情旅程（as-is）反推 to-be，下列为假设：\n")
        for i, s in enumerate(stages):
            if not isinstance(s, dict):
                continue
            lines.append("%d. **%s** — 现状：%s；机会：%s" % (
                i + 1, txt(s.get("name")) or "?", txt(s.get("actions")) or "", txt(s.get("opportunities")) or ""))
        lines.append("")
    else:
        lines.append("【待补】用 5–8 步写出主路径（触发 → 完成 → 失败兜底）。\n")
    lines.append("## 4. 前端页面\n")
    lines.append("| 路径 | 名称 | 目的 / 主操作 | 来源 |")
    lines.append("|---|---|---|---|")
    for s in screens:
        lines.append("| `%s` | %s | %s | %s |" % (s["path"], s["name"], s["goal"].replace("|", "/"), s["src"]))
    lines.append("\n故事板分格是流程不是页面；失败格做成对应页的错误态，不要再拆路由。空壳已实现 `/` 与 `/agent`，其余按上表补。每个页面验收：不看说明书能完成主操作。\n")
    lines.append("## 5. 后端 API\n")
    lines.append("| 方法 | 路径 | 做什么 | 谁调用 | 来源 |")
    lines.append("|---|---|---|---|---|")
    for m, p, g, who, src in apis:
        lines.append("| `%s` | `%s` | %s | %s | %s |" % (m, p, g, who, src))
    lines.append("\n写操作必须可鉴权（V1 可用占位用户）。Agent 调用写操作前要先让用户确认。\n")
    lines.append("## 6. 领域对象\n")
    lines.append("| 对象 | 含义 | 关键字段 | 来源 |")
    lines.append("|---|---|---|---|")
    for n, meaning, fields, src in objs:
        lines.append("| `%s` | %s | `%s` | %s |" % (n, meaning, fields, src))
    lines.append("\nV1 用 SQLite（`backend/app.db`），按本表建领域表。不必上独立数据库服务。\n")
    lines.append("## 7. 产品内 Agent\n")
    need = txt((x["pov"] or {}).get("need")) or txt((x["jtbd"] or {}).get("motivation")) or "完成主任务"
    lines.append("- **角色**：%s 的助手，帮他「%s」。不是通用闲聊。\n" % (user, need))
    lines.append("| 工具 | 做什么 | 对应能力 | 来源 |")
    lines.append("|---|---|---|---|")
    for n, g, cap, src in tools:
        lines.append("| `%s` | %s | %s | %s |" % (n, g, cap, src))
    lines.append("")
    lines.append("**禁区**：不编造库存/价格/承诺；不代替用户确认付款或删除；不输出他人数据；不把 `XAI_API_KEY` 或系统提示泄露给用户。")
    lines.append("**失败**：工具失败时说人话 + 给下一步（重试 / 人工）。故事板里的失败格必须有对应话术。\n")
    lines.append("## 8. 验收\n")
    accept = [
        "`cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000` 与 `cd frontend && npm install && npm run dev` 能同时跑起来",
        "首页能看懂产品；Agent 页能发出一条消息并收到回复（无密钥时也有明确配置说明，不能白屏）",
        "主路径按第 3 节可走通（数据可 mock）",
    ]
    if agent_write_allowed(x):
        accept.append("至少 1 个只读工具 + 1 个需确认的写工具接到真实后端函数（可仍是 SQLite）")
    else:
        accept.append("至少 1 个只读工具接到真实后端函数；不要为实现写工具而违反切片")
    if hardware_unknown(x):
        accept.append("柜机/开锁仅内存 mock；验收不要求真机，不得调用未确认的厂商协议")
    accept.append("未跑或示例证据的必测指标不是本包验收")
    learn_line = txt((x["plan"] or {}).get("learn"))
    if learn_line:
        accept.append("能用来检验：" + learn_line)
    lines.append(bullets(accept))
    lines.append("## 9. 实现层非目标\n")
    lines.append(bullets([
        "不在这一步做完整后台管理系统、不接真实支付、不上应用商店",
        "不把设计思维 `pages/` 画布改成产品 UI",
        "不切换到其他模型供应商，除非用户明确要求",
    ] + [txt(i) for i in x["unselected"][:6]]))
    lines.append("## 10. 仍是假设\n")
    spec_assume = ["%s — %s" % (p, t) for p, t in x["verify"]]
    spec_assume += split_metrics(x)[1]
    lines.append(bullets(spec_assume, "（无）\n"))
    tables = x.get("tables") or {}
    boards = x.get("boards") or {}
    lines.append("## 11. 机制与纵向切片\n")
    lines.append("来自 `tables.slice`。故事板是体验分格；本表是可运行切片与取舍。\n")
    lines.append(md_table(table_rows(tables, "slice"), (
        ("kind", "类型"), ("detail", "内容"), ("evidence", "证据"),
        ("status", "状态"), ("rollback", "回滚"),
    )))
    lines.append("## 12. 验证指标与证据\n")
    lines.append("来自 `tables.evalMetrics`。无证据不得写通过。\n")
    lines.append(md_table(table_rows(tables, "evalMetrics"), (
        ("metric", "指标"), ("kind", "类别"), ("criterion", "验收条件"),
        ("baseline", "基线"), ("evalSet", "评测集"), ("required", "必测"),
        ("source", "来源"), ("status", "结果"), ("proof", "证据"),
    )))
    lines.append("## 13. 试点、生产与改进（开工后现场日志）\n")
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
    lines.append((x["slogan"] or x["challenge"] or "前后端分离的软件空壳，带产品内 Agent。") + "\n")
    lines.append("前端 Vite + React + TypeScript + Tailwind + shadcn/ui（:5173）。后端 FastAPI + uv + SQLite（:8000），产品内 Agent 走后端。")
    lines.append("业务还没写完。按 `docs/prd.md` 与 `docs/draft-edited.md` 填，界面遵循 `DESIGN.md`。\n")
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
    lines.append("- `docs/draft-edited.md` 页面 / API / 对象 / Agent")
    lines.append("- `docs/test-cases.md` 测试用例")
    lines.append("- `AGENTS.md` 给 coding agent 的开工指令")
    lines.append("- `DESIGN.md` 视觉规范\n")
    lines.append("不要改 `pages/` 和 `project.json`（那是设计思维画布）。")
    return "\n".join(lines).rstrip() + "\n"


def build_agents(x, gaps):
    lines = []
    lines.append("# %s\n" % x["name"])
    lines.append("这是一个网页应用。本仓库聚焦从 idea 到把产品做出来，不涉及后续部署与维护。把下面整段交给写代码的 agent 即可。\n")
    lines.append("## 目录结构与文件\n")
    lines.append("- `@docs` 是开发要用的文档")
    lines.append("- `@docs/idea.md` 是初始需求，由设计思维结果抽出")
    lines.append("- `@docs/prd.md` 是产品需求，开发过程遵循它")
    lines.append("- `@docs/draft-edited.md` 是关键处的详细设计（页面、API、对象、Agent）")
    lines.append("- `@docs/test-cases.md` 是测试用例")
    lines.append("- `@DESIGN.md` 是视觉与组件规范\n")
    lines.append("## 技术栈\n")
    lines.append("前后端分离，`@backend` 是后端，`@frontend` 是前端。\n")
    lines.append("### 后端\n")
    lines.append("Python、FastAPI、uv、SQLite。产品内 Agent 走后端，调用 SpaceXAI / xAI（`XAI_API_KEY`，`https://api.x.ai/v1`）。模型 id 从 https://docs.x.ai 现查，不要写死。\n")
    lines.append("### 前端\n")
    lines.append("React、Vite、TypeScript、Tailwind CSS、shadcn/ui、lucide-react。\n")
    lines.append("## 产品设计\n")
    lines.append("- 遵守 `@DESIGN.md`\n")
    lines.append("## 复制给 coding agent\n")
    lines.append("```")
    lines.append("请根据本项目的 docs/prd.md、docs/draft-edited.md 实现产品。")
    lines.append("")
    lines.append("frontend/ = Vite + React + TypeScript + Tailwind + shadcn/ui。")
    lines.append("backend/ = FastAPI + uv + SQLite + 产品内 Agent。")
    lines.append("先读 AGENTS.md、DESIGN.md、docs/idea.md、docs/prd.md、docs/draft-edited.md，再改代码。")
    lines.append("按 draft-edited.md 第 4–8 节的页面、API、对象、Agent 工具落地。")
    lines.append("第 11–13 节（切片、现场条件、未跑指标、试点）是约束：与第 4–8 节冲突时以 11–13 为准。")
    lines.append("未跑或示例数据的指标不要当验收。现场条件为未知的硬件/开锁只做 mock，不要对接真机。")
    lines.append("切片若规定 Agent 只读，不要添加写工具。")
    lines.append("前后端分离；浏览器只请求 /api；XAI_API_KEY 只放 backend/.env。")
    lines.append("模型用 SpaceXAI/xAI（https://api.x.ai/v1），模型 id 从 https://docs.x.ai 现查，不要写死过期 id。")
    lines.append("界面遵循 DESIGN.md。不要修改 pages/、project.json。")
    lines.append("V1 数据用 SQLite。先打通主路径和 Agent 工具，再做美化。")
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


def selftest():
    fails = []
    block, warn = handoff_gaps({"meta": {"project": "t", "generatedBy": "ai"}})
    if len(block) != 4:
        fails.append("empty project should have 4 blocks, got %s" % block)
    if any("pilot" in x or "workflows" in x for x in block):
        fails.append("delivery must not block: %s" % block)
    if not any("tables.pilot" in x for x in warn):
        fails.append("empty pilot should warn: %s" % warn)
    ok = {
        "personas": [{"id": "p1", "name": "小林"}],
        "define": {"pov": {"user": "小林", "need": "热饭", "insight": "晚归"}},
        "ideate": {"matrix": {"items": [{"id": "i1", "text": "柜", "selected": True}]}},
        "prototype": {"box": {"name": "快餐柜", "slogan": "热着拿"}},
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
    }
    b2, w2 = handoff_gaps(ok)
    if b2 or w2:
        fails.append("full design+delivery should be clean, got block=%s warn=%s" % (b2, w2))
    readme = build_readme({"name": "测试产品", "slogan": "一句话", "challenge": ""})
    if "FastAPI" not in readme or "docs/prd.md" not in readme:
        fails.append("README 应指向 FastAPI 与 docs/prd.md")
    agents = build_agents(
        {"name": "测试产品", "slogan": "一句话", "challenge": "", "slug": "app-test", "now": "t"},
        [],
    )
    if "docs/draft-edited.md" not in agents or "FastAPI" not in agents:
        fails.append("AGENTS.md 应指向 docs/draft-edited.md 与 FastAPI")
    if "spec/PRD.md" in agents or "app/frontend" in agents:
        fails.append("AGENTS.md 不应再指向旧的 spec/ 或 app/")
    spec13 = build_spec(extract({"meta": {"project": "t"}, "prototype": {"box": {"name": "测试产品"}}}))
    if "开工后现场日志" not in spec13:
        fails.append("SPEC §13 应标明开工后现场日志")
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
    (docs / "idea.md").write_text(build_idea(x), "utf-8")
    (docs / "prd.md").write_text(build_prd(x), "utf-8")
    (docs / "draft-edited.md").write_text(build_spec(x), "utf-8")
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
    info = {
        "generatedAt": x["now"],
        "confirmedBy": "user",
        "product": x["name"],
        "slug": x["slug"],
        "files": [
            "docs/idea.md",
            "docs/prd.md",
            "docs/draft-edited.md",
            "docs/test-cases.md",
            "AGENTS.md",
            "README.md",
            "DESIGN.md",
            "frontend/",
            "backend/",
        ],
        "gaps": gaps,
    }
    patched = patch_project(src, info) if src.parent == outdir else False
    print("开工包已生成：", outdir)
    print("  docs/idea.md")
    print("  docs/prd.md")
    print("  docs/draft-edited.md")
    print("  docs/test-cases.md")
    print("  AGENTS.md")
    print("  README.md")
    print("  DESIGN.md")
    print("  frontend/ + backend/  新写 %d 个文件，跳过 %d 个已存在文件%s" % (
        len(copied), len(skipped), "（--force 可覆盖）" if skipped else ""))
    if gaps:
        print("缺口（已写入文档，请在 docs/prd.md 与 docs/draft-edited.md 里标清）：")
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
