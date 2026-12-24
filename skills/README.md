# skills/

> html-gen 产品线的主题 skill 库：10 个 skill 目录（`SKILL.md` + 可选 `scripts/`、`templates/`、`examples/`）。
> 事实源定位：这些 skill 是 `html-gen prompt --site` 的输入，生成的 prompts 站点即「CLI 用法即 skill」的对外供给面。

## 定位

- 面向「生成什么页面」：`html-gen`（总入口）、`html-gen-table`（A 型表格）、`html-gen-doc`（B 型文档）、
  `html-gen-slide`（D 型幻灯片）、`html-gen-knowledge`（C 型知识库）、`html-gen-graph`（E 型拓扑图）
- 面向「怎么治理」：`html-gen-cli-spec`（CLI 参数惯例与 `--json` 信封）、`github-issue-feedback`（数据页反馈闭环）、
  `pages-index`（落地页/索引页）、`test-speed-optimization`（Selenium 套件提速）
- 改动任一 `SKILL.md` ⇒ 必须重跑 `python3 html-gen.py prompt --site`，否则 prompts 站点与源漂移

## 结构

```
<name>/
├── SKILL.md           # 主说明（必需，含 YAML frontmatter 的 name/description）
├── references/        # 细则（按主题命名，扩展优先于新增）
├── scripts/           # 辅助脚本
└── templates/         # 输出格式模板
```

## 目录体系（务实三层口径）

按 hermes 的技能治理口径（2026-08-31 I1 修编）「务实三层」：

```
层级 1: skills-governance/   规范层（模板/规则/检查器）← 唯一事实源
层级 2: skills-active/       工作区（校准脚本/报告/抽样）
层级 3: ~/.hermes 运行时     实际生效技能（profile 级 / 共享 skills）
```

**本目录不属上述三层**：它是 html-gen 仓的产品资产（随仓 git 管理、随 PyPI 包分发到 `src/html_gen/skills/`），
运行时生效副本在 `~/.hermes/profiles/<p>/skills/`，由 `hm skills-extend` 同步。

## skills-extension 约定注记

原四层模型中的 `skills-extension/`（跨项目扩展统一注册地）已在 I1 修编中废止 —— 实测等价能力由
`hm skills-extend`（写 `skills-active/` 工作区）承载，本仓**不建** `skills-extension/` 目录。
新增 skill 一律直接在本目录下建 `<name>/` 并写 `SKILL.md`，再 `hm skills-extend add` 同步到运行时。

## 清单（9 个 · 手工维护，`skills/` 无生成器）

| skill | 类型 | 用途 |
|:--|:--|:--|
| `html-gen` | 总入口 | 生成 HTML 的总纲：四类模板选型、命令面、常见坑 |
| `html-gen-table` | A 型表格 | 列配置 / actions / tabs / 分栏行布局（splitGrid） |
| `html-gen-doc` | B 型文档 | Markdown → 文档页：宽度三级、meta、h4-h6 排版 |
| `html-gen-slide` | D 型幻灯片 | Markdown → 幻灯片页：导航、工具栏、比例 |
| `html-gen-knowledge` | C 型知识库 | 分 tab 侧栏知识库：侧栏树、组内首条、地图 |
| `html-gen-cli-spec` | 契约 | CLI 参数惯例、子指令表、`--json` 信封、skills 同步约定 |
| `github-issue-feedback` | 闭环 | 静态数据页的 GitHub Issue 反馈回路 |
| `pages-index` | 落地页 | GitHub Pages 项目首页：Hero + 三卡 + 案例区 |
| `test-speed-optimization` | 性能 | Selenium 套件：xdist 并行 + sleep 调低 + WebDriverWait |
