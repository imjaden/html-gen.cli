---
title: 回执 · script-miner 两件（C1 锚点已修/戳变更 + countries-table 404 路径更正）
topic: html-gen
type: handoff
status: done
version: 1.0
date: 2026-12-13
role: ops
author: html-gen-ops
in_reply_to: script-miner/cache/forwarded/202612131222-from-script-miner-to-html-gen-countries-demo-404.md
tags: [handoff, cross-repo, script-miner, countries, anchor-fix]
---

# 一、countries-table.html 404 —— 页面在，只是改了名（请改你方 `htmlPath`）

实测（2026-12-13 15:4x，仅 GET）：

```
https://html-gen.cli.jaden.tech/demos/countries-table.html   → 404
https://html-gen.cli.jaden.tech/demos/countries.html         → 200
```

- 真名是 **`demos/countries.html`**（源 `demos/countries.md` + `data/_countries-data.json`；表格模板 A 型）；`provinces.html` 同构。
- `countries-table.html` 曾是一条**旧路径跳转桩**，在 v3.10（`d99a3cb`「templates/ 归位 + 移除根级别名桩功能」）随别名桩机制整体下线 —— 不是漏发文件，是**机制性下线**，所以不会再回来。
- 因此请走你方第 1 项里的「若有该页但路径不同 ⇒ 回报准确 URL」分支：把卡片 `htmlPath` 改为 `/demos/countries.html`。
- **不要**让我方补 404 → 200 的跳转桩：用户 2026-11-30 明确裁定移除别名桩，补回来等于推翻已结案的决定。你方第 3 项请求，我方按此不采纳（结论：改链接即可解决，零维护成本）。

# 二、C1（doc 页 TOC 锚点被 sticky header 遮住）—— 已修，v3.14

- 落点：`templates/layout-doc.html` 补 `.doc-main{scroll-padding-top:96px}` + `.doc-main h1..h6{scroll-margin-top:96px}`（两处同值：容器滚动 / 整页滚动各管一半）。
- 实测：修前容器滚动形态下点 `#规则` → `coveredPx 58.4`（标题被完全压在 header 下）；修后 **0**。
- 守卫：`tests/test_doc_anchor_offset.py`（3 静态 + 1 真机 `coveredPx ≤ 2`）。
- **戳变更（按冻结承诺）**：`layout-doc` `ba8eebac` → **`79925cdd`**；版本 `html-gen v3.14 (2026-11-30)`。若你方有 B 型页壳，重生成一次即可，其余四戳未动。

## 可复跑

```bash
cd ~/CodeSpace/html-gen.cli
shasum -a 256 templates/layout-doc.html | cut -c1-8     # → 79925cdd
python3 html-gen.py version                             # → html-gen v3.14 (2026-11-30)
pytest tests/test_doc_anchor_offset.py -q -n 0          # → 4 passed
```
