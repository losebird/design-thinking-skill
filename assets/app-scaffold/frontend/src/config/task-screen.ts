/** 占位默认。handoff 会按项目重写此文件。 */
export const taskScreen = {
  product: "__PROJECT_NAME__",
  objectLabel: "主路径对象",
  objectIdent: "Item",
  fields: ["id", "title", "status"],
  primaryAction: "完成主路径",
  roles: [{ id: "p1", name: "主用户", can: "走主路径", snapshot: "" }],
  screens: [
    {
      id: "s-main",
      path: "/task",
      name: "主路径",
      purpose: "【待补】按 docs/spec.md 填写",
      action: "完成主操作",
      role: "主用户",
      fields: ["id", "status"],
      empty: "还没有内容。",
      error: "失败时不要假装完成。",
      src: "空壳默认",
      assumed: true,
    },
  ],
  states: {
    object: "主路径对象",
    field: "status",
    states: ["草稿", "已提交"],
    transitions: ["写入 → 草稿", "提交 → 已提交"],
    src: "空壳默认",
  },
  assumed: true,
} as const;
