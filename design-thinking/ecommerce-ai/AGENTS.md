# 拍板

这是一个网页应用。本仓库聚焦从 idea 到把产品做出来，不涉及后续部署与维护。把下面整段交给写代码的 agent 即可。

## 目录结构与文件

- `@docs` 是开发要用的文档
- `@docs/idea.md` 是初始需求，由设计思维结果抽出
- `@docs/prd.md` 是产品需求，开发过程遵循它
- `@docs/draft-edited.md` 是关键处的详细设计（页面、API、对象、Agent）
- `@docs/test-cases.md` 是测试用例
- `@DESIGN.md` 是视觉与组件规范

## 技术栈

前后端分离，`@backend` 是后端，`@frontend` 是前端。

### 后端

Python、FastAPI、uv、SQLite。产品内 Agent 走后端，调用 SpaceXAI / xAI（`XAI_API_KEY`，`https://api.x.ai/v1`）。模型 id 从 https://docs.x.ai 现查，不要写死。

### 前端

React、Vite、TypeScript、Tailwind CSS、shadcn/ui、lucide-react。

## 产品设计

- 遵守 `@DESIGN.md`

## 复制给 coding agent

```
请根据本项目的 docs/prd.md、docs/draft-edited.md 实现产品。

frontend/ = Vite + React + TypeScript + Tailwind + shadcn/ui。
backend/ = FastAPI + uv + SQLite + 产品内 Agent。
先读 AGENTS.md、DESIGN.md、docs/idea.md、docs/prd.md、docs/draft-edited.md，再改代码。
按 draft-edited.md 第 4–8 节的页面、API、对象、Agent 工具落地。
第 11–13 节（切片、现场条件、未跑指标、试点）是约束：与第 4–8 节冲突时以 11–13 为准。
未跑或示例数据的指标不要当验收。千牛/抖音/旺旺协议未知，只做 mock，不要对接真实店铺后台。
切片规定 Agent 只读，不要添加改价/发旺旺/下单工具。
V1 页面是待确认队列、详情、规矩卡片、/agent，不要做成预约或取件。
前后端分离；浏览器只请求 /api；XAI_API_KEY 只放 backend/.env。
模型用 SpaceXAI/xAI（https://api.x.ai/v1），模型 id 从 https://docs.x.ai 现查，不要写死过期 id。
界面遵循 DESIGN.md。不要修改 pages/、project.json。
V1 数据用 SQLite。先打通主路径和 Agent 工具，再做美化。
```

## 产品
- 名称：拍板
- 一句话：必须你点的，才出现在这一张清单上
- slug：`app-1a6e2e93`

## 开工约束（覆盖空壳默认）

- 现场条件里千牛/抖音/旺旺协议为未知或阻塞：本包只做软件 mock，禁止对接真实店铺后台、禁止代登录/代改价/代发消息。
- 切片规定产品内 Agent 只读（查待确认、解释、起草卡片）；确认/驳回/打勾走页面。不要添加写工具。
- 必测指标未跑或证据为示例：不进入 V1 验收，写入「仍是假设」。
- 页面 / API / Agent 工具按 `tables.slice` 收口为待确认队列，不要做成预约/取件。故事板只描述体验。
- 领域对象是 PendingItem 与 RuleCard，不是 Appointment。

## 怎么跑空壳

```bash
cp backend/.env.example backend/.env   # 填 XAI_API_KEY 与 XAI_MODEL
cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000
cd frontend && npm install && npm run dev   # :5173，/api 已代理到 :8000
```
