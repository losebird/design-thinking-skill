# Changelog

## 1.13.0 — 2026-12
### 开工包编译成同一份产品说明书
- 设计思维与 FDE 是同一条生产线：故事板 / 何时何地 / 失败格空了，就从切片生成并标假设，给人看一眼再开工。
- Spec 改名为 `docs/spec.md`：角色、逐屏（空态/失败）、对象状态机。`tasks.md` 按屏写给定/当/则。
- 空壳增加 `/task` 信息结构占位（`frontend/src/config/task-screen.ts`），不含业务逻辑。
- README 对齐：同一份开工包、按屏任务、`pack_compile.py`。

## 1.12.0 — 2026-12
### 开工包对象从切片步骤拆出来
- `handoff.py` 从切片步骤 / 选定机制原文拆主对象、字段、API、Agent 工具（如「未完项」→ `OpenItem` / `/api/open-items` / `list_open_items`）。
- 无切片仍是 `Item` + `/api/items`，标【待补】。不按「下单 / 预约 / 开柜」发明 `Order` / `Appointment` / `LockerCell`。
- 页面仍只有 `/` `/agent` `/task`。本体不进 V1 信息架构。
- README 写清开工闸门、切片长对象、来料快检 / 班组交接板 dogfood。

## 1.11.2 — 2026-12
### 八阶段可点、总览条子收细
- 仪表盘 / 工具总览单击某交付阶段：设为当前，并只列出该阶段画布；「显示全部工具」恢复全表。
- 总览八阶段改为细进度条 +「当前」角标，不再撑成整块色条。

## 1.11.1 — 2026-12
### 快餐柜 demo 挂已生成图谱
- `examples/ontology_locker/` 是保温取餐本体工作区；交付拷在 `examples/docs/ontology/`。
- 仪表盘芯片「本体 · 已生成」打开 `ontology-graph.html`。clinic / 糊需求金样仍未跑。
- 已生成芯片用青绿底白字加「→」，和其他灰描边芯片分开，一眼能看出能点开。
- 图谱可以比切片大；V1 仍只实现切片对象，不得铺满。

## 1.11.0 — 2026-12
### 本体流水线打进本技能
- 把 `ontology-business-map` 1.0.0 放进 `vendor/ontology-business-map/`。装设计思维即可建本体，不必再装邻接技能。
- 用户说「建本体」时读该目录 `SKILL.md`，用 `scripts/obm.py`。工作区仍是项目旁 `ontology_<域>/`，产物进开工包 `docs/ontology/`。
- `toyaml` / `render` 若缺 PyYAML，agent 自行 `pip install pyyaml`。
- 何时跑、V1 只跟切片、糊需求默认跳过：规则仍见 `references/ontology.md`。

## 1.10.0 — 2026-12
### 可选本体（第 5 刀）
- 企业切片后询问是否调用邻接技能 `ontology-business-map`；默认不建，不挡开工。糊需求不要自动跑。
- 新方法 `references/ontology.md`：何时问、怎么喂、产物进开工包 `docs/ontology/`。不改本体技能源码，不把六视角折成画布。
- `meta.ontology`：`none` / `skipped` / `generated`。缺产物只 ⚠️，不阻断开工。
- `handoff.py` 发现 `ontology_*/yaml/` 或 `docs/ontology/` 才拷 YAML + 图谱；`AGENTS.md` 写明 V1 只实现切片里的对象/行为，不得铺满全部聚合。
- 仪表盘 / 总览 / 现场核对显示「本体 · 未跑 / 已跳过 / 已生成」，不是第九阶段。
- `clinic.json` 仍不填交付表。不把 Semantica 搬进本仓库。

## 1.9.0 — 2026-12
### 两条入口写进 SKILL（第 4 刀）
- 企业梳理按八阶段停；糊需求一次填 12 张 `core:1` 假设（工作流候选、结果待确认、指标未跑、试点不要通过）。
- 触发：入口=糊需求，或用户说「直接做 / 一句话做出来 / 先做出来再改」，或只有一句话且没有资料。
- 填完 12 核后渲染、口播、**停住**；人说「开工」才跑 `handoff.py`。不要自动出包。
- 中途补访谈 / SOP 可切换 `meta.entry`。改成企业后，入选 / 已确认 / 通过必须补确认日志和 `sources/`，不要倒填假确认。
- 开工包在糊需求 / `generatedBy=ai` 时写明全是假设。金样 `examples/oneshot-seed.json`：一句话报修助手，validate 0 ❌，切片收成 `/task`，不发明 Appointment。
- 企业入口仍走设计思维，入场 ⚠️ 仍可「我知道，先继续」。`clinic.json` 仍不填交付表。

## 1.8.0 — 2026-12
### 企业证据（第 3 刀）
- 客户原件约定：项目目录 `sources/`（SOP / 纪要 / 截图）。只检查文件名+摘录，不做原件仓库或 PDF 预览。
- 入选工作流、已确认结果、现场「已确认」必须有确认日志对应行（谁、哪天、确认了什么）。没有记录 → `validate.py` ❌。技能不能替客户点头。
- 企业入口（`meta.entry=enterprise`）还须引用 `sources/` 下已有原件。糊需求没有原件仍可开工，包里写清全是假设。
- 指标 `status=通过` 的 `proof` 必须是仓库内已有文件路径，validate 检查文件存在。示例 / 空话仍 ❌。
- 试点/生产 `status=通过` 必须有用户授权原话（哪家店或哪个账号、可否写入）；切片写了回滚的，试点行也须写回滚。
- 金样 `smart-locker.json` 把未真正确认的范围/非目标从「已确认」改回「待确认」。`clinic.json` 仍不填交付表。
- 确认日志仍是 `core:2`；空表不挡开工。四条设计阻断与企业空切片/现场调查阻断不变。

## 1.7.0 — 2026-12
### 开工包收口（第 2 刀）
- 删除「下单 / 预约 / 开柜」关键词模板。页面、API、对象、Agent 只从 `tables.slice` 与 `tables.environment` 收口。
- 无切片时 Spec 标【待补】，不再发明 `/order`、Appointment、`/pickup`、LockerCell。
- 开工包增加 `docs/tasks.md`、`docs/eval-contract.md`、`docs/runbook.md`；`AGENTS.md` 写死主路径、非目标、mock、Agent 只读/可写、不要改 `pages/` 与 `project.json`。
- README / PRD 声明：空壳不是产品；未知或阻塞的系统/接口只 mock。
- 未跑或示例证据的必测指标仍不进 PRD 成功标准，改写入评测合同。
- 企业入口（`meta.entry=enterprise`）另阻断空切片表、空现场调查表（行可全是未知）。糊需求仍只警告。
- `clinic.json` 仍不填交付表。不原地重写 `design-thinking/ecommerce-ai/docs/`。

## 1.6.0 — 2026-12
### 八阶段可见、能停（第 1 刀）
- `meta.entry`：`enterprise`（企业梳理）/ `oneshot`（糊需求）；同一套画布，不是两套方法。
- `meta.deliveryStage`：发现 → 定义结果 → 现场调查 → 切片 → Eval → 试点 → 移交 → 改进。六阶段 `meta.phase` 不变。
- 仪表盘 / 总览增加八阶段条；导航增加「现场核对」。
- 新页 `field-check.html`：汇总未填、未知、待确认、未跑、阻塞。
- 确认日志 `tables.confirmations`（可选，core:2）；本刀只做骨架，入选/已确认硬门禁留第 3 刀。
- SKILL 首次多问入口；每轮口播带交付阶段和现场缺口。
- 不改 `handoff.py` 推断。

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
