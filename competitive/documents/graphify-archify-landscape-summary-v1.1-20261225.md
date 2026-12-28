---
name: graphify-archify-landscape
title: graphify 与 archify 定位对比及同类项目图谱
description: graphify 指令画像解读、graphify 与 archify 的能力边界对比、drawio-skill 三方对照、五类同类高星项目盘点与选型建议
topic: graphify-archify-landscape
type: summary
version: 1.1
date: 2026-12-25
author: TRAE (DeepSeek-V4.1-Flash)
tags: [graphify, archify, drawio-skill, code-graph, agent-skill, landscape]
---

# graphify 与 archify 定位对比及同类项目图谱 v1.1

> 本文回答四个问题：`git-cloner info --ai` 的输出该怎么读、graphify 到底解决什么问题、graphify 与 archify 是竞品还是互补、drawio-skill 又补上了哪块能力，以及同一垂直方向上还有哪些值得关注的开源项目。
> 覆盖范围：项目画像解读、功能定位、能力对比、同类生态盘点与选型建议；不包含三套工具的源码级架构拆解。

## 1. 功能概述与核心结论

graphify 与 archify 都面向 AI 编程助手，都以“仓库理解”为入口，但分处数据、表达与维护三个位置。

- **graphify 是数据层与检索层**：把代码、文档、SQL、配置、PDF、音视频编译成一张可持久查询的知识图，价值在“反复查询而不是反复读文件”。
- **archify 是表达层与交付层**：把想法、文档或仓库证据变成经过校验的交互式图与一页解答，价值在“一次讲清楚并且可评审”。
- **drawio-skill 是维护层与资产层**：把描述、代码、IaC、Schema 变成可编辑的 `.drawio` 模型，价值在“代码演进后图还能同步、能测试、能交接”。
- **三者不是替代关系**：graphify 缺策展式视觉与交付校验，archify 缺持久图索引与增量查询，drawio-skill 缺语料级知识图与叙事型交互；组合使用可以覆盖“事实底座 → 可维护模型 → 可视化交付”的完整链路。

## 2. graphify 指令输出解读

`git-cloner info https://github.com/Graphify-Labs/graphify --ai` 做的是**仓库元数据抓取加 Agent 摘要**，不是架构分析。
输出字段的准确含义如下。

| 字段 | 实测值 | 含义与注意事项 |
|:--|:--|:--|
| GitHub | Graphify-Labs/graphify | 规范化后的仓库地址 |
| 本地 | `~/CodeSpace/git-cloner/Graphify-Labs-graphify` | 克隆位置，命名规则为 `owner-repo` |
| 语言 | Python | 仓库主语言，依据文件扩展名统计 |
| Stars / Forks | 164,686 / 15,913 | 社区规模信号，不等于技术质量 |
| Watchers | 447 | 订阅数，与 star 不同；GitHub API 的 `watchers_count` 实际等于 star |
| Open issues | 2,063 | 未关闭 issue，含讨论与误报 |
| License | Apache-2.0 | 允许商用与修改，需保留声明 |
| 最后提交 | 2026-12-23 | 当前分支最新提交日期 |
| 克隆时间 | 2026-12-25 09:12 | 本地快照时点 |
| 规模 | 约 1,477 个文件 | **按“文件数 × 1KB”估算，不是磁盘实测体积** |
| 分支 | v8（默认）/ git-cloner | 默认分支与当前检出分支 |
| 与远端 | 落后 0 提交，无冲突 | 当前分支与 origin 同步 |

读取该输出时有两个常见误判。

- **star 数存在时点差异**：命令报告 164,686，同日 GitHub API 返回 159,449，说明两次读取时间不同；引用时必须标注日期。
- **文件数只是量级**：仓库内 `tests/` 下有数百个测试目录，测试与语料占比很高，不能据此推断有效代码规模。

## 3. graphify 功能定位

一句话：**把任意语料编译成可持久查询的知识图，让 Agent 用图查询代替 grep 和逐文件阅读。**

### 三层输入与处理管道

| 输入类型 | 处理方式 | 是否调用 LLM | 说明 |
|:--|:--|:--|:--|
| 代码 | tree-sitter AST | 否 | 约 40 种语言，确定性、零 API 成本 |
| 音视频 | faster-whisper 本地转写 | 否 | 用高连接度节点为转写提示播种 |
| 文档 / PDF / 图片 | 宿主 Agent 子代理或 Gemini、OpenAI、Ollama 等后端 | 是 | 语义抽取，消耗 token |

处理链为 `detect → extract → build → cluster → analyze → report → export`。
代码与语义两条通道可以并行，最终合并成一张 NetworkX 图。

### 产物与查询接口

```text
graphify-out/
├── graph.html       力导向知识图，可点击、过滤、搜索
├── GRAPH_REPORT.md  高连接节点、子系统、意外连接、建议问题
└── graph.json       持久图（node-link 格式），后续查询不再读原文件
```

查询能力由三条命令构成。

```bash
graphify query "what connects auth to the database?"   # 返回相关子图
graphify path "UserService" "DatabasePool"             # 求两个概念的最短路径
graphify explain "RateLimiter"                         # 解释单个节点及其连接
```

同一能力可通过 MCP 暴露给任意 Agent，也支持 `--watch` 监听重建与 git hook 常驻。

### 机制特征

- **每条边都有置信标签**：`EXTRACTED`（源码显式）、`INFERRED`（解析推断，带 0–1 分数）、`AMBIGUOUS`（待人工复核）。
- **不是向量库**：没有 embedding，靠图结构与 `semantically_similar_to` 边做 Leiden 社区聚类。
- **增量与缓存**：按内容 SHA-256 指纹跳过未变文件，支持增量更新与变更监听。
- **多出口**：HTML、Markdown 报告、SVG、GraphML、Cypher（Neo4j / FalkorDB）、Obsidian、Wiki、Mermaid callflow。

### 产品形态

开源 CLI 加 20 多个助手的 Skill 安装，上层是商业化的 `app.graphify.com`，主打跨仓库、常驻图与 SDLC 评审。
官方基准宣称 recall@10 为 0.497、单次查询 token 降低 71.5 倍；这些是厂商自测数据，未独立复现，引用时应标注“官方宣称”。

## 4. graphify 与 archify 对比

### 能力对照

| 维度 | graphify | archify |
|:--|:--|:--|
| 一句话定位 | 代码库、文档、音视频 → 可查询知识图 | 想法、文档、仓库 → 经校验的交互式图与一页解答 |
| 核心抽象 | 节点为符号或概念；边为关系加置信度 | Typed JSON IR：组件、关系、边界、证据、布局 |
| 输入 | 代码、SQL、配置、PDF、图片、音视频 | 自然语言描述、文档、固定 commit 的仓库证据 |
| 解析方式 | 自建 tree-sitter AST 引擎，约 40 种语言 | Agent 取证并编写 IR；Code Analysis 另带 8 语言静态诊断 |
| 主要产物 | `graph.json`、`graph.html`、`GRAPH_REPORT.md` | 10 类图的自包含 HTML、Explainer、SVG、Excalidraw、PPTX、Story 视频 |
| 交互能力 | 力导向浏览、过滤、搜索、query/path/explain | Focus、Route、Reach、Lens、源码证据卡、下钻、Story 播放、离线直改 |
| 持久化 | 图持久化、增量缓存、watch、git hook | 每个产物独立 HTML，重跑需重新取证与 finalize |
| 信任模型 | 数据溯源：EXTRACTED / INFERRED / AMBIGUOUS | 产物完整性：Schema 校验、四道交付门、原子替换、browser-check |
| 查询能力 | 强：子图检索、最短路径、概念解释、MCP | 弱：面向阅读与讲述，不是查询引擎 |
| 视觉质量 | 自动布局，结构正确优先 | 布局候选评分、路由与重叠检查，展示质量优先 |
| 生态 | 20 多个助手、MCP、Neo4j、商业云 | 5 类助手、GitHub Action、10 语言 Viewer、画廊 |
| 规模快照 | 约 15.9 万 star，v0.9.133，2026-04 创建 | 约 11.4 万 star，v3.4.0，2026-04 创建 |

### 三个本质差异

1. **“图”的语义不同**：graphify 的图是可遍历的数据结构，节点是代码实体，边是调用或导入；archify 的图是可阅读的论证结构，节点是职责，边回答“谁调用谁、传什么、失败会怎样”。
2. **优化目标不同**：graphify 优化重复问答的 token 成本与检索准确率；archify 优化人类或团队一次看懂，并能评审、演示、归档。
3. **确定性来源不同**：graphify 靠 AST 加显式置信标签，防止“模型编造边”；archify 靠 JSON Schema 加交付门加 commit 级源码引用，防止“漂亮但错误的图被当成成功交付”。

### 重叠与互补

重叠区包括：都面向 Agent、都本地优先、都产出可点击 HTML、都强调源码证据、都覆盖仓库理解。

互补关系可以概括为一条工作流。

```text
graphify 建图与查询 → 得到关键子图与影响面
        ↓
archify 取证与策展 → 形成可评审的架构图 / PR 图解 / 一页说明
```

### 各自边界

- **graphify**：语义通道仍消耗 token；不同语言的解析深度不均；`graph.html` 是探索视图而非审校后的架构图；静态图不等于运行时真相。
- **archify**：没有内置的持久化查询索引；图的质量取决于取证是否扎实；大仓取证成本高；HTML 产物不适合机器查询。

## 5. drawio-skill 功能与三方对比

`git-cloner info https://github.com/Agents365-ai/drawio-skill --ai` 返回的画像只覆盖仓库位置、约 200 个文件、默认分支 `main` 与同步状态；语言、star、issue 等字段没有出现在本次输出中，需要另行核对 GitHub API。
以下分析以本地 README、`skills/drawio-skill/SKILL.md` 与 `docs/COMPARISON.md` 为准。

### 5.1 功能定位

一句话：**把自然语言、代码、IaC、Schema、CI 配置变成可编辑、可同步、可测试的 `.drawio` 架构模型。**

它与“生成一张图”的工具不同，核心主张是 **Diagram IR 与数字孪生**：语义、证据与几何分离，同一份模型可以投影出执行层、系统层、部署层、数据流层与安全层五个视图；代码变化后用 `diagramctl sync` 增量更新，同时保留手工调过的坐标、样式与标注。

### 5.2 能力拆解

| 阶段 | 关键能力 | 具体表现 |
|:--|:--|:--|
| 生成 | 11 类图表预设 | Architecture、C4、UML Class、Sequence、ERD、BPMN、SysML、Network、Swimlane、ML/DL、Flowchart |
| 生成 | Mermaid 转原生 draw.io | 支持 28 类标准图（mindmap、gantt、timeline、journey、pie、sankey、kanban 等），需要 draw.io ≥ 30 |
| 生成 | 位图反向重建 | 白板照片、截图、旧 PNG 经视觉抽取后，用 `raster2drawio.py` 还原为可编辑图并保留原布局 |
| 导入 | 16 个抽取器 | Python、JS/TS、Go、Rust 导入图与 Python 类继承；Terraform、Kubernetes、docker-compose；`terraform show -json`、`docker inspect`、`kubectl get -o json` 的实时状态；SQL DDL、OpenAPI、AsyncAPI、Protobuf、GraphQL、GitHub Actions、GitLab CI |
| 布局 | 确定性布局与路由 | Graphviz 放置、正交路由、transitive reduction、模块容器、序列图生命线与激活条、C4 多页下钻 |
| 维护 | Diagram IR 与增量同步 | `sync` 只更新变化节点与关系，保留手工布局；删除项默认保留为待复核 |
| 维护 | 多视图投影 | 从一份 IR 生成 executive / system / deployment / dataflow / security 五个视图 |
| 验证 | Diagram-as-Test | YAML/JSON 规则检查公网到数据库、环路、孤儿、信任边界、对比度；官方 GitHub Action 在 PR 上执行 |
| 验证 | 视觉自检与评审 | 导出 PNG 后自检重叠、裁切、压边，最多两轮自动修复；支持五轮人工反馈 |
| 分析 | 查询、评审、what-if | 查询组件、owner、路径；识别割点与高耦合；模拟故障传播；生成可访问的 Story 导览 |
| 交付 | 多格式导出 | `.drawio`、PNG/SVG/PDF、交互 HTML（平移/缩放/搜索）、PPTX（图片页）、Mermaid/Markdown、动画 SVG、runbook、timelapse |
| 资产 | 官方形状与品牌图标 | 10,000+ 官方 draw.io 形状、311 个 AI/LLM 品牌 logo、18 个数据存储品牌、71 个 Databricks 图标 |
| 接口 | CLI 与 MCP | 统一入口 `diagramctl`（doctor/build/sync/views/query/test/review/whatif/story/publish/transform），可选 MCP server；核心流程仅需 Python 3 且可离线 |

### 5.3 三方能力对照

| 维度 | graphify | archify | drawio-skill |
|:--|:--|:--|:--|
| 一句话定位 | 语料 → 可查询知识图 | 想法/证据 → 经校验的交互式图 | 描述/代码 → 可维护的 `.drawio` 模型 |
| 核心产物 | `graph.json`、`graph.html`、报告 | 自包含 HTML、SVG、Excalidraw、PPTX、视频 | `.drawio` 加多种导出物 |
| 输入 | 代码、文档、SQL、配置、PDF、音视频 | 自然语言、文档、固定 commit 的仓库证据 | 自然语言、代码、IaC、Schema、CI、位图 |
| 生成方式 | tree-sitter AST 加语义通道 | Agent 编写 Typed IR，经四道交付门 | 程序化抽取器加 LLM 编排，PNG 自检修复 |
| 可编辑性 | 图数据可查询，非绘图资产 | HTML 可离线直改，可导出 Excalidraw | 原生 `.drawio`，可在 draw.io 中继续编辑 |
| 演进方式 | 持久图、增量缓存、watch、hook | 每个产物独立重跑，commit 级引用 | IR 增量同步，保留手工布局 |
| 多视图 | 社区聚类与子图查询 | 10 类图，各自独立产物 | 一份 IR 投影五个架构视图 |
| 验证机制 | 边置信标签、抽取校验 | Schema、四道交付门、browser-check | 架构规则、CI Action、PR 视觉 diff、PNG 自检 |
| 查询分析 | 子图、最短路径、概念解释 | 阅读型交互，不做查询引擎 | 组件/owner/路径、割点、故障传播 |
| 视觉资源 | 自动力导向布局 | 布局候选评分、路由与重叠检查 | 10,000+ 官方形状与品牌图标 |
| 交互交付 | 力导向浏览 | Focus/Route/Reach/Lens/Story | 交互 HTML、Story、runbook、timelapse |
| 生态集成 | 20 多个助手、MCP、Neo4j | 5 类助手、GitHub Action | 8+ 助手、MCP、CLI、GitHub Action |
| 许可证 | Apache-2.0 | Apache-2.0 | MITNC-1.0（source-available，非 OSI） |
| 规模快照 | 约 15.9 万 star，v0.9.133 | 约 11.4 万 star，v3.4.0 | 约 1.15 万 star，v3.6.2 |

### 5.4 与 archify 的边界

两者的重叠区是“架构图 + 交互交付 + 校验”，但交付物所有权不同。

- **archify 交付“讲清楚的成品”**：固定 commit 的证据、叙事型交互、多语言 Viewer、Story 视频，适合评审、汇报、教学。
- **drawio-skill 交付“能继续维护的源文件”**：`.drawio` 可被架构师继续调整，官方图标与 UML/BPMN/网络拓扑更完整，适合正式文档与跨团队交接。
- **维护模型不同**：drawio-skill 用 IR 增量同步并保留手工布局；archify 每次重新取证并重新 finalize，强调产物完整性而非持续同步。
- **依赖不同**：drawio-skill 的完整链路需要 draw.io desktop，自动布局需要 Graphviz；archify 以 Node 与浏览器为主。
- **许可证不同**：archify 是 Apache-2.0；drawio-skill 是 MITNC-1.0，属于 source-available，商用与再分发需要单独评估。

选型上，需要“可编辑源文件、官方云图标、UML/BPMN、CI 架构契约”时选 drawio-skill；需要“一次性讲清楚、带证据链与交互叙事”时选 archify。

### 5.5 与 graphify 的边界

- **图的性质不同**：graphify 的图是语料级知识索引，覆盖代码、文档、PDF、音视频；drawio-skill 的图是架构模型，导入范围虽广，但不做跨语料语义合并。
- **查询深度不同**：graphify 提供子图检索、最短路径与概念解释；drawio-skill 的 query/what-if 面向图内组件与故障传播，不覆盖自由文本问题。
- **产物去向不同**：graphify 输出可反复查询的 `graph.json`；drawio-skill 输出可编辑、可测试、可交接的 `.drawio`。
- **组合方式**：用 graphify 建索引回答“影响谁”，用 drawio-skill 把关键架构固化成可维护模型，再用 archify 把结论讲成可评审的产物。

### 5.6 局限与风险

- **许可证**：MITNC-1.0 明确排除 Anthropic 及其关联方，且不是 OSI 开源；企业商用、二次分发、托管服务需要法务确认。
- **工具链偏重**：原生导出依赖 draw.io desktop，自动布局依赖 Graphviz；AI 品牌 logo 默认走 CDN，离线需 `--embed`。
- **模型边界**：Diagram IR 服务于架构图，不是通用知识库；跨仓库、跨文档的语义检索仍需 graphify 一类工具。
- **质量仍取决于输入**：抽取器能保证结构，但架构分组、命名与视图取舍仍需要人或模型判断。

## 6. 同类垂直项目图谱

以下 star 数为 2026-12-25 GitHub API 读数，仅作热度信号，不代表质量排序。

### 代码库 → 可查询知识图 / 代码 RAG

| 项目 | Stars | 定位 |
|:--|--:|:--|
| [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | 约 15.9 万 | 本地 AST 加语义通道，持久图、query/path/explain、MCP |
| [microsoft/graphrag](https://github.com/microsoft/graphrag) | 3.7 万 | 通用 GraphRAG 方法论，非代码专用 |
| [HKUDS/LightRAG](https://github.com/HKUDS/LightRAG) | 4.1 万 | 轻量 GraphRAG，通用语料 |
| [AsyncFuncAI/deepwiki-open](https://github.com/AsyncFuncAI/deepwiki-open) | 1.87 万 | 仓库到 AI Wiki，偏文档生成与问答 |
| [CodeBoarding/CodeBoarding](https://github.com/CodeBoarding/CodeBoarding) | 2,736 | 代码库交互式架构图与分析 |
| [giancarloerra/SocratiCode](https://github.com/giancarloerra/SocratiCode) | 3,401 | 企业级代码智能，依赖图、影响分析、HTML viewer |

这一类的竞争核心是解析覆盖率、增量更新与查询精度，不是视觉表现。

### 代码库 → 架构图（与 archify 最直接竞争）

| 项目 | Stars | 定位 |
|:--|--:|:--|
| [tt-a1i/archify](https://github.com/tt-a1i/archify) | 约 11.4 万 | 10 类图、交付校验、Diagnosis、Story 与 PR |
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | 8.39 万 | 54 种编辑型图表，自包含 HTML 与 SVG |
| [ahmedkhaleel2004/gitdiagram](https://github.com/ahmedkhaleel2004/gitdiagram) | 2.06 万 | GitHub URL 替换即生成架构图与讲解视频 |
| [Agents365-ai/drawio-skill](https://github.com/Agents365-ai/drawio-skill) | 1.15 万 | 可编辑 `.drawio`、16 类导入、增量同步、多视图、CI 架构测试 |
| [Cocoon-AI/architecture-diagram-generator](https://github.com/Cocoon-AI/architecture-diagram-generator) | 7,793 | 暗色架构图，单文件 HTML 与 SVG |
| [oh-my-mermaid/oh-my-mermaid](https://github.com/oh-my-mermaid/oh-my-mermaid) | 3,544 | 代码库到可导航架构图 |
| [caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram) | 3,383 | 一句话到带官方图标的架构图 |

这一类的爆发点是 Agent Skill 形态，2026 年上半年集中出现，说明“让 Agent 直接产出可交付图”已成为独立赛道。

### 图表即代码 / 通用绘图底座

| 项目 | Stars | 定位 |
|:--|--:|:--|
| [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw) | 13.8 万 | 手绘风白板，archify 可导出 `.excalidraw` |
| [mermaid-js/mermaid](https://github.com/mermaid-js/mermaid) | 9.16 万 | 文本转图的事实标准，嵌入 Markdown |
| [mingrammer/diagrams](https://github.com/mingrammer/diagrams) | 4.29 万 | Python 画云架构图 |
| [d2lang/d2](https://github.com/d2lang/d2) | 2.63 万 | 现代图脚本语言，自动布局强 |
| [plantuml/plantuml](https://github.com/plantuml/plantuml) | 1.35 万 | 经典文本建模 |
| [jgraph/drawio](https://github.com/jgraph/drawio) | 1.00 万 | 通用图表编辑器 |
| [plantuml-stdlib/C4-PlantUML](https://github.com/plantuml-stdlib/C4-PlantUML) | 7,482 | C4 模型加 PlantUML |

archify 与它们不是替代关系：它把图升级为带交互、证据、校验和多格式导出的交付物，底层表达仍可能落到 SVG、Excalidraw 或 PPTX。

### 依赖 / 调用 / 静态结构分析

| 项目 | Stars | 定位 |
|:--|--:|:--|
| [CoatiSoftware/Sourcetrail](https://github.com/CoatiSoftware/Sourcetrail) | 1.64 万（已归档） | 交互式源码浏览器，停更但仍是标杆 |
| [pahen/madge](https://github.com/pahen/madge) | 1.02 万 | JS 与 TS 模块依赖图 |
| [sverweij/dependency-cruiser](https://github.com/sverweij/dependency-cruiser) | 7,570 | 依赖规则校验与可视化 |
| [scottrogowski/code2flow](https://github.com/scottrogowski/code2flow) | 4,628 | 动态语言调用图 |
| [joernio/joern](https://github.com/joernio/joern) | 3,728 | Code Property Graph，面向安全审计 |
| [thebjorn/pydeps](https://github.com/thebjorn/pydeps) | 2,126 | Python 模块依赖图 |
| [MaibornWolff/codecharta](https://github.com/MaibornWolff/codecharta) | 613 | 代码指标可视地图 |

这一类技术最成熟、star 最低，说明“分析能力”本身不是壁垒，包装成 Agent 可用的工作流才是。

### 仓库上下文打包 / 语义检索

| 项目 | Stars | 定位 |
|:--|--:|:--|
| [oraios/serena](https://github.com/oraios/serena) | 3.25 万 | 语义检索与编辑的 MCP 工具包 |
| [yamadashy/repomix](https://github.com/yamadashy/repomix) | 3.01 万 | 整仓打包成单个 AI 友好文件 |
| [coderamp-labs/gitingest](https://github.com/coderamp-labs/gitingest) | 1.64 万 | URL 替换即得 prompt 友好的仓库摘要 |
| [mem0ai/mem0](https://github.com/mem0ai/mem0) | 7.09 万 | Agent 记忆层，graphify 在基准中与它对标 |

### 生态观察

- **赛道已经分层**：底层是 Mermaid、D2、Excalidraw 等渲染底座；中层是 madge、Joern、deepwiki 等分析与文档工具；上层是 graphify、archify、drawio-skill、diagram-design、gitdiagram 等 Agent Skill。
- **上层竞争最激烈**，也最容易被模型能力进步重新洗牌；star 增长更多来自“形态创新”而非“算法突破”。
- **drawio-skill 代表第三条路线**：不追求一次性生成，而是把图当成需要持续维护的工程资产，用 IR、同步与 CI 契约换取长期正确性。
- **最明显的空白**是“持久图索引 + 策展式可视化 + 交付校验”的结合：graphify 有索引没策展，archify 有策展没索引，gitdiagram 有图但缺证据链。

## 7. 选型与使用场景

### 选型判断

- 需要反复回答结构性问题、跨会话记忆、影响面分析时，选 graphify。
- 需要对外沟通架构、做 PR 评审、事故复盘、教学或方案对比时，选 archify。
- 需要交付可编辑 `.drawio`、正式云图标、UML/BPMN、CI 架构契约或长期维护的架构基线时，选 drawio-skill。
- 三者同时使用时，graphify 提供事实底座，drawio-skill 维护可编辑模型，archify 负责把关键子图讲成人类可读的产物。

### 命令与提示词示例

```bash
# graphify：建图后反复查询
graphify . --update
graphify query "which modules depend on the billing service?"
graphify path "CheckoutController" "orders_table"
```

```text
# archify：让 Agent 产出可评审的架构图
Use Archify to map this repository's checkout flow, then mark the failure path.

# archify：做 PR 图解
Use archify to explain this pull request and attach the diagram to the PR.
```

### 组合用法

1. 先用 graphify 建立索引，查询变更影响面与关键路径。
2. 用 drawio-skill 把关键架构固化为可编辑的 `.drawio` 模型，并接入同步与架构规则检查。
3. 把关键子图作为证据交给 archify，生成固定 commit 的架构图或 PR 图解。
4. 用 archify 的 finalize 交付门确认图与引用有效，再归档或评审。

## 关键决策摘要

| 编号 | 事项 | 决策 |
|:--|:--|:--|
| D1 | 信息源选择 | 以本地仓库源码与 GitHub API 为准，不用二手评测替代事实 |
| D2 | star 数口径 | 统一标注读取日期；命令与 API 读数不一致时并列说明 |
| D3 | graphify 与 archify 关系 | 定义为“数据层与表达层”的互补，而非同类竞品 |
| D4 | 对比维度 | 两方用八轴；三方增加可编辑性、演进方式、多视图、验证机制、视觉资源、许可证等维度 |
| D5 | 生态分类 | 按“知识图、架构图、绘图底座、依赖分析、上下文打包”五类划分 |
| D6 | 质量判断 | star 只作热度信号，技术判断以解析能力、证据链与交付校验为准 |
| D7 | 厂商数据 | 基准与 token 收益标注“官方宣称”，不作为独立结论 |
| D8 | 落点 | 主题文档写入本仓 `documents/` 根目录，按 style A 维护版本 |
| D9 | 三方定位 | graphify 数据层、archify 表达层、drawio-skill 维护层，按“事实 → 资产 → 交付”组合 |
| D10 | 许可证口径 | drawio-skill 标注为 MITNC-1.0（source-available，非 OSI），不简写为 MIT |

## 版本演进

| 版本 | 日期 | 变更摘要 |
|:--|:--|:--|
| v1.1 | 2026-12-25 | 增加 drawio-skill 功能拆解、三方能力对照、与 archify/graphify 的边界、许可证与选型建议 |
| v1.0 | 2026-12-25 | 首版：graphify 指令画像解读、graphify 与 archify 对比、五类同类项目盘点与选型建议 |

## 参考文档

- [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify)：README、`docs/how-it-works.md`、`ARCHITECTURE.md`、`graphify/skill.md`
- [tt-a1i/archify](https://github.com/tt-a1i/archify)：README、`archify/bin`、`archify/renderers`、`archify/modules/code-analysis`
- [Agents365-ai/drawio-skill](https://github.com/Agents365-ai/drawio-skill)：README、`skills/drawio-skill/SKILL.md`、`docs/COMPARISON.md`、`LICENSE`
- 本地快照：`~/CodeSpace/git-cloner/Agents365-ai-drawio-skill`（分支 main，commit `0ec0897c`，v3.6.2）
- 本地快照：`~/CodeSpace/git-cloner/Graphify-Labs-graphify`（分支 v8，commit `93060102`）
- 本地快照：`~/CodeSpace/git-cloner/tt-a1i-archify`（分支 git-cloner，commit `bca5338f`）
- 本仓产物：`reports/tt-a1i-archify/topology.html`、`reports/tt-a1i-archify/function-map.html`
- 数据接口：GitHub REST API `/repos/{owner}/{repo}` 与 `gh search repos`（读取日期 2026-12-25）
- 写作规范：`~/CodeSpace/script-miner/trae-manager/skills-governance/document-frontmatter.md`、`~/CodeSpace/script-miner/skills/documents-theme-doc/SKILL.md`
