# 开工：PRD + Spec + 项目目录

用户**明确确认设计没问题**之后才进入本流程。本步把设计思维结果翻译成 coding agent 能直接动手的开工包，**不把产品写完**。

触发说法（同义）：没问题了 / 可以开工 / 出 spec / 出 PRD / 开始做应用 / 交给 coding agent。

## 你来执行（不要让用户跑命令）

```
python3 <skill>/scripts/handoff.py <project.json> [输出目录] [--force] [--continue]
```

默认输出到 `project.json` 所在目录。生成：

```
docs/idea.md           初始创意（从挑战 / 画像抽出）
docs/prd.md            产品需求：为什么做、做什么、不做、成功标准
docs/draft-edited.md   详细设计：页面、API、数据、产品内 Agent
docs/test-cases.md     从页面 / Agent / 指标抽出的测试
AGENTS.md              给 coding agent 的开工指令
README.md              怎么跑空壳
DESIGN.md              视觉与组件规范（Genesis）
frontend/              Vite + React + TypeScript + Tailwind + shadcn/ui（:5173，/api → :8000）
backend/               FastAPI + uv + SQLite + 产品内 Agent（:8000，密钥在服务端）
```

空壳只有 `/` 与 `/agent`。推断出的业务页面写在 `docs/draft-edited.md`，由 coding agent 补进 `frontend/`。

然后：

1. 打开生成的 `docs/prd.md`、`docs/draft-edited.md`，补全所有 `【待补】`。
2. 页面 / API / Agent 工具优先从 `tables.slice`（选定机制、切片步骤）和 `tables.environment` 收口，盒子原则与选中点子作补充，必须标「假设」。故事板分格是用户流程，不是产品页面；失败格做成对应页的错误态，不要按格拆路由。切片规定 Agent 只读时，Spec 不要求写工具。现场条件里硬件/协议为未知时，开锁与柜机只 mock。
3. 必测指标 `status=未跑` 或证据为示例/模拟的，写入「仍是假设」，不进 PRD 成功标准。不编造用户原话、数字、来源 URL。缺证据就写「未填写」或「假设」。
4. 把下面片段合并进 `project.json`，再 `--all` 渲染仪表盘。

```json
"handoff": {
  "generatedAt": "<脚本打印的时间>",
  "confirmedBy": "user",
  "files": ["docs/idea.md", "docs/prd.md", "docs/draft-edited.md", "docs/test-cases.md", "AGENTS.md", "README.md", "DESIGN.md", "frontend/", "backend/"]
}
```

5. 告诉用户这些路径，并给出可转发给 coding agent 的那段话（见根目录 `AGENTS.md`「复制给 coding agent」）。

已有 `frontend/`、`backend/` 时脚本不会覆盖已改文件；只有 `--force` 才重铺空壳。`AGENTS.md`、`DESIGN.md`、`README.md`、`docs/*.md` 每次都会重写，补全后的人工修改若需保留，先说明。纯中文产品名的 slug 为 `app-` + 名称 sha1 前 8 位，避免全部变成 `app`。

曾用旧布局生成过的项目会留下 `spec/` 和 `app/`；脚本不删除它们。新包写在仓库根目录的 `docs/`、`frontend/`、`backend/`。

有阻断缺口时脚本退出码 1、**不写文件**。把 ❌ 缺口告诉用户，请他补齐后重跑。只有用户说「我知道，先继续」才加 `--continue`。

## 入场条件

清单由 `dev/build.py` 根据 `tools.json` → `gates.handoffBlock` / 交付 `core:1` 生成。交付表为空只警告，不阻断。

<!-- gates:handoff:start -->
阻断缺口（缺任一则不生成）：

- 用户画像 `personas`
- PoV `define.pov`
- 丘吉尔矩阵至少 1 条 `selected: true`
- 盒子原则 `prototype.box`（名称、标语或已填内容）

降级提醒（仍生成，写入文档）：

- 移情图 `empathyMap`
- 故事板 `storyboard`（Spec 主路径会变弱）
- 候选工作流（现状，不是旅程） `tables.workflows`
- 结果与范围约定 `tables.outcome`
- 现场条件调查 `tables.environment`
- 纵向切片（可运行链路，不是分镜） `tables.slice`
- 验证指标与证据 `tables.evalMetrics`
- 试点范围与结果 `tables.pilot`
- 验收与移交 `tables.handover`
<!-- gates:handoff:end -->

交付表写入 PRD 第 11–13 节（工作流 / 结果约定 / 现场条件）、Spec 第 11–12 节（切片 / 指标）。Spec 第 13 节是试点 / 移交 / 改进，属于**开工后现场日志**，不进入本包 V1 验收。这些表同时约束第 4–8 节的页面 / API / Agent / 验收。方法见 `delivery.md`。空表不阻断开工。

未关闭的 `toVerify` 不阻断开工，必须原样写入 PRD / Spec 的「仍是假设」。

`prototype.plan.kind` 为 `physical` / `service` 时仍生成软件 V1 开工包，并在 Spec 注明「这是软件侧翻译」。

## 两份文档怎么分工

| | PRD（`docs/prd.md`） | 详细设计（`docs/draft-edited.md`） |
|---|---|---|
| 读者 | 人 + coding agent | coding agent |
| 写什么 | 谁、问题、V1 范围、非目标、成功标准 | 前端页面、后端 API、对象、Agent 角色与工具、验收 |
| 不写什么 | 目录结构、框架选型细节 | 新编用户故事（沿用 PRD / 画布） |

技术默认（用户没指定时）：前端 Vite + React + TypeScript + Tailwind + shadcn/ui（:5173）；后端 FastAPI + uv + SQLite（:8000）；产品内 Agent 走 FastAPI，SpaceXAI / xAI（`XAI_API_KEY`，`https://api.x.ai/v1`）。模型 id 从 https://docs.x.ai 现查，不写死。密钥写在 `backend/.env`（从 `backend/.env.example` 复制），不要打进前端。

## 产品内 Agent

Spec 必须写清：

- **角色**：帮主画像完成哪条 JTBD，不是通用聊天机器人
- **可调工具**：与后端领域 API 一一对应
- **禁区**：不代替用户确认不可逆操作；不编造库存/价格/医疗结论；不把密钥或他人数据说出来
- **失败**：工具失败时怎么说、怎么落到人工/客服

空壳里已有 `/agent` 页和 `POST /api/agent/chat`。coding agent 按 Spec 换成真正的领域工具。

## 质量

- PRD 的范围能从选中点子 + 盒子背面 + 切片选定机制核对
- Spec 每个页面有路径、目的、主操作、验收；页面是产品能力（默认 `/` 与 `/agent`），不是故事板分格
- 每条 API 有方法、路径、做什么、谁调用
- Agent 每个工具有对应 API，或切片已规定只读故不列出写工具
- 「仍是假设」包含未跑/示例证据的必测指标（除非用户已验证全部 `toVerify` 且指标已通过）
