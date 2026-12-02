# 设计思维 Skill（AI 辅助 · 中文）

[![License: MIT](https://img.shields.io/badge/代码-MIT-blue.svg)](LICENSE)
[![Content: CC BY-NC-SA 4.0](https://img.shields.io/badge/内容-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE)
[![Tools](https://img.shields.io/badge/工具页面-50个-orange.svg)](references/tools-index.md)
[![Version](https://img.shields.io/badge/版本-1.13.0-green.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.8+-green.svg)]()

让 AI agent 带你走完设计思维全流程：**共情 → 定义视角 → 构思 → 原型 → 测试 → 反思**。每个步骤都会生成**可交互的图形化页面**，浏览器里打开即可，无需服务器。八张交付画布挂在这六个阶段上，共用同一份 `project.json` 和仪表盘。

本 skill **不把产品写完**。它是开工闸门：先把问题、范围、非目标、现场未知和谁签字梳清，再交给任意 coding agent。设计确认后说一句「开工」，得到 **PRD、`docs/spec.md`（角色 / 逐屏 / 状态机）、按屏任务、评测合同，以及前后端分离、带产品内 Agent 的空壳**。空壳不是产品；`/task` 已有信息结构占位，业务由 coding agent 按 spec 接上。

对 agent 说话即可，你不需要跑命令。填完 12 张核心、仪表盘变绿，都不等于开工。

---

## ✨ 能做什么

- **两条入口、同一套画布、同一份开工包**：企业梳理按八阶段停；糊需求一次填 12 张核心假设。故事板 / 何时何地 / 失败格空了就从切片生成并标假设，给人看一眼再问「开工」。入口只影响证据（假设 vs 已确认），不把包写瘦。中途补材料可切换入口
- **50 个工具页面**，挂在六个阶段上。其中 12 张是核心画布（设计 5 · 交付 7），仪表盘「下一步」按这条路径走：画像 / 移情 → 候选工作流 → PoV → 结果约定 / 现场调查 → 丘吉尔矩阵 → 盒子 → 纵向切片 → 验证指标 → 试点 / 移交
- **8 张交付画布**（候选工作流、结果与范围约定、现场条件调查、纵向切片、验证指标、试点、验收移交、改进排序）把发现→切片→试点写进同一套流程；方法见 `references/delivery.md`
- **项目仪表盘**（`dashboard.html`）显示设计思维六阶段、FDE 八阶段、现场缺口、下一步建议和开工入口；`field-check.html` 汇总未知 / 待确认 / 未跑 / 阻塞
- **页面间数据自动同步**：改任意页面，其他页面立刻更新
- **内置 AI 工作流**：每个工具有「复制给 AI」和「质量自评」；交付画布另有「让 AI 填充」
- **开工包**：`docs/`（idea / PRD / spec / 按屏任务 / 评测合同 / 运行手册 / 测试）、`AGENTS.md`、`DESIGN.md`，以及 `frontend/`（Vite + React + TypeScript，:5173）和 `backend/`（FastAPI + SQLite + 产品内 Agent，:8000）。空壳有 `/` `/agent` `/task`（`/task` 是信息结构占位）。对象名、字段、API、Agent 工具从切片步骤原文拆；故事板/逐屏/状态机从整条方法编译，空则标假设。不按「下单 / 预约 / 开柜」猜行业页
- **可选本体**：企业切片后可在本技能内建领域本体（内置 `vendor/ontology-business-map`），产物进 `docs/ontology/`。不必另装技能。默认不建，糊需求不自动跑；有图谱时 V1 仍只实现切片里的对象，不得铺满全部聚合
- 单文件 HTML，**离线可用**；支持深色模式与手机端

完整工具清单见 [`references/tools-index.md`](references/tools-index.md)。

---

## 🖼 页面预览

> 截图来自「智能快餐柜」示例（AI 假设数据，仅作演示）。本地可打开 `examples/demo/dashboard.html`。

### 项目仪表盘 — 统一入口

50 个工具的完成状态、核心 12 张（设计 5 · 交付 7）、FDE 八阶段条、现场缺口、开工包入口。

![项目仪表盘](docs/screenshots/dashboard.png)

### 现场核对 — 下周要问客户的清单

`field-check.html` 汇总未填、未知、待确认、未跑、阻塞。确认日志为空只作备忘、不挡开工；标了入选/已确认却没有日志会校验失败。

![现场核对](docs/screenshots/field-check.png)

### 项目总览 — 工具速查

六个阶段的微观 / 宏观循环，加上 FDE 八阶段条；可切换入口（企业梳理 / 糊需求）。单击某个交付阶段设为当前，并只列出该阶段画布。

![项目总览](docs/screenshots/overview.png)

### 交付画布

**候选工作流**：现在真实怎么做事（触发、步骤、回退、证据），和顾客旅程分开。

![候选工作流](docs/screenshots/table-workflows.png)

**纵向切片**：从输入到结果的最小可运行链路；故事板是体验分格，本表是切片与取舍。

![纵向切片](docs/screenshots/table-slice.png)

### 共情阶段

**用户画像**：10 步法画像画布，区分功能/情感/社交需求，附图片生成提示词。

![用户画像](docs/screenshots/persona.png)

**移情图**：Says / Thinks / Does / Feels 四象限，自动检测「说 vs 做」矛盾，提炼核心洞察。

![移情图](docs/screenshots/empathy-map.png)

**顾客旅程图**：分阶段行为 + 情绪曲线 + 机会点。

![顾客旅程图](docs/screenshots/journey.png)

### 定义阶段

**价值主张画布**：顾客任务/痛点/收益 ↔ 产品/止痛剂/增益，自动计算契合度，检测「自嗨功能」。

![价值主张画布](docs/screenshots/value-canvas.png)

### 构思阶段

**丘吉尔矩阵**：影响力 × 可行性 二维收敛，拖拽排序。

![丘吉尔矩阵](docs/screenshots/matrix.png)

**Crazy 8s**：8 分钟 8 个草图方案，内置计时器和投票。

![Crazy 8s](docs/screenshots/board-crazy8.png)

### 原型 / 测试阶段

**场景故事板**：用分镜呈现用户在具体情境中的经历，含情绪弧线和 Hook 阶段标注。

![场景故事板](docs/screenshots/storyboard.png)

**用户研究计划**：从假设清单到访谈提纲到分析框架，一键生成对应的 AI prompt。

![用户研究计划](docs/screenshots/research-plan.png)

### AI 辅助桌面研究

**来源管理板**：记录二手资料的出处、摘要、可信度与相关性；低可信来源自动标红。

![来源管理板](docs/screenshots/source-board.png)

**综合矩阵**：跨来源对比观点——共识 / 分歧 / 不确定，每条观点关联来源编号。

![综合矩阵](docs/screenshots/synthesis.png)

---

## 🚀 快速开始

### 安装

```bash
# Claude Code（全局）
mkdir -p ~/.claude/skills && git clone https://github.com/losebird/design-thinking-skill.git ~/.claude/skills/design-thinking

# Claude Code（项目内）
mkdir -p .claude/skills && git clone https://github.com/losebird/design-thinking-skill.git .claude/skills/design-thinking

# Codex / Grok / 其他支持 skills 的 agent
# 克隆到该 agent 文档说明的 skills 目录
```

> **不支持 skills 目录的 agent**：把 `SKILL.md` 内容粘贴为系统提示 / 项目说明，并确保 agent 能读取本文件夹。

### 使用

对 agent 说：

```
用设计思维帮我分析一个想法：给加班的上班族做一个智能快餐柜
```

agent 会先问四件事（一句话挑战、当前阶段、已有资料、企业梳理还是糊需求），再按入口走：

- **企业梳理**：写入 `project.json`，打开仪表盘，说「继续」按 12 张核心往下走；入场未齐时会停。
- **糊需求**（或你说「直接做 / 一句话做出来 / 先做出来再改」）：一次填 12 张核心假设；故事板等开工输入若空，从切片生成并标假设，渲染给人看一眼，然后停住。说「开工」才出包。

设计确认后说「开工」。填完 12 张核心不等于开工。

**你不需要运行任何命令。**

### 先看示例

| 示例 | 路径 | 说明 |
|---|---|---|
| 智能快餐柜 | [`examples/demo/dashboard.html`](examples/demo/dashboard.html) | 画布都有内容，含 8 张交付表；芯片「本体 · 已生成」打开图谱 |
| 社区医院慢病复诊 | [`examples/demo-clinic/dashboard.html`](examples/demo-clinic/dashboard.html) | 只含设计画布，交付表故意留空 |
| 糊需求金样 | [`examples/oneshot-seed.json`](examples/oneshot-seed.json) | 一句话报修助手：12 张核心全是假设，等人说开工 |
| 来料快检 | [`design-thinking/incoming-qc/`](design-thinking/incoming-qc/) | 糊需求 dogfood：判定草稿 → `/api/drafts` |
| 班组交接板 | [`design-thinking/shift-board/`](design-thinking/shift-board/) | 企业 dogfood：未完项（机台/工单/风险）+ 本体图谱 |
| 拍板（电商决策台） | [`design-thinking/ecommerce-ai/`](design-thinking/ecommerce-ai/) | 早期 dogfood：画布 + 开工包 |

---

## 📦 开工包长什么样

用户确认设计后，`scripts/handoff.py` 写到 `project.json` 所在目录：

```
docs/idea.md            初始创意
docs/prd.md             产品需求
docs/spec.md            详细设计：角色、逐屏、空态/失败、API、对象状态机
docs/tasks.md           按屏验收（给定 / 当 / 则）
docs/eval-contract.md   评测合同（未跑指标不进成功标准）
docs/runbook.md         启动空壳；未知系统只 mock
docs/test-cases.md      测试用例
docs/ontology/          可选：本技能内置本体 yaml + 图谱（用户说「建本体」才有）
AGENTS.md               给 coding agent 的开工指令
README.md               怎么跑空壳（空壳不是产品）
DESIGN.md               视觉与组件规范
frontend/               Vite + React + TypeScript + Tailwind + shadcn/ui（:5173）
backend/                FastAPI + uv + SQLite + 产品内 Agent（:8000）
```

空壳路由有 `/`、`/agent`、`/task`。`/task` 是逐屏信息结构占位。页面、对象、API、Agent 从切片与现场调查收口，写在 `docs/spec.md`；`docs/tasks.md` 按屏写给定/当/则。对象名和字段从切片步骤原文拆。故事板空则从切片生成 to-be 并标假设。无切片则标【待补】，不发明预约/取件页。`DESIGN.md` 约束视觉。没有本体不挡开工，也不建空的 `docs/ontology/`。密钥放在 `backend/.env`（仓库里只有 `.env.example`）。

阻断缺口（缺画像 / PoV / 矩阵选中点子 / 盒子）时默认不写文件。企业入口另阻断空切片表、空现场调查表（行可全是未知）。糊需求交付表为空只警告。用户说「我知道，先继续」时加 `--continue`。

---

## 📁 目录结构

```
SKILL.md                    agent 入口（安装后 agent 自动读取）
tools.json                  工具注册表（阶段、文件、数据路径、完成判断、入场/开工门禁）
README.md                   本文件
LICENSE                     MIT（代码）+ CC BY-NC-SA 4.0（内容）
CHANGELOG.md                版本记录

templates/                  交互模板（单文件 HTML；通用 board/table/radial 配合预设复用）
presets/                    看板 / 表格 / 环形图预设（含 8 张交付表列定义）

scripts/
  render.py                 渲染脚本（Python 标准库，agent 自动调用）
  validate.py               数据质量检查（含交付证据规则）
  handoff.py                用户确认后生成 PRD / spec / 前后端+Agent 空壳
  pack_compile.py           把故事板 / 角色 / 逐屏 / 状态机编译进开工包
  gates.py                  入场 / 核心 / 开工门禁的共享求值

assets/app-scaffold/        开工包空壳（Vite+React / FastAPI + Agent）

references/                 agent 读取的方法论与提示词
  empathize.md … reflect.md 六个阶段方法
  delivery.md               八张交付画布怎么挂、怎么填
  handoff.md                确认设计后如何生成开工包
  ontology.md               可选本体：何时跑、怎么喂、怎么进开工包
  desk-research.md          二手资料研究
  prompts.md                各工具提示词
  tools-index.md            工具与数据字段索引
  quality.md                评分标准与好坏示例

vendor/ontology-business-map/  内置本体流水线（画像 → 骨架 → 分片 → YAML + 图谱）

schema/project.schema.json  项目数据 JSON Schema

examples/
  smart-locker.json         智能快餐柜（含交付表 + 已生成本体）
  ontology_locker/          快餐柜本体工作区
  docs/ontology/            快餐柜图谱与 YAML（demo 芯片点这里）
  clinic.json               社区医院（只含设计画布）
  oneshot-seed.json         糊需求金样（12 张核心假设）
  demo/  demo-clinic/       对应渲染好的页面

design-thinking/<项目>/
  project.json pages/ docs/ …
  sources/                客户原件（企业；文件名+摘录）
  ontology_<域>/          可选本体工作区（用户说「建本体」才建）
  docs/ontology/          可选；yaml + ontology-graph.html

design-thinking/ecommerce-ai/  拍板 dogfood（画布 + 开工包）
design-thinking/incoming-qc/   来料快检（糊需求 dogfood）
design-thinking/shift-board/   班组交接板（企业 dogfood + 本体）

dev/                        开发用（使用本 skill 不需要关心）
```

---

## 🔄 工作流

```
你  →  "帮我分析XXX项目"  或  "直接做：业主拍张照片就能报修"
         ↓
Agent  →  问清挑战 / 阶段 / 已有资料 / 入口（能从这句话推断的不再问）
         ↓
         ┌─ 企业梳理：按阶段停，说「继续」沿 12 核往下走；切片后可问建本体（默认不建）
         └─ 糊需求：一次填 12 张核心假设（候选 / 待确认 / 未跑）；不要自动跑本体
         ↓
Agent  →  生成 project.json → validate → render → dashboard
         ↓
糊需求填完后停住；企业核心齐了再请你确认
         ↓
你  →  「没问题了，开工」（填完 12 核不等于开工）
         ↓
Agent  →  运行 scripts/handoff.py
         ↓
         docs/ + AGENTS.md + DESIGN.md + frontend/ + backend/
         （若已建本体：再加 docs/ontology/）
         ↓
你  →  把 AGENTS.md 交给 coding agent 做产品
```

---

## 🚪 三张清单

`tools.json` 的 `gates` 是唯一来源。三者不是同一张表：

| 清单 | 口径 | 效果 |
|---|---|---|
| **核心** `core:1` | 12 张（设计 5 · 交付 7） | 仪表盘下一步、进度条、SKILL 核心画布 |
| **阶段入场** `gates.enter` | 进入下一阶段前建议补齐 | ⚠️，用户说「我知道，先继续」可跳过 |
| **开工阻断** `gates.handoffBlock` | 画像、PoV、选中点子、盒子 | 缺任一则 `handoff.py` 不写文件 |
| **企业额外阻断** `gates.handoffBlockEnterprise` | 切片表、现场调查表 | 仅 `meta.entry=enterprise`；行可全是未知 |

糊需求与未选入口：交付核心为空只警告、仍可开工。糊需求的推荐走法是一次填 12 张核心假设再等人说开工，不是空表出包。企业入口缺切片或现场调查则阻断。现场调查是进入构思前的额外入场；切片在进入测试前；验证指标在进入反思前。中途补材料可切换入口。可选本体不是第四张清单，也不是第九阶段；没有本体不挡开工。

---

## 🛠 高级用法

```bash
# 手动渲染全部页面（已注册通用工具即使数据缺失也出空页）
python3 scripts/render.py --all examples/smart-locker.json out/

# 渲染单个页面
python3 scripts/render.py persona examples/smart-locker.json out/persona.html

# 查看可用模板和预设
python3 scripts/render.py --list
python3 scripts/render.py --preset tables.experiments

# 数据质量检查
python3 scripts/validate.py examples/smart-locker.json

# 用户确认设计后：生成 PRD / Spec / 项目空壳（默认写到 JSON 所在目录）
python3 scripts/handoff.py examples/smart-locker.json /tmp/locker-handoff
# 有阻断缺口时退出且不写文件；用户说「我知道，先继续」时加 --continue

# 开发：修改模板源码后构建
python3 dev/build.py

# 开发：Playwright 全量截图检查（需要 Node.js + Playwright）
node dev/check.mjs ./screenshots
```

---

## 📌 设计原则

1. **你生成的一切都是假设**，直到被真实用户验证——每个工具都有 `toVerify` 清单
2. **方案不是需求**——需求、痛点、PoV 中出现具体功能词时自动提醒
3. **区分证据来源**——`quote` 原话 / `observed` 观察 / `inferred` 推断 / `assumed` 假设；入选须有原话/观察和确认日志；企业入口引用 `sources/` 原件；指标通过的 proof 须是已有文件（`validate.py` ❌）
4. **未知就写未知**——接口、权限、试点不要为过关改成已确认；本地演练不要标成试点/生产通过；试点/生产通过须有授权原话
5. **Hook 模型伦理检查**——目标是帮用户养成他们自己想要的习惯，拒绝操纵式设计
6. **用户是主角**——关键取舍交给用户决定，agent 给选项和理由
7. **空壳不是产品**——开工包把范围和未知写清，交给 coding agent；本 skill 不生成可上线应用

---

## 📚 来源与致谢

- 主要基于 Michael Lewrick 等著 *The Design Thinking Playbook*（Wiley, 2018）
- Hook 模型出自 Nir Eyal《Hooked》；JTBD 由 Clayton Christensen 等人推广
- 交付画布的八个阶段来自 FDE 交付实践，嵌进原有六阶段流程
- 对原讲义的几处勘误：移情图中「看」应对应 Sees；SCAMPER 的 R 应为 Rearrange（重组）

---

## 📄 许可

双许可授权：

| 部分 | 许可 |
|---|---|
| 代码（scripts、templates、dev、schema、presets） | [MIT License](LICENSE) |
| 文档与内容（SKILL.md、README、references、examples） | [CC BY-NC-SA 4.0](LICENSE) |
