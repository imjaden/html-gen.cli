---
title: html-gen graph 模板设计方案（E 型 · 拓扑图 + live 数据架构）
topic: html-gen
type: design
version: 1.0
date: 2026-12-24
author: ops
profile: ops
model: deepseek-v4-flash
source: HTML-GEN-CL075 / CL076 / CL078
tags: [html-gen, graph, layout-graph, topology, archify, live-data, design]
---

# html-gen graph 模板设计方案 v1.0

> 目标：给 html-gen 加**第五型模板 E 型 · 拓扑图（graph）**——把依赖关系数据（JSON，字段对齐 archify architecture schema 的兼容子集）渲染为自包含单文件页：列分层拓扑 + 节点点击（打开链接 / 展开详情 / 跨图 drilldown）+ 可选的运行时取数（live）。
> 保留既有「四型」措辞，新增一行「E 型 · 拓扑图（graph）」；不改 A/B/C/D 任何标题文案。
> 配套面清单见 `documents/templates.md`「影响面矩阵」（面维度单源）与「模板成套面现状」（模板维度台账）。

## 1. 现状与动机

- 两个手写页各 760–1,230 行里只剩 ~100 行数据：`www.jaden.tech/web/shortcut/index.html`（20 节点 3 列 + 16 边 + 右栏 iframe 预览；style 13.2KB + JS 30.3KB）、`agent-loop.lab/index.html`（6 张步骤卡 + 源码折叠 + 双模式）。
- html-gen 无任何图形能力；`doc` 模板 gz 9,407B 仅余 ≈2.9KB 预算（`tests/test_page_weight.py:25` 12,300B），且模板戳一改会波及 12 仓 KB 重生成 ⇒ 方向是**新模板，不碰 doc**。
- 外部参照：archify（Node/JS，JSON-IR 10 类图 + 交互 Viewer）——只借**数据规范命名/语义**，不搬代码、不用其运行时（产物一页 1.2MB：704KB JS + 121KB 字体，与「demo 中位 61KB + gz 预算门」冲突）。
- 风险参照：`layout-table` 的「生成期烘死」五条硬原因（转交件 `http-server.cli/cache/forwarded/202612241740-…-table-live-data-architecture.md`：数据是 `const`、无刷新控制器、状态无对账、契约缺位、模板耦合）——graph **不能重踩**。

## 2. 目标 / 非目标

目标
- `html-gen graph -i data.json -o out.html`：零第三方依赖，产物自包含单文件（CSS/JS 内存内联）。
- 数据规范 = archify architecture 兼容子集 + `boundaries`（分组框）+ 少量我们自己的扩展块 `live`。
- 构建期确定性布局（坐标写进 IR，可被 baseline 钉住、可单测）。
- 节点点击三态：`href`（新页签）/ `detail`（构建期渲染的 md 片段展开）/ `drilldowns`（跨图导航）；选中高亮入出链；pan/zoom。
- live-ready 架构：`live` 缺省 = 纯静态；`live` 出现才注入刷新引擎（CL078 实现）。

非目标
- 不做 10 类图（只做拓扑/依赖图一类）；不做 archify 式 Viewer（动画 / 导出 PNG·MP4 / direct-edit / semantic lens / outline / 内嵌字体 / 品牌图标）。
- 不改 `layout-doc.html`（doc 内嵌 ```topo 围栏模块延后，复用本模板 JS/CSS 片段）；不改 `layout-table.html`（table live 不排期）。
- 不做「从代码自动抽依赖」（archify code-analysis 在他仓他栈，只登记）。

## 3. 数据规范（graph IR v1）

顶层（字段命名对齐 archify `architecture.schema.json`）：

| 键 | 说明 |
|:--|:--|
| `schema_version` | `"1"` |
| `diagram_type` | `"architecture"`（占位，供未来互操作识别） |
| `meta` | `title` / `subtitle` / `legend[]` / `views[]` / `parentHref`（子图返回父页） |
| `layout` | `mode`（`auto` 缺省） / `cols` / `gapX` / `gapY` / `nodeW` / `nodeH` |
| `components[]` | 节点：`id` `type` `label` 必填；可选 `sublabel` `tag` `detail` `explanation` `href` `drilldowns` `sources` `change` `emphasis` `row` `col` `pos` |
| `connections[]` | 边：`from` `to` 必填；可选 `label` `variant`（`default` 实线 / `dashed` 虚线） |
| `boundaries[]` | 分组框：`label` `wraps`（节点 id 数组）`pad` |
| `live` | 可选（见 §6）：`url` / `intervalMs` / `etag` / `rowKey` / `mode` |

枚举（借 archify `common.schema.json`）
- `components[].type`：`frontend` / `backend` / `database` / `cloud` / `security` / `messagebus` / `external`（缺省配色表由模板给；未知值降级为灰 + warn）。
- `connections[].variant`：`default` | `dashed`。
- `change`：`added` / `modified` / `removed` / `unchanged`（`removed` = ghost 样式）；`emphasis`：布尔（重描边加粗，不只靠颜色）。

校验（构建期 `validate_ir`）
- 必填缺失 / `from`·`to` 引用不存在 / `boundaries.wraps` 引用不存在 / 有向环（显式 `col` 不参与环判定失败）→ **exit 2** 并给可读报错（指出 id 与环路径）。
- 未知键 → 缺省 stderr `WARN` 一行；`--strict` 视为错误 exit 2。
- 坐标规则：`pos` 有 → 直接用；否则 `col`/`row` 显式 → 按网格；否则 `layout.mode=auto` → Kahn 拓扑分层（入度 0 = 第 0 列；层号 = max(前置层)+1），同层按声明序。Python 把算好的 `col/pos` 写回 IR（`pos` 为单位网格坐标），产物可被 baseline 钉住。

示例（shortcut 场景片段）：

```json
{
  "schema_version": "1", "diagram_type": "architecture",
  "meta": {"title": "Shortcut 视图导航", "legend": [{"type": "frontend", "label": "Shortcut 实例"}]},
  "layout": {"mode": "auto", "gapX": 74, "gapY": 27, "nodeW": 176, "nodeH": 56},
  "components": [
    {"id": "sc-daily-report", "type": "frontend", "label": "Daily Report", "sublabel": "健康报告入口", "tag": "SC",
     "detail": "**加载** `render/daily-report.html`", "href": "render/daily-report.html"},
    {"id": "tpl-multi", "type": "backend", "label": "多视图报告模板", "col": 1},
    {"id": "out-daily", "type": "database", "label": "身体健康报告", "col": 2}
  ],
  "connections": [
    {"from": "sc-daily-report", "to": "out-daily", "label": "加载"},
    {"from": "tpl-multi", "to": "out-daily", "label": "生成", "variant": "dashed"}
  ],
  "boundaries": [{"label": "Shortcut 层", "wraps": ["sc-daily-report"]}]
}
```

## 4. 渲染与交互（模板 `templates/layout-graph.html`）

构建期：`inject` 注入 `<!--GRAPH_IR-->`（`<script type="application/json" id="graph-ir">`，JSON 内 `</` 转义）与首帧骨架；JS 只读这份 IR。

运行期（inline JS，v1 估 8–14KB）：
- `state = {ir, model, view}`；`model = normalize(ir)` → `nodes: Map(id)` / `edges` / `boundaries`；**一切渲染由 model 派生**（为 live 对账留口）。
- 渲染：SVG（分组框层 → 边/箭头层 → 节点层）；节点 = 卡片（label / sublabel / tag / 状态点）；边 = 三次贝塞尔 + `<marker>` 箭头（实线/虚线两种）。
- 交互：节点选中 → 高亮入出链（其余降透明）；点 `href` 新页签打开；点有 `detail` 的节点 → 右侧/下方面板展开（构建期渲好的 HTML 片段，直接插入）；`drilldowns` 多个目标时面板列出全部；`parentHref` 存在 → 顶部「← 返回」。
- pan/zoom：CSS transform（wheel + 拖拽；缩放范围 0.35–2.2；`?zoom=` 可选记忆）；首帧 fit-to-view。
- 加载体验：L1（CLI 直写 IR，JS 首帧渲染）；骨架类复用 `style-guide.css`（`.skel` 等）。
- 安全：文本一律 `textContent` / `escapeHtml`；`href` 白名单 = `http(s)` 或**同目录 `filename.html`（可带 `?`/`#`）**，禁 `../`、`/`、其他 scheme（对齐 archify 跨图规则）。

CLI（新增 `graph` 子命令）：

```
html-gen graph -i data.json [-o out.html] [--title ...] [--strict] [--quiet]
              [--data-url URL] [--interval 60]        # 后两项 = 写 live 块（CL078 起生效）
```

## 5. 分层：数据面 / 渲染面 / 刷新控制器

```
构建期(Python)   load_json → validate_ir → layout → inject(IR, live_js?) → stamp
运行期(JS)       state/model → render → interact
                 live.js 只在 IR 有 live 块且 intervalMs>0 时被注入（条件注入，静态页零负担）
```

对照 table 五条硬原因的设计对策：

| table 现状 | graph 对策 |
|:--|:--|
| 数据是构建期 `const`，无第二写入入口 | IR 独立 JSON 块；`applyIr(newIr)` 是对账/第二写入口 |
| 无刷新控制器 | `live.js` 独立控制器（手动/定时/visibility 暂停/退避/Abort/ETag） |
| 状态从快照派生，无对账 | 以 id 为键的 `model` + diff 对账，保留选中/视口/展开 |
| 数据契约缺位 | `validate_ir` 一份规则表（构建期）+ JS 容错（运行期） |
| 部署形态 + 模板耦合 | 模板只认 IR 字段与三个交互槽；特性开关进 `meta`，无 SPEC 专属分支 |

## 6. live 数据架构（CL078 实现；本设计先定口径）

`live` 块：

```json
"live": {"url": "/api/topology", "intervalMs": 60000, "etag": true, "rowKey": "id", "mode": "merge"}
```

- `mode`: `replace`（全量替换 + 重布局）｜ `merge`（按 `rowKey` 合并：已存在保位；新增列尾补位；消失标 `change: "removed"` ghost）。
- 时序：
  - init：内嵌种子 IR → JS 容错校验 → 首帧直画（无加载态）→ 有 live 则启动 refresher。
  - refresh：`GET url`（`AbortController` + 可选 `If-None-Match`）→ 304 只刷时间戳；200 → `map(json)` → 新 IR → diff → 结构未变就原地改文本/属性不动布局；有增删走 `merge` → 保留 `selected` / `expanded` / `view(scale,tx,ty)` / 查询。
  - error：退避 `1×2^n`（上限 5min）→ badge「数据源失败（N 次）· 重试 ｜ 显示快照」。
  - hidden：`visibilitychange` 暂停定时器；恢复可见立刻拉一次。
  - 时间戳：按单表格页面结构规范 §3.6 S1 —— 写「最近一次 fetch 时刻 + (N 分钟前)」，由 JS 现算，壳不含时间戳。
- 契约：live 只更新数据字段（`label`/`sublabel`/`tag`/`change`/`emphasis`/连接增删）；`detail`/`explanation` 属构建期结构，运行期不更新（避免运行期再跑 md 渲染器）。
- 降级：`file://` 或 fetch 失败 → 用内嵌种子 IR + 顶部提示条「数据源不可用 · 显示快照」。
- 体积：`live.js` 条件注入；live 版 demo 单独列预算，不与静态页混算。

## 7. 分阶段与验收

| 阶段 | 内容 | 验收判据 |
|:--|:--|:--|
| 075a | `TEMPLATE_CONTRACT['graph']` + help 常量 + `data-formats`/`templates`/`cli-reference` 段 + `skills/html-gen-graph` + `skills/html-gen` 加 E 型行 + `demos/graph-guide.md` | `html-gen help graph` 出键表；`pytest tests/test_help_contract.py -q` 绿；`hm check readme .` 过 |
| 075b | `templates/layout-graph.html` + `cmd_graph` + `validate_ir` + `layout` + `data/graph-demo.json` + `tests/test_graph_schema.py` | `html-gen graph -i data/graph-demo.json -o demos/graph-demo.html` 出口；节点/边/分组框/箭头数断言；坏输入/环报错；坐标快照 |
| 075c | 预算行 + baseline `SUBSET`/`GRAPH_PRODUCTS` + docs-index + demo --rebuild + prompt --site + build-package/build-dist + 版本 3.18 + AGENTS/testing 计数 | `baseline --check` 一致（51→54）；全量 pytest 绿；dist 版本自检；`hm-docs-index --check` rc=0 |
| 076 | `href`/`drilldowns` + `parentHref` 返回 为一等公民；`layout: split` 右栏 iframe 预览可选 | 双页互链 demo + 返回面包屑；split 预览错误路径出错误卡；1 Selenium 用例 |
| 078 | `live` 块 + 条件注入 `live.js` + 刷新控制器 + 对账 + 时间戳口径 S1 | 假 API Selenium：换数据不丢选中/视口；断网错误态可重试；页隐藏暂停；静态页不含 live.js |

## 8. 风险

- 双实现漂移（Python 布局 vs JS 增量补位）：规约同源（同一份分层规则写进文档与 help），用同一 fixture 断言层号一致；JS 只做增量补位不做全量重排。
- 预算门：新模板 18–25KB raw（gz 5–7KB），先实测后登记 `+30%` 口径；live.js 单列预算。
- 模板戳变更（CL076 起若有改动）⇒ 下游 12 仓 KB 重生成（同 3.16/3.17 流程）；`test_templates` 影响面矩阵单源守卫、`test_help_contract` 键名白名单必须同批跟。
- 跨图 href 只允许同目录 `filename.html`（防 `../` 与 scheme 注入）。

## 9. 参考

- `documents/templates.md` — 模板三层、影响面矩阵、模板成套面现状、加载体验（L0–L3）
- `documents/data-formats.md` — table / knowledge / groups 输入（graph 段由 CL075a 补）
- `~/CodeSpace/git-cloner/tt-a1i-archify/archify/schemas/architecture.schema.json`、`common.schema.json`（只读参照，不引用）
- `~/CodeSpace/hermes-manager/documents/solutions/single-table-page-structure-spec-v1.0-20261221.md` §3.6（live 时间戳口径 S1）
- `~/CodeSpace/http-server.cli/cache/forwarded/202612241740-…-table-live-data-architecture.md`（table live 五条硬原因，已登记不回执）

## 10. 3.20 追加：渲染旋钮（A1/A2/A3/A5/A6）

为对齐旧版 shortcut 拓扑页语义，模板新增**缺省保持基础渲染**的可选旋钮（键规范见 `html-gen help graph`）：

| 键 | 取值 / 缺省 | 语义 |
|:--|:--|:--|
| `meta.columns` | `[{label,count}]` | 无框列头（按列索引定位；`count` 缺省自动统计该列节点数，`false` 隐藏；fit 预留 28px 列头高） |
| `meta.stateKey` | 字符串 | 覆盖 localStorage 状态键（缺省按页面路径隔离 `html-gen:graph:state:<pathname>`） |
| `layout.edgePorts` | `center`(缺省) / `fan` | 边接点：居中束拢 / 按出入度 `(k+1)/(n+1)` 扇形分散（横边分 y、竖边分 x） |
| `layout.edgeStyle` | `mono`(缺省) / `sourceType` | 箭头与热边按源节点类型着色（热边写 `--edge-hot` 变量，标记 `gArrow-<type>`） |
| `layout.edgeLabels` | `always`(缺省) / `selected` / `none` | 边标签常显 / 仅选中链路显 / 不显 |
| `layout.edgeDim` | `false`(缺省) / `true` | 选中后非热边淡出（同时修复 `!hot` 恒假导致的 `.g-edge.dim` 死代码） |
| `layout.highlight` | `chain`(缺省) / `hop2` | 高亮语义：整条有向链路 / 无向 2 跳 |
| `layout.toggleSelect` | `true`(缺省) / `false` | 再点已选节点：取消选中 / 保持选中并重载预览 |

状态持久化同步修正：`Esc` 取消与 `0` 重置视图均 `saveState()`；选中态统一落盘。
案例验证：以 shortcut 案例 IR 开上述旋钮生成纯模板页，对照原页拓扑差异记录——列头 3/3、初始可见边标签 0/0、高亮 `sel/dim/hot = 1/17/2` 对 `on/near/off/edgeOn = 1/2/17/2`、扇出接点 y 一致、再次点击保持选中，全部归零；剩余差异仅 A4 色板/卡片样式/行内 tooltip/`↗` 角标等未纳入本批的呈现项。

## 11. 3.21 追加：A4 节点呈现旋钮

| 键 | 取值 / 缺省 | 语义 |
|:--|:--|:--|
| `meta.colors` | `{type: 颜色}` | 类型色覆盖（节点/图例/箭头/热边同源） |
| `components[].color` | CSS 颜色 | 节点级颜色覆盖（左色条/卡底/热边与箭头） |
| `layout.nodeVariant` | `flat`(缺省) / `soft` | 节点卡：纯色卡 / 按类型色渐变底 + 左色条 + hover 上浮 + 选中光晕（11px 圆角） |
| `layout.nodeTooltip` | `false`(缺省) / `true` | 节点 `title = label · sublabel/file`（sublabel 优先） |
| `layout.openBadge` | `true`(缺省) / `false` | 隐藏 `↗` 角标并禁用双击/Alt 打开 |

`edgeStyle: sourceType` 同步原页基础边样式（1.1px/22% 灰、热边 1.8px、虚线 5 4、弱化箭头 `gArrow-dim`）。
案例验证：shortcut 案例 IR 开 A1–A6 + A4 旋钮后对照原页 15 项全 PASS：列头 3/3、初始标签 0/0、高亮 1/17/2 对 1/2/17/2、tooltip 20/20 一致、`↗` 0、节点卡 11px+渐变、off/dim 透明度 0.26、边基础样式与热边色一致、fan 接点 y 一致、再次点击保持选中。

## 12. 3.22 追加：classic 外壳（shell 层差异收口）

| 键 | 取值 / 缺省 | 语义 |
|:--|:--|:--|
| `layout.shell` | `standard`(缺省) / `classic` | 外壳模式：classic 启用旧 shortcut 页布局/交互/状态 schema，opt-in 不影响默认渲染 |
| `layout.splitRatio` | 0.30–0.72（standard 0.54 / classic 0.46） | 初始左栏占比（拖拽仍可调并记忆） |
| `meta.versionTag` | 非空字符串 | header 版本徽标（classic 显示） |
| `meta.home` | `{href,label,title}` | header 首页按钮（classic 且 http 非 iframe 显示，anchor 打开 `href`） |
| `meta.chips` | `{type: tag}` | 预览栏 chip 文案映射（classic） |
| `meta.empty` | `{icon,title,body,noFile}` | 预览初始空态卡 / 无产出文案；`body` 的 `\n` 渲染 `<br>`（classic） |

classic 语义对齐：
- 图例与缩放条移入左栏工具条 `g-lbar`；header 按钮顺序/标题对齐原页（收起标题栏 / 收起图谱 / 重置视图 / 首页），标题栏整栏收起后由预览栏展示按钮恢复；footer 隐藏。
- 预览目标：`SC` 类型节点映射到同文件（或同名 basename）`OUT` 类型节点加载；chip/title 仍取点击节点，路径取目标 `file`（`./` 前缀）；无 `file` 显示 `meta.empty.noFile`；打开/刷新按钮仅在有目标时启用；classic iframe 追加 `?_t=` 缓存戳；初始空态卡与错误卡文案对齐原页。
- 状态：localStorage schema `{sel, split, collapsed, hdrHidden, zoomLocked, view:{x,y,k}}`（配合 `meta.stateKey` 可继承旧页键）；fit 视野对齐原页公式（画布 bbox 左右各加 22px 留白、fit 边距 26px、移动端 `MOBILE_MIN_ZOOM 0.72` 与 16px 边距）。
- 移动端（≤900px）：`body` 纵向滚动、上下分栏、看预览/看拓扑按钮、单指触摸平移与双指捏合缩放。
案例验证：/tmp/verify_shell.py 以 HTTP 对照原 shortcut 页 42/42 项全 PASS（header/version/home、图例与缩放位置和文案、初始与选中/无产出预览状态及按钮禁用态、toast、标题栏收起/展示、fit 缩放值、localStorage 键集合与字段、加载 URL 含 `_t`）；A1–A4 拓扑外观 15/15 保持 PASS。
收尾对齐：移动端上下分栏均撑满视口高度（`100dvh − header`），看预览/看拓扑滚动落点对齐原页（预览顶对齐标题栏下沿、看拓扑回顶）；看预览/看拓扑按钮改用原页双路径箭头 SVG（`stroke-width=2`）；header 行高/按钮高度对齐原页（49→51 / 45→47）。剩余有意差异：首页按钮为 `<a href>`（原页为 button+JS 跳转）。

## 13. 3.23 追加：classic 无分栏详情模式与 Prompt 案例切换

| 变更点 | 语义 |
|:--|:--|
| `layout.split: false`（缺省） | 不渲染右栏预览；classic 左栏全宽（移动端单栏满屏 `100dvh − header`），隐藏「看预览 / 看拓扑」按钮 |
| `layout.detail: true`（缺省；本批案例显式开启） | 点击节点弹详情浮层（标题/副标题/`detailHtml`/`explanation`/链接/来源；无正文也弹）；`toggleSelect:false` 再点已选节点重开详情浮层 |
| 案例 `data/graph-shortcut.json` | `shell:'classic'` + `split:false` + `detail:true` + `nodeTooltip:true`；改回 `split:true` + `splitRatio:0.46` 即还原原页分栏 |
| Prompt 门户「拓扑图演示」 | 菜单案例从 `demos/graph-demo.html` 切到 `demos/graph-shortcut.html`（原 graph-demo 保留在 demos 索引/guide 案例面） |
