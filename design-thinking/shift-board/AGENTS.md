# 班组交接板

这是一个网页应用。空壳不是产品。本仓库聚焦从 idea 到把产品做出来，不涉及后续部署与维护。把下面整段交给写代码的 agent 即可。

## 目录结构与文件

- `@docs` 是开发要用的文档
- `@docs/idea.md` 是初始需求，由设计思维结果抽出
- `@docs/prd.md` 是产品需求，开发过程遵循它
- `@docs/draft-edited.md` 是关键处的详细设计（页面、API、对象、Agent）；**业务以这份为准**
- `@docs/tasks.md` 是主路径勾选清单
- `@docs/eval-contract.md` 是评测合同（未跑指标不进成功标准）
- `@docs/runbook.md` 是启动空壳与 mock 未知接口
- `@docs/test-cases.md` 是测试用例
- `@DESIGN.md` 是视觉与组件规范

## 技术栈

前后端分离，`@backend` 是后端，`@frontend` 是前端。

### 后端

Python、FastAPI、uv、SQLite。产品内 Agent 走后端，调用 SpaceXAI / xAI（`XAI_API_KEY`，`https://api.x.ai/v1`）。模型 id 从 https://docs.x.ai 现查，不要写死。

### 前端

React、Vite、TypeScript、Tailwind CSS、shadcn/ui、lucide-react。

## 主路径

- `/` 首页：讲清产品是什么、主操作入口。空壳不是产品。
- `/agent` Agent：用对话查询状态、给推荐；不提交写操作
- `/task` 主路径：白班班中或班末写入一条未完（机台+工单+风险）→ 夜班打开本班列表 → 点收到 → 按三条开机。失败：未点收到则记为未交，允许电话但不算完成。

按 `docs/tasks.md` 勾选顺序打通。不要另开预约页、取件页或其它行业模板页。

## 非目标

- 不要改 `pages/` 与 `project.json`（那是设计思维画布）
- 不要把空壳 `/` 与 `/agent` 当成已交付产品
- 不要按「下单 / 预约 / 开柜 / 菜单」等词发明行业页面或 Appointment / LockerCell
- 未跑或示例证据的必测指标不要当验收
- 不对接未知 MES 自动拉单；不做排班、工资、设备维修工单；Agent 不替班长点收到

## Mock

现场条件里系统或接口为未知、阻塞或拒绝访问：**只 mock**，禁止对接未确认的真实系统。细节见 `docs/runbook.md`。

## Agent

切片规定产品内 Agent **只读**（查询/推荐/解释）。写操作走页面主路径，不要添加写工具。

## 本体（可选）

领域口径见 `docs/ontology/`（先打开 `ontology-graph.html`）。
**V1 只实现切片选定机制和切片步骤里出现的对象 / 行为**，不要铺满本体里的全部聚合。
「本域不建什么」与结果约定的非目标合并；冲突时以切片和非目标为准。
页面 / API / Agent 仍只从切片和现场调查收口，本体不能发明行业页面。

## 产品设计

- 遵守 `@DESIGN.md`

## 复制给 coding agent

```
请根据本项目的 docs/prd.md、docs/draft-edited.md 实现产品。空壳不是产品。

frontend/ = Vite + React + TypeScript + Tailwind + shadcn/ui。
backend/ = FastAPI + uv + SQLite + 产品内 Agent。
先读 AGENTS.md、DESIGN.md、docs/idea.md、docs/prd.md、docs/draft-edited.md、docs/tasks.md、docs/eval-contract.md、docs/runbook.md，再改代码。
业务以 docs/draft-edited.md 为准。按第 4–8 节的页面、API、对象、Agent 工具落地。
第 11–13 节（切片、现场条件、未跑指标、试点）是约束：与第 4–8 节冲突时以 11–13 为准。
主路径按 docs/tasks.md。未跑或示例数据的指标不要当验收（见 docs/eval-contract.md）。
未知/阻塞/拒绝访问的系统或接口只 mock（见 docs/runbook.md），不要对接未确认的真实系统。
切片规定 Agent 只读，不要添加写工具。
不要按「下单/预约/开柜」发明行业页面。不要做成预约或取件，除非切片步骤就是这个。
前后端分离；浏览器只请求 /api；XAI_API_KEY 只放 backend/.env。
模型用 SpaceXAI/xAI（https://api.x.ai/v1），模型 id 从 https://docs.x.ai 现查，不要写死过期 id。
界面遵循 DESIGN.md。不要修改 pages/、project.json。
V1 数据用 SQLite。先打通主路径和 Agent 工具，再做美化。
若有 docs/ontology/：领域口径看图谱；V1 只实现切片里出现的对象/行为，不要铺满全部聚合。
```

## 产品
- 名称：班组交接板
- 一句话：三条就够，看见才算交过
- slug：`app-b95bbee6`

## 开工约束（覆盖空壳默认）

- 空壳（`/` 与 `/agent`）不是产品；主路径见 `docs/tasks.md`，评测见 `docs/eval-contract.md`，启动与 mock 见 `docs/runbook.md`。
- 现场条件里系统或接口为未知、阻塞或拒绝访问：本包只做软件 mock，禁止对接未确认的真实系统。
- 切片规定产品内 Agent 只读（推荐/查状态）；写操作走页面主路径，Agent 不提供写工具。
- 必测指标未跑或证据为示例：不进入 V1 验收，写入「仍是假设」。
- 页面 / API / Agent 工具按 `tables.slice` 与 `tables.environment` 收口，不要按「下单/预约/开柜」等关键词发明行业页面。

## 怎么跑空壳

见 `docs/runbook.md`。

```bash
cp backend/.env.example backend/.env   # 填 XAI_API_KEY 与 XAI_MODEL
cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000
cd frontend && npm install && npm run dev   # :5173，/api 已代理到 :8000
```
