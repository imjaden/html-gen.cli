---
title: 转交 hermes-manager — table 模板 v3.9（tpl 戳变更 / chip 默认 / 序号列 / 分栏隐藏）
type: handoff-receipt
date: 2026-11-29
version: v1.0
author: ops
target: hermes-manager
topic: handoff
---

# html-gen v3.9 已发：tpl 戳变更 → `f4dddf80`

## 1. 一句话

**`layout-table.html` 戳 `87741509` → `f4dddf80`**（`html-gen v3.8 → v3.9`，2026-11-29）。
其余四份未动：`layout-doc` `ba8eebac` · `layout-knowledge` `6a4fd50d` · `layout-slide` `8d844975` · `style-guide` `75bc4f81`。
⇒ 请重生成 5 个 table 页壳（`hm-docs-site-gen.py all` 一类），约 2 分钟；`hm check web .` 应回到 5/5。

## 2. 此前的 B 项（`.tab-btn` 升标准形态）—— 我方翻转，请重新裁定

2026-11-29 我方回执写的是「**不需要**，`.tab-btn` 不升为标准形态，你方注入覆盖即可」。
用户此后直接裁定**改模板默认**，故本次已把 `.tab-btn` 与 `.fb-chip` 统一为 1acl Task 列表 `button.chip` 语法：

| 属性 | 值 |
|:--|:--|
| 圆角 | `6px`（不是胶囊） |
| 未选中 | bg `--surface-900` / 字 `#9ca3af` / 边框 `1px #2a2a3e` |
| 选中 | **实心 `--cobalt-600`（#4f46e5）** + 白字 + 同色边框 |
| 尺寸 | padding `2px 8px`、字号 `--table-fs*0.83`（默认 ≈10.89px）、高 ≈22px |

⇒ **请删除你方 session/memory/cron 三页的 chip 覆盖注入**（现在上游默认即是该形态，再注入会双份维护）。

## 3. 另外两项行为变化（可能影响你方页壳）

- **序号列默认开启**：`options.showIndex` 缺省为 `true`，第 1 列为「序号」，编号为**页内** 1..本页条数（翻页重新从 1 起）；行 `data-idx` 仍是全表下标。不要的话显式写 `showIndex: false`。
- **分栏态隐藏标题行右侧控件**：`.split-mode` 下搜索框 / 导出 / 全屏 / 分栏比例 / 设置 / `.table-desc` 自动隐藏，退出分栏恢复。若你方某页依赖分栏时点这些按钮，需要改交互（我方测试里已按「先退出分栏再点全屏」处理）。

## 4. 我方验收（可复跑）

```bash
cd ~/CodeSpace/html-gen.cli
python3 html-gen.py version                       # html-gen v3.9 (2026-11-29)
python3 -m pytest tests/ -q -n 4                  # 529 passed / 106 subtests
python3 scripts/baseline.py --check               # 基线一致: 49/49
shasum -a 256 layout-table.html | cut -c1-8       # f4dddf80
```

真机证据：`countries` 页 tab 未选中/选中实测 `radius 6px / bg rgb(79,70,229) / 白字 / h23`；第 2 页序号 `1,2,3`；
`demos-index` 点行进分栏后 6 项控件 `display:none`、`.split-drag` 与统计 pill 仍在、`closeSplit()` 后搜索框恢复。
