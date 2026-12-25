---
name: html-gen-graph
description: html-gen E 型拓扑图模板规范。用 html-gen graph 生成依赖关系/拓扑图页面（节点点击、详情浮层、drilldown、split 预览、classic 外壳、可选 live）时参考。
version: 1.0.0
author: dev
license: MIT
metadata:
  related_skills: [html-gen, html-gen-doc, html-gen-table]
---

# html-gen E 型拓扑图规范（graph）

## 概述

E 型拓扑图把依赖关系数据（JSON）渲染为自包含单文件页：**列分层拓扑**（HTML 节点 + SVG 贝塞尔边 + 分组框）+ 节点交互（选中高亮 / 详情抽屉 / 打开链接 / 跨图 drilldown）+ 可再生布局 + 可选**运行时取数（live）**。
数据规范对齐 archify `architecture` schema 的兼容子集（`components` / `connections` / `boundaries` / `meta` / `layout`，外加 `live`）。

## 何时使用

- 依赖/流程/链路需要「看得见关系」：Shortcut → 模板 → 产出、服务 → 库 → 表、模块 → 文件
- 需要点节点看详情 / 跳详情页 / 下钻子图（`drilldowns` + `parentHref`）
- 需要「左拓扑右预览」导航页（`layout.split` + 节点 `file`）或旧 shortcut 式 classic 外壳（`layout.shell: 'classic'`；无分栏时点击节点弹详情浮层）
- 需要运行时刷新拓扑（`live.url`；见「live 数据」段）

不适合：序列图/ER/时间线/瀑布（只做拓扑一类）；需要导出图片/动画/编辑器（不做）。

## CLI 用法

```shell
html-gen graph -d data.json [-o out.html] [--title "标题"] [--subtitle "副标题"] [--strict]
html-gen graph -d data.json --data-url /api/topology --interval 60 -o graph.html
```

- 逐 flag 清单与默认值见 **`html-gen help graph`** 的「CLI 参数」段
- `--strict`：未知键视为错误（exit 2）；缺省仅 stderr 告警
- 输出目标：`-o` > JSON 顶层 `output` > 中断（exit 1）
- 退出码：0 成功 / 1 输入文件或输出目标缺失 / 2 校验失败（回环、引用不存在、缺必填）

## 数据格式

### 最小可用

```json
{
  "components": [
    {"id": "sc", "type": "frontend", "label": "Shortcut 实例", "sublabel": "健康报告入口"},
    {"id": "tpl", "type": "backend", "label": "报告模板"},
    {"id": "out", "type": "database", "label": "身体健康报告", "file": "render/daily-report.html"}
  ],
  "connections": [
    {"from": "sc", "to": "tpl", "label": "加载"},
    {"from": "tpl", "to": "out", "label": "生成", "variant": "dashed"}
  ]
}
```

### 顶层键

`schema_version` / `diagram_type` / `meta` / `layout` / `components`（必填）/ `connections` / `boundaries` / `live` / `output`

### 节点键（components[]）

| 键 | 说明 |
|:--|:--|
| `id` `type` `label` | **必填**；`type` 见下表 |
| `sublabel` `tag` | 副标题（单行省略）/ 右上角短标签 |
| `detail` | 点击展开的详情（**markdown**，构建期渲染） |
| `explanation` | 纯文本长说明（`detail` 缺失时展示） |
| `href` | 链接（「↗」角标或双击打开新页签） |
| `drilldowns` | 跨图目标数组（字符串或 `{label, href}`） |
| `sources` | 来源引用数组 |
| `change` | `added` / `modified` / `removed`（ghost）/ `unchanged` |
| `emphasis` | 布尔：重描边加粗（不只靠颜色） |
| `col` `row` `pos` | 显式位置（`pos` = `[x, y]` px，优先于 col/row） |
| `file` | 同目录页面路径（`layout.split: true` 下点击加载到右栏；`layout.split: false` 时仅作为详情浮层链接） |

### 节点类型（缺省配色）

`frontend` 蓝 · `backend` 绿 · `database` 黄 · `cloud` 紫 · `security` 粉 · `messagebus` 橙 · `external` 灰（未知值降级灰 + 告警）

### 连线键（connections[]）

`from` `to`（必填，必须指向存在的节点）｜ `label` ｜ `variant`（`default` 实线 / `dashed` 虚线）

### 分组框（boundaries[]）

`label`（必填）｜ `wraps`（节点 id 数组，必须都存在）｜ `pad`（外扩 px，默认 16）

### 布局

- 位置优先级：`pos` > `col`+`row` > 自动（**Kahn 拓扑分层**：入度 0 = 第 0 列）
- **回环**（未显式 `col`）：exit 2 —— 给环上节点显式 `col` 即可
- `layout` 参数：`gapX`(74) `gapY`(27) `nodeW`(176) `nodeH`(56) `split`(false) `detail`(true) `zoomLock`(false)
  - `detail`（缺省 `true`）→ 点击节点弹详情浮层（标题/副标题/`detailHtml`/`explanation`/链接/来源；节点无正文也弹）；`detail: false` → 只选中 + 高亮链路 + 预览；`zoomLock: true` → 默认锁滚轮缩放（−/%/+ 仍可用）
  - `split: false`（缺省）→ 不显示右栏预览，拓扑占满宽度（classic 下移动端单栏满屏、隐藏看预览/看拓扑）；`split: true` → 左拓扑右预览
  - 渲染旋钮（缺省保持基础渲染）：`edgePorts`（`center`|`fan` 按出入度扇形分接点）、`edgeStyle`（`mono`|`sourceType` 按源类型着色箭头与热边，并同步原页基础边样式）、`edgeLabels`（`always`|`selected`|`none`）、`edgeDim`（`true` 选中后非热边淡出）、`highlight`（`chain`|`hop2` 无向 2 跳）、`toggleSelect`（`false` 再点已选节点保持选中：split 时重载预览，无分栏且 `detail≠false` 时重开详情浮层）
  - 节点呈现（A4）：`nodeVariant`（`flat`|`soft` 按类型色渐变卡+左色条+hover 上浮）、`nodeTooltip`（`true` 节点 `title = label · sublabel/file`，sublabel 优先）、`openBadge`（`false` 隐藏 `↗` 并禁用双击/Alt 打开）
  - classic 外壳：`shell`（`standard` 缺省 / `classic` 旧 shortcut 外壳：图例/缩放条并入左栏工具条、预览栏 chip+标题+路径、toast、标题栏整栏收起/展示；`split:true` 时移动端上下分栏 + 看预览/看拓扑 + 触控平移/双指缩放；`split:false` 时单栏满屏、无预览栏与滚动按钮）、`splitRatio`（0.30–0.72，缺省 standard 0.54 / classic 0.46）

### meta

`title` / `subtitle` / `legend`（`[{type,label}]`，缺省按实际类型合成） / `parentHref`（头部「← 返回」） / `columns`（列头 `[{label,count}]`，count 缺省按列节点数自动、`false` 隐藏）/ `stateKey`（状态 localStorage 键覆盖，缺省按页面路径隔离；classic 可设旧页键如 `gather-view:v1.3`）/ `colors`（类型色覆盖 `{type: 颜色}`，节点/图例/箭头/热边同源；节点级另见 `components[].color`）/ `versionTag`（classic 版本徽标）/ `home`（classic 首页按钮 `{href,label,title}`，http 非 iframe 显示）/ `chips`（classic 预览芯片 `{type: tag}`）/ `empty`（classic 空态卡 `{icon,title,body,noFile}`，`body` 的 `\n` 渲染 `<br>`）

### live 数据（运行时取数）

```json
"live": {"url": "/api/topology", "intervalMs": 60000, "etag": true, "rowKey": "id", "mode": "merge"}
```

- 无 `live.url` ⇒ 纯静态页（不注入刷新脚本）
- `mode`: `merge`（按 `rowKey` 合并：老节点保位、新节点列尾补位、消失标 `removed` ghost）｜ `replace`（全量替换）
- 行为：首帧用内嵌种子 IR 直接画 → 定时/手动刷新（`document.hidden` 暂停 + 指数退避 + `AbortController` + ETag 304）→ 页脚「最近一次 fetch 时刻（N 分钟前）」
- 失败：头部状态「数据源失败（N 次）· 重试 ｜ 显示快照」+ 快照继续展示
- 运行期只更新数据字段（label/sublabel/tag/change/emphasis/连接增删）；`detail`/`explanation` 属构建期

## 交互速查

| 动作 | 效果 |
|:--|:--|
| 点节点 | 选中 + **高亮整条链路**（上游∪下游节点与全部连线；`highlight: hop2` 改为无向 2 跳）+ 其余置灰；`layout.detail≠false`（缺省）时开详情浮层（有 `detail`/`explanation` 显示正文，否则显示标题/副标题/链接）；`layout.split: true` 同时加载右栏预览 |
| 再点 / `Esc` | 取消选中（`toggleSelect: false` 保持选中：split 时重载预览，无分栏时重开详情浮层）/ 关抽屉；`Esc`、`0` 都会落盘状态 |
| 滚轮 | 缩放 0.35–2.2（以光标为中心；`zoomLock` 时禁用） |
| 缩放控件（左下） | 🔒 锁定滚轮 / − / 百分比 / + |
| 头部按钮 | 收起标题栏 · 收起图谱（split 时，预览铺满）· 新页签（被 iframe 嵌入时，开本页）· 重置视图 |
| 预览栏 | 复制路径 · 新页签 · 重试（错误卡另有 复制路径 / 忽略并继续） |
| 按钮形态 | 全部图标按钮（内联 SVG，无可见文字；`title` / `aria-label` 写原文字标题）|
| 状态 | 选中/缩放平移/标题栏收起/收起图谱/分栏/缩放锁 写 `localStorage`（`html-gen:graph:state` 默认按页面路径隔离，`meta.stateKey` 可覆盖），刷新还原；PC 还原回填预览 |
| 移动端 | ≤900px：`split:true` 上下分栏（+ 看预览/看拓扑滚动按钮），`split:false` 单栏满屏；不自动拉预览（只还原选中态）；≤480px 图例只留色点 |
| 空白拖拽 | 平移 |
| `0` 或「重置视图」 | fit 到视口 |
| 「↗」角标 / 双击 | 打开 `href` / `drilldowns[0]` / `file`（新页签） |

## 常见坑

- 有向环不给 `col` → exit 2（报错会点名回环节点）
- `wraps` / `from` / `to` 指向不存在的 id → exit 2
- `detail` 是 markdown 不是 HTML；要原样 HTML 请写 `explanation`
- split 预览只在 `layout.split: true` 时生效；`split:false` 时点击节点只弹详情浮层（classic 无分栏不会渲染右栏，要右栏预览必须 `split:true`）；`file` 是相对**页面**的路径（同目录）
- classic 分栏比例 `splitRatio` 只在 `split:true` 时有视觉作用；`split:false` 时左栏自动全宽/移动端满屏并隐藏看预览/看拓扑按钮
- `--interval` 单位是**秒**（写入 IR 时转毫秒）

## 验证

```shell
python3 html-gen.py graph -d data/graph-demo.json -o /tmp/g.html && grep -c 'id="graph-ir"' /tmp/g.html
python3 -m pytest tests/test_graph_schema.py tests/test_graph_interact.py tests/test_graph_live.py -q -n 0
```

## 相关

- `html-gen help graph` — 键规范单一事实源
- `demos/graph-guide.md` — 模板方案指南（场景/数据格式/影响面）
- `demos/graph-shortcut.html` + `data/graph-shortcut.json` — classic 无分栏 + 点击详情浮层案例（Prompt 门户「拓扑图演示」）
- `documents/graph-template-design-v1.0-20261224.md` — 设计方案（含 live 架构）
- `documents/templates.md` — 影响面矩阵 / 模板成套面现状
