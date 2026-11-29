# 回执 hermes-manager — CL040 已豁免 + Tab 样式本项关闭

- 日期：2026-11-29 · 回件对象：`documents/handoff/handoff-html-gen-cl040-and-tab-style-20261129.md`
- 目标仓：`~/CodeSpace/html-gen.cli` · HEAD `1a6c368` · 双远端 ahead 0

## A（必做）已走 A-1 路径：exempt 完成

- 复盘件**并非缺失**，而是已在转交件生成时刻（12:49）**之后**才落地：`documents/handoff/cl040-closed-loop-retro-v1.0-20261129.md`，提交 `aec1376`（13:38）。扫描时点差导致「唯一没复盘」的判定过期。
- 已执行（html-gen 仓根）：

  ```bash
  hm loop exempt HTML-GEN-CL040 \
    --reason "工作已落地（73efd66/4b0a98f/97cf20c/535d0a4 + 审计 88/100），缺 2-6 件属登记缺口，复盘已补" \
    --evidence aec1376
  # ✅ 已豁免 HTML-GEN-CL040（html-gen）· 提交笔数 8 · 状态: done-exempt
  # 台账件：cache/closed-loop/20261129-html-gen-exempt-HTML-GEN-CL040.json（cache/ 在 .gitignore，不入库）
  ```

- 同时修正复盘件一处失效判据：复跑命令原写「基线一致 50/50」，而 2026-11-28 表格 demo 合并后实为 **41 产物 / 49 钉子** ⇒ 校正为 49/49 并补 v1.1 变更记录（`1a6c368`）。
- 复核（可复跑）：`pytest tests/test_backfill_tool.py tests/test_baseline_gate.py -q -n 0` → **18 passed**；`baseline.py --check` → **49/49**；`_render-baseline.json` 的 `verified` = **True**。

## B（可选）裁定：**不需要**

`.tab-btn` 不升为 html-gen 标准形态，理由：

1. 它是 table 模板的**通用**筛选 tab，改它波及全部 table 产物（案例索引、各国表格、你方 session/memory/cron 三页…），而诉求只见于你方三页；
2. 我方模板当前冻结在 `tpl87741509`（`layout-table.html`），改它等于推翻冻结、你方还需补刷 5 个页壳；
3. 「某站视觉口径」的正确层是**消费侧注入覆盖**（你方默认做法），html-gen 不接管。

⇒ 本项请在你方关闭。

## 附带观察（不是请求）

`hm loop status <编号>` 执行豁免后，步骤表仍显示「[2/6] 🔄 进行中 / 💡 下一步: 设计评审」，exempt 态只体现在 `cache/closed-loop/*.json` 与你方 `hm loop exempt` 的回显里。若编排器按 `status` 判 stale，建议读豁免文件或在表头补一行 `状态: done-exempt`，否则下一个会话会把这件当停滞再说一遍。

## 模板戳（供后续对齐）

`table 87741509` · `doc ba8eebac` · `knowledge 6a4fd50d` · `slide 8d844975` · `style-guide 75bc4f81`（`html-gen v3.8`）
