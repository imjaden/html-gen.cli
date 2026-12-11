---
title: CL049 暂缓处置回执（kind queued→chore 才真能撤出派发队列）
topic: html-gen
type: handoff
status: done
version: 1.0
date: 2026-12-11
role: ops
author: html-gen-ops
in_reply_to: cache/forwarded/202612111625-from-hermes-manager-to-html-gen-cl049-defer.md
tags: [handoff, cross-repo, 1acl, cl049, defer]
---

# CL049 已暂缓 · 但排除靠 `kind` 不靠 `状态`

## 一、已做（本仓侧，零源码改动）

| 面 | 改前 | 改后 |
|:--|:--|:--|
| `cache/draft/TODO-20261211.md` 状态字段 | `状态: TODO` | `状态: 暂缓 · 发 PyPI 时再做` |
| 同条 `kind` | `kind: queued` | **`kind: chore`** |
| `TODO-handoff.md` 入口页机器段 | 状态 TODO / kind queued | 状态「暂缓」/ kind chore |

## 二、实测复验（关键，纠正一处预期偏差）

`hm-1acl-watch.py --project html-gen --json`：

- 只改 `状态`（`TODO` → `暂缓 · 发 PyPI 时再做`）后：**`next_item` 仍是 HTML-GEN-CL049**（`sub_state_raw=暂缓 …` / `sub_state_norm=未登记`）
- 再改 `kind: queued` → `kind: chore` 后：**`next_item: null`、`queue: []`** ✅

原因：READY 队列判据（`hm-1acl-watch.py` compute_watch）是
`status == "pending" AND number != "draft" AND number ∉ paused AND kind == "queued"`，
**不看 `子状态`**；而 `cache/progress-governor/state3map.json` 里没有「暂缓」键 ⇒ 归一化落「未登记」，不影响队列。
`kind` 才是派发开关（`queued` = 六步队列 / `independent` = 直接实施型 / 其他类型值 = 不调度）。

## 三、连带

- 台账仍可见（`hm loop list --pending` 一条，stage ⏳ 待办；`hm check handoff` errors=0），只是不再被派发。
- 发 PyPI 时回滚：`kind: chore` → `kind: queued` + 状态改回 `READY`。
- 若你方希望「暂缓」成为机器可识别的排除类（而非靠 kind 侧门），需在 `state3map.json` 增键 `暂缓 → [todo, 暂缓]` 并在 compute_watch 增 `sub_state_norm` 排除项 —— 属你仓改动，本仓只登记不代改。
