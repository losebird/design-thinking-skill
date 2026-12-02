#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把整条方法编译成开工包输入：故事板、角色、逐屏、空态/失败、对象状态机。

入口（企业 / 糊需求）只影响证据标签。章节结构相同。
画布已有则用画布；空则从切片 / 画像生成并标「假设」。
"""
from __future__ import annotations

import json
import re


def _txt(o):
    if o is None:
        return ""
    if isinstance(o, str):
        return o.strip()
    if isinstance(o, (int, float)):
        return str(o)
    if isinstance(o, dict):
        return str(o.get("text") or o.get("name") or o.get("title") or o.get("action") or "").strip()
    return str(o).strip()


def _has(o):
    if o is None or o is False:
        return False
    if isinstance(o, list):
        return len(o) > 0
    if isinstance(o, dict):
        return any(k != "id" and _has(v) for k, v in o.items())
    if isinstance(o, (int, float)):
        return o != 0
    return str(o).strip() != ""


def _table_rows(tables, key):
    t = (tables or {}).get(key)
    if isinstance(t, dict):
        return [r for r in (t.get("rows") or []) if isinstance(r, dict)]
    if isinstance(t, list):
        return [r for r in t if isinstance(r, dict)]
    return []


def _slice_rows(x, kind=None):
    rows = [r for r in _table_rows(x.get("tables"), "slice") if _has(r.get("detail")) or _has(r.get("rollback"))]
    if kind:
        return [r for r in rows if _txt(r.get("kind")) == kind]
    return rows


def split_steps(detail):
    return [p.strip(" 。；") for p in re.split(r"\s*→\s*", _txt(detail)) if p.strip(" 。；")]


def _assumed(x):
    return x.get("entry") == "oneshot" or x.get("generated") == "ai"


def fill_when_where(x):
    """盒子 when/where 空时，从画像 snapshot / 挑战回退。"""
    box = dict(x.get("box") or {})
    assumed = False
    personas = x.get("personas") or []
    snap = ""
    if personas and isinstance(personas[0], dict):
        snap = _txt(personas[0].get("snapshot"))
    if not _txt(box.get("when")):
        box["when"] = (snap.split("·")[-1].strip() if snap else "") or "使用主路径的当场"
        assumed = True
    if not _txt(box.get("where")):
        part = snap.split("·")[1].strip() if snap and "·" in snap else ""
        box["where"] = part or _txt(x.get("challenge"))[:24] or "现场"
        assumed = True
    return box, assumed


def roles_from(x):
    roles = []
    for i, p in enumerate(x.get("personas") or []):
        if not isinstance(p, dict):
            continue
        name = _txt(p.get("name")) or ("角色 %d" % (i + 1))
        job = ""
        jobs = p.get("jobs")
        if isinstance(jobs, dict):
            job = _txt(jobs.get("functional"))
        elif isinstance(jobs, str):
            job = jobs.strip()
        can = job or "走主路径"
        roles.append({
            "id": _txt(p.get("id")) or ("p%d" % (i + 1)),
            "name": name,
            "can": can,
            "snapshot": _txt(p.get("snapshot")),
        })
    if not roles:
        roles.append({
            "id": "p1",
            "name": _txt((x.get("pov") or {}).get("user")) or "主用户",
            "can": "走主路径",
            "snapshot": "",
            "assumed": True,
        })
    steps = []
    for r in _slice_rows(x, "切片步骤"):
        steps.extend(split_steps(r.get("detail")))
    blob = " ".join(steps)
    if len(roles) >= 2 and re.search(r"确认|收到|点收", blob):
        roles[0]["can"] = roles[0]["can"] or "写入主路径对象"
        roles[1]["can"] = "确认 / 点收到（页面上操作，Agent 不代点）"
    return roles


def frames_from(x):
    sb = x.get("storyboard") or {}
    raw = sb.get("frames") or []
    out = []
    assumed = False
    if raw:
        for i, f in enumerate(raw):
            if not isinstance(f, dict):
                continue
            out.append({
                "id": _txt(f.get("id")) or ("f%d" % (i + 1)),
                "title": _txt(f.get("title")) or ("第 %d 格" % (i + 1)),
                "action": _txt(f.get("action")) or "【待补】",
                "emotion": f.get("emotion", 0),
                "thought": _txt(f.get("thought")),
                "fail": (isinstance(f.get("emotion"), (int, float)) and f.get("emotion") <= -2)
                        or ("失败" in _txt(f.get("title")) or "故障" in _txt(f.get("title"))),
                "src": "storyboard",
            })
        return out, False
    steps = []
    rollback = ""
    for r in _slice_rows(x, "切片步骤"):
        steps.extend(split_steps(r.get("detail")))
        rollback = rollback or _txt(r.get("rollback"))
    if not steps:
        return [], True
    assumed = True
    emotions = [-1, 0, 1, 1, -2, 0]
    for i, s in enumerate(steps[:6]):
        title = re.split(r"[，。；]", s)[0][:12]
        out.append({
            "id": "f%d" % (i + 1),
            "title": title,
            "action": s,
            "emotion": emotions[i] if i < len(emotions) else 0,
            "thought": "",
            "fail": False,
            "src": "假设 · 由切片步骤生成",
        })
    fail_txt = rollback or next((s for s in steps if re.search(r"失败|未点|驳回|未交", s)), "")
    if fail_txt and not any(f["fail"] for f in out):
        out.append({
            "id": "ffail",
            "title": "失败兜底",
            "action": fail_txt,
            "emotion": -2,
            "thought": "不能假装做完",
            "fail": True,
            "src": "假设 · 由切片失败/回滚生成",
        })
    if out:
        out[0]["emotion"] = min(int(out[0].get("emotion") or 0), 0)
    return out, assumed


def states_from(x, domain):
    """对象状态机：从切片用词收，不发明行业状态。"""
    blob = _slice_text(x)
    label = domain.get("label") or "主路径对象"
    states = ["草稿"]
    if re.search(r"确认|入账|点收|收到", blob):
        states.append("已确认")
    if re.search(r"驳回", blob):
        states.append("已驳回")
    if re.search(r"未交|未点", blob):
        states.append("未交")
    if "已确认" not in states and re.search(r"完成|入柜|取走|过件", blob):
        states.append("已完成")
    if "已确认" not in states and "已完成" not in states:
        states.append("已提交")
    seen = []
    for s in states:
        if s not in seen:
            seen.append(s)
    trans = []
    trans.append("写入 / 生成 → %s" % seen[0])
    if "已确认" in seen:
        trans.append("人在页面点确认或点收到 → 已确认（Agent 不代点）")
    if "已驳回" in seen:
        trans.append("人驳回 → 已驳回")
    if "未交" in seen:
        trans.append("未点收到或未完成定义 → 未交")
    if "已完成" in seen:
        trans.append("主路径走完 → 已完成")
    if "已提交" in seen:
        trans.append("提交主路径对象 → 已提交")
    rb = ""
    for r in _slice_rows(x, "切片步骤"):
        rb = rb or _txt(r.get("rollback"))
    if rb:
        trans.append("失败回滚：%s" % rb)
    return {
        "object": label,
        "field": "status",
        "states": seen,
        "transitions": trans,
        "src": domain.get("src") or "tables.slice",
    }


def _slice_text(x):
    parts = []
    for r in _slice_rows(x, "切片步骤") + _slice_rows(x, "选定机制"):
        t = _txt(r.get("detail"))
        if t:
            parts.append(t)
        t2 = _txt(r.get("rollback"))
        if t2:
            parts.append(t2)
    return "\n".join(parts)


def screens_from(x, domain, frames, roles):
    """逻辑屏都挂在 /task，不拆行业路由。"""
    steps = []
    rollback = ""
    for r in _slice_rows(x, "切片步骤"):
        steps.extend(split_steps(r.get("detail")))
        rollback = rollback or _txt(r.get("rollback"))
    fields = [p.strip() for p in (domain.get("fields") or "").split(",") if p.strip() and p.strip() not in ("id",)]
    writer = roles[0]["name"] if roles else "主用户"
    confirmer = roles[1]["name"] if len(roles) > 1 else writer
    label = domain.get("label") or "主路径对象"
    assumed = domain.get("pending") or False
    src = domain.get("src") or "假设"
    screens = []

    def add(sid, name, purpose, action, role, empty, error, extra_src=None):
        screens.append({
            "id": sid,
            "path": "/task",
            "name": name,
            "purpose": purpose,
            "action": action,
            "role": role,
            "fields": fields,
            "empty": empty,
            "error": error,
            "src": extra_src or src,
            "assumed": assumed,
        })

    if not steps:
        add("s-main", "主路径", "【待补】完成主任务", "【待补】", writer,
            "还没有内容。按切片补主路径。", "操作失败时留下对象，不要假装完成。")
        return screens

    write_i = next((i for i, s in enumerate(steps) if re.search(r"写|生成|拍|选图|新增|补", s)), 0)
    list_i = next((i for i, s in enumerate(steps) if re.search(r"打开|列表|查看|查记录|查", s)), None)
    ack_i = next((i for i, s in enumerate(steps) if re.search(r"确认|点收|收到|入账", s)), None)

    add("s-write", "写入", steps[write_i],
        "保存一条「%s」（字段：%s）" % (label, "、".join(fields) or "status"),
        writer,
        "还没有「%s」。用主按钮新建一条。" % label,
        "必填字段不齐时不能保存，留在本页说明缺什么。")

    if list_i is not None and list_i != write_i:
        add("s-list", "列表", steps[list_i],
            "打开本班 / 当前「%s」列表" % label,
            confirmer,
            "当前没有「%s」。空态说明谁该去写入。" % label,
            "加载失败时说明是 mock 或网络，允许重试。")

    if ack_i is not None:
        add("s-ack", "确认", steps[ack_i],
            steps[ack_i],
            confirmer,
            "没有待确认的「%s」。" % label,
            rollback or "未确认不得记为完成；允许走失败路径，界面要写清完成定义没达成。")

    fail = rollback or next((s for s in steps if re.search(r"失败|未点|驳回|未交", s)), "")
    if fail:
        add("s-fail", "失败兜底", fail, fail, writer,
            "—",
            fail,
            extra_src="切片失败/回滚")

    # de-dupe names
    seen = set()
    uniq = []
    for s in screens:
        if s["id"] in seen:
            continue
        seen.add(s["id"])
        uniq.append(s)
    return uniq


def experience(x, domain):
    box, box_assumed = fill_when_where(x)
    frames, frames_assumed = frames_from(x)
    roles = roles_from(x)
    screens = screens_from(x, domain, frames, roles)
    states = states_from(x, domain)
    return {
        "box": box,
        "boxAssumed": box_assumed,
        "frames": frames,
        "framesAssumed": frames_assumed,
        "roles": roles,
        "screens": screens,
        "states": states,
        "assumed": _assumed(x) or frames_assumed or domain.get("pending"),
    }


def synthesized_storyboard(x, frames):
    if not frames:
        return None
    personas = x.get("personas") or []
    pid = ""
    if personas and isinstance(personas[0], dict):
        pid = _txt(personas[0].get("id"))
    return {
        "personaId": pid,
        "scenario": _txt(x.get("slogan") or x.get("challenge")) or "主路径",
        "question": "按切片生成的 to-be（假设），人看过再说开工",
        "frames": [{
            "id": f["id"],
            "title": f["title"],
            "action": f["action"],
            "emotion": int(f.get("emotion") or 0),
            "thought": f.get("thought") or "",
        } for f in frames],
        "toVerify": ["这些分格由切片生成，需真人走一遍主路径"],
    }


def apply_to_project(d, exp):
    """把生成的故事板 / 盒子 when·where 写回 project.json（标假设，供画布给人看）。"""
    changed = False
    box = d.setdefault("prototype", {}).setdefault("box", {})
    if isinstance(box, dict):
        src_box = exp.get("box") or {}
        for k in ("when", "where"):
            if not _txt(box.get(k)) and _txt(src_box.get(k)):
                box[k] = src_box[k]
                changed = True
    sb = d.get("storyboard")
    has_frames = isinstance(sb, dict) and (sb.get("frames") or [])
    if not has_frames and exp.get("frames"):
        syn = synthesized_storyboard(
            {"personas": d.get("personas"), "slogan": (d.get("prototype") or {}).get("box", {}).get("slogan") if isinstance((d.get("prototype") or {}).get("box"), dict) else "",
             "challenge": (d.get("meta") or {}).get("challenge")},
            exp["frames"],
        )
        if syn:
            d["storyboard"] = syn
            changed = True
    return changed


def ts_config(exp, domain, name):
    data = {
        "product": name,
        "objectLabel": domain.get("label") or "主路径对象",
        "objectIdent": domain.get("ident") or "Item",
        "fields": [p.strip() for p in (domain.get("fields") or "id, status").split(",") if p.strip()],
        "primaryAction": (exp["screens"][0]["action"] if exp.get("screens") else "完成主路径"),
        "roles": exp.get("roles") or [],
        "screens": exp.get("screens") or [],
        "states": exp.get("states") or {},
        "assumed": bool(exp.get("assumed")),
    }
    body = json.dumps(data, ensure_ascii=False, indent=2)
    return "/** 由 handoff 从切片/故事板生成。占位，不含业务逻辑。 */\nexport const taskScreen = %s as const;\n" % body
