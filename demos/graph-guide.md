# 🧩 拓扑图（模板E）

> html-gen **E 型 · 拓扑图（graph）**：把依赖关系数据（JSON，字段对齐 archify `architecture` schema 的兼容子集）渲染为自包含单文件页 —— 列分层拓扑 + 节点点击（打开链接 / 展开详情 / 跨图 drilldown）+ 可选的运行时取数（live）。
> 设计方案见 `documents/graph-template-design-v1.0-20261224.md`；键名以 `html-gen help graph` 为准；成套面落点见本文 §七 与 `documents/templates.md`。

## 一、使用场景

| 场景 | 说明 | 典型规模 |
|:---|:---|:---:|
| **依赖关系视图** | Shortcut → 模板 → 产出、服务 → 库 → 表、模块 → 文件 | 5–60 节点 |
| **拓扑导航** | 左拓扑右预览：点节点在右栏 iframe 加载同目录页面（`layout.split`） | 4–30 节点 |
| **多级下钻** | 总览图 → 子图（`drilldowns` + `parentHref` 返回） | 每图 4–20 节点 |
| **运行时数据** | 拓扑数据来自接口（`live.url` 定时 fetch + 对账） | 任意 |

### 与 B/A/C/D 型的关系

- B 型 doc：长文阅读；D 型 slide：分页演示；A 型 table：表格数据；C 型 knowledge：多篇导航壳。
- E 型 graph 只画「关系」：**节点**（`components`）+ **连线**（`connections`）+ **分组框**（`boundaries`）。节点的长文详情仍可交给 doc 页（`href` / `file`）。

### 不适合的场景

- 10 类图全都要（序列图 / ER / 时间线 / 瀑布）—— 只做拓扑一类。
- 需要导出 PNG/MP4、动效、编辑器 —— 不做（保持单文件轻页；demo 中位 61KB 的取向）。

## 二、方案设计

### 架构

```
Layer 1: style-guide.css（CSS 变量 + 骨架类）
Layer 2: layout-graph.html（模板：CSS + 壳 + 内联 JS 渲染器）
Layer 3: html-gen.py cmd_graph（校验 → 分层布局 → 注入 IR → 可选 live.js → 版本戳）
```

### 数据流

```
data.json ──► graph_validate（必填/枚举/引用/环/未知键）
          ──► graph_layout（显式 pos > 显式 col/row > Kahn 分层）→ 写回 col/pos
          ──► detail（markdown → detailHtml，构建期渲染）
          ──► inject(<!--GRAPH_IR--> = <script type="application/json">, <!--GRAPH_LIVE_JS-->)
          ──► stamp_generator → out.html
运行期：JS 读 IR → normalize → SVG 边 + HTML 节点 + 分组框 → 交互；live 页另注入刷新引擎
```

### 界面结构

- 顶部：h1 + 副标题 + 图例（按实际 component 类型合成）+ 状态位（live）+ 刷新/重置视图按钮。
- 主区：舞台（节点/边/分组框，可平移缩放）+ 详情抽屉（右浮层）+ split 模式下的右栏预览。
- 页脚：`节点 N · 连接 M · 分组 K` + live 的「最近一次 fetch 时刻（N 分钟前）」。

### 关键设计决策

- **构建期算坐标**：Python 写 `col/pos` 进 IR ⇒ 产物确定、可被 baseline 钉住、首帧零计算；JS 只对 live 新增节点做列尾补位，不做全量重排（避免阅读位置跳变）。
- **数据面/渲染面分离**：IR 单独一块 JSON，`window.__graphRuntime.applyIr(newIr)` 是对账入口（为 live 留口）。
- **live 条件注入**：IR 无 `live.url` ⇒ 静态页完全不含刷新脚本（体积零负担）。
- **不碰 doc 模板**：doc gz 9,407B 只剩 ≈2.9KB 预算且戳一改波及 12 仓 KB ⇒ 新模板独立。

## 三、数据格式（graph IR v1）

顶层键：`schema_version` / `diagram_type` / `meta` / `layout` / `components` / `connections` / `boundaries` / `live` / `output`（键说明见 `html-gen help graph`）。

```json
{
  "components": [
    {"id": "sc", "type": "frontend", "label": "Shortcut 实例", "sublabel": "健康报告入口",
     "tag": "SC", "col": 0, "detail": "**说明**", "href": "detail.html"},
    {"id": "out", "type": "database", "label": "身体健康报告", "col": 2, "file": "render/daily-report.html"}
  ],
  "connections": [{"from": "sc", "to": "out", "label": "加载", "variant": "dashed"}],
  "boundaries": [{"label": "Shortcut 层", "wraps": ["sc"]}]
}
```

### 节点类型（7）

`frontend` 蓝 · `backend` 绿 · `database` 黄 · `cloud` 紫 · `security` 粉 · `messagebus` 橙 · `external` 灰（未知类型降级为灰 + stderr 告警）。

### 节点键（16）

`id` `type` `label`（必填）｜ `sublabel` `tag` `detail` `explanation` `href` `drilldowns` `sources` `change` `emphasis` `row` `col` `pos` `file`。

### 连线键（4）

`from` `to`（必填）｜ `label` ｜ `variant`（`default` 实线 / `dashed` 虚线）。

### 分组框（3）

`label`（必填）｜ `wraps`（节点 id 数组）｜ `pad`（外扩 px，默认 16）。

### 变更标记

`change` ∈ `added`（绿描边） / `modified`（黄描边） / `removed`（虚线 + 删除线） / `unchanged`；`emphasis: true` = 重描边加粗（不只靠颜色）。

### live 块（可选）

`url` ｜ `intervalMs`（0 = 仅手动）｜ `etag` ｜ `rowKey`（默认 `id`）｜ `mode`（`merge` 默认 / `replace`）。

### 布局与校验

- 位置优先级：`pos`（`[x,y]` px）> `col`/`row`（整数）> `auto`（Kahn 拓扑分层：入度 0 = 第 0 列）。
- **回环**：未显式 `col` 的环 ⇒ `exit 2`（给环上节点显式 `col` 即可）。
- 非法引用（`from`/`to` 不存在、`wraps` 里 id 不存在）⇒ `exit 2`；未知键 ⇒ stderr 告警（`--strict` 转错误）。
- 交互开关：`layout.split`（缺省 `false`；`true` 才显示右栏 iframe 预览 `file`）、`layout.detail`（缺省 `true`；点击节点弹详情浮层，节点无正文也显示标题/副标题/链接，`false` 只选中/高亮/预览）、`layout.zoomLock`（默认锁滚轮缩放）；`split:false` 时拓扑占满宽度（classic 移动端单栏满屏、隐藏看预览/看拓扑）。
- 可选渲染旋钮（缺省均保持基础渲染）：`layout.edgePorts`（`center`/`fan`）、`edgeStyle`（`mono`/`sourceType`）、`edgeLabels`（`always`/`selected`/`none`）、`edgeDim`（选中后非热边淡出）、`highlight`（`chain`/`hop2`）、`toggleSelect`（再点已选节点取消；`false` 保持选中：split 时重载预览，无分栏时重开详情浮层）；`meta.columns`（列头 `[{label,count}]`）、`meta.stateKey`（localStorage 键覆盖，缺省按路径隔离）。
- 可选节点呈现（A4）：`meta.colors` 类型色覆盖 `{type: 颜色}`、`components[].color` 节点颜色、`layout.nodeVariant`（`flat`/`soft`）、`nodeTooltip`（`label · sublabel/file`）、`openBadge`（false 隐藏 ↗ 并禁用双击/Alt 打开）。
- 可选 classic 外壳（对齐旧 shortcut 页）：`layout.shell: 'classic'` + `layout.splitRatio`（缺省 0.46，仅 `split:true` 生效）、`meta.versionTag`、`meta.home`（`{href,label,title}`）、`meta.chips`（`{type: tag}`）、`meta.empty`（`{icon,title,body,noFile}`）；图例/缩放条并入左栏工具条、预览栏 chip+标题+路径、toast、标题栏整栏收起、状态 schema 兼容旧页（`meta.stateKey`）；`split:true` 时移动端上下分栏 + 看预览/看拓扑 + 触控平移/双指缩放，`split:false` 时无预览栏与滚动按钮。

## 四、功能清单

### 已实现 ✅

- 自动分层（Kahn）+ 显式 `col`/`row`/`pos`；贝塞尔边 + 箭头（实线/虚线）；分组框。
- 节点选中 → 高亮入出链 + 其余置灰（`layout.highlight=hop2` 可切无向 2 跳）；`layout.detail`（缺省 `true`）点击节点弹详情浮层（`detail` markdown 构建期渲染 / `explanation` 兜底；无正文也有标题/副标题/链接）；`href` / `drilldowns` 打开（「↗」或双击）。
- 渲染旋钮：列头（`meta.columns`）、连线接点/着色/标签/淡出（`edgePorts`/`edgeStyle`/`edgeLabels`/`edgeDim`）、无向 2 跳高亮 / 不 toggle 选中（`highlight`/`toggleSelect`）、节点渐变卡/提示/角标（`nodeVariant`/`nodeTooltip`/`openBadge` + `meta.colors`/节点 `color`）。
- classic 外壳（`layout.shell: 'classic'`）：版本徽标/首页按钮/预览芯片与空态卡（`meta.versionTag`/`home`/`chips`/`empty`）、图例与缩放条移入左栏工具条、预览栏 chip+标题+路径（点击复制）、toast 提示、标题栏整栏收起/展示、分栏比例记忆（`splitRatio`）；`split:true` 时移动端上下分栏 + 看预览/看拓扑按钮 + 触控平移/双指缩放，`split:false` 时左栏全宽 / 移动端单栏满屏并隐藏滚动按钮；状态键可继承旧页（`meta.stateKey`）。
- 缩放 0.35–2.2 / 拖拽平移 / 重置视图（`0` 键）；Esc 取消选中（Esc/0 均落盘状态）；状态键默认按页面路径隔离，`meta.stateKey` 可覆盖。
- `layout.split`（缺省 `false`）：`true` 时右栏 iframe 预览 `file` 节点（8s 看门狗 + 错误卡 + 重试/新页签/忽略 + 拖拽分栏 + localStorage 记忆）；`false` 时不渲染右栏预览，点击节点只走详情浮层（classic 移动端满屏）。
- 跨图：`parentHref` → 头部「← 返回」。
- **live**：`--data-url` / IR `live.url` ⇒ 条件注入刷新引擎（手动刷新 + 定时 + 页隐藏暂停 + 指数退避 + AbortController + ETag +「最近一次 fetch 时刻（N 分钟前）」）；`merge` 模式按 `rowKey` 对账（保留选中/视口，消失节点标 removed ghost）。

### 待实现 🔜

- 节点级 `views` 预设、`--strict` 的 schema 文件导出（`help graph --json` 已可用）。
- 运行期 `detail` 更新（当前 live 只更新数据字段）。

## 五、快速开始

```bash
# 静态图（默认自动分层）
python3 html-gen.py graph -d data/graph-demo.json -o demos/graph-demo.html

# 带运行时取数（写 live.url / live.intervalMs）
python3 html-gen.py graph -d data/graph-demo.json --data-url /api/topology --interval 60 -o graph.html

# 严格校验（未知键视为错误）
python3 html-gen.py graph -d data/graph-demo.json --strict -o graph.html
```

### 命令行参数

| 参数 | 说明 |
|:---|:---|
| `-d/--data` | JSON 数据文件（必填） |
| `-o/--output` | 输出 HTML（兜底：JSON 顶层 `output`） |
| `--title` / `--subtitle` | 覆盖 `meta.title` / `meta.subtitle` |
| `--strict` | 未知键视为错误（exit 2） |
| `--data-url` / `--interval` | 写入 `live.url` / `live.intervalMs`（`--interval` 单位秒） |
| `--github-url` / `--home-url` / `--favicon` / `--quiet` | 与其他模板同款 |

## 六、模板案例

- `demos/graph-demo.html` ← `data/graph-demo.json`：18 节点 / 14 连接 / 3 分组框（Shortcut 依赖拓扑），含详情、emphasis、change、drilldowns。
- `demos/graph-detail.html` ← `data/graph-detail.json`：drilldown 子页（自动分层 + `parentHref` 返回）。
- `demos/graph-split-demo.html` ← `data/graph-split-demo.json`：分栏预览（`layout.split`，`file` 节点在右栏加载）。
- `demos/graph-shortcut.html` ← `data/graph-shortcut.json`：**Shortcut 视图导航 classic 案例**（20 节点 / 16 连线，开 A1–A4 旋钮 + `layout.shell:'classic'`；`split:false` 隐藏右侧渲染预览、`detail:true` 点击节点弹详情浮层、`zoomLock:true`；改回 `split:true` + `splitRatio:0.46` 即还原原页分栏）；**Prompt 门户「拓扑图演示」案例即此页**（`prompts/?group=graph&item=拓扑图演示`）；
  其 `file` 指向 www 仓的 `render/*.html`，本仓无对应文件 → 详情内文件链接 404 属预期，只用于看布局与交互形态。

## 七、影响面说明

> 改本模板的能力/键/行为时按此表逐面清点；**单源权威是 `documents/templates.md` §影响面矩阵**（含判据命令与 1→8 标准流程），这里只列本模板落点。

| 面 | 本模板落点 |
|:---|:---|
| **指令面** | `html-gen help graph`（`TEMPLATE_CONTRACT['graph']`：顶层键 / meta / layout / components / connections / boundaries / live / 节点类型 / 变更标记 / 交互行为 / CLI） |
| **Skills 面** | `skills/html-gen-graph/SKILL.md`、`skills/html-gen/SKILL.md`（总览 E 型行 + E 型段） |
| **文档面** | 本文件（→ `graph-guide.html`）、`documents/templates.md`、`documents/data-formats.md`（graph 输入段）、`documents/graph-template-design-v1.0-20261224.md`、`features.md` |
| **案例面** | `demos/graph-demo.html` + `data/graph-demo.json`；`demos/graph-detail.html` + `data/graph-detail.json`；`demos/graph-split-demo.html` + `data/graph-split-demo.json`；`demos/graph-shortcut.html` + `data/graph-shortcut.json`（classic 无分栏+详情浮层，Prompt 门户「拓扑图演示」）；`data/_demos-data.json` 卡片话术 |
| **测试面** | `tests/test_graph_schema.py`（校验/布局/环）、`tests/test_graph_interact.py`（Selenium 交互）、`tests/test_graph_live.py`（假 API 对账）、`tests/test_help_contract.py`、`tests/test_page_weight.py` |
| **基线/门禁面** | `scripts/baseline.py`（`GRAPH_PRODUCTS` + `SUBSET`）、`data/_render-baseline.json`、`documents/docs-index.md` |
| **打包面** | `src/html_gen/layout-graph.html` → `scripts/build-package.py`；`prompts/index.html` 由 `html-gen prompt --site` 出（+ 拓扑图页签） |
