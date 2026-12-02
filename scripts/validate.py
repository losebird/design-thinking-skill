#!/usr/bin/env python3
"""检查设计思维项目 JSON 的结构与质量（仅需 Python 3 标准库）。

用法: python3 validate.py project.json
      python3 validate.py --selftest
输出 ❌ 错误（会导致页面异常，必须修正）与 ⚠️ 提醒（质量问题，建议修正）。
有错误时退出码为 1。render.py 渲染前也会自动运行本检查。
交付表：入选无原话/观察、通过无真实证据、未知无原因、本地冒充试点、
入选/已确认无确认日志、企业入口无原件引用、指标通过的 proof 不是已有文件、
试点/生产通过无授权原话 → ❌。
"""
import json, re, sys, pathlib, tempfile
from gates import (
    registry,
    check_enter,
    table_rows as _table_rows,
    handoff_gaps,
    registry_problems,
)

SOL_TERMS = ["App","APP","app","应用","小程序","平台","系统","功能","按钮","界面","页面","网站","设备","机器","柜","台灯","灯具","推送","通知","算法","插件","软件","硬件","二维码","优惠券","会员卡","机器人","AI","传感器","屏幕"]
SOL = re.compile(r"(" + "|".join(re.escape(t) for t in SOL_TERMS) + r")")


def sol_check(text, domain_terms=()):
    """检查文本是否含方案词；domain_terms 为白名单（meta.domainTerms），命中则跳过。
    逐词判断：只有所有命中词都在白名单里时才返回 None，否则返回第一个非白名单方案词。
    """
    for m in SOL.finditer(text):
        if m.group(1) not in (domain_terms or []):
            return m.group(1)
    return None
EV = {"quote", "observed", "inferred", "assumed"}
EV_CN = {"原话", "观察", "推断", "假设"}
EV_FIRSTHAND = {"原话", "观察", "quote", "observed"}
EM_ZONES = ["sees", "hears", "says", "does", "thinks", "feels", "pains", "gains"]
DEMO_PROOF_RE = re.compile(r"示例|模拟|mock|假数据|fixture|演示数据", re.I)
LOCAL_PROOF_RE = re.compile(r"本地|角色扮演|纸板|演示")
FILE_TOKEN_RE = re.compile(
    r"(?:sources[/\\])?[^\s,;，；()（）\[\]「」\"']+?\.(?:md|txt|pdf|png|jpe?g|webp|json|csv|log|html|docx|xlsx)",
    re.I,
)
AUTH_RE = re.compile(r"授权|准许|同意(?:试点|上线|生产|部署)|允许写入|可以写入")
SITE_RE = re.compile(r"店|门店|站点|柜点|场地|账号|账户")
WRITE_RE = re.compile(r"写入|只读|不可写|不能写|允许写|禁止写")
CONF_KINDS = {"范围", "非目标", "切片", "接口", "责任人", "工作流", "试点", "其他"}


def _txt(v):
    if v is None or isinstance(v, bool):
        return ""
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, (int, float)):
        return str(v)
    return str(v).strip()


def _row_label(r, *keys):
    for k in keys:
        t = _txt(r.get(k))
        if t:
            return t[:40]
    return _txt(r.get("id")) or "?"


def _looks_like_path(text):
    t = _txt(text).split()[0] if _txt(text) else ""
    t = t.strip("()（）[]「」\"'")
    if not t:
        return False
    if "/" in t or "\\" in t:
        return True
    return bool(re.search(r"\.(md|txt|pdf|png|jpe?g|webp|json|csv|log|html|docx|xlsx)$", t, re.I))


def _path_tokens(text):
    t = _txt(text)
    if not t:
        return []
    out = []
    first = t.split()[0].strip("()（）[]「」\"'")
    if _looks_like_path(first):
        out.append(first)
    for m in FILE_TOKEN_RE.finditer(t):
        tok = m.group(0).strip("()（）[]「」\"'")
        if tok and tok not in out:
            out.append(tok)
    return out


def resolve_existing(root, text):
    """在 project.json 所在目录内解析 proof/source 路径；找不到返回 None。"""
    if not root:
        return None
    root = pathlib.Path(root)
    try:
        root = root.resolve()
    except OSError:
        return None
    for token in _path_tokens(text):
        p = pathlib.Path(token)
        cands = []
        if p.is_absolute():
            cands.append(p)
        else:
            cands.append(root / token)
            name = pathlib.Path(token).name
            cands.append(root / "sources" / name)
            norm = str(token).replace("\\", "/")
            if not norm.startswith("sources/"):
                cands.append(root / "sources" / token)
        for c in cands:
            try:
                rp = c.resolve()
                rp.relative_to(root)
                if rp.is_file():
                    return rp
            except (OSError, ValueError):
                continue
    return None


def _valid_conf(r):
    return bool(_txt(r.get("who")) and _txt(r.get("what")) and _txt(r.get("when")))


def _covers(conf, row, *keys):
    """确认日志覆盖某行：who/what/when 齐全，且 what/note/source 能对上 id 或正文。"""
    if not _valid_conf(conf):
        return False
    blob = " ".join(_txt(conf.get(k)) for k in ("what", "note", "source"))
    rid = _txt(row.get("id"))
    if rid and rid in blob:
        return True
    for k in keys:
        t = _txt(row.get(k))
        if not t:
            continue
        if t in blob:
            return True
        n = 6 if len(t) >= 6 else min(4, len(t))
        if n and t[:n] in blob:
            return True
    ck, rk = _txt(conf.get("kind")), _txt(row.get("kind"))
    if ck and rk and ck == rk:
        stmt = _txt(row.get("statement")) or _txt(row.get("name")) or _txt(row.get("finding"))
        if stmt:
            n = 6 if len(stmt) >= 6 else min(4, len(stmt))
            if n and stmt[:n] in blob:
                return True
    return False


def _find_cover(confs, row, *keys):
    for c in confs:
        if _covers(c, row, *keys):
            return c
    return None


def check(d, root=None):
    E, W = [], []
    err, warn = E.append, W.append
    if not isinstance(d, dict):
        return ["顶层必须是 JSON 对象"], []

    # domainTerms 白名单（meta.domainTerms 中的词不触发 SOL 方案词告警）
    domain_terms = (d.get("meta") or {}).get("domainTerms") or []
    sol = lambda text: sol_check(text, domain_terms)

    # 顶层结构检查
    reg = registry()
    KNOWN_TOP = {p.split(".")[0] for t in reg["tools"] for p in t["path"] + t["check"]} | {
        'meta', 'project', 'name', '_target', '_rev', '_pages', 'handoff'}
    SHOULD_NEST = {'pov':'define.pov','scamper':'ideate.scamper','matrix':'ideate.matrix',
                   'box':'prototype.box','plan':'prototype.plan','ab':'test.ab'}
    for k in d:
        if k in SHOULD_NEST:
            err(f"字段 '{k}' 写在顶层，应放在 {SHOULD_NEST[k]} 下（agent 常见错误）")
        elif k not in KNOWN_TOP:
            warn(f"未知顶层字段 '{k}'，可能路径错误")
    meta = d.get("meta") or {}
    if not meta.get("project"):
        warn("meta.project 为空：页面标题和浏览器保存键会用 default")
    gb = meta.get("generatedBy", "ai")
    if gb not in ("ai", "mixed", "human"):
        err(f"meta.generatedBy 只能是 ai / mixed / human，当前为 {gb!r}")
    entry = meta.get("entry")
    if entry not in (None, "", "enterprise", "oneshot"):
        err(f"meta.entry 只能是 enterprise / oneshot，当前为 {entry!r}")
    dstages = {s["k"] for s in (reg.get("deliveryStages") or [])}
    ds = meta.get("deliveryStage")
    if ds and dstages and ds not in dstages:
        err(f"meta.deliveryStage 不合法：{ds!r}，应为 {sorted(dstages)}")
    ont = meta.get("ontology")
    if ont not in (None, ""):
        if not isinstance(ont, dict):
            err("meta.ontology 应为对象（status / workdir / copiedTo）")
        else:
            ost = ont.get("status")
            if ost not in (None, "", "none", "skipped", "generated"):
                err(f"meta.ontology.status 只能是 none / skipped / generated，当前为 {ost!r}")
            if ost == "generated":
                hit = False
                for key in ("copiedTo", "workdir"):
                    p = _txt(ont.get(key))
                    if p and resolve_existing(root, p):
                        hit = True
                if root is not None:
                    r = pathlib.Path(root)
                    if (r / "docs" / "ontology").is_dir() or any(r.glob("ontology_*/yaml")):
                        hit = True
                if not hit:
                    warn("meta.ontology.status=generated 但未找到 docs/ontology/ 或 ontology_*/yaml：图谱还没拷进项目")

    # 阶段入场条件：清单在 tools.json → gates.enter（⚠️，可「我知道，先继续」）
    for w in check_enter(d):
        warn(w)

    ho = d.get("handoff")
    if isinstance(ho, dict) and ho.get("generatedAt"):
        mx_raw = (d.get("ideate") or {}).get("matrix") or {}
        matrix_items = mx_raw.get("items", []) if isinstance(mx_raw, dict) else mx_raw
        if not any(isinstance(x, dict) and x.get("selected") for x in (matrix_items or [])):
            if not ((d.get("prototype") or {}).get("box") or {}).get("name"):
                warn("已生成开工包（handoff），但没有选中点子也没有盒子名称；Spec 的 V1 范围会很弱")

    def ids(path, arr):
        if not isinstance(arr, list):
            err(f"{path} 应为数组"); return
        seen = set()
        for i, x in enumerate(arr):
            if not isinstance(x, dict):
                continue
            if not x.get("id"):
                err(f"{path}[{i}] 缺少 id")
            elif x["id"] in seen:
                err(f"{path} 中 id 重复：{x['id']}")
            seen.add(x.get("id"))

    # 画像
    ps = d.get("personas") or []
    ids("personas", ps)
    for i, p in enumerate(ps):
        miss = [k for k in ("name", "snapshot", "tags", "jobs", "pains", "behaviors", "motivation", "quote") if not p.get(k)]
        if miss:
            warn(f"personas[{i}]（{p.get('name', '')}）缺少画布要素：{', '.join(miss)}")
        j = p.get("jobs") or {}
        if j and not all(j.get(k) for k in ("functional", "emotional", "social")):
            warn(f"personas[{i}].jobs 应区分功能 / 情感 / 社交三类需求")
        for x in p.get("pains") or []:
            if isinstance(x, dict) and sol(x.get("text", "")):
                warn(f"personas[{i}] 痛点含方案词：{x.get('text')}")

    # 故事板
    pids = {p.get("id") for p in ps if isinstance(p, dict)}
    sb = d.get("storyboard")
    if sb:
        fr = sb.get("frames") or []
        ids("storyboard.frames", fr)
        if sb.get("personaId") and sb["personaId"] not in pids:
            err(f"storyboard.personaId 不存在：{sb['personaId']}")
        if fr and not 3 <= len(fr) <= 8:
            warn(f"storyboard 有 {len(fr)} 格，建议 4–8 格（起因→经过→转折→结果）")
        for i, f in enumerate(fr):
            if not f.get("action"):
                warn(f"storyboard.frames[{i}] 缺少 action（这一格发生了什么）")
            e = f.get("emotion", 0)
            if not isinstance(e, (int, float)) or not -2 <= e <= 2:
                err(f"storyboard.frames[{i}].emotion 应为 -2 到 2 的数字")
            if f.get("hook") not in (None, "", "trigger", "action", "reward", "investment"):
                err(f"storyboard.frames[{i}].hook 只能是 trigger/action/reward/investment 或空")
        # 情绪弧：第 1 格通常是负面触发，全程正面缺乏可信度
        if fr and len(fr) >= 2:
            first_e = fr[0].get("emotion", 0)
            if isinstance(first_e, (int, float)) and first_e > 0:
                warn("故事板第 1 格情绪为正（>0），通常第一格应描述触发情境/痛点（负面或中性）")
            all_e = [x.get("emotion", 0) for x in fr if isinstance(x.get("emotion"), (int, float))]
            if all_e and not any(e < 0 for e in all_e):
                warn("故事板情绪全程非负：应包含至少 1 格负面情绪（痛点触发 / 意外事件 / 失败场景），增加可信度")
        if not sb.get("toVerify"):
            warn("storyboard.toVerify 为空：故事里哪些情节是推测的？")

    # 价值主张画布
    vc = d.get("valueCanvas")
    if vc:
        if vc.get("personaId") and vc["personaId"] not in pids:
            err(f"valueCanvas.personaId 不存在：{vc['personaId']}")
        for k in ("jobs", "pains", "gains", "products", "relievers", "creators"):
            ids(f"valueCanvas.{k}", vc.get(k) or [])
            if not vc.get(k):
                warn(f"valueCanvas.{k} 为空")
        pain_ids = {x.get("id") for x in vc.get("pains") or []}
        gain_ids = {x.get("id") for x in vc.get("gains") or []}
        for k, ok, nm in (("relievers", pain_ids, "痛点"), ("creators", gain_ids, "收益")):
            for x in vc.get(k) or []:
                bad = [t for t in x.get("targets") or [] if t not in ok]
                if bad:
                    err(f"valueCanvas.{k}（{x.get('text', '')}）关联了不存在的{nm}：{', '.join(bad)}")
                if not x.get("targets"):
                    warn(f"valueCanvas.{k}（{x.get('text', '')}）没有对应任何{nm}，可能是“自嗨功能”")
        for x in (vc.get("pains") or []) + (vc.get("jobs") or []) + (vc.get("gains") or []):
            if sol(x.get("text", "")):
                warn(f"valueCanvas 顾客侧含方案词（顾客档案应描述需求而非产品）：{x.get('text')}")
        # Jobs 多样性：至少功能型 + 情感型
        job_types = {x.get("type") for x in (vc.get("jobs") or []) if isinstance(x, dict)}
        if vc.get("jobs") and "functional" not in job_types:
            warn("valueCanvas.jobs 缺少功能型任务（functional）：顾客档案应至少包含功能型 + 情感型 jobs")
        if vc.get("jobs") and "emotional" not in job_types:
            warn("valueCanvas.jobs 缺少情感型任务（emotional）：顾客档案应至少包含功能型 + 情感型 jobs")
        for x in vc.get("jobs") or []:
            if x.get("type") not in ("functional", "emotional", "social"):
                err(f"valueCanvas.jobs（{x.get('text', '')}）type 应为 functional/emotional/social")
        if not vc.get("toVerify"):
            warn("valueCanvas.toVerify 为空")

    # 移情图
    em = d.get("empathyMap")
    if em:
        all_ids = {}
        for z in EM_ZONES:
            arr = em.get(z) or []
            ids(f"empathyMap.{z}", arr)
            for x in arr:
                if not isinstance(x, dict):
                    err(f"empathyMap.{z} 的条目应为对象"); continue
                all_ids[x.get("id")] = z
                ev = x.get("evidence", "assumed")
                if ev not in EV:
                    err(f"empathyMap.{z} 中 {x.get('id')} 的 evidence 无效：{ev}")
                if gb == "ai" and ev in ("quote", "observed"):
                    warn(f"empathyMap.{z} 中 {x.get('id')} 标为{'原话' if ev == 'quote' else '观察'}，但 generatedBy=ai：AI 不能编造原话/观察，请改为 inferred/assumed，或把 generatedBy 改为 mixed/human")
        for z in ("says", "does", "thinks", "feels"):
            n = len(em.get(z) or [])
            if n < 2:
                warn(f"empathyMap.{z} 只有 {n} 条，建议 2–4 条")
        cs = em.get("contradictions") or []
        if len(cs) < 2:
            warn("empathyMap.contradictions 少于 2 条：洞察来自“说 vs 做 vs 想”的矛盾")
        for c in cs:
            for k in ("a", "b"):
                if c.get(k) not in all_ids:
                    err(f"empathyMap.contradictions 引用了不存在的卡片 id：{c.get(k)}")
            if not c.get("insight"):
                warn(f"矛盾 {c.get('a')} vs {c.get('b')} 缺少 insight")
        ci = em.get("coreInsight", "")
        if not ci:
            warn("empathyMap.coreInsight 为空")
        if not em.get("toVerify"):
            warn("empathyMap.toVerify 为空：请给出 2–4 条真人验证动作")
        if em.get("personaId") and ps and em["personaId"] not in {p.get("id") for p in ps}:
            err(f"empathyMap.personaId={em['personaId']} 在 personas 中不存在")

    # 旅程
    jn = d.get("journey")
    if jn:
        if jn.get("personaId") and jn["personaId"] not in pids:
            err(f"journey.personaId 不存在：{jn['personaId']}")
        stages = jn.get("stages") or []
        ids("journey.stages", stages)
        for s in stages:
            e = s.get("emotion", 0)
            if not isinstance(e, (int, float)) or not -2 <= e <= 2:
                err(f"journey 阶段「{s.get('name')}」emotion 应为 -2..2 的数字")
        if stages and len(stages) < 3:
            warn(f"journey 只有 {len(stages)} 个阶段，建议至少 3 个覆盖“发现→首次使用→结果”全链路")
        emotions = [s.get("emotion", 0) for s in stages if isinstance(s.get("emotion"), (int, float))]
        if emotions and not any(e < 0 for e in emotions):
            warn("journey 情绪全程非负（无痛点低谷）：用户旅程应包含至少 1 个负面情绪阶段，对应真实痛点")
        low_no_opp = [s.get("name", f"阶段{i}") for i, s in enumerate(stages)
                      if isinstance(s.get("emotion"), (int, float)) and s["emotion"] < 0 and not s.get("opportunities")]
        if low_no_opp:
            warn(f"journey 有负面情绪但无机会点的阶段：{', '.join(low_no_opp)}；低谷情绪应对应一个具体机会")
        if not any(s.get("opportunities") for s in stages):
            warn("journey 没有任何机会点 opportunities")
        if not jn.get("toVerify"):
            warn("journey.toVerify 为空：旅程图哪些阶段的情绪 / 行为是推测的？")

    # Hook
    hk = d.get("hook")
    if hk:
        et = hk.get("ethics") or {}
        if not et.get("improves") or not et.get("selfUse"):
            warn("hook.ethics 未填写：必须回答“是否改善用户生活”“自己是否会长期使用”")
        elif et.get("improves") == "no" and et.get("selfUse") == "no":
            warn("hook 伦理检查落在“操纵者”象限：请重新设计或明确告知用户风险")
        trig = hk.get("trigger") or {}
        if isinstance(trig, dict):  # 旧格式 trigger 为字符串时跳过
            if not trig.get("external"):
                warn("hook.trigger.external 为空：需填写外部触发（渠道 / 场景 / 通知）")
            if not trig.get("internal"):
                warn("hook.trigger.internal 为空：需填写内部触发（情绪 / 心理状态）")
        elif trig and not isinstance(trig, dict):
            warn(f"hook.trigger 应为对象（含 external/internal 字段），当前为字符串（旧格式），请迁移")
        rw = hk.get("reward") or {}
        if isinstance(rw, dict):
            filled_rewards = [k for k in ("tribe", "hunt", "self") if rw.get(k)]
            if len(filled_rewards) < 2:
                warn(f"hook.reward 只填了 {len(filled_rewards)} 类奖励（tribe/hunt/self），建议至少覆盖其中 2 类")
        elif rw and not isinstance(rw, dict):
            warn("hook.reward 应为对象（含 tribe/hunt/self 字段），当前为字符串（旧格式），请迁移")

    # 定义
    df = d.get("define")
    if df:
        ids("define.insights", df.get("insights") or [])
        ids("define.hmw", df.get("hmw") or [])
        pov = df.get("pov") or {}
        if pov.get("format") not in (None, "standard", "story", "storyPain", "hmw"):
            err(f"define.pov.format 无效：{pov.get('format')}")
        if sol(pov.get("need", "")):
            warn(f"PoV 需求含方案词（{sol(pov['need'])}）：方案不是需求，请改写为用户要完成的任务")
        if pov.get("insight") and len(pov["insight"]) < 12:
            warn("PoV 洞察过短，可能是“正确的废话”，请解释“为什么”")
        if not df.get("hmw"):
            warn("define.hmw 为空：建议导出 3–5 条 HMW")

    # 构思
    ide = d.get("ideate") or {}
    sc = ide.get("scamper")
    if sc:
        for k in "SCAMPER":
            ids(f"ideate.scamper.{k}", sc.get(k) or [])
        empty_letters = [k for k in "SCAMPER" if not (sc.get(k) or [])]
        if empty_letters:
            warn(f"ideate.scamper 有 {len(empty_letters)} 个字母没有任何想法：{'  '.join(empty_letters)}；SCAMPER 七个角度应各至少 1 条")

    mx = ide.get("matrix")
    if mx and isinstance(mx, list):
        warn("构思.matrix 应为对象（含 mode 和 items），当前是数组（旧格式），请按新结构迁移")
        mx = None
    if mx:
        if mx.get("mode") not in (None, "value", "urgency"):
            err(f"ideate.matrix.mode 只能是 value / urgency")
        ids("ideate.matrix.items", mx.get("items") or [])
        for it in mx.get("items") or []:
            for k in ("x", "y"):
                v = it.get(k)
                if not isinstance(v, (int, float)) or not 1 <= v <= 5:
                    err(f"矩阵项「{it.get('text')}」的 {k} 应为 1–5 的数字")
            if not it.get("note"):
                warn(f"矩阵项「{it.get('text')}」缺少 note（评分依据 / 关键假设）")
            if isinstance(it.get("x"), (int, float)) and isinstance(it.get("y"), (int, float)):
                if 2.5 <= it["x"] <= 3.5 or 2.5 <= it["y"] <= 3.5:
                    warn(f"矩阵项「{it.get('text')}」评分在边界区（2.5–3.5），建议补充 note 说明为何不确定")
        items = mx.get("items") or []
        if len(items) >= 4:
            q_counts = [0, 0, 0, 0]
            for it in items:
                x, y = it.get("x", 3), it.get("y", 3)
                if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                    q = (0 if y > 3 else 2) + (0 if x > 3 else 1)
                    q_counts[q] += 1
            empty_q = sum(1 for c in q_counts if c == 0)
            if empty_q >= 2:
                warn(f"ideate.matrix 有 {empty_q} 个象限没有任何点子，建议四象限均有分布（否则可能存在评分偏差）")
        if not any(it.get("selected") for it in (mx.get("items") or [])):
            warn("ideate.matrix 没有任何 selected:true 的点子；进入原型阶段前需在矩阵中选定至少 1 个方向")

    # 原型
    pr = d.get("prototype")
    if pr:
        b = pr.get("box") or {}
        miss = [k for k in ("name", "slogan", "benefits", "features", "who", "why") if not b.get(k)]
        if miss:
            warn(f"prototype.box 缺少：{', '.join(miss)}")
        pl = pr.get("plan") or {}
        if pl.get("fidelity") not in (None, 0, 1, 2):
            err("prototype.plan.fidelity 只能是 0 / 1 / 2")
        if not pl.get("learn"):
            warn("prototype.plan.learn 为空：原型要写清“这次要学到什么”")

    # 测试
    ab = (d.get("test") or {}).get("ab")
    if ab:
        for k in ("a", "b"):
            g = ab.get(k) or {}
            n, c = g.get("n", 0), g.get("conv", 0)
            if not isinstance(n, int) or not isinstance(c, int) or n < 0 or c < 0:
                err(f"test.ab.{k} 的 n / conv 应为非负整数")
            elif c > n:
                err(f"test.ab.{k} 转化数 {c} 大于样本量 {n}")
        if not ab.get("hypothesis"):
            warn("test.ab.hypothesis 为空")
        if not ab.get("variable"):
            warn("test.ab.variable 为空：A/B 测试应明确只改变一个变量")
        if ab.get("conclusion") and ab["conclusion"] not in ("keep", "iterate", "drop", "more-data"):
            err(f"test.ab.conclusion 只能是 keep/iterate/drop/more-data，当前为 {ab['conclusion']!r}")
        if gb == "ai" and (ab.get("a") or {}).get("n") and "示例" not in json.dumps(ab, ensure_ascii=False):
            warn("A/B 数据在 generatedBy=ai 下出现：如果是示例数字，请在 name 或 desc 中注明\"示例数据\"")

    # 桌面研究（二手研究）
    dr = d.get("deskResearch")
    if dr is not None:
        if not isinstance(dr, dict):
            err("deskResearch 应为对象")
        else:
            check_desk(dr, err, warn, domain_terms)

    # 研究计划
    rp_data = d.get("researchPlan")
    if rp_data is not None:
        if not isinstance(rp_data, dict):
            err("researchPlan 应为对象")
        else:
            check_research_plan(rp_data, err, warn)

    # 通用看板 / 表格 / 环形图
    pre = {}
    preset_dir = pathlib.Path(__file__).resolve().parent.parent / "presets"
    for g in ("boards", "tables", "radials"):
        f = preset_dir / f"{g}.json"
        pre[g] = json.loads(f.read_text("utf-8")) if f.exists() else {}
    for key, b in (d.get("boards") or {}).items():
        cols = b.get("columns") or (pre["boards"].get(key) or {}).get("columns")
        if not cols:
            err(f"boards.{key} 不是预设，必须自带 columns"); continue
        keys = {c["key"] for c in cols}
        loose = [k for k in b if k in keys | {"hypothesis"} and not isinstance(b[k], dict)]
        if loose:
            warn(f"boards.{key} 把内容写在了 {', '.join(loose)} 字段：渲染时会转成 cards，建议直接写 cards.<列>")
        for ck, arr in (b.get("cards") or {}).items():
            if ck not in keys:
                err(f"boards.{key}.cards 中的列 {ck!r} 不在列定义中（可用：{', '.join(sorted(keys))}）")
            ids(f"boards.{key}.cards.{ck}", arr)
        # 回溯板：四个象限应各有内容
        if key == "retro":
            retro_cards = b.get("cards") or {}
            for col_key, col_name in [("well", "做得好"), ("improve", "可改进"),
                                      ("puzzle", "问题/困惑"), ("action", "行动项")]:
                if not retro_cards.get(col_key):
                    warn(f"boards.retro 的「{col_name}」列为空；回溯板四个象限应各至少 1 条")
        # 回溯板：行动项需要有负责人与完成时间
        if key == "retro":
            for i, card in enumerate((b.get("cards") or {}).get("action") or []):
                if not isinstance(card, dict): continue
                if not card.get("owner"):
                    warn(f"boards.retro 行动项（{card.get('text','')[:20] or card.get('id','')}）缺少 owner（负责人），行动项应明确谁来跟进")
                if not card.get("deadline"):
                    warn(f"boards.retro 行动项（{card.get('text','')[:20] or card.get('id','')}）缺少 deadline（完成时间），行动项应有明确截止日期")
    for key, t in (d.get("tables") or {}).items():
        cols = t.get("columns") or (pre["tables"].get(key) or {}).get("columns")
        if not cols:
            err(f"tables.{key} 不是预设，必须自带 columns"); continue
        keys = {c["key"] for c in cols}
        if not t.get("rows") and (t.get("questions") or t.get("items")):
            warn(f"tables.{key} 用了 {'questions' if t.get('questions') else 'items'} 字段：渲染时会自动转成 rows，建议直接写 rows")
        ids(f"tables.{key}.rows", t.get("rows") or [])
        for i, r in enumerate(t.get("rows") or []):
            extra = [k for k in r if k != "id" and k not in keys]
            if extra:
                warn(f"tables.{key}.rows[{i}] 有不在列定义中的字段（不会显示）：{', '.join(extra)}")
    for key, r in (d.get("radials") or {}).items():
        ids(f"radials.{key}.items", r.get("items") or [])
        if len(r.get("items") or []) > 8:
            warn(f"radials.{key} 超过 8 项，建议保持聚焦")
    check_delivery_tables(d, err, warn, gb, root=root)
    return E, W


def check_delivery_tables(d, err, warn, gb, root=None):
    """交付画布硬规则：入选须有原话/观察、通过须有真实证据、未知须写原因、本地不能冒充试点。
    另：入选/已确认须有确认日志；企业入口须引用 sources/ 原件；指标通过的 proof 须是已有文件；
    试点/生产通过须有授权原话。design-only 示例不跑这些证据门禁。"""
    tables = d.get("tables") if isinstance(d.get("tables"), dict) else {}
    meta = d.get("meta") if isinstance(d.get("meta"), dict) else {}
    design_only = meta.get("example") == "design-only"
    enterprise = meta.get("entry") == "enterprise"

    def rows(key):
        return _table_rows(tables, key)

    def enum_ok(val, allowed, path, nm, field):
        if val and val not in allowed:
            err(f"{path}（{nm}）{field} 只能是 {' / '.join(allowed)}，当前为 {val!r}")
            return False
        return True

    confs = rows("confirmations")
    for r in confs:
        nm = _row_label(r, "what", "kind")
        enum_ok(_txt(r.get("kind")), CONF_KINDS, "tables.confirmations", nm, "kind")

    def require_log(row, path, nm, verb, *keys):
        if design_only:
            return None
        cover = _find_cover(confs, row, *keys)
        if not cover:
            err(f"{path}（{nm}）标为{verb}但确认日志没有对应行：没有记录不能改成{verb}。技能不能替客户点头")
            return None
        if enterprise:
            excerpt = _txt(cover.get("note"))
            blob = " ".join(_txt(cover.get(k)) for k in ("source", "note", "what")) + " " + _txt(row.get("source"))
            hit = resolve_existing(root, blob)
            if not excerpt:
                err(f"{path}（{nm}）企业入口{verb}须在确认日志摘录原件片段（filename + excerpt）")
            elif not hit:
                err(f"{path}（{nm}）企业入口{verb}须引用 sources/ 下已有原件（文件名+摘录），当前出处对不上文件")
        return cover

    for r in rows("workflows"):
        nm = _row_label(r, "name")
        ev, disp, src = _txt(r.get("evidence")), _txt(r.get("disposition")), _txt(r.get("source"))
        enum_ok(ev, EV_CN, "tables.workflows", nm, "evidence")
        enum_ok(disp, {"候选", "入选", "暂缓", "排除"}, "tables.workflows", nm, "disposition")
        enum_ok(_txt(r.get("freq")), {"每日", "每周", "每月", "偶发", "未知"}, "tables.workflows", nm, "freq")
        enum_ok(_txt(r.get("cost")), {"高", "中", "低", "未知"}, "tables.workflows", nm, "cost")
        enum_ok(_txt(r.get("stopCost")), {"高", "中", "低", "未知"}, "tables.workflows", nm, "stopCost")
        if disp == "入选":
            if ev not in EV_FIRSTHAND:
                err(f"tables.workflows（{nm}）disposition=入选 但证据是{ev or '空'}：入选须有原话或观察，不能只靠假设/推断")
            elif not src:
                err(f"tables.workflows（{nm}）入选但 source 为空：须写出来源（访谈/观察记录）")
            elif gb == "ai":
                err(f"tables.workflows（{nm}）入选标了{ev}，但 generatedBy=ai：AI 不能编造原话/观察来入选。改成候选，或把 generatedBy 改为 mixed/human 并补上真实来源")
            require_log(r, "tables.workflows", nm, "入选", "name")
        elif ev in EV_FIRSTHAND and gb == "ai":
            warn(f"tables.workflows（{nm}）标为{ev}，但 generatedBy=ai：AI 不能编造原话/观察，请改为推断/假设，或把 generatedBy 改为 mixed/human")

    for r in rows("evalMetrics"):
        nm = _row_label(r, "metric")
        st, proof = _txt(r.get("status")), _txt(r.get("proof"))
        enum_ok(st, {"未跑", "进行中", "通过", "警告", "失败"}, "tables.evalMetrics", nm, "status")
        if st == "通过" and not design_only:
            if not proof:
                err(f"tables.evalMetrics（{nm}）status=通过 但 proof 为空：无证据不得写通过")
            elif DEMO_PROOF_RE.search(proof):
                err(f"tables.evalMetrics（{nm}）status=通过 但证据是示例/模拟：示例数据不得写通过，改为警告或未跑")
            elif not resolve_existing(root, proof):
                if not _path_tokens(proof):
                    err(f"tables.evalMetrics（{nm}）status=通过 但 proof 不是文件路径：通过的证据须是仓库内已有文件")
                else:
                    err(f"tables.evalMetrics（{nm}）status=通过 但 proof 指向的文件不存在：须是 project.json 旁已有路径")
        elif st in ("警告", "失败") and not proof:
            warn(f"tables.evalMetrics（{nm}）status={st} 但 proof 为空：人工接受警告/失败时须在证据列写理由")

    for r in rows("environment"):
        nm = _row_label(r, "finding", "area")
        st = _txt(r.get("status"))
        acc, cls, nA = _txt(r.get("access")), _txt(r.get("class")), _txt(r.get("nAReason"))
        finding, gap = _txt(r.get("finding")), _txt(r.get("gap"))
        enum_ok(st, {"已确认", "未知", "不适用", "阻塞"}, "tables.environment", nm, "status")
        enum_ok(acc, {"允许", "拒绝", "未知", "不适用"}, "tables.environment", nm, "access")
        enum_ok(cls, {"公开", "内部", "敏感"}, "tables.environment", nm, "class")
        if st == "不适用" and not nA:
            err(f"tables.environment（{nm}）status=不适用 但未写 nAReason：不适用须写原因")
        elif st == "未知" and not (finding or gap or nA):
            err(f"tables.environment（{nm}）status={st} 但未写发现或原因：未知/不适用须写原因，禁止空着过关")
        if acc == "不适用" and not nA:
            err(f"tables.environment（{nm}）access=不适用 须写 nAReason")
        if acc == "拒绝" and st == "未知":
            err(f"tables.environment（{nm}）access=拒绝 不是未知，请改为阻塞或已确认，不要改写成未知")
        if st == "已确认":
            require_log(r, "tables.environment", nm, "已确认", "finding", "area")

    slice_has_rollback = any(_txt(s.get("rollback")) for s in rows("slice"))

    for r in rows("pilot"):
        nm = _row_label(r, "summary", "category")
        scope, st, proof = _txt(r.get("scope")), _txt(r.get("status")), _txt(r.get("proof"))
        enum_ok(scope, {"本地", "沙箱", "试点", "生产"}, "tables.pilot", nm, "scope")
        enum_ok(st, {"未知", "待处理", "进行中", "通过", "失败", "阻塞", "不适用"}, "tables.pilot", nm, "status")
        if scope in ("试点", "生产") and st == "通过" and not design_only:
            if not proof:
                err(f"tables.pilot（{nm}）scope={scope} 且 status=通过 但 proof 为空：试点/生产通过须有授权与现场证据")
            elif LOCAL_PROOF_RE.search(proof) or DEMO_PROOF_RE.search(proof):
                err(f"tables.pilot（{nm}）scope={scope} 标为通过，但证据是本地/示例：本地测试不能冒充试点或生产")
            else:
                blob = proof + " " + _txt(r.get("summary"))
                for c in confs:
                    kind = _txt(c.get("kind"))
                    what = _txt(c.get("what"))
                    if _valid_conf(c) and (kind == "试点" or "试点" in what or "生产" in what or _covers(c, r, "summary")):
                        blob += " " + " ".join(_txt(c.get(k)) for k in ("what", "note", "source"))
                if not (AUTH_RE.search(blob) and SITE_RE.search(blob) and WRITE_RE.search(blob)):
                    err(f"tables.pilot（{nm}）scope={scope} 标为通过，但缺少授权原话（哪家店或哪个账号、可否写入）")
                if slice_has_rollback and "回滚" not in (proof + _txt(r.get("summary"))):
                    err(f"tables.pilot（{nm}）切片写了回滚，试点/生产通过行也须写回滚")

    for r in rows("handover"):
        nm = _row_label(r, "summary", "category")
        st, proof = _txt(r.get("status")), _txt(r.get("proof"))
        enum_ok(st, {"待处理", "通过", "失败", "阻塞"}, "tables.handover", nm, "status")
        if st == "通过" and (not proof or DEMO_PROOF_RE.search(proof)):
            err(f"tables.handover（{nm}）status=通过 但证据为空或示例：不编造签字/培训完成，缺证据保持待处理")

    for r in rows("slice"):
        nm = _row_label(r, "detail", "kind")
        st = _txt(r.get("status"))
        enum_ok(st, {"候选", "已跑通", "失败", "待确认"}, "tables.slice", nm, "status")
        if st == "已跑通" and not _txt(r.get("detail")):
            warn(f"tables.slice（{nm}）status=已跑通 但内容为空：须写清从输入到结果的最小链路")

    for r in rows("outcome"):
        nm = _row_label(r, "statement", "kind")
        kind, st = _txt(r.get("kind")), _txt(r.get("status"))
        enum_ok(kind, {"结果", "范围", "非目标", "责任人", "停止条件", "基线"}, "tables.outcome", nm, "kind")
        enum_ok(st, {"待确认", "已确认", "阻塞"}, "tables.outcome", nm, "status")
        if st == "已确认":
            require_log(r, "tables.outcome", nm, "已确认", "statement", "kind")


def check_desk(dr, err, warn, domain_terms=()):
    """deskResearch：研究问题 → 来源 → 综合 → 空白 → 报告。"""
    def ids(path, arr):
        if not isinstance(arr, list):
            err(f"{path} 应为数组"); return []
        seen = set()
        for i, x in enumerate(arr):
            if not isinstance(x, dict):
                err(f"{path}[{i}] 应为对象（含 id 与 text）"); continue
            if not x.get("id"):
                err(f"{path}[{i}] 缺少 id")
            elif x["id"] in seen:
                err(f"{path} 中 id 重复：{x['id']}")
            seen.add(x.get("id"))
        return [x for x in arr if isinstance(x, dict)]
    nonempty = lambda o: isinstance(o, dict) and any(o.get(k) for k in o)

    q = dr.get("query") or {}
    subs = ids("deskResearch.query.subQuestions", q.get("subQuestions") or [])
    sub_ids = {s.get("id") for s in subs}
    for k in ids("deskResearch.query.keywords", q.get("keywords") or []):
        if k.get("subId") and k["subId"] not in sub_ids:
            err(f"deskResearch.query.keywords（{k.get('id')}）的 subId 不存在：{k['subId']}")
    if subs and not q.get("question"):
        warn("deskResearch.query 有子问题但 question 为空")
    if q.get("question") and not 3 <= len(subs) <= 7:
        warn(f"deskResearch.query 有 {len(subs)} 个子问题，建议 4–6 个且互不重叠")
    for s in subs:
        if s.get("angle") != "competitor" and sol_check(s.get("text", ""), domain_terms):
            warn(f"研究子问题含方案词（{sol_check(s['text'], domain_terms)}），可能预设了答案：{s.get('text')}")

    srcs = ids("deskResearch.sources", dr.get("sources") or [])
    src_ids = {s.get("id") for s in srcs}
    for s in srcs:
        nm = s.get("title") or s.get("id")
        for k in ("credibility", "relevance"):
            v = s.get(k, 3)
            if not isinstance(v, (int, float)) or not 1 <= v <= 5:
                err(f"deskResearch.sources（{nm}）的 {k} 应为 1–5 的数字")
        if s.get("status") not in (None, "inbox", "keep", "maybe", "drop"):
            err(f"deskResearch.sources（{nm}）status 只能是 inbox/keep/maybe/drop")
        if s.get("type") not in (None, "report", "gov", "academic", "news", "company", "ugc"):
            err(f"deskResearch.sources（{nm}）type 只能是 report/gov/academic/news/company/ugc")
        if not s.get("title"):
            warn(f"deskResearch.sources（{s.get('id')}）缺少 title")
        if s.get("url") and not re.match(r"^https?://", s["url"]):
            warn(f"deskResearch.sources（{nm}）url 不是 http(s) 链接：{s['url']}")
        if not s.get("url") and s.get("status") == "keep":
            warn(f"deskResearch.sources（{nm}）已采纳但没有 url：无法追溯原始出处")
    if srcs and all((s.get("credibility") or 3) <= 2 for s in srcs):
        warn("deskResearch.sources 全部可信度 ≤ 2：结论缺乏可靠依据，请补充官方统计 / 行业报告 / 论文")

    sy = dr.get("synthesis") or {}
    for k in ("consensus", "divergence", "uncertain"):
        for x in ids(f"deskResearch.synthesis.{k}", sy.get(k) or []):
            bad = [i for i in x.get("sources") or [] if i not in src_ids]
            if bad:
                err(f"deskResearch.synthesis.{k}（{x.get('text', '')[:20]}）引用了不存在的来源：{', '.join(bad)}")
            if k == "consensus" and len(set(x.get("sources") or [])) < 2:
                warn(f"综合矩阵「共识」只有 {len(set(x.get('sources') or []))} 个来源，至少需要 2 个独立来源：{x.get('text', '')[:30]}")
            if x.get("evidence") in ("quote", "observed"):
                warn(f"deskResearch.synthesis.{k} 混入了一手研究证据（{x['evidence']}）：访谈原话 / 观察请放到移情图或洞察聚类")
    if srcs and not nonempty(sy):
        warn("deskResearch.sources 已有来源但 synthesis 为空：请用综合矩阵整理共识 / 分歧 / 不确定")

    gp = dr.get("gaps") or {}
    for k in ("known", "unknown", "toVerify", "actions"):
        arr = ids(f"deskResearch.gaps.{k}", gp.get(k) or [])
        for x in arr:
            bad = [i for i in x.get("sources") or [] if i not in src_ids]
            if bad:
                err(f"deskResearch.gaps.{k}（{x.get('text', '')[:20]}）引用了不存在的来源：{', '.join(bad)}")
            if k == "unknown" and x.get("priority") not in (None, "H", "M", "L"):
                err(f"deskResearch.gaps.unknown（{x.get('text', '')[:20]}）priority 只能是 H/M/L")
            if k == "actions" and x.get("type") not in (None, "desk", "primary"):
                err(f"deskResearch.gaps.actions（{x.get('text', '')[:20]}）type 只能是 desk/primary")

    rp = dr.get("report") or {}
    for k in ("findings", "implications", "actions"):
        for x in ids(f"deskResearch.report.{k}", rp.get(k) or []):
            bad = [i for i in x.get("sources") or [] if i not in src_ids]
            if bad:
                err(f"deskResearch.report.{k}（{x.get('text', '')[:20]}）引用了不存在的来源：{', '.join(bad)}")
            if k == "findings" and not x.get("sources"):
                warn(f"研究报告的发现没有关联来源：{x.get('text', '')[:30]}")
    if nonempty(rp) and not any(gp.get(k) for k in ("known", "unknown", "toVerify")):
        warn("deskResearch.report 已填写但 gaps 为空：报告前请先用「研究空白」说明已知 / 未知 / 需验证")


def check_research_plan(rp, err, warn):
    """researchPlan：假设 → 招募 → 访谈脚本 → 分析 → 追踪。"""
    RISK_SET = {"H", "M", "L"}
    MODE_SET = {"remote", "inperson", "diary", "usability"}
    CRIT_TYPE_SET = {"include", "prefer", "exclude"}
    QTYPE_SET = {"open", "probe", "scenario", "close"}

    def items(path, arr):
        """提取数组中的 dict 元素，同时检查 id 存在性。"""
        if not isinstance(arr, list):
            err(f"{path} 应为数组"); return []
        seen = set()
        result = []
        for i, x in enumerate(arr):
            if not isinstance(x, dict):
                continue
            if not x.get("id"):
                err(f"{path}[{i}] 缺少 id")
            elif x["id"] in seen:
                err(f"{path} 中 id 重复：{x['id']}")
            seen.add(x.get("id"))
            result.append(x)
        return result

    # ① 假设清单
    hyps = items("researchPlan.hypotheses", rp.get("hypotheses") or [])
    if not hyps:
        warn("researchPlan.hypotheses 为空：至少需要 1 条研究假设")
    for h in hyps:
        if h.get("risk") and h.get("risk") not in RISK_SET:
            err(f"researchPlan.hypotheses（{h.get('id')}）risk 只能是 H/M/L")
        if not h.get("text"):
            warn(f"researchPlan.hypotheses（{h.get('id')}）text 为空")
    if hyps and not any(h.get("selected") for h in hyps):
        warn("researchPlan.hypotheses 没有任何假设被 selected：研究计划应标记本轮验证的假设")

    # ② 招募方案
    rec = rp.get("recruit") or {}
    n = rec.get("n")
    if n is not None and not (isinstance(n, int) and n > 0):
        err(f"researchPlan.recruit.n 应为正整数，当前为 {n!r}")
    mode = rec.get("mode")
    if mode is not None and mode not in MODE_SET:
        err(f"researchPlan.recruit.mode 只能是 remote/inperson/diary/usability，当前为 {mode!r}")
    criteria = items("researchPlan.recruit.criteria", rec.get("criteria") or [])
    for c in criteria:
        if c.get("type") and c.get("type") not in CRIT_TYPE_SET:
            err(f"researchPlan.recruit.criteria（{c.get('id')}）type 只能是 include/prefer/exclude")
    if criteria:
        crit_types = {c.get("type") for c in criteria}
        if "include" not in crit_types:
            warn("researchPlan.recruit.criteria 缺少 include 条件：招募标准应明确要招什么样的用户")
        if "exclude" not in crit_types:
            warn("researchPlan.recruit.criteria 缺少 exclude 条件：招募标准应明确排除哪类用户")

    # ③ 访谈脚本
    script = rp.get("script") or {}
    for sec in ("warmup", "main", "wrap"):
        for q in items(f"researchPlan.script.{sec}", script.get(sec) or []):
            if q.get("type") and q.get("type") not in QTYPE_SET:
                err(f"researchPlan.script.{sec}（{q.get('id')}）type 只能是 open/probe/scenario/close")
            if q.get("type") == "close":
                warn(f"researchPlan.script.{sec}（{q.get('id')}）是封闭式提问（close），定性访谈应优先用开放式问题")
    if not (script.get("main") or []):
        warn("researchPlan.script.main 为空：核心问题尚未填写")
    if len(script.get("main") or []) < 3:
        warn(f"researchPlan.script.main 只有 {len(script.get('main') or [])} 条，建议至少 3 条核心问题")

    # ④ 分析框架
    analysis = rp.get("analysis") or {}
    FW_SET = {"affinity", "metrics", "insights"}
    if analysis.get("fw") and analysis["fw"] not in FW_SET:
        err(f"researchPlan.analysis.fw 只能是 affinity/metrics/insights，当前为 {analysis['fw']!r}")
    if not analysis.get("fw"):
        warn("researchPlan.analysis.fw 为空：研究计划应明确分析框架（affinity 亲和图 / metrics 量化指标 / insights 洞察提炼）")


def selftest():
    """交付证据规则的最小用例（不读示例文件）。"""
    fails = []

    def run(d, root=None):
        return check(d, root=root)

    def expect(d, needle, kind="err", root=None):
        E, W = run(d, root=root)
        pool = E if kind == "err" else W
        if not any(needle in x for x in pool):
            fails.append("missing %s %r in %s" % (kind, needle, pool[:8]))

    def expect_clean_err(d, *needles, root=None):
        E, _ = run(d, root=root)
        for n in needles:
            if any(n in x for x in E):
                fails.append("unexpected err %r in %s" % (n, E[:8]))

    base = {"meta": {"project": "t", "generatedBy": "ai", "phase": "empathize"}}
    expect({"meta": {"project": "t", "generatedBy": "ai", "entry": "foo"}}, "meta.entry")
    expect({"meta": {"project": "t", "generatedBy": "ai", "deliveryStage": "foo"}}, "meta.deliveryStage")
    expect_clean_err(
        {"meta": {"project": "t", "generatedBy": "ai", "entry": "oneshot", "deliveryStage": "discovery"}},
        "meta.entry",
        "meta.deliveryStage",
    )

    def with_table(key, rows, **meta):
        d = {"meta": dict(base["meta"], **meta), "tables": {key: {"rows": rows}}}
        return d

    expect(with_table("workflows", [{"id": "w1", "name": "加班点外卖", "disposition": "入选", "evidence": "假设", "source": "画像"}]), "入选须有原话或观察")
    expect(with_table("workflows", [{"id": "w1", "name": "加班点外卖", "disposition": "入选", "evidence": "原话", "source": "画像金句"}]), "generatedBy=ai")
    expect(with_table("evalMetrics", [{"id": "e1", "metric": "取餐时长", "status": "通过", "proof": ""}]), "无证据不得写通过")
    expect(with_table("evalMetrics", [{"id": "e1", "metric": "转化率", "status": "通过", "proof": "示例 A/B（示例数据）"}]), "示例数据不得写通过")
    expect(with_table("environment", [{"id": "en1", "area": "系统", "status": "未知"}]), "未写发现或原因")
    expect(with_table("environment", [{"id": "en1", "area": "系统", "status": "不适用"}]), "nAReason")
    expect(with_table("environment", [{"id": "en1", "area": "系统", "status": "未知", "access": "拒绝", "finding": "无权限"}]), "不是未知")
    expect_clean_err(with_table("environment", [{"id": "en1", "area": "系统", "status": "阻塞", "access": "拒绝", "finding": "无权限", "gap": "缺账号"}]), "不是未知")
    expect(with_table("pilot", [{"id": "p1", "category": "业务", "scope": "试点", "status": "通过", "proof": "纸板柜机角色扮演（本地）"}]), "本地测试不能冒充")
    expect(with_table("handover", [{"id": "h1", "category": "验收", "status": "通过", "proof": ""}]), "缺证据保持待处理")

    shell = {"meta": {"project": "t", "generatedBy": "ai", "phase": "prototype"},
             "tables": {"environment": {"columns": [{"key": "area"}], "rows": []}}}
    expect(shell, "tables.environment 为空", kind="warn")

    mixed = with_table("workflows", [{"id": "w1", "name": "加班点外卖", "disposition": "入选", "evidence": "原话", "source": "访谈 T3"}], generatedBy="mixed")
    expect(mixed, "确认日志")
    expect_clean_err(mixed, "入选须有原话", "generatedBy=ai")
    cand = with_table("workflows", [{"id": "w1", "name": "加班点外卖", "disposition": "候选", "evidence": "推断", "source": "竞品"}])
    expect_clean_err(cand, "入选", "确认日志", "原件")

    def with_conf(key, rows, confs, **meta):
        d = with_table(key, rows, **meta)
        d["tables"]["confirmations"] = {"rows": confs}
        return d

    conf_wf = [{"id": "c1", "kind": "工作流", "what": "确认加班点外卖入选", "who": "张三", "when": "2026-11-01", "source": "访谈 T3", "note": "每天加班后点外卖"}]
    mixed_ok = with_conf("workflows", [{"id": "w1", "name": "加班点外卖", "disposition": "入选", "evidence": "原话", "source": "访谈 T3"}], conf_wf, generatedBy="mixed", entry="oneshot")
    expect_clean_err(mixed_ok, "入选须有原话", "generatedBy=ai", "确认日志", "原件")

    expect(with_table("outcome", [{"id": "oc1", "kind": "范围", "statement": "V1 只做地铁站柜", "status": "已确认"}]), "确认日志")
    design_only = with_table("outcome", [{"id": "oc1", "kind": "范围", "statement": "V1 只做地铁站柜", "status": "已确认"}], example="design-only")
    expect_clean_err(design_only, "确认日志")

    expect(with_table("evalMetrics", [{"id": "e1", "metric": "取餐时长", "status": "通过", "proof": "现场跑了 20 人"}]), "已有文件")
    expect(with_table("pilot", [{"id": "p1", "category": "授权", "scope": "试点", "status": "通过", "proof": "现场日志已归档"}]), "授权原话")

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "sources").mkdir()
        (root / "sources" / "纪要.md").write_text("张三确认加班点外卖入选", "utf-8")
        (root / "docs").mkdir()
        (root / "docs" / "eval-ab.md").write_text("n=20 取餐 < 1 分钟", "utf-8")
        ent_no_file = with_conf(
            "workflows",
            [{"id": "w1", "name": "加班点外卖", "disposition": "入选", "evidence": "原话", "source": "访谈 T3"}],
            [{"id": "c1", "kind": "工作流", "what": "确认加班点外卖入选", "who": "张三", "when": "2026-11-01", "source": "sources/没有这份.md", "note": "每天加班后点外卖"}],
            generatedBy="mixed", entry="enterprise",
        )
        expect(ent_no_file, "原件", root=root)
        ent_ok = with_conf(
            "workflows",
            [{"id": "w1", "name": "加班点外卖", "disposition": "入选", "evidence": "原话", "source": "sources/纪要.md"}],
            [{"id": "c1", "kind": "工作流", "what": "确认加班点外卖入选", "who": "张三", "when": "2026-11-01", "source": "sources/纪要.md", "note": "每天加班后点外卖"}],
            generatedBy="mixed", entry="enterprise",
        )
        expect_clean_err(ent_ok, "确认日志", "原件", "generatedBy=ai", root=root)
        oneshot_no_src = with_conf(
            "workflows",
            [{"id": "w1", "name": "加班点外卖", "disposition": "入选", "evidence": "原话", "source": "访谈 T3"}],
            conf_wf, generatedBy="mixed", entry="oneshot",
        )
        expect_clean_err(oneshot_no_src, "原件", "确认日志", root=root)
        metric_ok = with_table("evalMetrics", [{"id": "e1", "metric": "取餐时长", "status": "通过", "proof": "docs/eval-ab.md"}])
        expect_clean_err(metric_ok, "不得写通过", "示例", "已有文件", root=root)
        missing_proof = with_table("evalMetrics", [{"id": "e1", "metric": "取餐时长", "status": "通过", "proof": "docs/missing.md"}])
        expect(missing_proof, "文件不存在", root=root)
        auth_ok = with_table("pilot", [{"id": "p1", "category": "授权", "summary": "朝阳路店试点", "scope": "试点", "status": "通过", "proof": "授权：朝阳路店用账号 ops-pilot，允许写入订单状态。回滚：停接单。"}])
        expect_clean_err(auth_ok, "授权原话", "本地测试不能冒充", root=root)
        slice_rb = {
            "meta": dict(base["meta"]),
            "tables": {
                "slice": {"rows": [{"id": "s1", "kind": "风险", "detail": "满柜", "rollback": "停接单"}]},
                "pilot": {"rows": [{"id": "p1", "category": "授权", "summary": "朝阳路店试点", "scope": "试点", "status": "通过", "proof": "授权：朝阳路店用账号 ops-pilot，允许写入订单状态。"}]},
            },
        }
        expect(slice_rb, "回滚", root=root)

    for p in registry_problems():
        fails.append("registry: " + p)

    empty = {"meta": {"project": "t", "generatedBy": "ai"}}
    block, wlist = handoff_gaps(empty)
    if "用户画像 personas" not in block:
        fails.append("handoff empty should block personas, got %s" % block)
    if any("workflows" in x for x in block):
        fails.append("empty delivery must not block handoff: %s" % block)
    if not any("tables.workflows" in x for x in wlist):
        fails.append("empty delivery should warn workflows, got %s" % wlist[:8])
    if "移情图 empathyMap" not in wlist:
        fails.append("empty empathy should warn, got %s" % wlist[:8])

    filled_design = {
        "meta": {"project": "t", "generatedBy": "ai", "phase": "reflect"},
        "personas": [{"id": "p1", "name": "小林"}],
        "empathyMap": {"says": [{"id": "s1", "text": "累"}]},
        "define": {"jtbd": {"job": "吃饭"}, "pov": {"user": "小林", "need": "热饭", "insight": "晚归"}, "hmw": ["如何…"]},
        "ideate": {"matrix": {"items": [{"id": "i1", "text": "柜", "selected": True}]}, "scamper": {"S": ["改"]}},
        "prototype": {"box": {"name": "柜", "slogan": "热"}, "plan": {"fidelity": 0, "learn": "学"}},
        "boards": {"brainstorm": {"cards": {"x": [{"id": "c1", "text": "a"}]}}},
        "tables": {
            "environment": {"rows": [{"id": "e1", "area": "系统", "status": "未知", "finding": "未接过"}]},
            "slice": {"rows": [{"id": "s1", "kind": "选定机制", "detail": "规则"}]},
            "testplan": {"rows": [{"id": "t1", "scene": "取餐"}]},
            "evalMetrics": {"rows": [{"id": "m1", "metric": "时长", "status": "未跑"}]},
        },
    }
    E, W = run(filled_design)
    if any("tables.environment 为空" in x for x in W):
        fails.append("filled environment still warned empty: %s" % W)
    b2, w2 = handoff_gaps(filled_design)
    if b2:
        fails.append("filled design should not block, got %s" % b2)
    if not any("tables.pilot" in x for x in w2):
        fails.append("missing pilot should still warn, got %s" % w2)

    seed_path = pathlib.Path(__file__).resolve().parent.parent / "examples" / "oneshot-seed.json"
    if seed_path.exists():
        seed = json.loads(seed_path.read_text("utf-8"))
        E, _W = run(seed, root=seed_path.parent)
        if E:
            fails.append("oneshot-seed should have 0 errors, got %s" % E[:8])
        if (seed.get("meta") or {}).get("entry") != "oneshot":
            fails.append("oneshot-seed meta.entry should be oneshot")
        if (seed.get("meta") or {}).get("generatedBy") != "ai":
            fails.append("oneshot-seed generatedBy should be ai")
        wf = ((seed.get("tables") or {}).get("workflows") or {}).get("rows") or []
        if not wf or any(r.get("disposition") == "入选" for r in wf):
            fails.append("oneshot-seed workflows must stay 候选")
        oc = ((seed.get("tables") or {}).get("outcome") or {}).get("rows") or []
        if any(r.get("status") == "已确认" for r in oc):
            fails.append("oneshot-seed outcome must stay 待确认")
        em = ((seed.get("tables") or {}).get("evalMetrics") or {}).get("rows") or []
        if not em or any(r.get("status") == "通过" for r in em):
            fails.append("oneshot-seed metrics must stay 未跑")
        pi = ((seed.get("tables") or {}).get("pilot") or {}).get("rows") or []
        if any(r.get("status") == "通过" for r in pi):
            fails.append("oneshot-seed pilot must not 通过")
        sl = ((seed.get("tables") or {}).get("slice") or {}).get("rows") or []
        if not any(r.get("kind") == "选定机制" for r in sl) or not any(r.get("kind") == "切片步骤" for r in sl):
            fails.append("oneshot-seed slice must close 选定机制 + 切片步骤")
        if seed.get("handoff"):
            fails.append("oneshot-seed must not auto-handoff")
        fake = json.loads(json.dumps(seed))
        fake["tables"]["workflows"]["rows"][0]["disposition"] = "入选"
        fake["tables"]["workflows"]["rows"][0]["evidence"] = "原话"
        expect(fake, "generatedBy=ai", root=seed_path.parent)
        fake2 = json.loads(json.dumps(seed))
        fake2["tables"]["evalMetrics"]["rows"][0]["status"] = "通过"
        fake2["tables"]["evalMetrics"]["rows"][0]["proof"] = "示例 A/B（示例数据）"
        expect(fake2, "示例数据不得写通过", root=seed_path.parent)

    skill = (pathlib.Path(__file__).resolve().parent.parent / "SKILL.md").read_text("utf-8")
    for needle in ("一次填 12", "不要自动跑", "先做出来再改", "中途切换", "建本体", "ontology.md", "不必另装"):
        if needle not in skill:
            fails.append("SKILL.md missing %r" % needle)
    ont_ref = pathlib.Path(__file__).resolve().parent.parent / "references" / "ontology.md"
    if not ont_ref.exists():
        fails.append("missing references/ontology.md")
    else:
        otxt = ont_ref.read_text("utf-8")
        for needle in ("ontology-business-map", "docs/ontology", "不得铺满", "糊需求", "vendor/ontology-business-map", "不必另装"):
            if needle not in otxt:
                fails.append("references/ontology.md missing %r" % needle)
    obm = pathlib.Path(__file__).resolve().parent.parent / "vendor" / "ontology-business-map"
    for rel in ("SKILL.md", "scripts/obm.py", "schema/closed-fields.json", "prompts/00-画像.md"):
        if not (obm / rel).is_file():
            fails.append("missing bundled ontology pack %s" % rel)

    expect({"meta": {"project": "t", "generatedBy": "ai", "ontology": {"status": "full"}}}, "meta.ontology.status")
    expect_clean_err({"meta": {"project": "t", "generatedBy": "ai", "ontology": {"status": "skipped"}}}, "meta.ontology")
    if seed_path.exists():
        if ((seed.get("meta") or {}).get("ontology") or {}).get("status") == "generated":
            fails.append("oneshot-seed must not auto-run ontology")

    if fails:
        print("selftest 失败：")
        for f in fails:
            print(" -", f)
        sys.exit(1)
    print("✓ validate delivery selftest")


def main(a):
    if a == ["--selftest"]:
        selftest(); return
    if len(a) != 1:
        sys.exit(__doc__)
    src = pathlib.Path(a[0])
    try:
        d = json.loads(src.read_text("utf-8"))
    except json.JSONDecodeError as e:
        print(f"❌ JSON 格式错误：第 {e.lineno} 行第 {e.colno} 列：{e.msg}"); sys.exit(1)
    E, W = check(d, root=src.parent)
    for x in E: print("❌", x)
    for x in W: print("⚠️ ", x)
    print(f"检查完成：{len(E)} 个错误，{len(W)} 个提醒" if E or W else "✓ 检查通过")
    sys.exit(1 if E else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
