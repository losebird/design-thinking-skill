# Changelog

## 1.5.1 — 2026-12
### 交付画布审查项收口
- README 对齐当前能力：核心 12 张、交付画布、HackMate 开工包、拍板示例；仪表盘 / 总览 / 工作流 / 切片截图重拍。
- 「复制给 AI」按路径嵌套，只带本页键（`tables.workflows` 不再整表 `tables`）。
- 8 张交付画布页内可「让 AI 填充」和「质量审查」；`prompts.md` 试点/移交/改进拆成三条，各带 JSON 骨架。
- `quality.md` 给每张交付表补好/坏例子；`tools-index.md` 补交付行字段。
- 表格 TINT 增加 teal；第一数据列 sticky。仪表盘名称区分旅程 vs 工作流、故事板 vs 切片。
- 现场调查增加分级 / 访问 / nAReason；额外入场从进入原型前改为进入构思前（仍可跳过）。结果约定增加「基线」；切片增加回滚；指标增加基线与评测集；工作流增加频率/成本/停做代价。
- Spec §13 标明开工后现场日志。阶段文件补上填表步骤。`clinic.json` 仍不填交付表。

## 1.5.0 — 2026-12
### 开工包改为 HackMate 形目录，Agent 留在 FastAPI
- `scripts/handoff.py` 写出 `docs/idea.md`、`docs/prd.md`、`docs/draft-edited.md`、`docs/test-cases.md`，以及根目录 `AGENTS.md` / `README.md` / `DESIGN.md`。
- 空壳改为仓库根目录的 `frontend/`（Vite + React + TypeScript + Tailwind + shadcn/ui，:5173）和 `backend/`（FastAPI + uv + SQLite，:8000）。产品内 Agent 仍走 `POST /api/agent/chat`，密钥在 `backend/.env`。
- 空壳只有 `/` 与 `/agent`；推断页面写在 `docs/draft-edited.md`，不预写业务路由。
- 不再生成 `spec/` 与 `app/`。旧项目里已有的这两处目录脚本不删。
- 文档、仪表盘开工文案、`assets/app-scaffold/` 同步这套布局。

## 1.4.5 — 2026-12
### `--all` 为空的已注册通用工具出页
- `render.py --all` 为 `tools.json` 里所有 board / table / radial 工具生成页面，即使 `project.json` 还没有对应键。空页用预设列和 intro（例如工作流「不要把方案写成现状」），表格显示「还没有内容」。
- 数据里多出来的未注册键仍出 `{tpl}-{key}.html`。专用模板（画像、盒子等）仍是有数据才出页。
- 仪表盘「打开空白页」和下一步「打开」因此不再 404。空壳不算已填，validate / 开工门禁不变。
- `examples/clinic.json` 仍不填交付表；重渲后 `demo-clinic` 多出空的交付画布 HTML。

## 1.4.4 — 2026-12
### 门禁表收口到 tools.json
- `tools.json` 增加 `gates`：阶段入场、开工阻断 4 条、开工警告（移情图/故事板 + 7 张交付核心）。`validate.py`、`handoff.py`、`dev/build.py` 都读这一份。
- SKILL 核心画布 = `core:1`（12 张）。入场条件可以包含非核心工具（发散工具、测试计划）。交付核心为空仍只警告、不阻断开工。
- `examples/clinic.json` 标明为设计画布示例，不补交付表。

## 1.4.3 — 2026-12
### 交付证据规则进 validate
- `validate.py` 对交付表做 ❌：`disposition=入选` 须有原话/观察和来源（`generatedBy=ai` 不能靠编造的原话入选）；`status=通过` 须有非示例 proof；`未知/不适用` 须写原因；试点/生产不得用本地或示例证据标通过。
- 阶段入场把「只有 columns 的空壳表」和「只有 id 的行」视为未填。
- 示例 `smart-locker.json`：工作流入选改为候选，示例 A/B 指标改为警告，移交摘要不再写「指标通过」。

## 1.4.2 — 2026-12
### 仪表盘下一步跟 core:1
- 「下一步建议」按 `tools.json` 的 12 个核心工具穿插交付画布（画像/移情 → 工作流 → PoV → 结果约定/现场调查 → 矩阵 → 盒子 → 切片 → 指标 → 试点/移交），不再在矩阵+MVP 后直接推开工。
- 进度条按每阶段核心工具计数；摘要区分「设计 5 · 交付 7」。核心未齐时开工区写 ⚠️ 缺项，不写「核心已齐」。
- `dev/build.py` 把 `method` 注入页面注册表，总览给交付画布打「交付」标记。下一步标题只剥中文名后的英文后缀（`用户画像 Persona` → `用户画像`）；缺页的交付画布不放「打开」链接。

## 1.4.1 — 2026-12
### 开工包读交付表
- `infer_screens` / `infer_apis` / `infer_objects` / `infer_tools` 读取 `tables.slice` 与 `tables.environment`：切片规定 Agent 只读则不强制写工具；硬件/协议未知则柜机开锁只 mock。
- 推断不再用故事板用词猜路由（避免把「取药」收成储物柜取件页）。
- PRD 成功标准只收必测指标里证据真实的「通过」；未跑或示例数据写入「仍是假设」。
- Spec 第 0 / 8 节与 `AGENTS.md` 复制段声明：第 11–13 节是约束，冲突时覆盖第 4–8 节。

## 1.4.0 — 2026-12
### 交付画布
- 把 FDE 八阶段嵌进原有六阶段：新增 8 张画布（候选工作流、结果与范围约定、现场条件调查、机制选择与纵向切片、验证指标与证据、试点范围与结果、验收与移交、改进排序），工具数 41 → 49。
- 方法见 `references/delivery.md`。不新增 `meta.phase`，不搬工作台 Web / Semantica / 挖掘实验室。
- 进入原型 / 测试 / 反思时，validate 对现场条件、切片、验证指标给出 ⚠️（可「我知道，先继续」）。
- 开工包把交付表写入 PRD 第 11–13 节、Spec 第 11–13 节；这些表为空只警告、不阻断。
- 示例 `examples/smart-locker.json` 补了八张交付画布的示范行（未知保持未知，本地演练不冒充试点），并重渲 `examples/demo/`。

## 1.3.0 — 2026-12
### 开工包
- 用户确认设计后，`scripts/handoff.py` 生成 `spec/PRD.md`、`spec/SPEC.md`、`spec/AGENTS.md`，并复制前后端分离、带产品内 Agent 的空壳到 `app/`。
- 新增 `references/handoff.md`、`assets/app-scaffold/`；仪表盘增加开工包入口。
- `project.json` 增加可选字段 `handoff`。
- Spec 页面按产品能力推断（默认 `/`、`/agent`，需要时加预订/取件/偏好），故事板分格不再变成路由。
- 纯中文产品名生成稳定 slug `app-<sha1 前 8 位>`，不再全部落到 `app`。
- 阻断缺口（画像、PoV、选中点子、盒子）时默认退出码 1 且不写文件；用户说「我知道，先继续」时加 `--continue`。

## 1.2.0 — 2025-07
### 功能增强
- **#7 复制给 AI 精简**：「复制给 AI」只发本页路径数据 + meta，减少发给 AI 的 token；dashboard/overview 仍含完整数据。
- **#8 validate 增强**：新增 `researchPlan` 结构校验（假设 risk/selected、招募 n/mode/criteria.type、脚本 type/close 告警、main 为空提醒）；`SOL` 方案词检查支持 `meta.domainTerms` 白名单。
- **#9 out() 精简**：导出时裁剪空结构（null/""/[]/{}，保留 0/false）；`meta._vchecked` 改存 localStorage，不再污染 JSON 导出。
- **#10 无障碍**：`ed()` 新增 `role="textbox"`、`aria-multiline`、`aria-label`；dashboard/research-plan 的裸 `navigator.clipboard` 调用统一改用 `DT.copy()`。
- **#11 CI**：新增 `.github/workflows/check.yml`（build 自检、validate、render、XSS 注入、页面结构检查）；`render.py --all` 自动清理过期 HTML；新增 `dev/xss.py`；check.mjs 支持多目录参数。

## 1.1.0 — 2025-07
### 架构重构
- 新建根目录 `tools.json` 作为 41 个工具的唯一注册表（phases + tools）。
- `_base.js` 中 PATHS/TOPS 由注册表派生；`build.py` 注入注册表、自检、同步工具数。
- dashboard/overview 工具卡片从注册表驱动；render.py/validate.py 的 PAGES/KNOWN_TOP 也从注册表读取。
- 文档：empathize/define/prompts/README 更新，刷新截图。

## 1.0.0 — 2025-07
### 初始版本
- 5 个桌面研究页面（research-query / source-board / synthesis / gap-analysis / research-report）。
- `deskResearch` schema、validate 检查、dashboard/overview 接入。
- `_base.js` 新增 `aiPanel/ctx/srcPick`；`importData` 深度合并。
