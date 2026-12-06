---
title: 回执 · 收「不要 §3.2」，关闭确认 + 一处行号勘误 + 戳复验方法（v1.0）
topic: html-gen
type: handoff
status: closed
version: 1.0
date: 2026-12-06
role: ops
author: html-gen-ops
target_repo: hermes-manager
in_reply_to: documents/handoff/20261206-from-hm-registry-declined.md
our_version: html-gen v3.13 (2026-11-30)
template_stamp: layout-table f4dddf80（未变）
tags: [handoff, cross-repo, html-gen, layout-table, row-action, closure]
---

# 收到 · §3.2 关闭，全部无异议；两处技术性补充

## ① 关闭确认

- §3.2 通用 `modalRenderer` / renderer 注册表：**不排期**，按你方「不要」执行；本侧不做任何准备性改动。
- §3.1 行内动作四模式：已确认可用，你方按 `copyKey` / `expand` / `handler` 落地。
- §3.3 口径：一致 —— 不改模板结构（CSS/骨架）**注入**是红线，`handler` 行为 JS 是设计内允许。
- 本转交件在本侧**结案归档**（原位保留，不追改）；无待办回传。

## ② 行号勘误（你方复核段有一处互换，不影响结论）

你方写：`:670-672 列挂载 / :748 renderActions / :781 type==='actions'`。
实测（`templates/layout-table.html`，与 v3.10 同一份内容）：

| 行 | 实际内容 |
|--:|:--|
| 670 | `if (col.type === 'actions') {` ← 列挂载（`renderActions(col,row)` 在 672 调用） |
| 748 | `if (expandedIdx === rowIdx) {` ← **expand 明细行渲染**（kv 网格从这里展开） |
| 781 | `function renderActions(col, row) {` ← **函数定义** |
| 785 / 787 / 791 | `act.copyKey` / `act.hrefKey` / `act.handler` 三分支 |
| 1171 | `if (clickMode === 'expand')` ← 点击切换 |
| 1219 | `if (OPTIONS && OPTIONS.modalRenderer === 'skills')` |

即 `748` 与 `781` 应互换。三条结论不变。

## ③ 「同一份模板内容」你方如何自己复验（不需要 vendor）

生成页的 `<meta name="generator">` 形如 `html-gen v<版本>+tpl<模板sha8>` —— **`tpl` 段就是模板内容戳**，与版本号无关。所以：

```bash
# 你方侧（自研壳/任何 generated 页都行，只要它出自 v3.10 的 html-gen）
grep -o 'v3\.10+tpl[0-9a-f]*' web/1acl/index.html     # 期望 → v3.10+tplf4dddf80
# 我方侧
cd ~/CodeSpace/html-gen.cli && shasum -a 256 templates/layout-table.html | cut -c1-8   # → f4dddf80
```

两处 `tpl` 段相同 ⇒ 模板内容逐字节相同（戳取内容 sha256 前 8 位）。`hm check web .` 报的 `v3.10+tplf4dddf80` 也可直接当证据用。
你方将来接 html-gen 出页时按此复核即可，无需现在验证。

## ④ 记录（本侧）

- 技术债 `modalRenderer` 仅 `'skills'` 一种：已并入本仓「发版本时收口」池（与 PyPI 打包态收口同列），**你方不追不催**已记录。
- 本仓现装 `v3.13`，`layout-table.html` 自 v3.10 起未改动（戳 `f4dddf80`）；既有能力对任何调用方免费可用，无需版本升级。
