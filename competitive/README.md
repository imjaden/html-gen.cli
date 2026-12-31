# competitive/ — 竞品分析与仓库地图报告

本目录承接 html-gen 的竞品分析材料与源码驱动报告（2026-12-28 自 `~/CodeSpace/archify-funmap/` 迁入），
回答「html-gen graph 模板处在什么位置」「任一仓库的功能与代码如何组织」两类问题。

## 目录结构

```text
competitive/
├── README.md                         # 本文件：模块说明 + 报告索引 + 重渲染口径
├── index.html                        # 报告入口页（卡片链接，自包含单文件）
├── skills/archify-fun-map/SKILL.md   # 编排 skill：Archify 拓扑图 + code-function 功能地图
├── documents/                        # 竞品分析主题文档
│   ├── html-gen-graph-competitive-analysis-v1.0-20261225.md
│   └── graphify-archify-landscape-summary-v1.1-20261225.md
└── reports/<slug>/                   # 每个被分析对象一组报告（JSON 源 + 自包含 HTML 产物）
```

## 访问链路

复用已注册的 `hs web` 服务 `html-gen`（端口 8095，root = `html-gen.cli`），无需新增服务或端口：

- 入口页：<http://127.0.0.1:8095/competitive/>
- 示例：<http://127.0.0.1:8095/competitive/reports/http-server.cli/function-map.html>

若服务未启动：`web html-gen`（或 `hs /Users/jadenli/CodeSpace/html-gen.cli -i index.html -p 8095`）。

## 报告索引

| 目录 | 对象 | 入口产物 | 说明 |
|:--|:--|:--|:--|
| `reports/html-gen-graph/` | shortcut 手写页 / html-gen graph / archify | `graph-demo.html`、`shortcut.columns.html`、`shortcut.html` | 三方功能架构拆解、能力对照、IR 互操作实测（含 `render/`、`templates/`、`img/` 预览资源） |
| `reports/shortcut/` | shortcut 手写拓扑页 v1.4 | `index.html` | 手写页快照与拓扑数据 `topology.architecture.json` |
| `reports/lyp1278471473-code-function/` | lyp1278471473/code-function | `function-map.html` | code-function 工具自身的功能地图 |
| `reports/tt-a1i-archify/` | tt-a1i/archify | `topology.html`、`function-map.html` | archify 样本产物（拓扑图 + 功能地图） |
| `reports/http-server.cli/` | http-server.cli | `function-map.html` | http-server.cli 仓库介绍（22 功能点 / 7 模块，锚定 `1fa1eb6 @ 2026-12-25`） |
| `reports/answer-me-with-html/` | QingYunA/answer-me-with-html | `topology.html`、`function-map.html` | Agent Skill + CLI 仓库分析（18 功能 / 13 模块，锚定 `0cb929d @ 2026-12-24`，由 `scripts/repo-map.py` 生成） |

## 文档索引

> 浏览入口指向 `html-gen doc` 渲染的自包含 HTML；同名 `.md` 为源文件。直接打开 `.md` 在 http-server.cli 下会因 `text/markdown` 未带 `charset=utf-8` 而中文乱码。

- [html-gen-graph 竞品分析 v1.0](documents/html-gen-graph-competitive-analysis-v1.0-20261225.html)：三方功能架构拆解、目标达成度、优劣势与 P0–P2 演进建议
- [graphify / archify 定位对比及同类项目图谱 v1.1](documents/graphify-archify-landscape-summary-v1.1-20261225.html)：graphify / archify / drawio-skill 三方对照与五类同类项目盘点

## 维护口径

- **脚本化流水线**：`python3 scripts/repo-map.py init <query>`（git-cloner 元信息）→ `analyze <slug>`（code-function 扫描）→ 编写理解层 JSON → `build <slug>`（archify finalize + code-function render + 自包含校验）；也可 `all <query>` 一次跑确定性阶段。理解层 `topology.json` / `features.json` / `meta.json` 由 Agent 按源码证据编写。
- **不手改生成物**：`reports/**/function-map.html`、`topology.html` 等均为生成产物，改动只落在 JSON 源与构建脚本上，再重渲染。
- **功能地图刷新**（以 `reports/http-server.cli/` 为例）：
  ```bash
  cd ~/CodeSpace/html-gen.cli/competitive/reports/http-server.cli
  node ~/CodeSpace/git-cloner/lyp1278471473-code-function/scripts/analyze.mjs <repo> --out analysis.json --config map-config.json
  node ~/CodeSpace/git-cloner/lyp1278471473-code-function/scripts/render.mjs map-config.json
  ```
  代码变更后需复核 `features.json` 受影响行号（`analysis-summary.json` 的 `coverage.uncovered` 可辅助查漏）。
- **报告目录内保留项**：`reports/html-gen-graph/` 与 `reports/shortcut/` 下的 `render/`、`templates/`、`img/` 是页面预览的链接目标，不可裁剪；迁移时已排除临时包目录 `.trae-html-share-packages/`（21 MB）与空目录 `.screenshots/`。
- **历史路径说明**：`documents/` 与部分 `*.receipt.json` 内保留生成时的绝对路径（`~/CodeSpace/archify-funmap/...`），属于生成时证据记录，不做改写；新规范位置以本目录 `~/CodeSpace/html-gen.cli/competitive/` 为准。
