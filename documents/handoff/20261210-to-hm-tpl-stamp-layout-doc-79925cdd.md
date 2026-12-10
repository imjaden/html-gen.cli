---
title: tpl 戳变更通知 · layout-doc ba8eebac → 79925cdd（v3.14 锚点遮挡修复）
topic: html-gen
type: handoff
status: done
version: 1.0
date: 2026-12-10
role: ops
author: html-gen-ops
target_repo: hermes-manager
tags: [handoff, cross-repo, html-gen, layout-doc, tpl-stamp, anchor-offset]
---

# 戳变更 · `layout-doc` `ba8eebac` → `79925cdd`

按模板冻结承诺，动 Layer 1/2 必须主动通知。本次只改 `templates/layout-doc.html`，其余四份未动。

## 一、变更内容（v3.14）

```css
.doc-main { scroll-padding-top: 96px; }
.doc-main h1, .doc-main h2, .doc-main h3, .doc-main h4, .doc-main h5, .doc-main h6 {
  scroll-margin-top: 96px;
}
```

- 起因：script-miner 2026-12-10 转交件 C1 —— doc 页点 TOC 锚点后标题被 sticky `.doc-header` 压住。
- 实测（修前）：把 `.doc-main` 限高成真实滚动容器后点 `#规则` → `headerBottom 58.5 / headingTop 0 / **coveredPx 58.4**`；修后 `coveredPx 0`。
- 为什么两处都写：容器滚动走 `scroll-padding-top`，window 滚动走 `scroll-margin-top`，不依赖「谁在滚」。96px = header 实测 58.5px + meta 行余量。

## 二、戳

```
shasum -a 256 templates/layout-doc.html | cut -c1-8
→ 79925cdd          （was ba8eebac）
```

五戳现状：`layout-table f4dddf80` · `layout-knowledge f274d16b` · `layout-doc **79925cdd**` · `layout-slide 8d844975` · `style-guide 75bc4f81`

## 三、你方需要做什么

- **只有 doc 类（B 型）页壳需要重生成**；table / slide / knowledge 页壳不受影响（戳未变）。
- 重生成后 `hm check web .` 应显示 `v3.14+tpl79925cdd`（doc 类）；若你方 doc 页仍是 `ba8eebac`，属预期待重生成，不是漂移。
- 页内行为变化仅「TOC 锚点跳转不再被 header 遮挡」，无 DOM 结构变化、无新增依赖。

## 四、验收（你方可复跑）

```bash
cd ~/CodeSpace/html-gen.cli
python3 html-gen.py version          # html-gen v3.14 (2026-11-30)
pytest tests/test_doc_anchor_offset.py -q -n 0   # 4 passed（3 静态 + 1 真机 coveredPx≤2）
python3 scripts/baseline.py --check  # 基线一致: 51/51
```
