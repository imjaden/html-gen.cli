# 📚 知识库（模板C）

---

## 一、使用场景

知识库模板适合**多类目知识的浏览和检索**场景，是三层模板中最综合、交互最复杂的一层。

| 场景 | 说明 | 典型条目数 |
|:---|:---|:---:|
| **技能知识库** | 编程技能/工具链的整理（Agent、HTML、CLI 等） | 10-100 条 |
| **面试准备** | 按主题分类的面试题和答案整理 | 10-50 条 |
| **项目 Wiki** | 多个项目的文档集合，按项目/模块归类 | 10-200 条 |
| **学习笔记系统** | 按学科/课程分类的学习笔记汇总 | 20-300 条 |

### 不适合的场景

- **单篇长文**（仅一个类目 → 用 B 型文档）
- **结构化数据浏览**（需要排序/搜索表格 → 用 A 型表格）
- **实时协作**（C 型是只读知识索引，不是编辑器）

---

## 二、方案设计

### 架构

```
Layer 1: style-guide.css (CSS 变量 + 组件基座)
Layer 2: layout-knowledge.html (骨架: 顶部标签 + 左侧章节 + 右侧内容)
Layer 3: html-gen.py → knowledge 子命令 (JSON 数据注入)
```

### 数据流

```
JSON data ─────→ html-gen knowledge ──→ single-file HTML
                │                       ├── top tab bar
(optional)      │                       ├── left chapter list
groups.json ────┤                       ├── right content pane
                │                       └── welcome panel
                └── categories auto-derived
```

### 界面结构

```
┌─ Top tab bar ────────────────────────────────────────────────────┐
│  [Skills]  [Tools]  [Frameworks]  [Best Practices]               │
├────────────────────┬─────────────────────────────────────────────┤
│  ▸ Hermes Agent    │  # Title                                    │
│  ▸ OpenClaw        │                                             │
│  ▸ Claude Code     │  inline content / iframe / welcome panel    │
│  ▸ Codex CLI       │                                             │
│  ▸ OpenCode        │                                             │
└────────────────────┴─────────────────────────────────────────────┘
```

### 关键设计决策

| 决策 | 选择 | 理由 |
|:---|:---|:---|
| **导航模式** | 顶部标签 + 左侧章节 | 两级导航，适合 3-10 个类目 × 每个类目 3-30 条 |
| **数据格式** | JSON 嵌入 | 与 A/B 型一致，CLI 工具链天然适配 |
| **类目分组** | 自动推导 + 可选 groups.json | 快速上手时可省去分组配置文件 |
| **内容渲染** | 内联 HTML | 内容字段直接作为 HTML 展示，支持格式化文本 |
| **欢迎面板** | 空状态展示 `--welcome` 文本 | 未选中条目时的提示信息 |
| **熟练度 badge** | 颜色编码（红/黄/蓝/灰） | 快速标识掌握程度 |
| **移动端** | 顶部可滑动标签 + 侧边栏可收起 | 小屏设备上的可用性保障 |

---

## 三、行业对标

| 维度 | C 型 · 知识库 | Notion Wiki | Confluence | GitBook |
|:---|:---|:---|:---|:---|
| **定位** | 知识索引 + 浏览 | 团队知识库 | 企业知识库 | 文档发布平台 |
| **部署** | 单文件 HTML | SaaS | SaaS/自建 | SaaS |
| **数据源** | JSON 注入 | 内置数据库 | 内置数据库 | Markdown |
| **导航** | 标签 + 章节 | 侧边栏树 | 侧边栏树 | 侧边栏树 |
| **搜索** | ✅ 面板（条目名/子分类/描述/全名/类目；`⌘K`） | ✅ 全文 | ✅ 全文 | ✅ 全文 |
| **标签切换** | ✅ | ⚠️ 需配置 | ✅ | ⚠️ 需配置 |
| **熟练度 badge** | ✅ 内置 | ❌ 自建 | ❌ 插件 | ❌ 自建 |
| **离线** | ✅ 单文件 | ❌ 需网络 | ❌ 需网络 | ❌ 需网络 |
| **外部依赖** | 零 | 需要 JS 框架 | 需要网络 | CDN |
| **文件大小** | ~82KB（98 条，`demos/knowledge-demo.html`） | N/A | N/A | N/A |

**核心差异**：C 型专注于「知识索引 + 快速浏览」场景，是知识库的轻量级前端。适合知识管理流程中「先收拢再深度消费」的前半步。

---

## 四、功能清单

### 已实现 ✅

| 功能 | 说明 | 优先级 |
|:---|:---|---:|
| 顶部标签栏 | 按大类目切换，标签自动匹配 | P0 |
| 左侧章节列表 | 当前类目下的条目列表，含熟练度 badge | P0 |
| 右侧内容面板 | 选中条目后展示内容（HTML 内联渲染） | P0 |
| 根页（欢迎语 + 菜单地图） | 未选条目时落在根页：欢迎语 + 菜单地图表（列 = 页签 / 每列纵向平铺该组条目（v3.10 起无 section 行）/ 长列 >12 折叠 / 点条目直达） | P0 |
| 自动分组推导 | 从数据 JSON 的 `group` 字段自动归类 | P0 |
| 可选 groups.json | 自定义类目顺序、图标、显示名称 | P0 |
| 深色主题 | 与 style-guide.css 一致的 surface-950 深色主题 | P0 |
| 零外部依赖 | 单文件 HTML，无需加载 CDN | P0 |
| URL 参数同步 | 点击菜单/页签实时写 group/item 到 URL；带 URL 打开定位指定页（拷贝中文原文链接） | P0 |
| 记忆恢复 | URL 参数优先 > localStorage（kw_group/kw_item）> 默认；group 单独恢复 | P0 |
| iframe 加载 + 内联渲染 | 有 url → iframe 加载；有 desc → 内联渲染；空态欢迎面板 | P0 |
| 概述页宽屏 | url 含 overview 时 iframe 自动附加 width=wide（doc 1280px） | P0 |
| 切页签回根页 | 切顶部 tab 一律回根页，不再自动选中该组首条（v3.6 起，取代原「跨组 section 保持」） | P0 |
| section 图标 | 数据 section_icon 字段渲染图标前缀（📋/📅/🧮） | P1 |
| 侧边栏折叠 + 搜索面板 | 折叠 48px（`[` 快捷键）；`⌘/Ctrl+K`、`Ctrl+F` 或 🔍 打开独立面板（匹配 条目名/子分类/描述/全名/类目；`↑↓←→`/`Enter`/`Esc`；`<mark>` 高亮） | P0 |
| 回根页 / 复制路径 | 点侧栏标题回根页（清 URL `item=` 与 localStorage）；复制路径走标题右侧 ⧉（中文参数解码） | P0 |
| `⌘F` 归浏览器 / `Ctrl+F` 开面板 | `⌘F` 模板不拦截原生查找；`Ctrl+F` 幂等打开面板并聚焦输入框，与 `⌘K` 并存 | P0 |
| 裸模式 (Bare) | 默认隐藏 sidebar/toolbar，?sidebar=1&toolbar=1 展示；嵌入 iframe 自动降级 | P1 |
| 单条目 section 直开 | 单条目 section 点击标题直接加载 (K2) | P1 |

### 待实现 🔜

| 功能 | 说明 | 优先级 |
|:---|:---|:---:|
| 正文全文检索 | iframe / desc 正文不做索引（现仅索引 条目名/子分类/描述/全名/类目） | P2 |
| 标签筛选 | 按标签/熟练度筛选当前类目下的条目 | P2 |
| 书签/收藏 | 标记常用条目，在顶部显示收藏夹 | P2 |
| iframe 深度内容 | 点击条目后在 iframe 中加载外部内容 | P2 |
| 内容编辑 | 内联编辑条目，支持 JSON 写回 | P3 |
| 版本历史 | 条目的修改记录追踪 | P3 |
| 键盘导航 | ← → 切换标签，↑↓ 切换条目，Enter 打开 | P3 |
| 折叠/展开 | 条目支持折叠展开，节省空间 | P3 |

---

## 五、快速开始

```shell
# 安装（三选一）
pip install html-gen-cli               # PyPI 包，命令 html-gen（短别名 htmlgen）
git clone https://github.com/imjaden/html-gen.cli && cd html-gen.cli   # 源码方式
python3 html-gen.py version            # 零依赖：不装也能直跑
```

```shell
# 最简单的启动
html-gen knowledge -d data.json -o kb.html

# 带自定义分组和标题
html-gen knowledge \\
  -d data.json -g groups.json \\
  --title "HTML 技能知识库" \\
  --welcome "从上方类目选择" \\
  -o kb.html
```

### 数据格式

```json
[
  {
    "title": "Hermes Agent 介绍",
    "group": "Agent 框架",
    "badge": "🟢",
    "content": "<p>Hermes Agent 是...</p>"
  }
]
```

> **输出目标（CL003）**：结构化 dict 顶层可带 `"output"`（仅 data 文件识别，groups 文件忽略）。优先级 CLI `-o` > JSON `output`；均无 → 提示中断（exit 1）。

### groups.json（可选）

```json
[
  { "key": "Agent 框架", "label": "Agent 框架", "icon": "🤖" },
  { "key": "HTML 工具",  "label": "HTML 工具",  "icon": "🌐" }
]
```

### 命令行参数

```
html-gen knowledge -h
  -d, --data FILE     条目 JSON 数据（必需）
  -g, --groups FILE   类目分组 JSON（可选）
  --title TEXT        知识库标题
  --subtitle TEXT     副标题
  --welcome TEXT      欢迎面板文本
  -o, --output FILE   输出 HTML（必填: CLI -o 或 JSON 顶层 output 二选一）
```

---

## 六、模板案例

该模板的精选案例（html-gen demo list ★ featured，路径相对 demos/）：

| 案例 | 说明 | 文件 |
|:---|:---|:---|
| [以剧读史 · 影视历史知识库](drama.html) | 中国历史 / 大明王朝1566 / 雍正王朝 3 组 · 概述/时间轴/36计策 | drama.html |
| [长亭科技 · 商业分析知识库](chaitin.html) | 4 个大类 · 14 个条目 · 售前架构师视角 | chaitin.html |
| [云智慧 · 商业分析知识库](cloudwise.html) | 智能运维 AIOps · 监控宝/透视宝/压测宝 · 12 条目 | cloudwise.html |
| [knowledge 模板 demo](knowledge-demo.html) | 模板基础功能演示 | knowledge-demo.html |

---

## 七、影响面说明

> 改本模板的能力/键/行为时按此表逐面清点；**单源权威是 `documents/templates.md` §影响面矩阵**（含判据命令与 1→8 标准流程），这里只列本模板落点。

| 面 | 本模板落点 |
|:---|:---|
| **指令面** | `html-gen help knowledge`（`TEMPLATE_CONTRACT['knowledge']`：item / groups / 数据源 / CLI / 点击模式） |
| **Skills 面** | `skills/html-gen-knowledge/SKILL.md`、`skills/html-gen/SKILL.md`（C 型段 + 交互小节） |
| **文档面** | 本文件（→ `knowledge-guide.html`）、`documents/templates.md`、`features.md` |
| **案例面** | `demos/knowledge-demo.html` + `data/_demo-kb-data.json` + `data/_demo-groups.json`；其余 3 个 kb 产物同理；`data/_demos-data.json` 卡片话术 |
| **测试面** | `tests/test_help_contract.py`、`tests/test_templates.py`、`tests/test_knowledge_sidebar.py`、`tests/test_knowledge_width.py`、`tests/test_drama_knowledge.py`、`tests/test_clipboard_fallback.py` |
| **基线/门禁面** | `scripts/baseline.py`（`KB_PRODUCTS`）、`data/_render-baseline.json`、`documents/docs-index.md` |
| **打包面** | `src/html_gen/layout-knowledge.html` → `scripts/build-package.py`；`prompts/index.html` 由 `html-gen prompt --site` 出（C 型门户） |
| **跨仓/发布面** | script-miner `skills/html-templates/layout-knowledge.html`（+ 其 vendor 测试）、hermes-manager `web/knowledge/index.html`（`hm-docs-site-gen.py build`）、版本三件 |

> 反例参照 CL047（2026-11-23）：模板改完漏了 Skills 面、案例面、打包面三处，靠事后全量扫描才发现。

## 迭代记录

| 版本 | 日期 | 变更 |
|:---|:---:|:---|
| v1.0 | 2026-07-05 | 初版：顶部标签 + 左侧章节 + 右侧内容 |
| v2.0 | 2026-08-11 | Bare 模式 + 折叠/搜索/记忆恢复 + 单条目直开 |
| v2.1 | 2026-08-18 | URL 参数同步（group/item 实时写 URL + 恢复优先）+ section 图标 + 隐藏搜索/折叠按钮 |
| v2.2 | 2026-08-19 | 跨组 section 保持；概述页 iframe 宽屏 width=wide；标题点击复制中文 URL |
| v2.3 | 2026-08-23 | 新增「模板案例」章节（★ featured 精选） |
| v2.4 | 2026-11-23 | 根页菜单地图 + 搜索面板（`⌘/Ctrl+K`）+ 点标题回根页 + `⌘F` 归还浏览器；移除跨组同名跟随与侧栏过滤 |
| v2.5 | 2026-12-16 | 菜单地图列回归 table-cell 布局（td 不再 display:flex）；`Ctrl+F` 打开搜索面板并聚焦输入框（`⌘F` 仍归浏览器） |
