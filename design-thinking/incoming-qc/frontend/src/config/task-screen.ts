/** 由 handoff 从切片/故事板生成。占位，不含业务逻辑。 */
export const taskScreen = {
  "product": "来料快检",
  "objectLabel": "判定草稿",
  "objectIdent": "Draft",
  "fields": [
    "id",
    "批次",
    "划痕建议",
    "status"
  ],
  "primaryAction": "保存一条「判定草稿」（字段：批次、划痕建议、status）",
  "roles": [
    {
      "id": "p1",
      "name": "质检员 老陈",
      "can": "在来料口把有划痕的料拦下来，并留下可追溯记录",
      "snapshot": "46 岁 · 机加车间来料口 · 上白班 · 每班过 80–120 件"
    }
  ],
  "screens": [
    {
      "id": "s-write",
      "path": "/task",
      "name": "写入",
      "purpose": "质检员拍照或选图",
      "action": "保存一条「判定草稿」（字段：批次、划痕建议、status）",
      "role": "质检员 老陈",
      "fields": [
        "批次",
        "划痕建议",
        "status"
      ],
      "empty": "还没有「判定草稿」。用主按钮新建一条。",
      "error": "必填字段不齐时不能保存，留在本页说明缺什么。",
      "src": "tables.slice · 未知系统只 mock",
      "assumed": false
    },
    {
      "id": "s-list",
      "path": "/task",
      "name": "列表",
      "purpose": "查记录",
      "action": "打开本班 / 当前「判定草稿」列表",
      "role": "质检员 老陈",
      "fields": [
        "批次",
        "划痕建议",
        "status"
      ],
      "empty": "当前没有「判定草稿」。空态说明谁该去写入。",
      "error": "加载失败时说明是 mock 或网络，允许重试。",
      "src": "tables.slice · 未知系统只 mock",
      "assumed": false
    },
    {
      "id": "s-ack",
      "path": "/task",
      "name": "确认",
      "purpose": "人确认入账或驳回",
      "action": "人确认入账或驳回",
      "role": "质检员 老陈",
      "fields": [
        "批次",
        "划痕建议",
        "status"
      ],
      "empty": "没有待确认的「判定草稿」。",
      "error": "识别失败则改手工填字段；未确认不得入账",
      "src": "tables.slice · 未知系统只 mock",
      "assumed": false
    },
    {
      "id": "s-fail",
      "path": "/task",
      "name": "失败兜底",
      "purpose": "识别失败则改手工填字段；未确认不得入账",
      "action": "识别失败则改手工填字段；未确认不得入账",
      "role": "质检员 老陈",
      "fields": [
        "批次",
        "划痕建议",
        "status"
      ],
      "empty": "—",
      "error": "识别失败则改手工填字段；未确认不得入账",
      "src": "切片失败/回滚",
      "assumed": false
    }
  ],
  "states": {
    "object": "判定草稿",
    "field": "status",
    "states": [
      "草稿",
      "已确认",
      "已驳回"
    ],
    "transitions": [
      "写入 / 生成 → 草稿",
      "人在页面点确认或点收到 → 已确认（Agent 不代点）",
      "人驳回 → 已驳回",
      "失败回滚：识别失败则改手工填字段；未确认不得入账"
    ],
    "src": "tables.slice · 未知系统只 mock"
  },
  "assumed": true
} as const;
