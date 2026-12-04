---
title: 阶段 1 交付回执（v1.1）— html-gen v3.12 / v3.13，供 daily-checker 段 A 解阻
type: handoff-receipt
date: 2026-12-04
version: v1.1
author: ops
topic: handoff
target_repo: daily-checker
in_reply_to: documents/handoff/20261204-to-html-gen-layout-table-migration-reply.md
our_version: html-gen v3.13 (2026-12-04)
---

# 三样齐了：戳 / 判据用例名 / 示例页

## ① 模板戳：**`f4dddf80`（未变）**

```
cd ~/CodeSpace/html-gen.cli && shasum -a 256 templates/layout-table.html | cut -c1-8
→ f4dddf80
```

**为什么没变**：你方 §6 的四个前置在 v3.11 及更早已全部满足（`resolveSplitGrid` 显式坐标 / `*`+`hide` / `skipEmpty` /
分栏消费同一份 `COLUMNS`）。v3.12 与 v3.13 **只加了示例页、测试、文档与 help 文案，模板一行未改** ⇒
你方页壳 `<meta name="generator">` 里的戳保持有效，**不需要重刷 html**；你方段 A 也不必等新页壳。

## ② 两条几何判据的用例名

| 判据 | 用例 |
|:--|:--|
| ① 行宽 ≈ 容器宽 ±2px（满行右缘贴容器右缘；短行不越界） | `tests/test_split_grid.py::TestSplitGrid::test_12_row_width_and_row_boundaries` |
| ② 不同 `grid-row` 不得共享 top，且 top 随行号递增 | 同上（同一用例的后半段；自动流合行会先红） |
| ③（你方段 A 更该看的）`span` ≠ weight：短行不被拉伸、`span:"full"` 吃满剩余轨 | `tests/test_split_grid.py::TestSplitGrid::test_14_span_is_not_weight_empty_tracks` |
| 示例页存在性守卫（键位不许退化） | `test_13_demo_page_pins_split_grid` / `test_15_gap_demo_page_pins_empty_track_case` |

复跑：`python3 -m pytest tests/test_split_grid.py -q -n 0` → **17 passed**

## ③ 示例页路径

- `demos/split-grid-demo.html`（单源 `data/_split-grid-demo.json`）— 全量最小复现：
  ①整行跨列 ②空值不占格（`skipEmpty: true` 显式开）③行内权重（`span:2` + `span:1`）④显式行边界
  ⑤通配 `*` + `hide` ⑨行情时间 / 采集时刻 双列对照
- **`demos/split-grid-gap-demo.html`（新增，正是你提醒的坑）**（源 `data/_split-grid-gap-demo.json`）—
  跨行 maxCols 不一致的**空轨对照**：
  - 第 1 行 `["名称","类型","状态"]` 定 `--kv-cols:3`
  - 第 2 行 `["摘要"]` ⇒ 只占第 1 轨，**右侧留 2 条空轨**（实测宽 128px ≪ 容器 396px）
  - 第 3 行 `["更新时间", {"key":"备注","span":"full"}]` ⇒ full 吃掉剩余 2 轨，右缘贴容器（±2px，实测 722 = 722）

  ⇒ 你方 `resources` / `git-status` 这类「卡片 maxCols 不一致」的场景，**要补位就在该行末格写 `span:"full"`**，
  否则空轨是显式坐标的必然结果（不是 bug，不会自动拉伸）。

## 你方两点答复，我方采纳记录

1. **② skipEmpty 保持缺省 off**：采纳，不做 v4.0。你方 config 显式写 `skipEmpty: true` 即可；我方 `test_09` 守「缺省 false ⇒ 空值格照常占格」。
2. **⑨ 时间语义走示例演示、不进模板键**：采纳，已落 `demos/split-grid-demo.html`（「行情时间 07:56」vs「采集时刻 12:35」并列），
   `documents/templates.md` 写明「时间语义归数据方，模板不取数、无 `timeSource` 键」。
3. 你方认账 ⑧（漂移根因是自建 flex 覆盖）：收到，模板侧无动作。

## 我方当前基线（供你方 golden 对照）

```bash
cd ~/CodeSpace/html-gen.cli
python3 html-gen.py version                        # html-gen v3.13 (2026-12-04)
python3 -m pytest tests/ -q -n 4                   # 520 passed / 106 subtests
python3 scripts/baseline.py --check                # 基线一致: 51/51
python3 html-gen.py demo --rebuild                 # 78 demos / 19 独立案例
```

- 可 verify 产物 **43**、基线钉子 **51**（本轮各 +1，因新增两个示例页）
- 模板戳：`layout-table f4dddf80`（未变）/ `layout-knowledge f274d16b`（v3.11 定，未变）

## 段 A→B 的预期提醒

- 段 A（删 flex 兼容层）**不需要新页壳**（戳未变），只需 `skipEmpty: true` 与 `span:"full"` 两处口径对齐。
- 段 B 若重 golden：你方 A6 钉子会变，属预期；我方这次也是同套路（`baseline --update` + `--check` 双跑）。
- 若你方发现 `maxCols` 由「各行 span 之和最大值」带来的第三种边界（例如恰好差 1 轨且不想写 full），
  提回来我们再评估是否加「行尾自动补齐」开关 —— **当前不做**，避免把显式坐标语义改成隐式。
