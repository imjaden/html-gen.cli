---
name: html-gen
description: Use when asked to generate HTML from markdown or JSON using html-gen, create data table pages, knowledge bases, slide presentations, or document pages. Use when user references html-gen CLI or wants markdown converted to styled HTML.
version: 2.7.0
author: dev
license: MIT
metadata:
  hermes:
    tags: [html-gen, template, markdown-to-html, json-to-html, cli, data-table, knowledge-base, slide, document]
    related_skills: [html-gen-table]
---

# html-gen — HTML 模板 CLI 生成器

## 概述

`html-gen` 是一个零依赖 Python CLI 工具，将 Markdown/JSON 数据注入 HTML 模板，输出自包含单文件 HTML。深色主题，5 种模板类型（A/B/C/D + E 型拓扑图）。

## 四型总览

| 类型 | 模板文件 | 命令 | 输入 | 输出场景 |
|:---|:---|:---|:---|:---|
| A 型 · 数据表格 | `layout-table.html` | `table` | JSON 数据 | 文件索引、项目列表、数据浏览 |
| B 型 · 文档阅读 | `layout-doc.html` | `doc` | Markdown | 分析报告、技术文档、长文阅读 |
| C 型 · 知识库 | `layout-knowledge.html` | `knowledge` | JSON 条目+类目 | 知识库、面试准备、项目 Wiki |
| D 型 · 幻灯片 | `layout-slide.html` | `slide` | Markdown | 课件演示、会议分享、分段阅读 |
| E 型 · 拓扑图 | `layout-graph.html` | `graph` | JSON 关系数据 | 依赖关系、拓扑导航、跨图下钻、live 拓扑 |

> A 型表格的详细列配置、操作按钮、Tab 过滤等高级功能参见 `html-gen-table` skill。
> E 型拓扑图的字段表 / 交互 / live 约定参见 `html-gen-graph` skill 与 `html-gen help graph`。

## CLI 命令

```shell
# B 型 — Markdown → 文档
html-gen doc -i report.md -o report.html

> 默认隐藏侧边栏/工具栏（Bare 模式）；独立完整浏览加 `?sidebar=1&toolbar=1` [--title "标题"] [--subtitle "副标题"]（自动剥离 YAML frontmatter）

# D 型 — Markdown → 幻灯片
html-gen slide -i slides.md -o slides.html [--title "标题"] [--subtitle "副标题"]

# A 型 — JSON → 数据表格
html-gen table -d data.json [--title "标题"] [-o index.html]

# C 型 — JSON → 知识库
html-gen knowledge -d data.json [-g groups.json] [--title "标题"] [--welcome "欢迎语"] [-o kb.html]

# E 型 — JSON → 拓扑图（可选运行时取数）
html-gen graph -d data.json [-o graph.html] [--strict]
html-gen graph -d data.json --data-url /api/topology --interval 60 -o graph.html
```

输出均为自包含单文件 HTML（CSS 内联，零外部依赖）。

四渲染子命令通用参数：`--github-url <url>`（右上角 GitHub corner，默认不带）、`--home-url <url>`（demo 首页入口）、`--favicon <url>`（favicon 图标，默认注入 `DEFAULT_FAVICON`，显式空串禁用）、`--quiet`（仅打印路径）；环境变量兜底 `HTML_GEN_GITHUB_URL` / `HTML_GEN_HOME_URL` / `HTML_GEN_FAVICON`（CLI 参数优先）。

**table 专属**：`--feedback-repo <owner/repo>`（GitHub Issue 反馈通道开关；默认不注入，显式空串禁用，env `HTML_GEN_FEEDBACK_REPO`，CLI > env > JSON `options.feedback.repo`）。启用后分栏预览 header 出 ✏️ 按钮 → 跳转 GitHub Issue Form（v1.3 起字段为**下拉选择**，主键/匹配键/视频列不可选）；表单模板名由 `options.feedback.template` 指定。脚本 `python3 scripts/countries-issue-sync.py`（`scripts/feedback-targets.yaml`）校验写回：`--list`（每条附 `--issue N --dry-run` 引导）/ `--dry-run` / `--apply`（默认自动 `git commit`，显式 pathspec 仅数据+产物，`--no-commit` 关闭，只提交不推送；回评带本地短 sha）；`--issue N --field KEY --value TEXT|--value-file PATH`（人工裁决）；`--check-template`（模板 ↔ config 一致性校验）。设计: documents/solutions/countries-issue-feedback-design-v1.4-20260911.md。

## prompt — 项目 skills 输出

skills/ 每子目录一个 skill（含 SKILL.md），可拼接 references/*.md：

```shell
html-gen prompt                    # 列出全部 skill (名称 + 摘要)
html-gen prompt <skill>            # 输出该 skill 摘要 + 章节
html-gen prompt <skill> --brief    # 仅摘要
html-gen prompt <skill> --json     # JSON 信封 {status,data,error}
html-gen prompt --site             # 生成 prompts/ 在线阅读站点 (31 文件)
html-gen prompt --site --dir <path> # 站点输出目录覆盖 (默认 仓库根/prompts/)
```

`--site` 产物（勿手改，由生成器产出；一律剥离 YAML frontmatter）：
- `prompts/index.html` — HG Prompt 门户（5 tab：表格（模板A） / 文档（模板B） / 知识库（模板C） / 幻灯片（模板D） / 通用 CLI；纵向 = 指令 CLI / 模板语法 / 使用案例；guide/case 以 iframe 加载 demos/ 页）
- `prompts/kb/{skill}.html` ×9 — 每 skill 的 doc detail 页
- `prompts/{skill}.md` / `.json` ×18 + `prompts/all.md` — curl 契约文件
- `prompts/_kb-groups.json` / `_kb-data.json` — 门户运行时数据（Jekyll `_` 前缀不发布，已内联 index.html）

curl 契约 URL（GitHub Pages 域）：
```shell
curl -s https://html-gen.cli.jaden.tech/prompts/              # 门户
curl -s https://html-gen.cli.jaden.tech/prompts/kb/html-gen.html
curl -s https://html-gen.cli.jaden.tech/prompts/html-gen.md    # 单 skill 纯 md
curl -s https://html-gen.cli.jaden.tech/prompts/html-gen.json  # JSON 信封
curl -s https://html-gen.cli.jaden.tech/prompts/all.md         # 全量合集
```

`--site` 与 `skill` / `--brief` / `--json` 互斥。

## 支持的 Markdown 语法

`md_to_html()` 内置渲染器支持以下语法子集。**AI 生成 Markdown 时必须遵守此规范**：

### 块级元素

| 语法 | 写法 | 说明 |
|:---|:---|:---|
| h1 标题 | `# 标题` | 全文档唯一 |
| h2 标题 | `## 标题` | 自动加入 TOC、slide 分页边界 |
| h3 标题 | `### 标题` | 自动加入 TOC |
| 无序列表 | `- 列表项` | 连续自动合并为 `<ul>` |
| 有序列表 | `1. 列表项` | 连续自动合并为 `<ol>` |
| 表格 | `\| A \| B \|` + `\|:---\|:---\|` | 第二行为对齐分隔行 |
| 围栏代码块 | ` ```lang ` … ` ``` ` | 支持变长 fence 嵌套 |
| 引用 | `> 文字` | 单行模式 |
| 分隔线 | `---` | 连续 3+ 短横 |
| Callout 提示框 | `> **Note:** 内容` | 支持 Note/Tip/Warning/Danger/Caution + 中文对应词 |

### 行内元素

| 语法 | 写法 | 说明 |
|:---|:---|:---|
| 加粗 | `**文字**` | 全局有效，表格内也支持 |
| 斜体 | `*文字*` | `**` 优先匹配 |
| 行内代码 | `` `code` `` | 在 `<pre><code>` 内无效 |
| 链接 | `[文字](url)` | 自动 `target="_blank"` |
| 图片 | `不解析` | 用纯 HTML `<img>` 代替 |

### 不支持

- 缩进子列表（平铺即可）
- 图片 Markdown 语法 `![alt](url)`
- HTML 标签（会被转义）
- Emoji 短码 `:smile:`（直接用 Unicode Emoji）

### Callout 关键词对照

```
> **Note:** ...     > **注意**：...
> **Tip:** ...      > **提示**：...
> **Warning:** ...  > **警告**：...
> **Danger:** ...   > **危险**：...
> **Caution:** ...  > **注意**：...
```

## B 型 · 文档阅读 (doc)

**输入**: Markdown 文件  
**输出**: 侧边栏 TOC + 内容区 HTML 文档

自动功能：
- 从 h2/h3 生成侧边栏目录，点击平滑滚动
- 滚动时自动高亮当前章节
- 代码块悬停复制按钮 + CSS 行号
- h2/h3 悬浮 ¶ 锚点链接，点击复制 `#id`
- 顶部阅读进度条
- 图片点击灯箱放大
- 外链自动归档到文档底部
- 文件元信息（路径/创建时间/字数/阅读时长）

**用法**:
```shell
html-gen doc -i report.md -o report.html

> 默认隐藏侧边栏/工具栏（Bare 模式）；独立完整浏览加 `?sidebar=1&toolbar=1` --title "标题" --subtitle "副标题"
```

## D 型 · 幻灯片 (slide)

**输入**: Markdown 文件（每个 `##` 为一页）  
**输出**: h2 分页幻灯片 + 底部圆点导航

自动功能：
- 封面页（h1 标题 + 副标题 + 元信息 + 节数统计）
- h2 自动分页，每个二级标题独立一页
- 键盘翻页：← → Space Home End
- 底部圆点导航（已读/当前/未读三色）
- 右上角页码 n/N（3s 渐隐）
- F 键全屏演示
- localStorage 进度保存
- 侧边栏 TOC（h3 默认隐藏，可通过 H3 开关显示）
- >50 h2 时显示性能警告

**用法**:
```shell
html-gen slide -i slides.md -o slides.html --title "标题" --subtitle "副标题"
```

## A 型 · 数据表格 (table)

**输入**: JSON 数据（简单数组 或 结构化对象）  
**输出**: 可搜索/排序/分页的交互表格

### 简单格式

```json
[{"名称": "项目A", "数量": 10}, {"名称": "项目B", "数量": 20}]
```

列名自动从首条 key 推导。

### 结构化格式

```json
{
  "columns": [
    {"key": "name", "label": "名称", "sortable": true, "locale": "zh"},
    {"key": "stars", "label": "Stars", "type": "number"},
    {"key": "actions", "label": "操作", "type": "actions", "actions": [
      {"icon": "📋", "label": "复制", "copyKey": "name"},
      {"icon": "🔗", "label": "打开", "hrefKey": "url"},
      {"icon": "👁️", "label": "详情", "desc": "查看详细信息"}
    ]}
  ],
  "data": [
    {"name": "project-a", "stars": 120, "url": "https://github.com/..."}
  ],
  "tabs": [
    {"key": "all", "label": "全部"},
    {"key": "Python", "label": "🐍 Python", "field": "lang"}
  ],
  "options": {"pageSize": 30, "exportCSV": true, "rowSelect": true}
}
```

列类型: `string`(默认) / `number` / `actions`。详见 `html-gen-table` skill。

## C 型 · 知识库 (knowledge)

**输入**: JSON 条目 + 可选类目分组  
**输出**: 顶部标签栏 + 左侧章节 + 右侧内容区

### 数据格式

```json
[
  {
    "title": "条目名称",
    "group": "所属类目",
    "section": "子分类",
    "badge": "标记",
    "desc": "<p>HTML 内容（内联渲染）</p>",
    "url": "detail.html"
  }
]
```

- `title`(必填): 条目名称
- `group`(必填): 所属类目，对应顶部 Tab
- `section`(可选): 子分类，侧栏分组
- `badge`(可选): 标记文本
- `desc`: 内联 HTML 内容（与 url 二选一）
- `url`: 外部 HTML 路径（iframe 加载，与 desc 二选一）

### 类目分组（可选）

```json
[
  {"key": "Agent 框架", "label": "🤖 Agent 框架", "icon": "🤖"},
  {"key": "HTML 工具", "label": "🌐 HTML 工具", "icon": "🌐"}
]
```

不提供 groups 时，从条目的 `group` 字段自动推导。

### 用法

```shell
# 自动推导类目
html-gen knowledge -d data.json --title "知识库" -o kb.html

# 指定类目
html-gen knowledge -d data.json -g groups.json --title "知识库" --welcome "从上方类目选择" -o kb.html
```

### 交互（v3.6 起）

- **根页**：欢迎语 + 菜单地图表（列 = 横向页签 / 每列纵向平铺该组条目 / 长列 >12 折叠「＋N 更多」/ 条目 + badge，点击直达）；点侧栏标题回根页
- **搜索**：`⌘/Ctrl+K`、`Ctrl+F` 或侧栏 🔍 打开独立面板（匹配 条目名 / 子分类 / 描述 / 全名 / 类目，不含正文），`↑↓←→` / `Enter` / `Esc`
- **`⌘F` 归浏览器 / `Ctrl+F` 开面板**：模板不拦截原生查找；Ctrl+F 幂等打开并聚焦输入框；两条搜索互不冲突
- **复制路径**：标题右侧 ⧉（中文参数解码为原文）；切页签回根页；`?view=root` 强制根页

## E 型 · 拓扑图 (graph)

**输入**: JSON 关系数据（`components` / `connections` / `boundaries`，字段对齐 archify `architecture` schema 的兼容子集）  
**输出**: 列分层拓扑（HTML 节点 + SVG 贝塞尔边 + 分组框）+ 节点交互 + 可选 live 刷新

### 最小数据

```json
{
  "components": [
    {"id": "sc", "type": "frontend", "label": "Shortcut 实例", "sublabel": "入口", "detail": "**说明**"},
    {"id": "out", "type": "database", "label": "报告产出", "file": "render/daily-report.html"}
  ],
  "connections": [{"from": "sc", "to": "out", "label": "加载", "variant": "dashed"}],
  "boundaries": [{"label": "Shortcut 层", "wraps": ["sc"]}]
}
```

- 节点必填 `id`/`type`/`label`；`type` ∈ frontend/backend/database/cloud/security/messagebus/external
- 位置：`pos` `[x,y]` > `col`/`row` > 自动 **Kahn 分层**；有向环须显式 `col`（否则 exit 2）
- 交互：点节点**高亮整条链路**（上游∪下游；`layout.highlight: hop2` 切无向 2 跳）+ 详情浮层（`layout.detail` 缺省 `true`；`detail` markdown 构建期渲染，无正文也显示标题/副标题/链接，`false` 可关）；再点取消（`layout.toggleSelect: false` 保持选中：split 时重载预览、无分栏时重开详情浮层）；`href`/`drilldowns` 跨图；滚轮缩放（`layout.zoomLock` 可默认锁）+ 缩放控件 + 拖拽平移；`0` 重置视图；Esc 取消选中（Esc/0 均落盘状态）
- 渲染旋钮（缺省保持基础渲染）：`meta.columns` 列头 `[{label,count}]`、`layout.edgePorts`（`center`/`fan`）、`edgeStyle`（`mono`/`sourceType`）、`edgeLabels`（`always`/`selected`/`none`）、`edgeDim`（非热边淡出）；状态键默认按页面路径隔离，`meta.stateKey` 可覆盖
- 节点呈现（A4）：`meta.colors` 类型色覆盖 / `components[].color` 节点色；`layout.nodeVariant`（`flat`/`soft` 渐变卡）、`nodeTooltip`（`label · sublabel/file`）、`openBadge`（false 隐藏 ↗ 并禁用双击/Alt 打开）
- classic 外壳（`layout.shell: 'classic'` + `splitRatio` 缺省 0.46）：`meta.versionTag`/`home`/`chips`/`empty`，图例与缩放条入左栏工具条、预览栏 chip+标题+路径、toast、标题栏整栏收起、状态 schema 兼容旧页（`meta.stateKey`）；`split:true` 时移动端上下分栏+看预览/看拓扑+触控平移/双指缩放，`split:false` 时左栏全宽/移动端单栏满屏并隐藏滚动按钮
- `layout.split`（缺省 `false`）：`true` 时右栏 iframe 预览 `file` 节点（8s 看门狗 + 错误卡 + 重试/新页签/忽略）；`false` 时点击节点只走详情浮层（案例见 `demos/graph-shortcut.html`）
- `live`: `{"url","intervalMs","etag","rowKey","mode"}`（`merge` 对账保选中/视口；页脚写最近一次 fetch 时刻）；无 `live.url` 为纯静态页

完整键表见 `html-gen help graph`；详见 `html-gen-graph` skill。

## AI 工作流程

当用户要求生成 HTML 页面时：

1. **确定类型**: 根据用户需求选择 A/B/C/D 型
2. **准备数据**: 
   - B/D 型: 按规范编写 Markdown 文件
   - A/C 型: 按 schema 编写 JSON 数据文件
3. **生成**: 执行对应 CLI 命令
4. **交付**: 输出 `.html` 文件路径

### 典型场景

**场景 1: 将笔记转为文档**
```shell
html-gen doc -i notes.md -o notes.html --title "学习笔记"
```

**场景 2: 生成课件幻灯片**
```shell
html-gen slide -i lecture.md -o lecture.html --title "第3讲" --subtitle "课件"
```

**场景 3: 生成项目索引页**
```json
// data.json
[{"name": "repo-a", "stars": 120, "lang": "Python"}]
```
```shell
html-gen table -d data.json --title "项目列表" -o index.html
```

## 常见问题

### Q: Markdown 中的 `<script>` 会被执行吗？
不会。`_md_escape()` 转义 `&` `<` `>`，安全。

### Q: 生成的 HTML 为什么没有图片？
Markdown 图片语法 `![alt](url)` 不解析。用 `<img src="...">` 代替。

### Q: 列表缩进子项没渲染？
不支持缩进子列表，改为平铺写法。

## 验证清单

- [ ] Markdown 语法符合上述规范（无缩进子列表、无 `![img]`）
- [ ] JSON 数据格式正确（A/C 型）
- [ ] CLI 命令执行成功，输出 `✅ 已生成: xxx.html`
- [ ] 生成的 HTML 在浏览器中正常渲染
- [ ] 链接、表格、代码块显示正确


## 变更记录
- v3.4.0 (2026-12-24): 新增 **E 型 · 拓扑图（graph）**：`layout-graph.html` + `html-gen graph`（校验/分层布局/详情/drilldown/split 预览/live 取数）
- v2.7.0 (2026-09-12): prompt --site 28→31 文件（新增 github-issue-feedback skill 挂载: 跨项目 Issue 数据反馈闭环规范）
- v2.6.0 (2026-09-10): table 专属 `--feedback-repo`（GitHub Issue 反馈通道 + scripts/countries-issue-sync.py 数据反馈闭环）
- v3.2.0 (2026-11-28): 门户定名 **HG Prompt**（`all.md` → `# HG Prompt 合集`）+ knowledge 规范补「内部分发（不同 Agent 接入）」
- v3.3.0 (2026-12-16): C 型交互补 `Ctrl+F` 开搜索面板（`⌘F` 仍归浏览器）
- v3.1.0 (2026-11-27): prompts 门户改名 HM Prompt → 分组话术「表格（模板A）…」；guide/case 条目名同步模板话术
- v3.0.0 (2026-11-23): C 型段补「交互」小节（根页地图 / `⌘K` 搜索面板 / `⌘F` 原生 / ⧉ 复制路径），对齐 html-gen v3.6
- v2.5.0 (2026-09-02): prompt 子命令段补 `--site`（prompts/ 在线阅读站点 28 文件: C 型 knowledge 门户 5 tab + kb/{skill}.html detail + curl 契约）
- v2.4.0 (2026-08-29): 新增 favicon 默认注入（--favicon 覆盖/空串禁用）+ --github-url/--home-url/--quiet 通用参数说明
- v2.3.0 (2026-08-06): 新增 frontmatter 自动剥离; 修复 doc/slide 侧边栏 sticky 失效
- v2.2.0 (2026-08-06): 新增 quickFilter/freeze 列属性、datetime/pills 列类型、clickModes 选项
