#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the locker demo ontology (profile + skeleton + parts + yaml + graph)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.dirname(HERE)
SKILL = os.path.dirname(EXAMPLES)
OBM = os.path.join(SKILL, "vendor", "ontology-business-map", "scripts", "obm.py")
DOMAIN = "保温取餐"
INDUSTRY = "餐饮零售"
CODE = "ML"


def save(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        if path.endswith(".md"):
            fh.write(data if data.endswith("\n") else data + "\n")
        else:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")


def A(name, label, typ, **kw):
    d = {"name": name, "label": label, "type": typ}
    d.update(kw)
    return d


def agg(sid, name, alias, desc, cap, attrs, tags, life=""):
    d = {
        "id": sid, "name": name, "alias": alias, "description": desc,
        "aggregateType": "AGGREGATE_ROOT", "attributes": attrs, "tags": tags,
        "_cap": cap,
    }
    if life:
        d["lifecycle"] = life
    return d


def assoc(sid, src, dst, card, src_role, dst_role, field, cap):
    return {
        "id": sid, "sourceAggregate": src, "targetAggregate": dst,
        "associationType": "REFERENCE", "cardinality": card,
        "sourceRole": src_role, "targetRole": dst_role, "referenceField": field,
        "description": "%s → %s" % (src_role, dst_role), "_cap": cap,
    }


def cmd(sid, name, owner, steps, rules, events, cap):
    return {
        "id": sid, "name": name, "alias": sid.split("-", 2)[-1].title().replace("-", ""),
        "ownerEntity": owner, "behaviorType": "COMMAND", "triggerType": "USER_ACTION",
        "operationSteps": steps, "appliedRules": rules, "producedEvents": events,
        "preconditions": ["前置条件已满足"], "postconditions": ["状态已按规则推进"],
        "_cap": cap,
    }


def qry(sid, name, owner, report, cap):
    return {
        "id": sid, "name": name, "alias": sid.split("-", 2)[-1].title().replace("-", ""),
        "ownerEntity": owner, "behaviorType": "QUERY", "triggerType": "USER_ACTION",
        "operationSteps": "读取当前聚合与关联对象，按筛选条件汇总后返回报表行，不改写任何状态。",
        "queryReportRef": report, "_cap": cap,
    }


def rule(sid, name, rtype, expr, src, reused, cap):
    return {
        "id": sid, "name": name, "ruleType": rtype, "description": name,
        "inputParams": [{"name": "value", "type": "String", "sourceField": src, "required": True}],
        "outputType": "Boolean", "expression": expr, "reusedBy": reused, "version": "1.0",
        "executionMode": "SYNC", "_cap": cap,
    }


def evt(eid, name, producer, entity, payload_src, subs, cap):
    return {
        "eventId": eid, "eventName": name, "producerType": "BEHAVIOR",
        "producerBehaviorRef": producer, "producerEntityRef": entity,
        "payload": [{"name": "id", "type": "String", "required": True, "sourceField": payload_src}],
        "subscribers": [{"subscriberType": "BEHAVIOR", "subscriberBehaviorRef": s} for s in subs],
        "ordering": "AT_LEAST_ONCE", "version": "1.0", "_cap": cap,
    }


def rpt(sid, name, alias, behavior, obj, cap, extra_obj=None):
    srcs = [{"objectRef": obj, "alias": "a", "primary": True}]
    joins = []
    if extra_obj:
        srcs.append({"objectRef": extra_obj, "alias": "b", "primary": False})
        joins.append({
            "joinType": "LEFT", "leftSource": "a", "rightSource": "b",
            "condition": "a.id = b.id",
        })
    return {
        "id": sid, "name": name, "alias": alias, "objectType": "STATISTICAL_QUERY",
        "description": name, "behaviorRef": behavior, "sourceObjects": srcs,
        "joins": joins,
        "resultColumns": [{
            "name": "cnt", "label": "数量", "dataType": "Integer",
            "sourceExpression": "COUNT(a.id)", "aggregateFunction": "COUNT",
        }],
        "version": "1.0", "_cap": cap,
    }


def step_bhv(n, bhv, nxt):
    return {"stepId": "S%02d" % n, "stepType": "BEHAVIOR_CALL", "behaviorRef": bhv, "nextSteps": nxt}


def step_rule(n, rid, nxt, cond):
    return {
        "stepId": "S%02d" % n, "stepType": "RULE_EVALUATE", "ruleRef": rid,
        "nextSteps": nxt, "gatewayType": "EXCLUSIVE", "condition": cond,
    }


def step_evt(n, eid, nxt):
    return {"stepId": "S%02d" % n, "stepType": "EVENT_EMIT", "eventRef": eid, "nextSteps": nxt}


def scn(sid, name, desc, src, targets, trigger, steps, cap):
    return {
        "id": sid, "name": name, "description": desc, "sourceObjectRef": src,
        "targetObjectRefs": targets, "triggerEventRef": trigger, "steps": steps, "_cap": cap,
    }


PROFILE = """# 餐饮零售 · 保温取餐 业务域画像

## 1. 行业与域
地铁站 / 写字楼保温柜：下班前 App 预订套餐，厨房排产入柜，出站扫码开柜取走。产品名「到站饭」。

## 2. 端到端主流程
下班前选套餐并支付（可 mock）→ 厨房排产入柜 → 「餐已入柜」通知 → 出站扫码开柜 → 取走。
失败：格口满 / 找不到柜 / 开锁失败 → 改外卖并关闭该格。

## 3. 能力域
预订与支付、厨房排产、入柜与开锁、取餐、失败改外卖、保温与合规、点位运营、查询与推荐。

## 4. 对象候选
顾客、套餐、预订订单、支付单、厨房工单、保温柜、格口、取餐码、当日库存、点位、运营人员、通知、异常单、保温记录、退款单。

## 5. 本域不建什么
订阅制每日自动备餐、柜机现场加热、堂食、护士作为首批用户。V1 不接真实柜机协议与真实扣款。

## 6. 行业硬约束
公共空间售餐需要温控记录与经营许可。Agent 只做推荐和状态查询，写操作先确认。不在 V1 用模型决定开锁或库存。
"""


def nodes():
    caps = {
        "CAP-RESERVE": "预订与支付",
        "CAP-KITCHEN": "厨房排产",
        "CAP-CABINET": "入柜与开锁",
        "CAP-PICKUP": "取餐",
        "CAP-EXCEPTION": "失败改外卖",
        "CAP-HOLDING": "保温与合规",
        "CAP-SITE": "点位运营",
        "CAP-AGENT": "查询与推荐",
    }
    items = [
        ("OBJ-ML-CUSTOMER", "OBJECT", "顾客", "下班晚的上班族", "CAP-RESERVE"),
        ("OBJ-ML-MEAL", "OBJECT", "套餐", "当日可预订的饭", "CAP-RESERVE"),
        ("OBJ-ML-ORDER", "OBJECT", "预订订单", "一次预订履约", "CAP-RESERVE"),
        ("OBJ-ML-PAYMENT", "OBJECT", "支付单", "mock 支付凭证", "CAP-RESERVE"),
        ("OBJ-ML-KITCHEN-TICKET", "OBJECT", "厨房工单", "排产入柜指令", "CAP-KITCHEN"),
        ("OBJ-ML-CABINET", "OBJECT", "保温柜", "站点柜机", "CAP-CABINET"),
        ("OBJ-ML-CELL", "OBJECT", "格口", "一个可开锁格", "CAP-CABINET"),
        ("OBJ-ML-PICKUP-CODE", "OBJECT", "取餐码", "扫码开柜凭证", "CAP-PICKUP"),
        ("OBJ-ML-STOCK", "OBJECT", "当日库存", "点位套餐余量", "CAP-KITCHEN"),
        ("OBJ-ML-SITE", "OBJECT", "点位", "地铁站或写字楼点", "CAP-SITE"),
        ("OBJ-ML-OPERATOR", "OBJECT", "运营人员", "补货与客服", "CAP-SITE"),
        ("OBJ-ML-NOTIFY", "OBJECT", "通知", "入柜/失败短信", "CAP-PICKUP"),
        ("OBJ-ML-EXCEPTION", "OBJECT", "异常单", "满柜或开锁失败", "CAP-EXCEPTION"),
        ("OBJ-ML-HOLDING-LOG", "OBJECT", "保温记录", "温控留样", "CAP-HOLDING"),
        ("OBJ-ML-REFUND", "OBJECT", "退款单", "改外卖后退款", "CAP-EXCEPTION"),
        ("DICT-ML-ORDER-STATUS", "OBJECT", "订单状态字典", "订单状态", "CAP-RESERVE"),
        ("DICT-ML-CELL-STATUS", "OBJECT", "格口状态字典", "格口状态", "CAP-CABINET"),
        ("ASSOC-ML-ORDER-CUSTOMER", "OBJECT", "订单-顾客", "归属", "CAP-RESERVE"),
        ("ASSOC-ML-ORDER-MEAL", "OBJECT", "订单-套餐", "点了哪款", "CAP-RESERVE"),
        ("ASSOC-ML-ORDER-PAYMENT", "OBJECT", "订单-支付", "支付凭证", "CAP-RESERVE"),
        ("ASSOC-ML-ORDER-CELL", "OBJECT", "订单-格口", "入了哪格", "CAP-CABINET"),
        ("ASSOC-ML-ORDER-CODE", "OBJECT", "订单-取餐码", "开柜凭证", "CAP-PICKUP"),
        ("ASSOC-ML-TICKET-ORDER", "OBJECT", "工单-订单", "为哪单做", "CAP-KITCHEN"),
        ("ASSOC-ML-CELL-CABINET", "OBJECT", "格口-柜机", "属于哪柜", "CAP-CABINET"),
        ("ASSOC-ML-CABINET-SITE", "OBJECT", "柜机-点位", "放在哪", "CAP-SITE"),
        ("ASSOC-ML-STOCK-MEAL", "OBJECT", "库存-套餐", "哪款余量", "CAP-KITCHEN"),
        ("ASSOC-ML-STOCK-SITE", "OBJECT", "库存-点位", "哪点余量", "CAP-SITE"),
        ("ASSOC-ML-NOTIFY-ORDER", "OBJECT", "通知-订单", "通知哪单", "CAP-PICKUP"),
        ("ASSOC-ML-EXCEPTION-ORDER", "OBJECT", "异常-订单", "哪单失败", "CAP-EXCEPTION"),
        ("ASSOC-ML-HOLDING-CELL", "OBJECT", "保温-格口", "记哪格温", "CAP-HOLDING"),
        ("ASSOC-ML-REFUND-ORDER", "OBJECT", "退款-订单", "退哪单", "CAP-EXCEPTION"),
        ("ASSOC-ML-CODE-CELL", "OBJECT", "取餐码-格口", "开哪格", "CAP-PICKUP"),
        ("BHV-ML-PLACE-ORDER", "BEHAVIOR", "提交预订", "选套餐下单", "CAP-RESERVE"),
        ("BHV-ML-PAY-ORDER", "BEHAVIOR", "确认支付", "mock 扣款", "CAP-RESERVE"),
        ("BHV-ML-DISPATCH-KITCHEN", "BEHAVIOR", "下发厨房", "支付后排产", "CAP-KITCHEN"),
        ("BHV-ML-LOAD-CELL", "BEHAVIOR", "餐品入柜", "放入空格", "CAP-CABINET"),
        ("BHV-ML-ISSUE-CODE", "BEHAVIOR", "发放取餐码", "生成开柜码", "CAP-PICKUP"),
        ("BHV-ML-NOTIFY-READY", "BEHAVIOR", "发送入柜通知", "告诉用户可取", "CAP-PICKUP"),
        ("BHV-ML-SCAN-UNLOCK", "BEHAVIOR", "扫码开柜", "校验后开锁", "CAP-PICKUP"),
        ("BHV-ML-CONFIRM-PICKUP", "BEHAVIOR", "确认取走", "关单放格", "CAP-PICKUP"),
        ("BHV-ML-HANDLE-FULL", "BEHAVIOR", "格口已满改外卖", "满柜失败路径", "CAP-EXCEPTION"),
        ("BHV-ML-HANDLE-UNLOCK-FAIL", "BEHAVIOR", "开锁失败改外卖", "开锁失败路径", "CAP-EXCEPTION"),
        ("BHV-ML-CANCEL-OVERTIME", "BEHAVIOR", "超时关格", "超 2 小时", "CAP-HOLDING"),
        ("BHV-ML-RECORD-HOLDING", "BEHAVIOR", "记录保温", "写下温度", "CAP-HOLDING"),
        ("BHV-ML-STOP-MEAL", "BEHAVIOR", "停售套餐", "口感差停售", "CAP-KITCHEN"),
        ("BHV-ML-ASSIGN-SITE", "BEHAVIOR", "分配点位", "柜机落到点", "CAP-SITE"),
        ("BHV-ML-OPEN-REFUND", "BEHAVIOR", "开退款单", "改外卖后退", "CAP-EXCEPTION"),
        ("BHV-ML-QUERY-CUSTOMER", "BEHAVIOR", "看顾客取餐频次", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-MEAL", "BEHAVIOR", "看套餐销量", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-ORDER", "BEHAVIOR", "看预订转化", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-CABINET", "BEHAVIOR", "看柜机占用", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-CELL", "BEHAVIOR", "看格口状态", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-STOCK", "BEHAVIOR", "看当日余量", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-SITE", "BEHAVIOR", "看点位取餐时长", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-OPERATOR", "BEHAVIOR", "看补货工作量", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-EXCEPTION", "BEHAVIOR", "看改外卖次数", "查询", "CAP-AGENT"),
        ("BHV-ML-QUERY-HOLDING", "BEHAVIOR", "看保温超时率", "查询", "CAP-AGENT"),
        ("RULE-ML-SLOT-AVAILABLE", "RULE", "格口可入柜", "有空格才入", "CAP-CABINET"),
        ("RULE-ML-CODE-MATCH", "RULE", "取餐码匹配", "码与格一致", "CAP-PICKUP"),
        ("RULE-ML-HOLDING-WINDOW", "RULE", "保温两小时", "超时关格", "CAP-HOLDING"),
        ("RULE-ML-PAY-BEFORE-COOK", "RULE", "支付后才排产", "未支付不下厨", "CAP-RESERVE"),
        ("RULE-ML-PEAK-STOP", "RULE", "高峰满柜停单", "无空格停接", "CAP-EXCEPTION"),
        ("RULE-ML-UNLOCK-RETRY", "RULE", "开锁失败次数", "超次改外卖", "CAP-EXCEPTION"),
        ("RULE-ML-MOCK-PAY", "RULE", "V1 mock 支付", "不真实扣款", "CAP-RESERVE"),
        ("RULE-ML-AGENT-READ-ONLY", "RULE", "Agent 只读", "写操作须确认", "CAP-AGENT"),
        ("RULE-ML-NO-HEAT", "RULE", "不做现场加热", "非目标闸门", "CAP-HOLDING"),
        ("RULE-ML-TEMP-LOG", "RULE", "温控记录必填", "入柜必记温", "CAP-HOLDING"),
        ("EVT-ML-ORDER-PLACED", "EVENT", "预订已提交", "下单完成", "CAP-RESERVE"),
        ("EVT-ML-PAID", "EVENT", "已支付", "mock 支付完成", "CAP-RESERVE"),
        ("EVT-ML-TICKET-DISPATCHED", "EVENT", "工单已下发", "厨房接到", "CAP-KITCHEN"),
        ("EVT-ML-MEAL-LOADED", "EVENT", "餐已入柜", "可取", "CAP-CABINET"),
        ("EVT-ML-CODE-ISSUED", "EVENT", "取餐码已发放", "用户可扫", "CAP-PICKUP"),
        ("EVT-ML-UNLOCKED", "EVENT", "已开锁", "门开了", "CAP-PICKUP"),
        ("EVT-ML-PICKED-UP", "EVENT", "已取走", "履约结束", "CAP-PICKUP"),
        ("EVT-ML-FALLBACK-TRIGGERED", "EVENT", "已改外卖", "失败路径", "CAP-EXCEPTION"),
        ("SCN-ML-HAPPY-PATH", "SCENARIO", "预订到取走", "主路径", "CAP-PICKUP"),
        ("SCN-ML-CELL-FULL", "SCENARIO", "格口满改外卖", "满柜失败", "CAP-EXCEPTION"),
        ("SCN-ML-UNLOCK-FAIL", "SCENARIO", "开锁失败改外卖", "开锁失败", "CAP-EXCEPTION"),
        ("SCN-ML-OVERTIME", "SCENARIO", "超时关格", "超两小时", "CAP-HOLDING"),
        ("QR-ML-CUSTOMER-FREQ", "REPORT", "顾客取餐频次", "查询", "CAP-AGENT"),
        ("QR-ML-MEAL-SALES", "REPORT", "套餐销量", "查询", "CAP-AGENT"),
        ("QR-ML-ORDER-CONV", "REPORT", "预订转化", "查询", "CAP-AGENT"),
        ("QR-ML-CABINET-OCC", "REPORT", "柜机占用", "查询", "CAP-AGENT"),
        ("QR-ML-CELL-STATUS", "REPORT", "格口状态汇总", "查询", "CAP-AGENT"),
        ("QR-ML-STOCK-LEFT", "REPORT", "当日余量", "查询", "CAP-AGENT"),
        ("QR-ML-SITE-TIME", "REPORT", "点位取餐时长", "查询", "CAP-AGENT"),
        ("QR-ML-OPERATOR-LOAD", "REPORT", "补货工作量", "查询", "CAP-AGENT"),
        ("QR-ML-EXCEPTION-CNT", "REPORT", "改外卖次数", "查询", "CAP-AGENT"),
        ("QR-ML-HOLDING-RATE", "REPORT", "保温超时率", "查询", "CAP-AGENT"),
    ]
    out = []
    for i in items:
        out.append({"id": i[0], "kind": i[1], "name": i[2], "alias": "", "duty": i[3], "cap": i[4]})
    edges = [
        ("OBJ-ML-ORDER", "BHV-ML-PLACE-ORDER", "OWNS"),
        ("BHV-ML-PLACE-ORDER", "RULE-ML-MOCK-PAY", "APPLIES"),
        ("BHV-ML-PLACE-ORDER", "EVT-ML-ORDER-PLACED", "PRODUCES"),
        ("QR-ML-ORDER-CONV", "BHV-ML-QUERY-ORDER", "QUERIES"),
    ]
    return (
        [{"id": k, "name": v, "desc": v, "system": "到站饭 V1"} for k, v in caps.items()],
        out,
        [{"from": a, "to": b, "type": t} for a, b, t in edges],
    )


def build_parts():
    D_ORDER, D_CELL = "DICT-ML-ORDER-STATUS", "DICT-ML-CELL-STATUS"
    aggregates = [
        agg("OBJ-ML-CUSTOMER", "顾客", "Customer", "下班晚、出站取餐的上班族主数据", "CAP-RESERVE", [
            A("id", "顾客ID", "String", required=True, unique=True),
            A("name", "称呼", "String", required=True),
            A("commuteSite", "常出站点", "String"),
        ], ["主数据", "预订"]),
        agg("OBJ-ML-MEAL", "套餐", "Meal", "当日可预订的六款套餐之一", "CAP-RESERVE", [
            A("id", "套餐ID", "String", required=True, unique=True),
            A("name", "名称", "String", required=True),
            A("price", "价格", "Money", required=True),
            A("onSale", "在售", "Boolean", required=True),
        ], ["主数据", "预订"], "在售 → 停售"),
        agg("OBJ-ML-ORDER", "预订订单", "Order", "一次从预订到取走或改外卖的履约", "CAP-RESERVE", [
            A("id", "订单ID", "String", required=True, unique=True),
            A("customerId", "顾客", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-CUSTOMER"),
            A("mealId", "套餐", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-MEAL"),
            A("paymentId", "支付单", "AggregateRootRef", targetAggregate="OBJ-ML-PAYMENT"),
            A("cellId", "格口", "AggregateRootRef", targetAggregate="OBJ-ML-CELL"),
            A("pickupCodeId", "取餐码", "AggregateRootRef", targetAggregate="OBJ-ML-PICKUP-CODE"),
            A("status", "状态", "DictionaryRef", required=True, dictionaryRef=D_ORDER),
            A("placedAt", "下单时间", "DateTime", required=True),
        ], ["履约"], "已下单 → 已支付 → 已入柜 → 已取走 / 已改外卖 / 已超时"),
        agg("OBJ-ML-PAYMENT", "支付单", "Payment", "V1 mock 支付，不产生真实扣款", "CAP-RESERVE", [
            A("id", "支付ID", "String", required=True, unique=True),
            A("orderId", "订单", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-ORDER"),
            A("amount", "金额", "Money", required=True),
            A("mocked", "是否 mock", "Boolean", required=True, defaultValue="true"),
        ], ["预订"]),
        agg("OBJ-ML-KITCHEN-TICKET", "厨房工单", "KitchenTicket", "支付后给厨房的排产入柜指令", "CAP-KITCHEN", [
            A("id", "工单ID", "String", required=True, unique=True),
            A("orderId", "订单", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-ORDER"),
            A("status", "状态", "Enum", required=True, enumValues=["待做", "制作中", "已入柜"]),
        ], ["履约"], "待做 → 制作中 → 已入柜"),
        agg("OBJ-ML-CABINET", "保温柜", "Cabinet", "站点保温柜机，协议未知故 V1 mock", "CAP-CABINET", [
            A("id", "柜机ID", "String", required=True, unique=True),
            A("siteId", "点位", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-SITE"),
            A("online", "在线", "Boolean"),
        ], ["柜机"]),
        agg("OBJ-ML-CELL", "格口", "Cell", "一个可开锁、可保温的格", "CAP-CABINET", [
            A("id", "格口ID", "String", required=True, unique=True),
            A("cabinetId", "柜机", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-CABINET"),
            A("status", "状态", "DictionaryRef", required=True, dictionaryRef=D_CELL),
            A("loadedAt", "入柜时间", "DateTime"),
        ], ["柜机"], "空闲 → 占用 → 开锁中 → 空闲 / 故障"),
        agg("OBJ-ML-PICKUP-CODE", "取餐码", "PickupCode", "出站扫码开柜的凭证", "CAP-PICKUP", [
            A("id", "码ID", "String", required=True, unique=True),
            A("orderId", "订单", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-ORDER"),
            A("cellId", "格口", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-CELL"),
            A("code", "取餐码", "String", required=True, unique=True),
        ], ["履约"]),
        agg("OBJ-ML-STOCK", "当日库存", "DailyStock", "某点位某套餐当天剩余份数", "CAP-KITCHEN", [
            A("id", "库存ID", "String", required=True, unique=True),
            A("mealId", "套餐", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-MEAL"),
            A("siteId", "点位", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-SITE"),
            A("left", "剩余", "Integer", required=True),
        ], ["履约"]),
        agg("OBJ-ML-SITE", "点位", "Site", "地铁站或写字楼的一个柜位点", "CAP-SITE", [
            A("id", "点位ID", "String", required=True, unique=True),
            A("name", "名称", "String", required=True),
            A("kind", "类型", "Enum", required=True, enumValues=["地铁站", "写字楼"]),
        ], ["主数据", "运营"]),
        agg("OBJ-ML-OPERATOR", "运营人员", "Operator", "补货、客服、开柜失败改外卖的人", "CAP-SITE", [
            A("id", "人员ID", "String", required=True, unique=True),
            A("name", "姓名", "String", required=True),
            A("siteId", "负责点位", "AggregateRootRef", targetAggregate="OBJ-ML-SITE"),
        ], ["运营"]),
        agg("OBJ-ML-NOTIFY", "通知", "Notify", "入柜可取或失败改外卖的触达", "CAP-PICKUP", [
            A("id", "通知ID", "String", required=True, unique=True),
            A("orderId", "订单", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-ORDER"),
            A("channel", "渠道", "Enum", required=True, enumValues=["短信", "App"]),
            A("sentAt", "发送时间", "DateTime"),
        ], ["履约"]),
        agg("OBJ-ML-EXCEPTION", "异常单", "ExceptionCase", "格口满或开锁失败后的改外卖记录", "CAP-EXCEPTION", [
            A("id", "异常ID", "String", required=True, unique=True),
            A("orderId", "订单", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-ORDER"),
            A("reason", "原因", "Enum", required=True, enumValues=["格口满", "开锁失败", "找不到柜"]),
        ], ["履约"]),
        agg("OBJ-ML-HOLDING-LOG", "保温记录", "HoldingLog", "入柜后的温度与时长，合规留样", "CAP-HOLDING", [
            A("id", "记录ID", "String", required=True, unique=True),
            A("cellId", "格口", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-CELL"),
            A("tempC", "温度", "Decimal", required=True),
            A("hours", "已保温小时", "Decimal"),
        ], ["合规"]),
        agg("OBJ-ML-REFUND", "退款单", "Refund", "改外卖后的退款（mock 不真退）", "CAP-EXCEPTION", [
            A("id", "退款ID", "String", required=True, unique=True),
            A("orderId", "订单", "AggregateRootRef", required=True, targetAggregate="OBJ-ML-ORDER"),
            A("amount", "金额", "Money", required=True),
        ], ["履约"]),
    ]
    associations = [
        assoc("ASSOC-ML-ORDER-CUSTOMER", "OBJ-ML-ORDER", "OBJ-ML-CUSTOMER", "MANY_TO_ONE", "下单人", "订单", "customerId", "CAP-RESERVE"),
        assoc("ASSOC-ML-ORDER-MEAL", "OBJ-ML-ORDER", "OBJ-ML-MEAL", "MANY_TO_ONE", "所点套餐", "被点", "mealId", "CAP-RESERVE"),
        assoc("ASSOC-ML-ORDER-PAYMENT", "OBJ-ML-ORDER", "OBJ-ML-PAYMENT", "ONE_TO_ONE", "支付凭证", "对应订单", "paymentId", "CAP-RESERVE"),
        assoc("ASSOC-ML-ORDER-CELL", "OBJ-ML-ORDER", "OBJ-ML-CELL", "MANY_TO_ONE", "入了哪格", "装着哪单", "cellId", "CAP-CABINET"),
        assoc("ASSOC-ML-ORDER-CODE", "OBJ-ML-ORDER", "OBJ-ML-PICKUP-CODE", "ONE_TO_ONE", "取餐码", "对应订单", "pickupCodeId", "CAP-PICKUP"),
        assoc("ASSOC-ML-TICKET-ORDER", "OBJ-ML-KITCHEN-TICKET", "OBJ-ML-ORDER", "MANY_TO_ONE", "为哪单做", "工单", "orderId", "CAP-KITCHEN"),
        assoc("ASSOC-ML-CELL-CABINET", "OBJ-ML-CELL", "OBJ-ML-CABINET", "MANY_TO_ONE", "属于哪柜", "格口", "cabinetId", "CAP-CABINET"),
        assoc("ASSOC-ML-CABINET-SITE", "OBJ-ML-CABINET", "OBJ-ML-SITE", "MANY_TO_ONE", "放在哪", "柜机", "siteId", "CAP-SITE"),
        assoc("ASSOC-ML-STOCK-MEAL", "OBJ-ML-STOCK", "OBJ-ML-MEAL", "MANY_TO_ONE", "哪款余量", "库存", "mealId", "CAP-KITCHEN"),
        assoc("ASSOC-ML-STOCK-SITE", "OBJ-ML-STOCK", "OBJ-ML-SITE", "MANY_TO_ONE", "哪点余量", "库存", "siteId", "CAP-SITE"),
        assoc("ASSOC-ML-NOTIFY-ORDER", "OBJ-ML-NOTIFY", "OBJ-ML-ORDER", "MANY_TO_ONE", "通知哪单", "通知", "orderId", "CAP-PICKUP"),
        assoc("ASSOC-ML-EXCEPTION-ORDER", "OBJ-ML-EXCEPTION", "OBJ-ML-ORDER", "MANY_TO_ONE", "哪单失败", "异常", "orderId", "CAP-EXCEPTION"),
        assoc("ASSOC-ML-HOLDING-CELL", "OBJ-ML-HOLDING-LOG", "OBJ-ML-CELL", "MANY_TO_ONE", "记哪格温", "保温记录", "cellId", "CAP-HOLDING"),
        assoc("ASSOC-ML-REFUND-ORDER", "OBJ-ML-REFUND", "OBJ-ML-ORDER", "MANY_TO_ONE", "退哪单", "退款", "orderId", "CAP-EXCEPTION"),
        assoc("ASSOC-ML-CODE-CELL", "OBJ-ML-PICKUP-CODE", "OBJ-ML-CELL", "MANY_TO_ONE", "开哪格", "取餐码", "cellId", "CAP-PICKUP"),
    ]
    dicts = [
        {"id": D_ORDER, "name": "订单状态字典", "description": "预订履约状态", "types": [
            {"code": "PLACED", "name": "已下单"}, {"code": "PAID", "name": "已支付"},
            {"code": "LOADED", "name": "已入柜"}, {"code": "PICKED", "name": "已取走"},
            {"code": "FALLBACK", "name": "已改外卖"}, {"code": "EXPIRED", "name": "已超时"},
        ], "_cap": "CAP-RESERVE"},
        {"id": D_CELL, "name": "格口状态字典", "description": "格口占用", "types": [
            {"code": "EMPTY", "name": "空闲"}, {"code": "OCCUPIED", "name": "占用"},
            {"code": "UNLOCKING", "name": "开锁中"}, {"code": "FAULT", "name": "故障"},
        ], "_cap": "CAP-CABINET"},
    ]
    behaviors = [
        cmd("BHV-ML-PLACE-ORDER", "提交预订", "OBJ-ML-ORDER",
            "用户选套餐和下班站点，生成预订订单，状态为已下单，等待 mock 支付。",
            ["RULE-ML-MOCK-PAY"], ["EVT-ML-ORDER-PLACED"], "CAP-RESERVE"),
        cmd("BHV-ML-PAY-ORDER", "确认支付", "OBJ-ML-PAYMENT",
            "对已下单订单做 mock 支付，不调用真实通道，支付单标记 mocked=true。",
            ["RULE-ML-MOCK-PAY", "RULE-ML-PAY-BEFORE-COOK"], ["EVT-ML-PAID"], "CAP-RESERVE"),
        cmd("BHV-ML-DISPATCH-KITCHEN", "下发厨房", "OBJ-ML-KITCHEN-TICKET",
            "确认已支付后生成厨房工单，厨房按点位排产，不在 V1 用模型决定库存。",
            ["RULE-ML-PAY-BEFORE-COOK"], ["EVT-ML-TICKET-DISPATCHED"], "CAP-KITCHEN"),
        cmd("BHV-ML-LOAD-CELL", "餐品入柜", "OBJ-ML-CELL",
            "找到空闲格口放入套餐，写下入柜时间，占用该格。无空格则走失败路径。",
            ["RULE-ML-SLOT-AVAILABLE", "RULE-ML-TEMP-LOG"], ["EVT-ML-MEAL-LOADED"], "CAP-CABINET"),
        cmd("BHV-ML-ISSUE-CODE", "发放取餐码", "OBJ-ML-PICKUP-CODE",
            "入柜成功后生成取餐码，绑定订单与格口，供出站扫码。",
            ["RULE-ML-CODE-MATCH"], ["EVT-ML-CODE-ISSUED"], "CAP-PICKUP"),
        cmd("BHV-ML-NOTIFY-READY", "发送入柜通知", "OBJ-ML-NOTIFY",
            "向用户发送餐已入柜通知，渠道为短信或 App 推送占位。",
            ["RULE-ML-AGENT-READ-ONLY"], [], "CAP-PICKUP"),
        cmd("BHV-ML-SCAN-UNLOCK", "扫码开柜", "OBJ-ML-PICKUP-CODE",
            "校验取餐码与格口匹配后请求开锁。柜机协议未知，V1 只 mock 开锁结果。",
            ["RULE-ML-CODE-MATCH", "RULE-ML-UNLOCK-RETRY"], ["EVT-ML-UNLOCKED"], "CAP-PICKUP"),
        cmd("BHV-ML-CONFIRM-PICKUP", "确认取走", "OBJ-ML-ORDER",
            "开锁成功且用户取走后把订单标已取走，格口放空。",
            ["RULE-ML-CODE-MATCH"], ["EVT-ML-PICKED-UP"], "CAP-PICKUP"),
        cmd("BHV-ML-HANDLE-FULL", "格口已满改外卖", "OBJ-ML-EXCEPTION",
            "高峰无空格时停接该点新单，本单改外卖并关闭对应格的占用意图。",
            ["RULE-ML-PEAK-STOP", "RULE-ML-SLOT-AVAILABLE"], ["EVT-ML-FALLBACK-TRIGGERED"], "CAP-EXCEPTION"),
        cmd("BHV-ML-HANDLE-UNLOCK-FAIL", "开锁失败改外卖", "OBJ-ML-EXCEPTION",
            "开锁超过允许次数仍失败，改外卖并关闭该格，不让模型决定开锁。",
            ["RULE-ML-UNLOCK-RETRY"], ["EVT-ML-FALLBACK-TRIGGERED"], "CAP-EXCEPTION"),
        cmd("BHV-ML-CANCEL-OVERTIME", "超时关格", "OBJ-ML-CELL",
            "入柜超过两小时仍未取，关格停该份，订单标已超时。",
            ["RULE-ML-HOLDING-WINDOW"], [], "CAP-HOLDING"),
        cmd("BHV-ML-RECORD-HOLDING", "记录保温", "OBJ-ML-HOLDING-LOG",
            "入柜时写下温度与时间，公共空间售餐留样用。",
            ["RULE-ML-TEMP-LOG", "RULE-ML-NO-HEAT"], [], "CAP-HOLDING"),
        cmd("BHV-ML-STOP-MEAL", "停售套餐", "OBJ-ML-MEAL",
            "口感差或超时投诉多时停该套餐，不启动柜机加热。",
            ["RULE-ML-NO-HEAT"], [], "CAP-KITCHEN"),
        cmd("BHV-ML-ASSIGN-SITE", "分配点位", "OBJ-ML-SITE",
            "把柜机登记到地铁站或写字楼点位，场地授权仍是未知。",
            ["RULE-ML-AGENT-READ-ONLY"], [], "CAP-SITE"),
        cmd("BHV-ML-OPEN-REFUND", "开退款单", "OBJ-ML-REFUND",
            "改外卖后开退款单。V1 mock，不产生真实退款。",
            ["RULE-ML-MOCK-PAY"], [], "CAP-EXCEPTION"),
        qry("BHV-ML-QUERY-CUSTOMER", "看顾客取餐频次", "OBJ-ML-CUSTOMER", "QR-ML-CUSTOMER-FREQ", "CAP-AGENT"),
        qry("BHV-ML-QUERY-MEAL", "看套餐销量", "OBJ-ML-MEAL", "QR-ML-MEAL-SALES", "CAP-AGENT"),
        qry("BHV-ML-QUERY-ORDER", "看预订转化", "OBJ-ML-ORDER", "QR-ML-ORDER-CONV", "CAP-AGENT"),
        qry("BHV-ML-QUERY-CABINET", "看柜机占用", "OBJ-ML-CABINET", "QR-ML-CABINET-OCC", "CAP-AGENT"),
        qry("BHV-ML-QUERY-CELL", "看格口状态", "OBJ-ML-CELL", "QR-ML-CELL-STATUS", "CAP-AGENT"),
        qry("BHV-ML-QUERY-STOCK", "看当日余量", "OBJ-ML-STOCK", "QR-ML-STOCK-LEFT", "CAP-AGENT"),
        qry("BHV-ML-QUERY-SITE", "看点位取餐时长", "OBJ-ML-SITE", "QR-ML-SITE-TIME", "CAP-AGENT"),
        qry("BHV-ML-QUERY-OPERATOR", "看补货工作量", "OBJ-ML-OPERATOR", "QR-ML-OPERATOR-LOAD", "CAP-AGENT"),
        qry("BHV-ML-QUERY-EXCEPTION", "看改外卖次数", "OBJ-ML-EXCEPTION", "QR-ML-EXCEPTION-CNT", "CAP-AGENT"),
        qry("BHV-ML-QUERY-HOLDING", "看保温超时率", "OBJ-ML-HOLDING-LOG", "QR-ML-HOLDING-RATE", "CAP-AGENT"),
    ]
    rules = [
        rule("RULE-ML-SLOT-AVAILABLE", "格口可入柜", "VALIDATION", "cell.status == EMPTY",
             "OBJ-ML-CELL.status", ["BHV-ML-LOAD-CELL", "BHV-ML-HANDLE-FULL"], "CAP-CABINET"),
        rule("RULE-ML-CODE-MATCH", "取餐码匹配", "VALIDATION", "code.cellId == order.cellId",
             "OBJ-ML-PICKUP-CODE.cellId", ["BHV-ML-ISSUE-CODE", "BHV-ML-SCAN-UNLOCK", "BHV-ML-CONFIRM-PICKUP"], "CAP-PICKUP"),
        rule("RULE-ML-HOLDING-WINDOW", "保温两小时", "VALIDATION", "now - loadedAt <= 2h",
             "OBJ-ML-CELL.loadedAt", ["BHV-ML-CANCEL-OVERTIME"], "CAP-HOLDING"),
        rule("RULE-ML-PAY-BEFORE-COOK", "支付后才排产", "VALIDATION", "order.status == PAID",
             "OBJ-ML-ORDER.status", ["BHV-ML-PAY-ORDER", "BHV-ML-DISPATCH-KITCHEN"], "CAP-RESERVE"),
        rule("RULE-ML-PEAK-STOP", "高峰满柜停单", "RISK", "emptyCells == 0",
             "OBJ-ML-CELL.status", ["BHV-ML-HANDLE-FULL"], "CAP-EXCEPTION"),
        rule("RULE-ML-UNLOCK-RETRY", "开锁失败次数", "VALIDATION", "unlockAttempts < 3",
             "OBJ-ML-PICKUP-CODE.code", ["BHV-ML-SCAN-UNLOCK", "BHV-ML-HANDLE-UNLOCK-FAIL"], "CAP-EXCEPTION"),
        rule("RULE-ML-MOCK-PAY", "V1 mock 支付", "VALIDATION", "payment.mocked == true",
             "OBJ-ML-PAYMENT.mocked", ["BHV-ML-PLACE-ORDER", "BHV-ML-PAY-ORDER", "BHV-ML-OPEN-REFUND"], "CAP-RESERVE"),
        rule("RULE-ML-AGENT-READ-ONLY", "Agent 只读", "VALIDATION", "writeRequiresConfirm",
             "OBJ-ML-ORDER.id", ["BHV-ML-NOTIFY-READY", "BHV-ML-ASSIGN-SITE"], "CAP-AGENT"),
        rule("RULE-ML-NO-HEAT", "不做现场加热", "VALIDATION", "heatingEnabled == false",
             "OBJ-ML-MEAL.onSale", ["BHV-ML-RECORD-HOLDING", "BHV-ML-STOP-MEAL"], "CAP-HOLDING"),
        rule("RULE-ML-TEMP-LOG", "温控记录必填", "VALIDATION", "holding.tempC != null",
             "OBJ-ML-HOLDING-LOG.tempC", ["BHV-ML-LOAD-CELL", "BHV-ML-RECORD-HOLDING"], "CAP-HOLDING"),
    ]
    events = [
        evt("EVT-ML-ORDER-PLACED", "预订已提交", "BHV-ML-PLACE-ORDER", "OBJ-ML-ORDER",
            "OBJ-ML-ORDER.id", ["BHV-ML-PAY-ORDER"], "CAP-RESERVE"),
        evt("EVT-ML-PAID", "已支付", "BHV-ML-PAY-ORDER", "OBJ-ML-PAYMENT",
            "OBJ-ML-PAYMENT.id", ["BHV-ML-DISPATCH-KITCHEN"], "CAP-RESERVE"),
        evt("EVT-ML-TICKET-DISPATCHED", "工单已下发", "BHV-ML-DISPATCH-KITCHEN", "OBJ-ML-KITCHEN-TICKET",
            "OBJ-ML-KITCHEN-TICKET.id", ["BHV-ML-LOAD-CELL"], "CAP-KITCHEN"),
        evt("EVT-ML-MEAL-LOADED", "餐已入柜", "BHV-ML-LOAD-CELL", "OBJ-ML-CELL",
            "OBJ-ML-CELL.id", ["BHV-ML-ISSUE-CODE", "BHV-ML-RECORD-HOLDING", "BHV-ML-NOTIFY-READY"], "CAP-CABINET"),
        evt("EVT-ML-CODE-ISSUED", "取餐码已发放", "BHV-ML-ISSUE-CODE", "OBJ-ML-PICKUP-CODE",
            "OBJ-ML-PICKUP-CODE.id", ["BHV-ML-SCAN-UNLOCK"], "CAP-PICKUP"),
        evt("EVT-ML-UNLOCKED", "已开锁", "BHV-ML-SCAN-UNLOCK", "OBJ-ML-PICKUP-CODE",
            "OBJ-ML-PICKUP-CODE.id", ["BHV-ML-CONFIRM-PICKUP"], "CAP-PICKUP"),
        evt("EVT-ML-PICKED-UP", "已取走", "BHV-ML-CONFIRM-PICKUP", "OBJ-ML-ORDER",
            "OBJ-ML-ORDER.id", ["BHV-ML-QUERY-ORDER"], "CAP-PICKUP"),
        evt("EVT-ML-FALLBACK-TRIGGERED", "已改外卖", "BHV-ML-HANDLE-FULL", "OBJ-ML-EXCEPTION",
            "OBJ-ML-EXCEPTION.id", ["BHV-ML-OPEN-REFUND"], "CAP-EXCEPTION"),
    ]
    # HANDLE-UNLOCK-FAIL also produces FALLBACK; keep producer as HANDLE-FULL to avoid EVENT_PRODUCER warn.
    scenarios = [
        scn("SCN-ML-HAPPY-PATH", "预订到取走",
            "已支付订单经厨房入柜、发码、扫码开柜到取走。无空格则本场景在改外卖处终止。",
            "OBJ-ML-ORDER", ["OBJ-ML-CELL", "OBJ-ML-PICKUP-CODE", "OBJ-ML-PAYMENT"],
            "EVT-ML-ORDER-PLACED", [
                step_bhv(1, "BHV-ML-PAY-ORDER", ["S02"]),
                step_bhv(2, "BHV-ML-DISPATCH-KITCHEN", ["S03"]),
                step_rule(3, "RULE-ML-SLOT-AVAILABLE", ["S04", "S07"], "有空闲格口"),
                step_bhv(4, "BHV-ML-LOAD-CELL", ["S05"]),
                step_bhv(5, "BHV-ML-ISSUE-CODE", ["S06"]),
                step_bhv(6, "BHV-ML-SCAN-UNLOCK", []),
                step_bhv(7, "BHV-ML-HANDLE-FULL", []),
            ], "CAP-PICKUP"),
        scn("SCN-ML-CELL-FULL", "格口满改外卖",
            "高峰无空格：停接该点、改外卖、开退款单（mock）。判定失败在此终止，不回主路径。",
            "OBJ-ML-ORDER", ["OBJ-ML-CELL", "OBJ-ML-EXCEPTION", "OBJ-ML-REFUND"],
            "EVT-ML-TICKET-DISPATCHED", [
                step_bhv(1, "BHV-ML-LOAD-CELL", ["S02"]),
                step_rule(2, "RULE-ML-PEAK-STOP", ["S03", "S06"], "无空闲格口"),
                step_bhv(3, "BHV-ML-HANDLE-FULL", ["S04"]),
                step_evt(4, "EVT-ML-FALLBACK-TRIGGERED", ["S05"]),
                step_bhv(5, "BHV-ML-OPEN-REFUND", []),
                step_bhv(6, "BHV-ML-RECORD-HOLDING", []),
            ], "CAP-EXCEPTION"),
        scn("SCN-ML-UNLOCK-FAIL", "开锁失败改外卖",
            "扫码后开锁超过次数仍失败，改外卖并开退款。柜机协议未知，V1 mock 开锁结果。",
            "OBJ-ML-PICKUP-CODE", ["OBJ-ML-EXCEPTION", "OBJ-ML-ORDER"],
            "EVT-ML-CODE-ISSUED", [
                step_bhv(1, "BHV-ML-SCAN-UNLOCK", ["S02"]),
                step_rule(2, "RULE-ML-UNLOCK-RETRY", ["S03", "S06"], "开锁次数未超限"),
                step_evt(3, "EVT-ML-UNLOCKED", ["S04"]),
                step_bhv(4, "BHV-ML-CONFIRM-PICKUP", []),
                step_bhv(5, "BHV-ML-HANDLE-UNLOCK-FAIL", []),
                step_bhv(6, "BHV-ML-HANDLE-UNLOCK-FAIL", []),
            ], "CAP-EXCEPTION"),
        scn("SCN-ML-OVERTIME", "超时关格",
            "入柜超过两小时未取：记保温、关格、订单标超时。不做现场加热。",
            "OBJ-ML-CELL", ["OBJ-ML-HOLDING-LOG", "OBJ-ML-MEAL", "OBJ-ML-NOTIFY"],
            "EVT-ML-MEAL-LOADED", [
                step_bhv(1, "BHV-ML-RECORD-HOLDING", ["S02"]),
                step_rule(2, "RULE-ML-HOLDING-WINDOW", ["S03", "S06"], "已超过两小时"),
                step_bhv(3, "BHV-ML-CANCEL-OVERTIME", ["S04"]),
                step_bhv(4, "BHV-ML-STOP-MEAL", ["S05"]),
                step_bhv(5, "BHV-ML-QUERY-HOLDING", []),
                step_bhv(6, "BHV-ML-NOTIFY-READY", []),
            ], "CAP-HOLDING"),
    ]
    # Fix unlock-fail scenario: S02 fail path should go to S05 not duplicate S06 as success.
    # S02 nextSteps [S03, S05]: pass → emit unlocked → confirm; fail → handle fail terminate.
    scenarios[2]["steps"] = [
        step_bhv(1, "BHV-ML-SCAN-UNLOCK", ["S02"]),
        step_rule(2, "RULE-ML-UNLOCK-RETRY", ["S03", "S05"], "开锁次数未超限"),
        step_evt(3, "EVT-ML-UNLOCKED", ["S04"]),
        step_bhv(4, "BHV-ML-CONFIRM-PICKUP", []),
        step_bhv(5, "BHV-ML-HANDLE-UNLOCK-FAIL", []),
    ]
    reports = [
        rpt("QR-ML-CUSTOMER-FREQ", "顾客取餐频次", "CustomerFreq", "BHV-ML-QUERY-CUSTOMER", "OBJ-ML-CUSTOMER", "CAP-AGENT"),
        rpt("QR-ML-MEAL-SALES", "套餐销量", "MealSales", "BHV-ML-QUERY-MEAL", "OBJ-ML-MEAL", "CAP-AGENT", "OBJ-ML-ORDER"),
        rpt("QR-ML-ORDER-CONV", "预订转化", "OrderConv", "BHV-ML-QUERY-ORDER", "OBJ-ML-ORDER", "CAP-AGENT"),
        rpt("QR-ML-CABINET-OCC", "柜机占用", "CabinetOcc", "BHV-ML-QUERY-CABINET", "OBJ-ML-CABINET", "CAP-AGENT", "OBJ-ML-CELL"),
        rpt("QR-ML-CELL-STATUS", "格口状态汇总", "CellStatus", "BHV-ML-QUERY-CELL", "OBJ-ML-CELL", "CAP-AGENT"),
        rpt("QR-ML-STOCK-LEFT", "当日余量", "StockLeft", "BHV-ML-QUERY-STOCK", "OBJ-ML-STOCK", "CAP-AGENT"),
        rpt("QR-ML-SITE-TIME", "点位取餐时长", "SiteTime", "BHV-ML-QUERY-SITE", "OBJ-ML-SITE", "CAP-AGENT", "OBJ-ML-ORDER"),
        rpt("QR-ML-OPERATOR-LOAD", "补货工作量", "OperatorLoad", "BHV-ML-QUERY-OPERATOR", "OBJ-ML-OPERATOR", "CAP-AGENT"),
        rpt("QR-ML-EXCEPTION-CNT", "改外卖次数", "ExceptionCnt", "BHV-ML-QUERY-EXCEPTION", "OBJ-ML-EXCEPTION", "CAP-AGENT"),
        rpt("QR-ML-HOLDING-RATE", "保温超时率", "HoldingRate", "BHV-ML-QUERY-HOLDING", "OBJ-ML-HOLDING-LOG", "CAP-AGENT"),
    ]
    return {
        "m1": {"model": "OBJECT", "domain": DOMAIN, "aggregates": aggregates,
               "aggregate_associations": associations, "data_dictionaries": dicts},
        "m2": {"model": "BEHAVIOR", "domain": DOMAIN, "behaviors": behaviors},
        "m3": {"model": "RULE", "domain": DOMAIN, "rules": rules},
        "me": {"model": "EVENT", "domain": DOMAIN, "events": events},
        "m4": {"model": "SCENARIO", "domain": DOMAIN, "event_scenarios": scenarios},
        "m7": {"model": "REPORT", "domain": DOMAIN, "query_reports": reports},
    }


def run_obm(*args):
    cmd = [sys.executable, OBM, *args]
    print("+", " ".join(cmd))
    rc = subprocess.call(cmd)
    if rc != 0:
        sys.exit(rc)


def main():
    caps, nds, edges = nodes()
    save(os.path.join(HERE, "profile.md"), PROFILE)
    save(os.path.join(HERE, "config.json"), {
        "industry": INDUSTRY, "domain": DOMAIN, "createdAt": "2026-12-02",
    })
    save(os.path.join(HERE, "skeleton.json"), {
        "domain": DOMAIN, "industry": INDUSTRY, "capabilities": caps, "nodes": nds, "edges": edges,
    })
    parts = build_parts()
    pdir = os.path.join(HERE, "_parts")
    if os.path.isdir(pdir):
        shutil.rmtree(pdir)
    os.makedirs(pdir)
    for letter, data in parts.items():
        save(os.path.join(pdir, "%s-00.json" % letter), data)

    run_obm("init", HERE, "--industry", INDUSTRY, "--domain", DOMAIN, "--force")
    # init may wipe skeleton; rewrite
    save(os.path.join(HERE, "skeleton.json"), {
        "domain": DOMAIN, "industry": INDUSTRY, "capabilities": caps, "nodes": nds, "edges": edges,
    })
    save(os.path.join(HERE, "profile.md"), PROFILE)
    for letter, data in parts.items():
        save(os.path.join(pdir, "%s-00.json" % letter), data)

    run_obm("check", HERE, "--json")
    run_obm("merge", HERE)
    run_obm("quality", HERE)
    run_obm("toyaml", HERE)
    run_obm("render", HERE, "--title", "餐饮零售·保温取餐 本体模型")
    run_obm("selftest", HERE)

    dest = os.path.join(EXAMPLES, "docs", "ontology")
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    src_yaml = os.path.join(HERE, "yaml")
    for name in os.listdir(src_yaml):
        if name.endswith((".yaml", ".yml", ".html", ".json")):
            shutil.copy2(os.path.join(src_yaml, name), os.path.join(dest, name))
    qr = os.path.join(HERE, "quality-report.json")
    if os.path.isfile(qr):
        shutil.copy2(qr, os.path.join(dest, "quality-report.json"))
    print("copied ->", dest)


if __name__ == "__main__":
    main()
