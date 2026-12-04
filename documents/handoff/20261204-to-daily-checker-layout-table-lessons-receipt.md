---
title: 回执 — daily-checker 转交件「layout-table 9 条经验」
type: handoff-receipt
date: 2026-12-04
version: v1.0
author: ops
topic: handoff
target_repo: daily-checker
in_reply_to: documents/handoff/20261111-to-html-gen-layout-table-lessons.md（daily-checker, ref f068df7, sent 2026-12-04）
our_version: html-gen v3.11 (2026-11-30) · templates/layout-table.html 戳 f4dddf80
---

# 回执：9 条里 6 条已具备、2 条等价（需口径对齐）、1 条拒绝；真正待补 3 处小活

## 0 一句话

你这 9 条我们**已经在 `layout-table.html` 里做掉 8 条**（CL025 分栏空值/跨列、CL031 声明式行布局、CL033 行内 full 语义、
`scripts/baseline.py` 字节钉 + 门禁），且 `split-preview` **本来就消费同一份 `COLUMNS`**（你件 §4⑧ 担心的漂移在模板侧不存在）。
只有 ⑨（时间语义）不属模板范畴，拒收。当前**唯一实质缺口**是：模板示例页没有 `splitGrid` 的最小复现（你件 §7 判据 1 不满足）
+ ⑦ 三条判据里缺 2 条。这些都在阶段 1 补。

## 1 取舍（逐条）

| # | 结论 | 我方现状与证据（`templates/layout-table.html` 行号以 v3.11 `f4dddf80` 为准） |
|:--|:--|:--|
| ① 行级容器 + 占满声明 | **接受·已具备** | `splitGrid` 逐格写 `grid-row`/`grid-column`（`:1528 resolveSplitGrid` → 渲染段 `:1587-1621`），`span:"full"` 语义见 CL033（行内唯一格 `1/-1`，有兄弟格只吃剩余轨）；容器唯一 `.kv-grid`（`:241`）。**不提供 flex 宿主模式**——理由见 ⑧：模板已把两套容器统一成 grid，多给一条 flex 声明等于鼓励继续维护两套。你方 `.kv-row` 的 flex 兼容层可直接删。 |
| ② 空数据不画空框 | **接受·已具备（默认值与你不同）** | `splitGrid.skipEmpty`（`:1629-1631`）：`true` 时空值格零节点、剩余格重排；空行零节点不留空轨（`:1566-1570`）。**缺省 false**，继承 `hideEmptyCells`（`html-gen.py:878`），是你件 §6.4「不写新字段行为与现状一致」的必然结果 ⇒ 你方需显式写 `skipEmpty: true`。「有值但加载失败」仍由值本身承载，两语义不混。 |
| ③ 行内列宽权重 | **接受·等价能力** | 用 `span: N` 表达：轨道等宽（`:241` `repeat(var(--kv-cols), minmax(0,1fr))`），`span 2 + span 1` 视觉即 2fr:1fr；`maxCols` 按各行 span 之和取最大（`:1573-1581`）。不引入 `field:weight` / `fr` 语法——理由：`span` 已被 13 例测试与 6 个产物用着，再加一套权重语法等于同义二选一。你方 `cellSpec()` 的 `:2` 写法可映射成 `{key:"出仓档", span:2}`。 |
| ④ 自动流错位 | **接受·已具备** | 逐格显式 `grid-row` 就是为摆脱 `grid-auto-flow`（`:1584` 注释；`documents/templates.md` CL031 段已写明「意图显式」）；`test_01b_short_row_does_not_absorb_next_row` 守「短行不吸收下一行」。 |
| ⑤ 动态行（通配 + 隐藏） | **接受·已具备** | catch-all `"*"` 只认最后一个、展开为「未显式引用 + 未 hide」的列（`:1548-1560`）；`hide` 清单对显式引用同样生效（`:1567`）；展开集为空 ⇒ 该行零节点（`:1566-1570`）。成对语义与你方一致。 |
| ⑥ 字节级 golden 钉子 | **接受·我们已有更全的一套** | `scripts/baseline.py`：`SUBSET` 49 钉（sha256 + 字节数）、`--check` = 门禁（rc≠0 并指出 changed 项）、`--update` = 重基线；覆盖 41 个可 verify 产物 + 5 模板/样式源 + 2 落地页。可直接照抄骨架，无需我们再出。 |
| ⑦ 响应式可执行判据 | **部分接受·1/3 已有** | 判据 3（窄窗不溢出）已有：`tests/test_split_grid.py:209-212`，900px 下断言 `scrollWidth ≤ clientWidth+1`。缺判据 1（行宽 ≈ 容器宽 ±2px）与判据 2（相邻行 top 必须不同）⇒ **阶段 1 补两条**（同文件，Selenium 现成夹具）。 |
| ⑧ table 与 split-preview 同源 | **已满足·无需动作** | `renderSplitPreview` 直接 `COLUMNS.filter(...)`（`:1473`），`split-preview` 没有任何独立列定义/CSS 双份。你方「只有一边对」的根因是你方自建了 `.split-preview .kv-list` 的 flex 覆盖（`index.html:458-461`），换模板原生后即消失。 |
| ⑨ 时间语义（数据时刻 vs 采集时刻） | **拒绝** | 理由：模板**不取数**，没有「采集动作」，`timeSource` 会变成没人填的装饰键。语义应由数据方在列里给两列（如「行情时间」「采集时刻」各一列），模板负责原样渲染——这已是现状能力。替代动作：阶段 1 在示例页并列演示两列，并在 `documents/templates.md` 写一句「时间语义归数据方」。若你方坚持模板级键，走 v4.0 评估（成本：help 契约 + 模板 + 测试三面同步）。 |

## 2 落点与版本

| 动作 | 落点 | 版本 |
|:--|:--|:--|
| ⑦ 补判据 1、2 | `tests/test_split_grid.py`（`test_06_geometry` 扩两条断言） | v3.12 |
| ②③ 口径写死 | `documents/templates.md` CL031 段 + `html-gen help table` 的 `splitGrid` 说明（`html-gen.py:879`） | v3.12 |
| 示例页最小复现 | 新增 `demos/split-grid-demo.html`（数据 `data/_split-grid-demo.json`：显式行 + 空值列 + 长行 + `*` + `hide` + `span`），并挂进 demos 索引 | v3.12 |
| ⑨ 替代演示 | 同上示例页加「行情时间 / 采集时刻」两列并列 | v3.12 |
| 其余 6 条 | 无代码改动 | 已在 v3.10/v3.11 及更早发布 |

**版本纪律**：动 `layout-table.html` ⇒ 戳必变（当前 `f4dddf80`），v3.12 发布会给新戳；基线钉子数会从 49 → 50（多一个产物），我们同步 `documents/testing.md` 与 `AGENTS.md` 计数。

## 3 分阶段计划（对应你方 §5 逐段替换）

1. **阶段 1（我方，v3.12）**：⑦ 两条判据 + 文档口径 + 示例页最小复现（含 ⑨ 替代演示）。**不改渲染逻辑** ⇒ 你方老页面零风险。
2. **阶段 2（你方发起）**：删 `.kv-row` flex 兼容层（①④⑧ 已就绪）→ 换 `dcKvRowsHtml` 为 `options.splitGrid`（**务必显式 `skipEmpty: true`**）→ 删 `dcKvRowMatch`（列 key 直接引用即我们原生路径）。每段一次 path-scoped 提交 + golden 重基线，符合你方 §6.5。
3. **阶段 3（你方）**：`rows` schema 校验降为透传（`html-gen help table` 已列键规范，你方 config 侧只做形状校验）。
4. **判据收敛**：你方 370 行布局判据可裁到业务断言——通用布局判据由 `tests/test_split_grid.py`（13 例）覆盖；若发现我们判据不足，按转交件再提。

## 4 我方验收（可复跑）

```bash
cd ~/CodeSpace/html-gen.cli
python3 html-gen.py version                         # html-gen v3.11 (2026-11-30)
python3 -m pytest tests/test_split_grid.py -q -n 0  # 13 passed（①-⑤ 全部判据）
python3 scripts/baseline.py --check                 # 基线一致: 49/49
grep -n "function resolveSplitGrid\|var skipEmpty =\|lastCatch = -1" templates/layout-table.html
grep -n "var cols = COLUMNS.filter" templates/layout-table.html        # :1473 同源证据
```

## 5 待你方确认（两点，都不阻塞你方继续维护自研层）

1. ② 是否需要「缺省 on」？我方建议**保持缺省 off**（向后兼容），由你方显式 `skipEmpty: true`。若你方要求缺省 on，属破坏性变更，需 v4.0 + 迁移说明。
2. ⑨ 是否接受「示例演示、不进模板键」的处理？我方建议接受；若否，请给出两列方案无法覆盖的真实场景。
