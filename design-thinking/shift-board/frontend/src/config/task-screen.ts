/** 由 handoff 从切片/故事板生成。占位，不含业务逻辑。 */
export const taskScreen = {
  "product": "班组交接板",
  "objectLabel": "未完项",
  "objectIdent": "OpenItem",
  "fields": [
    "id",
    "机台",
    "工单",
    "风险",
    "status"
  ],
  "primaryAction": "保存一条「未完项」（字段：机台、工单、风险、status）",
  "roles": [
    {
      "id": "p1",
      "name": "班组长 马姐",
      "can": "把本班未完、设备和待料情况一次交给夜班",
      "snapshot": "38 岁 · 离散机加车间 · 上白班带 12 人 · 交接只有 15 分钟"
    },
    {
      "id": "p2",
      "name": "夜班班长 老周",
      "can": "确认 / 点收到（页面上操作，Agent 不代点）",
      "snapshot": "51 岁 · 同车间夜班 · 带 9 人 · 不爱打字"
    }
  ],
  "screens": [
    {
      "id": "s-write",
      "path": "/task",
      "name": "写入",
      "purpose": "白班班中或班末写入一条未完（机台+工单+风险）",
      "action": "保存一条「未完项」（字段：机台、工单、风险、status）",
      "role": "班组长 马姐",
      "fields": [
        "机台",
        "工单",
        "风险",
        "status"
      ],
      "empty": "还没有「未完项」。用主按钮新建一条。",
      "error": "必填字段不齐时不能保存，留在本页说明缺什么。",
      "src": "tables.slice · 未知系统只 mock",
      "assumed": false
    },
    {
      "id": "s-list",
      "path": "/task",
      "name": "列表",
      "purpose": "夜班打开本班列表",
      "action": "打开本班 / 当前「未完项」列表",
      "role": "夜班班长 老周",
      "fields": [
        "机台",
        "工单",
        "风险",
        "status"
      ],
      "empty": "当前没有「未完项」。空态说明谁该去写入。",
      "error": "加载失败时说明是 mock 或网络，允许重试。",
      "src": "tables.slice · 未知系统只 mock",
      "assumed": false
    },
    {
      "id": "s-ack",
      "path": "/task",
      "name": "确认",
      "purpose": "点收到",
      "action": "点收到",
      "role": "夜班班长 老周",
      "fields": [
        "机台",
        "工单",
        "风险",
        "status"
      ],
      "empty": "没有待确认的「未完项」。",
      "error": "识别失败改回口头+纸卡；未收到不得记完成",
      "src": "tables.slice · 未知系统只 mock",
      "assumed": false
    },
    {
      "id": "s-fail",
      "path": "/task",
      "name": "失败兜底",
      "purpose": "识别失败改回口头+纸卡；未收到不得记完成",
      "action": "识别失败改回口头+纸卡；未收到不得记完成",
      "role": "班组长 马姐",
      "fields": [
        "机台",
        "工单",
        "风险",
        "status"
      ],
      "empty": "—",
      "error": "识别失败改回口头+纸卡；未收到不得记完成",
      "src": "切片失败/回滚",
      "assumed": false
    }
  ],
  "states": {
    "object": "未完项",
    "field": "status",
    "states": [
      "草稿",
      "已确认",
      "未交"
    ],
    "transitions": [
      "写入 / 生成 → 草稿",
      "人在页面点确认或点收到 → 已确认（Agent 不代点）",
      "未点收到或未完成定义 → 未交",
      "失败回滚：识别失败改回口头+纸卡；未收到不得记完成"
    ],
    "src": "tables.slice · 未知系统只 mock"
  },
  "assumed": false
} as const;
