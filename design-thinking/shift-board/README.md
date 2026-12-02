# 班组交接板

这是开工空壳，**不是产品**。未知或阻塞的系统/接口只 mock。按 `docs/draft-edited.md` 与 `docs/tasks.md` 把主路径做出来。

三条就够，看见才算交过

前端 Vite + React + TypeScript + Tailwind + shadcn/ui（:5173）。后端 FastAPI + uv + SQLite（:8000），产品内 Agent 走后端。
业务还没写完。按 `docs/prd.md` 与 `docs/draft-edited.md` 填，界面遵循 `DESIGN.md`。

## 本地启动

### 1. 启动后端

```bash
cd backend
cp .env.example .env   # 填 XAI_API_KEY 与 XAI_MODEL
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

后端地址：`http://127.0.0.1:8000`
API 文档：`http://127.0.0.1:8000/docs`

### 2. 启动前端

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

打开：`http://127.0.0.1:5173`

> Vite 已配置 `/api` 代理到 `http://127.0.0.1:8000`。

## 文档

- `docs/idea.md` 初始创意
- `docs/prd.md` 产品需求
- `docs/draft-edited.md` 页面 / API / 对象 / Agent
- `docs/tasks.md` 主路径勾选清单
- `docs/eval-contract.md` 评测合同（未跑指标不进成功标准）
- `docs/runbook.md` 启动空壳与 mock 未知接口
- `docs/test-cases.md` 测试用例
- `docs/ontology/` 领域本体（可选；V1 只实现切片里的对象）
- `AGENTS.md` 给 coding agent 的开工指令
- `DESIGN.md` 视觉规范

不要改 `pages/` 和 `project.json`（那是设计思维画布）。
