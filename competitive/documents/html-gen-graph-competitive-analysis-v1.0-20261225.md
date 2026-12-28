---
name: html-gen-graph-competitive-analysis
title: html-gen graph 模板竞品分析（shortcut 手写页 / html-gen graph / archify）
description: 以「架构轻量级、功能简洁、流程图与文字描述相互转化」为目标，拆解 shortcut 手写拓扑页、html-gen E 型拓扑图模板与 archify 架构模板的功能架构，给出能力对照、目标达成度、优劣势与演进建议
topic: html-gen-graph
type: summary
version: 1.0
date: 2026-12-25
author: TRAE (DeepSeek-V4.1-Flash)
tags: [html-gen, graph, topology, shortcut, archify, competitive-analysis]
---

# html-gen graph 模板竞品分析 v1.0

> 本文回答一个问题：**以「架构轻量级、功能简洁、可流程图与文字描述相互转化」为目标，html-gen 的 E 型拓扑图（graph）模板当前处在什么位置？**
> 覆盖范围：三方功能架构拆解、能力对照、目标达成度、优劣势、IR 互操作实测与演进建议；不展开各仓库的完整源码审计。

## 1. 核心结论

- **三方定位**：shortcut 手写页是「单页专用定制」；html-gen graph 是「通用轻量拓扑模板（JSON IR → 单文件 HTML）」；archify 是「重型交付级架构图平台（多类型图 + 校验门 + 导出 + 一页解答）」。
- **目标达成度**：
  - **轻量级：高**。graph 产物 17.7KB gzip，是 archify 324KB gzip 的约 5.5%，与手写页 16.9KB gzip 基本持平；零第三方依赖、构建期算坐标、live 条件注入。
  - **功能简洁：中**。比 archify 简洁一个量级，但相对「简单拓扑」已偏重：顶层 9 键 / 节点 16 键 / live 5 键 / CLI 11 项，真实 shortcut 案例只用 8 个节点键；且与手写生产页相比出现了多项可观测的 UX 回退。
  - **流程图 ↔ 文字描述互转：低**。当前只有 `JSON IR → HTML` 单向；没有文本 / Mermaid / 大纲导入，没有图 → 文字 / 大纲导出，`detail` 是构建期 markdown 且 live 不更新，doc 内嵌 `topo` 围栏在设计文档中明确延后。
- **最值得注意的事实**：2026-12-24 把 `www.jaden.tech/web/shortcut` 手写页迁到 graph 模板，2026-12-25 因「没有达到预期效果」撤回并恢复手写 v1.4 页（HTML-GEN-CL085），仅把数据快照与页面留作 `demos/graph-shortcut.html` 案例。回退原因未留下逐条清单，但两版页面的可观测差异集中在**列语义、节点卡视觉、Shortcut→产出预览映射、链路高亮深度**四处。
- **IR「兼容 archify 子集」目前是命名层对齐，不是 schema 互通**：实测 `archify validate` 拒收 `graph-demo.json`；反向用 `html-gen graph` 渲染 archify 的 `topology.json` 可以出页，但产生大量未知键告警并丢失 `icon` / `citations` / `cards` / `variant=emphasis` 语义。

## 2. 对比对象与样本口径

| 对象 | 版本 / 时点 | 样本 | 规模实测 | 性质 |
|:--|:--|:--|:--|:--|
| shortcut 手写页 | v1.4（20261217） | `www.jaden.tech/web/shortcut/index.html` | 1,228 行；57,498 B raw / 16,889 B gz9；20 节点 / 16 边 | 单页手写，数据与渲染同文件 |
| html-gen graph | v3.19（20261225） | `templates/layout-graph.html` + `html-gen.py` graph 段 | 模板 981 行 / 47,083 B raw / 13,763 B gz9；CLI 段约 312 行 | 通用模板 + 构建期 CLI |
| html-gen graph 案例 | v3.19 | `demos/graph-demo.html`（提示词站「拓扑图演示」） | 62,049 B raw / 17,746 B gz9；18 节点 / 14 边 / 3 分组 | E 型功能演示 |
| html-gen graph 案例 | v3.19 | `demos/graph-shortcut.html`（真实案例快照） | 62,824 B raw / 17,742 B gz9；20 节点 / 16 边 / 3 分组 | shortcut 生产页快照 |
| archify | v3.4（本地快照 `bca5338f`） | `reports/tt-a1i-archify/topology.html` | 1,254,612 B raw / 324,157 B gz9；13 节点 / 17 边 / cards | 交付级架构图 |

口径说明：gz9 = `gzip.compress(data, 9)` 实测；archify 产物体积含内联 Viewer JS 与字体（设计文档记 704KB JS + 121KB 字体）。

## 3. 功能架构拆解

### 3.1 shortcut 手写页：数据 / 布局 / 外壳一体

- **数据**：页面顶部 `<script>` 内 `CFG`（15 个常量）+ `NODES[]`（`id / type / col / name / sub / file / outs`）+ `EDGES[]`（`from / to / kind`）直接写死；改完刷新即生效，无构建步骤。
- **布局**：固定三列语义（shortcut / template / output），列内**垂直居中**（`startY = HEAD_H + (MAX_H - COL_H[ci]) / 2`），列头显示类型名 + 数量（`HEAD_H = 34`）。
- **渲染**：HTML 节点卡（按类型渐变底色、左色条、hover 上浮、副标题优先显示 file 路径）+ SVG 贝塞尔边；选中后**沿无向边做 2 跳扩散**高亮。
- **预览**：Shortcut 节点经 `outs` 匹配第 1 个 HTML 产出；模板 / 产出节点加载自身 `file`；8s 看门狗 + 错误卡（复制路径 / 重试 / 忽略并显示 / 新页签）；分栏拖拽、图谱折叠、标题栏收起、缩放锁、双指缩放、localStorage 记忆。
- **局限**：只服务这一页；无校验、无自动布局、无详情 / 分组 / drilldown / live / 变更标记；数据与渲染耦合在 1,228 行单文件里。

### 3.2 html-gen graph：构建期 Python + 运行期模板 + 条件 live

- **三层**：`style-guide.css`（每页内联，约 9KB CSS）→ `layout-graph.html`（981 行：CSS 8,948 字符 + 内联 JS 31,950 字符 + 壳）→ `html-gen.py`（`graph_validate` 126 行 → `graph_layout` 48 行 Kahn 分层 → detail markdown 构建期渲染 → 注入 `#graph-ir` → 可选 `GRAPH_LIVE_JS` 73 行 → 版本戳）。
- **数据面 / 渲染面分离**：IR 独立 JSON 块；`window.__graphRuntime.applyIr()` 是对账入口；live 只在 `live.url` 存在时注入，静态页零刷新脚本。
- **键规模**：顶层 9 / meta 5 / layout 9 / 节点 16 / 连线 4 / 分组 3 / live 5 / 节点类型 7 / 变更标记 4 / CLI 参数 11。
- **交互面**：整链高亮（上游 ∪ 下游）、详情抽屉（markdown）、`href` / `drilldowns` / `parentHref`、split 右栏 iframe 预览（HEAD 探针 + 8s 看门狗 + 错误卡）、缩放 0.35–2.2 / 平移 / fit / 缩放锁、状态持久化、移动端上下布局、图例 / 页脚计数、键盘 Esc / 0。
- **工程面**：48 个 graph 测试函数（schema 21 / interact 23 / live 4）；4 个 graph 产物进 `scripts/baseline.py`；gzip 预算门（模板 16,500 B、`graph-demo.html` 21,600 B、`graph-shortcut.html` 23,200 B）。

### 3.3 archify：Typed IR + 多类型渲染 + 交付门

- **能力面**：10 类图（architecture / workflow / sequence / dataflow / lifecycle / erd / class / tree / timeline / waterfall）+ explainer 一页解答；architecture 渲染器 41 个模块（placement / routing / labels / repairs 等）。
- **Schema 严格**：顶层 `additionalProperties: false`；`meta.output` 必填；`boundaries[].kind` 必填；`layout.mode=auto` 时禁止 `col` / `row` 且 layout 仅允许 `mode`；`connections` 18 个键、`components` 18 个键、`meta` 16 个键，含 `icon` / `brand` / `citations` / `cards` / `fromSide` / `route` / `via` 等。
- **交付门**：`finalize` 串联 validate → deliver → check → browser-check；仓库证据引用校验（本次样本 46 条通过）。
- **Viewer**：Focus / Route / Reach / Lens / Story / outline / 搜索 / 主题 / 8 种视觉预设 / 离线直改；导出 SVG、PNG、WebP、JPG、Excalidraw、PPTX、WebM / MP4。
- **文字侧**：explainer 用 Markdown 写作（`@architecture` 等紧凑表格行内嵌图）；Mermaid 作为**语义输入**由 Agent 重写为 Archify JSON（README 明确「不做自动 Mermaid 解析」）；未见「图 → 文字大纲」导出命令。

## 4. 能力对照矩阵

| 维度 | shortcut 手写页 | html-gen graph | archify architecture |
|:--|:--|:--|:--|
| 定位 | 单页专用导航 | 通用轻量拓扑模板 | 交付级多类型架构图平台 |
| 数据源 | 页面内 JS 字面量 | 独立 JSON IR（9 顶层键） | 严格 JSON IR（schema 校验） |
| 布局 | 固定 3 列 + 列内垂直居中 + 列头计数 | Kahn 分层 / 显式 col·row·pos，列顶对齐，无列头 | 自动 placement + routing + 标签避让 + 修复 |
| 分组框 | ❌ | ✅ `boundaries`（label / wraps / pad） | ✅ `boundaries`（含 `kind`） |
| 节点详情 | ❌ | ✅ `detail`（md，构建期）+ `explanation` | ✅ `detail` + `explanation` + Focus 证据卡 |
| 跨图 / 链接 | ❌ | ✅ `href` / `drilldowns` / `parentHref` | ✅ `href` / `drilldowns` / `parentHref` |
| 文件预览联动 | ✅ `outs` 匹配产出 + iframe | ✅ `layout.split` + `file`（需节点自带 file） | ❌（以 drilldown 子图为主，无同目录 iframe 预览） |
| 运行时刷新 | ❌ | ✅ `live`（定时 / 隐藏暂停 / 退避 / ETag / merge 对账） | ❌（仅动效 Live，无数据取数） |
| 变更标记 | ❌ | ✅ `change` + `emphasis` | ✅ `change` + `emphasis` |
| 链路高亮 | 2 跳无向扩散 | 整条链（上游 ∪ 下游） | Focus / Route / Reach / Lens |
| 缩放 / 平移 / 状态记忆 | ✅（手写） | ✅（模板 + localStorage） | ✅ + 预设 / 主题 / 快捷键 |
| 校验 | ❌ | 构建期必填 / 引用 / 回环 / 未知键 | Schema + 四道交付门 + 浏览器检查 |
| 测试与基线 | ❌ | ✅ 48 测试函数 + 4 产物基线 + 预算门 | ✅ 交付门 + 视觉 / 浏览器证据 |
| 导出 | ❌ | ❌ | ✅ SVG / PNG / PPTX / Excalidraw / 视频 |
| 体积（gz9） | 16.9KB | 17.7KB（模板 13.8KB） | 324KB |
| 第三方依赖 | 0 | 0 | Node 运行时 + Viewer 内置 JS / 字体 |
| 图类型 | 仅本页拓扑 | 仅拓扑（DAG） | 10 类 + explainer |
| 文字 ↔ 图互转 | ❌ | ❌（仅 JSON → HTML） | 部分（explainer 文本内嵌图；Mermaid 语义输入；无图→文本导出） |
| 主题 / 图标 | 深色 + 类型色 | 深色 + 类型色 | 明暗主题 + 8 预设 + 图标 / 品牌 |
| 适用规模 | 单页 20 节点 | 5–60 节点 | 大型 / 多图 / 交付评审 |

## 5. 目标达成度评估

### 5.1 目标一：架构轻量级 —— 达成度高

| 指标 | 实测 | 判断 |
|:--|:--|:--|
| 产物 gzip | graph-demo 17,746 B；graph-shortcut 17,742 B | 与手写页 16,889 B 基本持平，为 archify 324,157 B 的约 5.5% |
| 模板源 gzip | 13,763 B（981 行） | 单文件可控，但已非「小模板」 |
| 依赖 | 零第三方；单命令；单文件自包含 | 满足离线 / 归档 / baseline 钉住 |
| 确定性 | 构建期 Python 写回 `col/pos` | 产物可被 baseline 逐字节比对 |
| 按需加载 | 仅 `live` 条件注入 | 静态页零刷新脚本 |

风险：模板单文件已 981 行、内联 JS 约 32K 字符；CL081 / 082 / 085 连续补交互后，`graph-shortcut.html` 到 17,742 B gz9，距 23,200 B 预算约余 24%；CSS 每页内联约 9KB 重复。轻量优势仍在，但增长曲线已接近「继续加功能就破预算」的临界点。

### 5.2 目标二：功能简洁 —— 部分达成

- **相对 archify 明显更简洁**：schema 面约为其一半（节点 16 vs 18、连线 4 vs 18、meta 5 vs 16），无交付门链、无多类型路由、无 Viewer 体系；Agent 编写 IR 的 token 成本低。
- **相对「简单拓扑」已偏重**：
  - 节点 16 键里，`graph-demo` 实际用 11 个、`graph-shortcut` 只用 8 个（`id/type/label/sublabel/tag/col/file/detail`）；`meta.views`、`layout.cols` 是保留未渲染键。
  - 详情语义三套（`sublabel` / `detail` / `explanation`），跳转语义三套（`href` / `drilldowns` / `file` + `parentHref`），存在重叠。
  - CLI 11 项、交互 6 类、变更标记 4 个；对一个「轻量拓扑」模板而言，功能面已经超过「简洁」的直觉边界。
- **与生产页对比出现「该简化的没简化、不该丢的丢了」**：通用机制（split、live、zoomLock、change）增加了，但手写页的列语义与卡片表达在模板里没有对应能力（见 §6.1）。

### 5.3 目标三：流程图 ↔ 文字描述相互转化 —— 未达成

| 转化方向 | shortcut 手写页 | html-gen graph | archify |
|:--|:--|:--|:--|
| 文字 → 图 | 无（手改 JS 字面量） | 仅 Agent 按 SKILL 写 JSON；无 Mermaid / DSL / 大纲导入；doc 内嵌 `topo` 围栏明确延后 | explainer 的 `@architecture` 紧凑行（文本内嵌图）；Mermaid 由 Agent 语义重写为 JSON，不做自动解析 |
| 图 → 文字 | 无 | 无 IR / 大纲 / Mermaid 导出；无 `graph --json` 结构输出；无 HTML → IR 反解 | 未见「图 → 文字大纲」导出命令；导出均为视觉格式 |
| 图内文字 | 节点名 / 副标题 / 边标签 | `detail`（构建期 md）、`explanation`、`sublabel`、边 `label`；live 不更新 `detail` | `detail` / `explanation` / `cards` / 证据引用 |
| 流程语义 | 仅三类节点 + 加载 / 生成 | 仅 7 种**组件**类型 + 实线 / 虚线；无开始 / 判断 / 结束、无分支条件、无循环（环需显式 `col`）、无泳道 | 独立 `workflow` / `sequence` / `lifecycle` 等类型，支持 lane / mainPath / 出口 |

结论：html-gen graph 目前是**「JSON 描述 → 可交互拓扑」的单向编译器**，不是「流程图 ↔ 文字」的双向工具。目标三的缺口是结构性的，而不是补一两个字段能覆盖的。

## 6. 优劣势分析

### 6.1 相对 shortcut 手写页

**优势**

- 数据与构建分离：20 节点页从 1,228 行手写降为 79 行 JSON（`data/graph-shortcut.json` 5.6KB）。
- 构建期校验（必填 / 重复 id / 引用 / 回环 / 未知键）与 Kahn 自动分层，手写页完全没有。
- 通用能力外溢：分组框、详情抽屉、drilldown、live 刷新、变更标记、图例 / 页脚、键盘可达性、图标按钮、错误卡、移动端布局。
- 工程护栏：48 个测试函数、4 个产物基线、gzip 预算门、影响面矩阵。

**劣势 / 回退（与 2026-12-25 撤回直接相关的可观测差异）**

| 能力点 | shortcut 手写页 v1.4 | html-gen graph（`graph-shortcut.json`） |
|:--|:--|:--|
| 列标题 + 计数 | ✅ `col-head`，显示「SHORTCUT 实例 8」等 | ❌ 无（仅头部图例） |
| 列内垂直居中 | ✅ 每列按最大列高居中 | ❌ 从 row 0 顶对齐 |
| 节点卡视觉 | 类型渐变底 + 左色条 + hover 上浮；副标题优先显示 file 路径 | 左色条 + tag + sublabel；不显示 file 路径 |
| Shortcut → 产出预览 | `outs` 匹配第 1 个产出，无匹配给专用空态文案 | 需节点自带 `file`，造成路径重复；无产出节点只能写 `detail` 解释 |
| 链路高亮 | 2 跳无向扩散 | 整条上游 ∪ 下游链 |
| 页级操作 | 「看预览 / 看拓扑」滚动按钮、版本标签、toast | 图标工具条 + hint 淡出；无滚动按钮 / 版本标签 / toast 组件 |
| 数据量 | 20 节点 / 16 边 | 20 节点 / 16 边 + 额外 3 个 boundaries |

判断：graph 模板用「通用机制」替换了手写页的「专用表达」，但替换过程中丢掉了列语义与卡片信息密度；这类差异对「一眼看懂依赖关系」的导航页是体感级损失。回退决定发生在迁移次日，但未留下逐条评审记录，此处只列可观测差异，不作因果断言。

### 6.2 相对 archify

**优势**

- 体积与依赖：17.7KB vs 324KB gzip（约 1/18）；零第三方依赖、单命令、单文件。
- 编写成本：节点 16 键 vs archify components 18 键 + connections 18 键 + meta 16 键 + 严格 schema 与交付门。
- 确定性：构建期写回坐标，可 baseline 逐字节比对；archify 自动布局在运行期完成，auto 模式还禁止 `col` / `row`。
- 独有能力：`live` 运行时取数（archify 无）；`split` 同目录 iframe 预览（archify 无）。
- 工程门更轻：pytest + Selenium + baseline + 预算门，不依赖浏览器交付门链。

**劣势**

- 表达力：无 `icon` / `brand` / `cards` / 证据引用 / 多主题 / 视觉预设 / 动画 / Story；节点信息密度与「可讲述性」弱于 archify。
- 布局质量：固定网格 + 简单三次贝塞尔，无避让、路由、交叉优化与自动修复；复杂图易出现边压节点、标签重叠。
- 图类型：只有 DAG 拓扑一类，缺 workflow / sequence / lifecycle / erd 等流程语义。
- 交付与校验：无 schema 文件、无浏览器检查、无 provenance / 交付回执。
- 文字互转：archify 至少有 explainer 文本内嵌图与 Mermaid 语义输入；graph 两者皆无。
- 国际化与编辑：无多语言、无离线直改、无导出。

### 6.3 IR 互操作实测（「兼容子集」的真实边界）

**html-gen graph → archify validate**（`data/graph-demo.json`）：`ok=false`，主要报错：

- `schema_version` 为字符串 `"1"`，archify 要求整数常量 `1`；
- `meta.output` 缺失（html-gen 把 `output` 放顶层）；
- `meta.legend` 是数组，archify 要求对象（`mode` / `entries`）；
- `layout` 的 `gapX/gapY/nodeW/nodeH` 为额外属性；`mode=auto` 时 archify 禁止 `col` / `row`，而 html-gen 会把算好的 `col/pos` 写回 IR；
- `boundaries[]` 缺必填 `kind`；
- `sources` 是字符串数组，archify 要求对象数组。

**archify IR → html-gen graph**（`reports/tt-a1i-archify/topology.json`）：exit 0 可渲染（输出 66,584 B），但逐项告警 `cards` / `icon` / `citations` / `id` / `variant=emphasis` 等未知键或未知取值，渲染结果丢失图标、证据引用、卡片与强调线型。

结论：所谓「对齐 archify architecture schema 的兼容子集」目前只到**字段命名与语义参考**层面；两边 IR 不能直接互为上下游。若要让 graph 成为 archify 的轻量出口或入口，需要显式适配层或 schema 对齐。

## 7. 演进建议

### P0（补齐目标三：文字 ↔ 图双向）

1. **图 → 文本大纲**：新增 `html-gen graph --export md|mermaid`（或 `graph export`），输出节点 / 连线 / 分组 / 变更标记的 Markdown 大纲或 Mermaid flowchart；用于评审、diff、喂给 LLM。
2. **文本 → 图**：新增 `--from-mermaid` / `--from-markdown`（或 `graph import`），把 Mermaid flowchart 与 Markdown 缩进大纲转为 graph IR；复用现有 `graph_validate` 与 `graph_layout`。
3. **让 `detail` 可文本化维护**：支持 `detailFile`（引用同目录 md）或在 live 中更新 `detail`，避免文字说明只能写死在 JSON。
4. **补 `--schema` 导出**：`html-gen graph --schema` 输出 JSON Schema，供 `--strict` 与外部校验器复用（`graph-guide` 待实现项）。

### P1（修正迁移回退暴露的 UX 差距）

1. **列语义可选化**：`layout.columns` 或 `meta.columns` 声明列标题 / 计数 / 垂直居中（默认关，保持轻量；shortcut 类导航页打开）。
2. **预览目标别名**：节点支持 `preview` / `previewOf` 指向产出节点 id，替代重复写 `file`；无目标时沿用空态提示。
3. **高亮深度可配**：`layout.highlight: chain | 2hop`，兼容手写页的 2 跳语义。
4. **节点信息密度**：`layout.showFile` 让副标题显示路径；可选轻量内联 SVG 图标集（不引字体）。

### P2（轻量级护栏）

1. **功能分块 + 构建期裁剪**：split / detail / live / zoomLock 各自条件注入，静态页只带基础渲染；CSS 变量复用外部 style-guide，减少每页约 9KB 内联重复。
2. **收敛字段**：清理保留未渲染键（`meta.views` / `layout.cols`）或标为实验；合并详情 / 跳转字段语义。
3. **IR 适配层**：提供 `--archify-compat` 输出或输入转换（补 `meta.output`、`boundaries.kind`、整数 `schema_version`、`legend` 对象），明确「可互转」边界。

### 明确不做（守住轻量边界）

不做 10 类图、不做图片 / 视频导出、不做动画 / Story、不做字体与品牌图标、不做离线编辑器、不引入交付门链——这些是 archify 的战场，不是 graph 的目标。

## 8. 用法示例

```bash
# 生成 E 型拓扑图（静态）
python3 ~/CodeSpace/html-gen.cli/html-gen.py graph \
  -d data/graph-demo.json -o demos/graph-demo.html

# 严格校验（未知键视为错误）
python3 ~/CodeSpace/html-gen.cli/html-gen.py graph \
  -d data/graph-demo.json -o /tmp/graph.html --strict

# 运行时取数（写入 live.url / live.intervalMs）
python3 ~/CodeSpace/html-gen.cli/html-gen.py graph \
  -d data/graph-demo.json --data-url /api/topology --interval 60 -o graph.html

# 查看键规范（单一事实源）
python3 ~/CodeSpace/html-gen.cli/html-gen.py help graph

# 测试
cd ~/CodeSpace/html-gen.cli && python3 -m pytest tests/test_graph_schema.py -q -n 0
```

```bash
# 对照：archify 的交付路径
node ~/CodeSpace/git-cloner/tt-a1i-archify/archify/bin/archify.mjs \
  finalize architecture candidate.json out.html --quality showcase --json
```

```bash
# 历史：shortcut 手写页迁 graph 模板的生成命令（已于 2026-12-25 撤回）
python3 ~/CodeSpace/html-gen.cli/html-gen.py graph \
  -d web/shortcut/data/shortcut-topology.json \
  -o web/shortcut/index.html --strict
```

## 关键决策摘要

| 编号 | 事项 | 决策 |
|:--|:--|:--|
| D1 | 分析口径 | 以本地源码、产物与实测命令为准；体积统一用 `gzip.compress(level 9)` |
| D2 | 三方定位 | shortcut = 专用定制；graph = 轻量通用模板；archify = 交付级平台，不按替代关系比较 |
| D3 | 目标评估轴 | 拆为轻量级 / 功能简洁 / 流程与文字互转三轴分别给结论，不用单一总分掩盖短板 |
| D4 | 迁移回退的解读 | 只陈述可观测差异（列头、居中、卡片、预览映射、高亮深度），不臆测未记录的评审细节 |
| D5 | IR 兼容性 | 以实测 validate 结果为准，判定为「命名对齐、非 schema 互通」 |
| D6 | 演进优先级 | P0 先补文字互转（目标三缺口），P1 修 UX 回退，P2 做轻量护栏 |
| D7 | 能力边界 | 明确「不做」清单，避免向 archify 的 10 类图 / 导出 / 编辑器方向膨胀 |
| D8 | 文档落点 | 主题文档写入本仓 `documents/` 根目录，按 style A 维护版本 |

## 版本演进

| 版本 | 日期 | 变更摘要 |
|:--|:--|:--|
| v1.0 | 2026-12-25 | 首版：三方功能架构拆解、能力对照、目标达成度、优劣势、IR 互操作实测与 P0–P2 演进建议 |

## 参考文档

- shortcut 手写页：`~/CodeSpace/www.jaden.tech/web/shortcut/index.html`（v1.4，20261217，1,228 行）
- html-gen graph 模板：`~/CodeSpace/html-gen.cli/src/html_gen/templates/layout-graph.html`、`html-gen.py`（`graph_validate` / `graph_layout` / `GRAPH_LIVE_JS` / `cmd_graph`）
- html-gen 设计文档：`~/CodeSpace/html-gen.cli/documents/graph-template-design-v1.0-20261224.md`
- html-gen 方案指南：`~/CodeSpace/html-gen.cli/demos/graph-guide.md`、`skills/html-gen-graph/SKILL.md`
- html-gen 案例数据：`~/CodeSpace/html-gen.cli/data/graph-demo.json`、`data/graph-shortcut.json`
- html-gen 迁移与撤回记录：`~/CodeSpace/html-gen.cli/cache/forwarded/20261224*-shortcut-*.md`、`202612250720-*-shortcut-restore-original.md`
- archify 源码与 schema：`~/CodeSpace/git-cloner/tt-a1i-archify/archify/schemas/architecture.schema.json`、`common.schema.json`、`archify/SKILL.md`
- archify 样本产物：`~/CodeSpace/archify-funmap/reports/tt-a1i-archify/topology.html`、`topology.json`
- 本仓相关文档：[graphify-archify-landscape-summary-v1.1-20261225.md](file:///Users/jadenli/CodeSpace/archify-funmap/documents/graphify-archify-landscape-summary-v1.1-20261225.md)
