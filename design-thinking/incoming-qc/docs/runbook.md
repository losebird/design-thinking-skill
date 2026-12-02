# 运行手册 · 来料快检

空壳不是产品。本手册说明如何把空壳跑起来，以及未知系统如何 mock。生成时间 2026-12-02T13:25:23。

## 1. 启动空壳

```bash
cp backend/.env.example backend/.env   # 填 XAI_API_KEY 与 XAI_MODEL
cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000
cd frontend && npm install && npm run dev   # :5173，/api 已代理到 :8000
```

打开 `http://127.0.0.1:5173`。已有 `/`、`/agent`、`/task`（占位）。按 `docs/spec.md` 与 `docs/tasks.md` 把 `/task` 接上业务。

## 2. 必须 mock 的现场条件

下列行在 V1 **只 mock**，禁止对接真实系统：

| 类别 | 发现 | 访问 | 缺口 | 状态 |
|---|---|---|---|---|
| 系统 | 来料 MES / 质检后台未确认 | 未知 | 缺系统名与接口文档；V1 只 mock | 未知 |
| 组织 | 谁有权确认入账尚未指定 | 未知 | 缺确认人 | 未知 |

## 3. 禁止

- 不要改 `pages/` 与 `project.json`
- 不要把空壳当成已交付产品
- 不要按「下单 / 预约 / 开柜」等词发明行业页面
- 未知、阻塞、拒绝访问的系统或接口禁止真实对接
- 试点/生产通过须有用户授权原话（哪家店或哪个账号、可否写入）；切片写了回滚的，试点行也须写回滚
