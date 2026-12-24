---
title: knowledge 模板手册
topic: html-gen
type: summary
version: 1.0
date: 2026-12-24
author: ops
profile: ops
model: deepseek-v4-flash
tags: [html-gen, knowledge, layout-knowledge, taxonomy, groups, iframe, handbook, summary]
---

# html-gen knowledge 模板手册 v1.0

> C 型知识库模板（`templates/layout-knowledge.html`）的主题手册：页面结构、数据格式、交互行为、嵌入宽度、校验与已知坑。
> 键名与默认值以 `html-gen help knowledge` 为单一事实源（`TEMPLATE_CONTRACT['knowledge']`）；成套面清单见 `documents/templates.md` 的「影响面矩阵」与「模板成套面现状」。

## 1. 功能定位

`html-gen knowledge` 把 JSON（条目列表 + 可选 groups 类目文件）渲染为 **C 型知识库**：顶部横向页签（按 group）+ 左侧章节列表（按 section）+ 右侧内容区（iframe 加载详情页，或内联渲染正文 HTML）。
与 A/B/D 的分工：C 型是「多篇内容的导航壳」，每篇内容仍由 B 型 doc 页承担（`url` 指向同目录 html，自动进入 Bare 模式）。

## 2. CLI 用法

```
html-gen knowledge -d items.json [-g groups.json] [-o kb.html] [--title 知识库] [--welcome "..."]
```

| 参数 | 说明 | 默认 |
|:--|:--|:--|
| `--data` / `-d` | JSON 数据文件（必填） | — |
| `--groups` / `-g` | 类目分组文件；缺省从条目的 `group` 自动推导 | — |
| `--title` | 页面标题 | `知识库` |
| `--subtitle` | 页面副标题 | 空 |
| `--welcome` | 根页欢迎语（空态与根页显示；菜单地图自动附在其下） | `从上方类目选择，浏览整理的知识内容。` |
| `--output` / `-o` | 输出 HTML 路径；三态 `CLI > 顶层 output > 均无则中断 exit 1` | 同名的 `.html` |
| `--github-url` / `--home-url` / `--favicon` | 角标与图标（默认不带，隐私） | 空 |
| `--quiet` / `-q` | 仅打印生成路径 | 关 |

## 3. 数据格式

两种输入形态（详见 `documents/data-formats.md` §knowledge 输入）：

- **简单格式**：顶层 JSON 数组 = 条目列表，类目与章节自动推导（条目 `icon` 参与类目图标推导）。
- **结构化格式**：`{"items": [...]}`（别名 `data`）；顶层可带 `output`（仅 data 文件识别，groups 文件忽略）。

### 3.1 条目（item，9 键）

| 键 | 说明 |
|:--|:--|
| `title` | 条目名称（必填） |
| `group` | 所属类目（必填，对应顶部页签） |
| `section` | 子分类（可选，侧栏分组） |
| `badge` | 标记文本（可选，侧栏条目右侧徽标） |
| `desc` | 条目正文 HTML（内联渲染；与 `url` 二选一） |
| `url` | 详情页地址（iframe 加载；与 `desc` 二选一） |
| `icon` | 条目图标 emoji（无 groups 文件时用于推导类目图标） |
| `width` | 详情页宽度 `narrow\|medium\|wide\|xwide`（iframe 追加 `?width=`） |
| `page_title` | 侧栏悬停 tooltip 的全名（侧栏文本单行 ellipsis，长名靠它兜） |

### 3.2 类目（groups，3 键）

`key`（与条目 `group` 全等匹配）、`label`（顶部页签文案，可含 emoji）、`icon`（emoji）。

### 3.3 组织规范

- **每组至少 3 条**（`HTML-GEN-CL072` 治理口径）：`<3` 项的类目合并进相邻组，避免「一个页签只挂一条」的空壳感。
- 分组键与 `taxonomy.json`（若该仓用 hm 知识库生成器）保持同一套 `key/label/icon`。

## 4. 页面结构与交互

- 顶部横向页签栏 + 左侧章节列表 + 右侧内容区；页签切换只切类目并回根页（不自动选中该组首条）。
- **根页**（`#welcomePanel`，未选条目时的落点）：标题 + 欢迎语 + 徽章图例 + **菜单地图表**（列 = 页签，每列该组条目纵向平铺；单列 >12 条折叠「＋N 更多」；点条目直达）。点侧栏标题 `.sidebar-title` 回根页。
- **搜索面板**（`⌘/Ctrl+K`、`Ctrl+F` 或 🔍 按钮）：Spotlight 浮层，输入即匹配清单，`↑↓←→` 选、`Enter` 打开、`Esc`/外点关闭、`<mark>` 高亮、无匹配空态；匹配面 = `title` / `section` / `desc` / `page_title` / `group`（**不含 `url` 与正文**）；`⌘F` 不拦截（浏览器原生查找照旧）。
- **上次选择恢复**：URL `group`/`item` 与 localStorage 双层；`?view=root` 强制回根页。
- **sidebar 折叠/展开**：48px 收起态，`[` 快捷键；宽度可拖（localStorage 持久化）。
- **section 标题可点击**：单条目 section 点标题直接加载（K2）。
- **侧栏文本单行 ellipsis**，全名走 `title` 属性（取 `page_title` → 回退 `title`）。

## 5. 嵌入与宽度（Bare 模式）

- 条目带 `url` 时以 iframe 加载详情页，并在该 URL 追加 `sidebar=0&toolbar=0`，使 doc 页进入 Bare 模式（知识库页自身无 sidebar/toolbar URL 状态）。
- **⚙️ 设置面板**（右上，CL071）：改文档侧边栏 / 工具栏显隐 + 宽度 `narrow|medium|wide|xwide`，实时重载 iframe，记 localStorage（`html-gen:kw_embed`）。
- **宽度优先级**：用户显式设置 > `item.width` 显式值 > url 含 `overview` 推导 `wide` > `medium`。
- 工具栏 `.kw-toolbar` 的 `top: 4px` 与 `#kwTabBar` 垂直居中；`sub` 单行 ellipsis 重排为「共 N 条目 · M 篇 / G 组 · 源」。

## 6. 校验与已知坑

- 键名/默认值以 `html-gen help knowledge` 为准；契约与模板偏差由 `tests/test_help_contract.py` 守。
- `desc` 与 `url` 二选一：两者都缺 → 条目无内容可渲染（空白面板）。
- `url` 指向的 doc 页需与知识库页**同源/同目录**；file:// 下跨文件仍可加载，但改 `?width=` 依赖同源脚本。
- 无 groups 文件时类目由条目 `group` + `icon` 推导，顺序按首次出现；类目 ≥3 条是治理要求，不是代码校验（`hm check knowledge` 在 hm 仓侧守）。
- 加载体验（L3）：侧栏骨架 + 「加载中…」、页签 `.skel-pill`，`renderSidebar()`/`renderTabs()` 首帧替换并清类；骨架 class 单源在 `templates/style-guide.css`（`tests/test_page_weight.py` 守）。

## 7. 测试面

- `tests/test_knowledge_cfg.py`（⚙️ 面板 / sub 单行 / 工具栏对齐 / iframe 重载 / 宽度优先级，Selenium）
- `tests/test_knowledge_sidebar.py`、`tests/test_knowledge_width.py`、`tests/test_drama_knowledge.py`
- `tests/test_page_weight.py`（knowledge 模板 gz 预算 + 骨架断言）
- `tests/test_help_contract.py`（键名 ⇄ 契约一致）

## 8. 相关文档

- `documents/templates.md` — 模板三层、影响面矩阵（单源）、模板成套面现状、加载体验（L0–L3）
- `documents/data-formats.md` — knowledge / groups 输入格式
- `skills/html-gen-knowledge/SKILL.md` — 模板专篇（给 LLM 的用法摘要）
- `documents/doc-slide-template-handbook-v1.0-20260908.md` — B/D 模板（知识库详情页的 Bare 模式口径在那边）
