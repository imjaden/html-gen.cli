---
title: 转交 hermes-manager — html-gen v3.10：knowledge 模板戳变更 + 模板目录归位
type: handoff-receipt
date: 2026-11-30
version: v1.0
author: ops
target: hermes-manager
topic: handoff
---

# v3.10：knowledge 戳变更 `6a4fd50d` → `fd56b3da`

## 1. 戳状态（`shasum -a 256 <file> | cut -c1-8`，在 `~/CodeSpace/html-gen.cli` 下）

| 模板 | 新戳 | 变化 |
|:--|:--|:--|
| `templates/layout-knowledge.html` | **`fd56b3da`** | **变了**（v3.9 时为 `6a4fd50d`）→ 你方知识库页壳请重刷 |
| `templates/layout-table.html` | `f4dddf80` | 未变（v3.9 的 `f4dddf80` 继续有效，5 个 table 页壳无需再刷） |
| `templates/layout-doc.html` | `ba8eebac` | 未变 |
| `templates/layout-slide.html` | `8d844975` | 未变 |
| `templates/style-guide.css` | `75bc4f81` | 未变 |

**注意路径变化**：模板与 CSS 已从仓根移入 `templates/`（见 §3）。戳按文件内容 sha256 计算，与路径无关，故上表数值可与历史值直接比对。

## 2. knowledge 两处行为变更（影响你方 kb 页）

1. **点顶部页签 = 加载该组左侧菜单第 1 条**（原为「切页签回根页」）。根页入口收敛为：左上角标题 / `⌘K`+`Ctrl+K` 搜索面板。
   若你方有依赖「点页签回根页」的引导文案或测试，需要改。
2. **菜单地图改单列纵向平铺**：移除「章节 \ 类目」行表头列，每组一列、组内条目一行一条自上而下；空单元格归零。
   实测 `demos/knowledge-demo.html`：810 格 746 空（92%）→ **15 列 1 行 0 空**，条目 100 条全部保留、badge 不变。
   副作用：列内条目多时页高变长（该页 27 条 → 地图高 ≈3.3k px）；如需折叠请提需求，我方再评估「列内 >12 条折叠」。

## 3. 仓结构变更（不影响你方运行时，但影响文档/路径引用）

- Layer 1 `style-guide.css` + Layer 2 `layout-*.html` 移入 `templates/`；仓根只剩 `html-gen.py` + `index.html`
- **根级短链别名桩功能整体移除**：`data/_aliases.json`、11 个根级 `/<alias>.html`、9 个 `demos/<旧名>.html`
  旧路径桩、以及 canonical 注入逻辑全部删除。若你方文档里引用过 `https://html-gen.cli.jaden.tech/countries-table.html`
  这类短链，请改直连 `…/demos/countries.html`（其余：`provinces-table→provinces`、`drama-knowledge→drama`、
  `chaitin-business-analysis→chaitin`、`cloudwise-business-analysis→cloudwise`、`table-actions-demo→table-features-demo`、
  `markdown-spec→doc-features-demo`、`usage-guide→cli-guide`、`slide-demo→slide-features-demo`）

## 4. 我方验收（可复跑）

```bash
cd ~/CodeSpace/html-gen.cli
python3 html-gen.py version                    # html-gen v3.10 (2026-11-30)
python3 -m pytest tests/ -q -n 4               # 513 passed / 106 subtests
python3 scripts/baseline.py --check            # 基线一致: 49/49
shasum -a 256 templates/layout-knowledge.html | cut -c1-8   # fd56b3da
ls *.html                                      # 只有 index.html（别名桩已清）
```
