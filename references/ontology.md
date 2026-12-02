# 可选本体：本技能内置 ontology-business-map

本 skill **内置**本体建模流水线（`vendor/ontology-business-map`，版本 1.0.0），不必另装邻接技能。企业梳理在切片之后，用户说「建本体」才跑。糊需求默认跳过。本体不是第九阶段，也不是 `core:1`。没有本体不挡开工。本包不做 Semantica。

## 何时问、何时跑

企业入口、`tables.slice` 已有选定机制 + 切片步骤之后，问一句：

> 切片已有一条链路。要不要在本技能里建领域本体？默认不建。说「建本体」才跑。

出现任一才跑：建本体 / 做本体 / 领域模型 / 本体建模 / 生成业务本体。

不要跑：

- 糊需求 / `meta.entry=oneshot`（除非用户明确要建）
- `meta.example=design-only`（clinic 这类）
- 切片还是空的
- 用户没说要建

用户说「先不要」→ `meta.ontology.status=skipped`，继续评测 / 开工。

## 流水线在哪

本体包路径：`<skill>/vendor/ontology-business-map/`（下称 `OBM`）。

1. 读 `OBM/SKILL.md`（阶段 0–6、校验门、字段口径）。
2. 字段真相：`OBM/schema/closed-fields.json`。
3. 工具链：`python3 OBM/scripts/obm.py`（`init` / `check` / `merge` / `quality` / `toyaml` / `render` / `selftest`）。
4. `toyaml` 与 `render` 需要 PyYAML。没有则你来执行 `python3 -m pip install pyyaml`，不要让用户装技能。

不要把六视角 YAML 折进 `project.json`。不要在本仓库另写一套本体流水线。

## 怎么喂

工作目录：`design-thinking/<项目>/ontology_<域码>/`（域码短英文，如 `repair`、`rd`）。不要建在 `pages/` 里。

喂给本体流水线的材料：

| 来源 | 怎么用 |
|---|---|
| `meta.challenge`、盒子名称 | 行业 + 业务域 |
| `tables.workflows` | 现状主流程 |
| `tables.outcome` 里 kind=非目标 | 写成画像「本域不建什么」 |
| `tables.slice` 选定机制 / 切片步骤 | V1 边界；图谱可以比切片大，开工包只收切片里出现的对象 |
| `sources/` | 复制进本体工作区 `docs/`（文件名原样） |

按 `OBM/SKILL.md` 跑完 check / merge / quality / toyaml / render / selftest。产物在工作区 `yaml/`。

然后：

1. 把 `yaml/*.yaml`、`yaml/ontology-graph.html`，以及工作区根上的 `quality-report.json`（若有）拷到项目 `docs/ontology/`（开工前就可以拷；开工时 `handoff.py` 会再拷一次）。
2. 写入 `meta.ontology`：`status=generated`，`workdir=ontology_<域码>`，`copiedTo=docs/ontology/`。
3. 重新渲染仪表盘。芯片显示「本体 · 已生成」。

## 写进开工包

`handoff.py` 发现本体产物就拷进 `docs/ontology/`，并在 `AGENTS.md` 写约束。没有产物则开工包里没有 `docs/ontology/`，也不要把「缺本体」写成缺口。

coding agent 必须遵守：

- 领域口径看 `docs/ontology/`（先打开 `ontology-graph.html`）
- **V1 只实现切片选定机制和切片步骤里出现的对象 / 行为**
- 不得铺满本体里的全部聚合（常见 15–30 个）
- 「本域不建什么」与结果约定的非目标合并；冲突时以切片和非目标为准
- 页面 / API / Agent 仍然只从 `tables.slice` 与 `tables.environment` 收口，本体不能发明预约页或行业模板

## 不要做的事

- 不要把六视角 YAML 折成又一张设计思维画布
- 不要用图谱替换 `tables.slice`
- 不要为了仪表盘变绿去跑全量本体，也不得铺满 15–30 个聚合再当 V1
- 不要在糊需求一次填核时自动跑本体
- 不要把没拷进 `docs/ontology/` 的工作区中间文件（`_parts/`、`merged/`）交给 coding agent
- 不要要求用户再安装一份 `ontology-business-map` 技能
