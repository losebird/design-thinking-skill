# 工具索引：工具 → 页面 → 数据

渲染：`python3 scripts/render.py <模板> <数据.json> <输出.html> [--target 路径]`，或 `--all <数据.json> <目录>` 一次生成全部。`--all`：专用模板有数据才出页；已注册通用工具即使数据缺失也出空页（预设壳）；数据里多出来的未注册键仍按 `{tpl}-{key}.html` 生成。通用模板（board/table/radial）的预设见 `presets/`，用 `--list` 查看、`--preset boards.retro` 打印。数据只需写 `cards` / `rows` / `items`，预设会自动补齐列定义与说明。

<!-- tools:start（由 dev/build.py 根据 tools.json 生成，请勿手改） -->
| 阶段 | 工具 | 模板 / 输出文件 | 数据路径 | 方法 |
|---|---|---|---|---|
| 全程 | 项目仪表盘（入口） | dashboard / dashboard.html | 整个项目 | SKILL.md |
| 全程 | 项目总览 + 工具速查 | overview / overview.html | 整个项目 | 本文件 |
| 全程 | 现场核对 | field-check / field-check.html | 未知 / 待确认 / 未跑 / 阻塞 | SKILL.md |
| 共情 | 用户画像 Persona | persona / persona.html | `personas`、`personaSteps` | empathize.md §4 |
| 共情 | 移情图 Empathy Map | empathy-map / empathy-map.html | `empathyMap` | empathize.md §5 |
| 共情 | 顾客旅程图 | journey / journey.html | `journey` | empathize.md §6 |
| 共情 | Hook 上瘾模型 | hook / hook.html | `hook` | empathize.md §7 |
| 共情 | AEIOU 观察 | board / board-aeiou.html | `boards.aeiou` | empathize.md §3 |
| 共情 | 访谈提纲 | table / table-interview.html | `tables.interview` | empathize.md §2 |
| 共情 | AEIOU 问卷 | table / table-survey.html | `tables.survey` | empathize.md §3 |
| 共情 | 利益相关者地图 | radial / radial-stakeholders.html | `radials.stakeholders` | empathize.md §1 |
| 共情 | 极端 / 未来用户 | table / table-extremes.html | `tables.extremes` | empathize.md §8 |
| 共情 | 候选工作流（现状，不是旅程） | table / table-workflows.html | `tables.workflows` | delivery.md §1 |
| 原型 | 故事板 Storyboard | storyboard / storyboard.html | `storyboard` | prototype.md §1b |
| 原型 | 纵向切片（可运行链路，不是分镜） | table / table-slice.html | `tables.slice` | delivery.md §4 |
| 共情 | 竞品分析 | table / table-competitors.html | `tables.competitors` | empathize.md §9 |
| 共情 | 研究问题拆解 | research-query / research-query.html | `deskResearch.query` | desk-research.md §2.1 |
| 共情 | 来源管理板 | source-board / source-board.html | `deskResearch.sources` | desk-research.md §2.2 |
| 定义 | JTBD → PoV → HMW | pov / pov.html | `define` | define.md §3–6 |
| 定义 | 价值主张画布 | value-canvas / value-canvas.html | `valueCanvas` | define.md §2 |
| 定义 | 洞察聚类 | board / board-insights.html | `boards.insights` | define.md §1 |
| 定义 | 360 度视角 | radial / radial-view360.html | `radials.view360` | define.md §2 |
| 定义 | 九宫格 | board / board-ninegrid.html | `boards.ninegrid` | define.md §2 |
| 定义 | 雏菊图 | radial / radial-daisy.html | `radials.daisy` | define.md §2 |
| 定义 | 关键假设清单 | table / table-assumptions.html | `tables.assumptions` | define.md §2 |
| 定义 | 综合矩阵 | synthesis / synthesis.html | `deskResearch.synthesis` | desk-research.md §2.3 |
| 定义 | 研究空白 | gap-analysis / gap-analysis.html | `deskResearch.gaps` | desk-research.md §2.4 |
| 定义 | 研究报告 | research-report / research-report.html | `deskResearch.report` | desk-research.md §2.5 |
| 定义 | 结果与范围约定 | table / table-outcome.html | `tables.outcome` | delivery.md §2 |
| 定义 | 现场条件调查 | table / table-environment.html | `tables.environment` | delivery.md §3 |
| 构思 | 丘吉尔矩阵 | matrix / matrix.html | `ideate.matrix` | ideate.md §9 |
| 构思 | SCAMPER 奔驰法 | scamper / scamper.html | `ideate.scamper` | ideate.md §4 |
| 构思 | Crazy 8s | board / board-crazy8.html | `boards.crazy8` | ideate.md §3 |
| 构思 | 头脑风暴墙 | board / board-brainstorm.html | `boards.brainstorm` | ideate.md §3 |
| 构思 | 问题反转 | table / table-reversal.html | `tables.reversal` | ideate.md §5 |
| 构思 | 跨行业对标 | table / table-analogy.html | `tables.analogy` | ideate.md §6 |
| 构思 | 点子沟通表 | table / table-ideas.html | `tables.ideas` | ideate.md §8 |
| 原型 | 盒子原则 + 保真度 | box / box.html | `prototype` | prototype.md §2–4 |
| 原型 | 架子原则 | board / board-shelf.html | `boards.shelf` | prototype.md §5 |
| 原型 | 原型工作坊 | board / board-workshop.html | `boards.workshop` | prototype.md §6 |
| 原型 | MVP 画布 | board / board-mvp.html | `boards.mvp` | prototype.md §4 |
| 原型 | 服务蓝图 | table / table-blueprint.html | `tables.blueprint` | prototype.md §2 |
| 共情 | 用户研究计划 | research-plan / research-plan.html | `researchPlan` | empathize.md §12 |
| 测试 | A/B 测试 | ab-test / ab-test.html | `test.ab` | test.md §4 |
| 测试 | 测试计划 | table / table-testplan.html | `tables.testplan` | test.md §2 |
| 测试 | 反馈收集表 | board / board-feedback.html | `boards.feedback` | test.md §3 |
| 测试 | 试验表 | table / table-experiments.html | `tables.experiments` | test.md §5 |
| 测试 | 验证指标与证据 | table / table-evalMetrics.html | `tables.evalMetrics` | delivery.md §5 |
| 反思 | 确认日志 | table / table-confirmations.html | `tables.confirmations` | reflect.md §确认 |
| 反思 | 回溯板 | board / board-retro.html | `boards.retro` | reflect.md |
| 反思 | 试点范围与结果 | table / table-pilot.html | `tables.pilot` | delivery.md §6 |
| 反思 | 验收与移交 | table / table-handover.html | `tables.handover` | delivery.md §7 |
| 反思 | 改进排序 | board / board-improvement.html | `boards.improvement` | delivery.md §8 |
<!-- tools:end -->

只有方法、没有专门页面的：发言棒、正念、WH 问题（并入访谈提纲）、草图、理想原型、MVP。需要时可自建 `boards.<新key>` / `tables.<新key>`（自带 `title`、`columns`），通用模板同样能渲染。

八张交付画布挂在原六阶段上（方法见 `delivery.md`），不是新的 `meta.phase`。开工包不是画布工具：`python3 scripts/handoff.py project.json` 写出 `docs/`（idea / prd / spec / tasks / test-cases）、根目录 `AGENTS.md` / `README.md` / `DESIGN.md`、以及 `frontend/`（Vite，含 `/task` 占位）和 `backend/`（FastAPI + 产品内 Agent）（方法见 `handoff.md`）。入场 / 开工清单在 `tools.json` 的 `gates`，由 `dev/build.py` 写进 SKILL.md / delivery.md / handoff.md。有阻断缺口时退出且不写文件，用户说「我知道，先继续」时加 `--continue`。交付表为空只警告；有内容时约束页面 / API / Agent / 成功标准。`validate.py` 对入选无证据、通过无真实 proof、未知无原因、本地冒充试点打 ❌。可选字段 `handoff` 记录生成时间。`examples/clinic.json` 是设计画布示例，不含交付表。

可选本体：企业切片后可在本技能内建（方法 `ontology.md`，流水线 `vendor/ontology-business-map`）。产物在开工包 `docs/ontology/`。不是第 51 个工具，也不是第九阶段。糊需求默认不跑。没有本体不挡开工。不必另装技能。

## 数据格式速查
完整示例：`examples/smart-locker.json`；结构定义：`schema/project.schema.json`。所有列表项都带唯一 `id`（如 `"s1"`）。

```jsonc
{
  "meta": {"project": "项目名", "challenge": "设计挑战", "phase": "empathize|define|ideate|prototype|test|reflect",
           "macro": "diverge|pivot|converge", "generatedBy": "ai|mixed|human"},
  "personas": [{"id":"p1","name":"","avatar":"emoji","image":"图片URL","snapshot":"年龄 · 城市 · 职业 · 收入 · 家庭",
     "tags":[""],"jobs":{"functional":"","emotional":"","social":""},"pains":[{"id":"","text":""}],
     "behaviors":[{"time":"08:20","action":""}],"motivation":"","quote":"","imagePrompt":""}],
  "personaSteps": [{"done": true}],                       // 10 项，对应 10 步
  "empathyMap": {"personaId":"p1","view":"simple|full",
     "sees|hears|says|does|thinks|feels|pains|gains":[{"id":"s1","text":"","evidence":"quote|observed|inferred|assumed"}],
     "contradictions":[{"a":"s1","b":"d1","insight":""}],"coreInsight":"","toVerify":[""]},
  "journey": {"personaId":"p1","scenario":"","stages":[{"id":"","name":"","actions":"","touchpoints":"","thoughts":"",
     "emotion":-2,"pains":"","opportunities":""}]},       // emotion: -2..2
  "hook": {"product":"","trigger":{"external":"","internal":""},"action":{"behavior":"","ability":""},
     "reward":{"tribe":"","hunt":"","self":""},"investment":{"what":"","next":""},"bmat":{"m":3,"a":3,"t":3},
     "ethics":{"improves":"yes|no","selfUse":"yes|no"}},
  "define": {"insights":[{"id":"","text":"","votes":0,"selected":false}],
     "jtbd":{"situation":"","motivation":"","outcome":"","functional":"","emotional":"","social":""},
     "pov":{"format":"standard|story|storyPain|hmw","user":"","need":"","insight":"","benefit":"","pain":""},
     "hmw":[{"id":"","text":"","star":false}]},
  "ideate": {"scamper":{"subject":"","S":[{"id":"","text":"","star":false}],"C":[],"A":[],"M":[],"P":[],"E":[],"R":[]},
     "matrix":{"mode":"value|urgency","items":[{"id":"","from":"来源点子id","text":"","x":1,"y":1,"note":"依据/假设"}]}},
                                                          // x=可行性或紧迫 1-5, y=价值或影响 1-5
  "prototype": {"box":{"type":"问题盒子|解决方案盒子|项目盒子|流程盒子","logo":"emoji","name":"","slogan":"",
     "color":"blue|green|orange|red|purple|teal|pink|gray","benefits":[{"id":"","text":""}],"features":[{"id":"","text":""}],
     "who":"","which":"","when":"","where":"","why":"","price":"","company":""},
     "plan":{"kind":"physical|service|digital","fidelity":0,"learn":"","core":"","rules":[true,false,false]}},
  "test": {"ab":{"name":"","hypothesis":"","variable":"","metric":"","a":{"label":"","desc":"","n":0,"conv":0},
     "b":{"label":"","desc":"","n":0,"conv":0},"alpha":0.05,"power":0.8,"baseline":10,"mde":20}},
  "boards": {"<key>": {"cards": {"<列key>": [{"id":"","text":"","votes":0}]}, "actions":[{"id":"","text":"","owner":"","due":"YYYY-MM-DD","done":false}], "step":0}},
  "tables": {"<key>": {"rows": [{"id":"", "<列key>": "值"}]}},   // rows 也可写成 questions（如 survey）
  "radials": {"<key>": {"center":"", "items": [{"id":"","label":"","text":""}]}}   // items 也可写成 petals，格式相同
}
```
自定义看板/表格时补充：board `{title,en,intro,cols,columns:[{key,title,hint,color}],voting:{enabled,perPerson},timer:{minutes},steps:[],actionsEnabled}`；table `{title,en,intro,rowLabel,columns:[{key,label,type:"text|long|select|number|check|date",options,colors,width,placeholder}]}`。

### 交付表行字段
列定义在 `presets/tables.json` / `presets/boards.json`，数据只写 `rows` / `cards`。

| 路径 | 行字段 |
|---|---|
| `tables.workflows` | `name` 工作流 · `trigger` 谁何时触发 · `steps` 真实步骤 · `fallback` 回退 · `evidence` 原话/观察/推断/假设 · `source` · `disposition` 候选/入选/暂缓/排除 · `freq` 每日/每周/每月/偶发/未知 · `cost` 高/中/低/未知 · `stopCost` 高/中/低/未知 · `worth` |
| `tables.outcome` | `kind` 结果/范围/非目标/责任人/停止条件/基线 · `statement` · `evidence` · `owner` · `check` 如何验收 · `status` 待确认/已确认/阻塞 |
| `tables.environment` | `area` 数据/系统/接口/安全/组织 · `class` 公开/内部/敏感 · `finding` · `evidence` · `access` 允许/拒绝/未知/不适用 · `nAReason` · `gap` · `owner` · `status` 已确认/未知/不适用/阻塞 |
| `tables.slice` | `kind` 机制比较/选定机制/切片步骤/结果/风险 · `detail` · `evidence` · `status` 候选/已跑通/失败/待确认 · `rollback` |
| `tables.evalMetrics` | `metric` · `kind` 业务/接口/界面/AI/性能/安全 · `criterion` · `baseline` · `evalSet` · `required` · `source` · `status` 未跑/进行中/通过/警告/失败 · `proof` |
| `tables.pilot` | `category` 授权/集成/恢复/技术/业务/问题 · `summary` · `scope` 本地/沙箱/试点/生产 · `status` · `proof` · `owner` |
| `tables.handover` | `category` 发布/采用/验收/交付物/移交 · `summary` · `status` 待处理/通过/失败/阻塞 · `proof` · `owner` |
| `boards.improvement` | 四栏 `signal` / `change` / `impact` / `validate`，卡片 `{id,text,votes}` |
| `tables.confirmations` | `kind` 范围/非目标/切片/接口/责任人/工作流/试点/其他 · `what` 确认了什么 · `who` · `when` · `source` 须指向 `sources/` 原件 · `note` 摘录 |
