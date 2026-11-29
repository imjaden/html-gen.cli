# 收尾复盘 — HTML-GEN-CL040（基线二次洗白 + 回填工具健壮性）v1.0

- 日期：2026-11-29 · 编号：`HTML-GEN-CL040` · 分类：治理 · 优先级：P1
- 缘起：hermes-manager 转交件 `handoff-html-gen-cl040-and-tab-style-20261129.md`（A 项：六件缺 2-6 且无复盘，要求补件或关闭）
- 证据锚：`b6923b4`（复盘时 HEAD）；受审 4 笔 `73efd66` / `4b0a98f` / `97cf20c` / `535d0a4`

## 0. 结论

工作**已落地**并经独立实现审计（CONDITIONAL 88/100，无 🔴 阻断项），走转交件 A-1 路径：补本复盘件后 `hm loop exempt`。
台账历史缺件（2 设计评审 / 4 ops 核查 / 5 实现审计）系**登记缺口而非工作缺口**——对应工作实际发生且有件可查，见 §1 对应表。

## 1. 六件对应表

| 件 | 状态 | 落点 |
|:--|:--|:--|
| 1 方案 | ✅ 台账已登记 | `documents/solutions/cl040-baseline-rewash-backfill-robustness-design-v1.0-20261113.md` |
| 2 设计评审 | ⚠️ 无独立件 | 并入实现审计件同轮完成（20261117 评审以设计真值 §1–§8 为判据逐条核） |
| 3 dev 实施 | ✅ 台账已标 | `fix@` 4 笔：`73efd66` / `4b0a98f` / `97cf20c` / `535d0a4`（`scripts/backfill-table-json.py`、`scripts/baseline.py`、`tests/test_backfill_tool.py`、`tests/test_baseline_gate.py`） |
| 4 ops 核查 | ⚠️ 无独立件 | 测试与门禁实跑可复现：`tests/test_baseline_gate.py` 13 例 + `tests/test_backfill_tool.py` 5 例全绿；`baseline.py --check` 49/49 且 `verified=true` |
| 5 实现审计 | ⚠️ 台账未登 | `documents/handoff/cl040-baseline-rewash-backfill-review-v1.0-20261117.md`（CONDITIONAL 88；HG-SEC-249/250/252/253/254/257 闭合判定含 5 条变异 M1–M5 独立证伪） |
| 6 收尾复盘 | ✅ 本件 | `documents/handoff/cl040-closed-loop-retro-v1.0-20261129.md` |

## 2. 验证与证据（可复跑）

```bash
python3 -m pytest tests/test_backfill_tool.py tests/test_baseline_gate.py -q -n 0   # 期望：全绿（5+13 例）
python3 scripts/baseline.py --check | tail -1     # 期望：基线一致: 49/49（2026-11-28 表格 demo 合并后 41 产物 / 49 钉子）
python3 -c "import json;print(json.load(open('data/_render-baseline.json'))['verified'])"  # 期望：True
```

## 3. 审计遗留跟踪（编号 260–263）

| 条目 | 现状（2026-11-29 复核） |
|:--|:--|
| HG-SEC-260 `dangling_legacy` 参照系 | **已修**（`9d6f6ed`）：`dangling_legacy(raw, live_rows)` 改产物行 join，改名当场可报 |
| HG-SEC-261 `--check --json` 无 `verified` | **已修**（`ea1da62`）：JSON 面已带 `verified` |
| HG-SEC-263 `--force` help 文案冲突 | **已修**（`9d6f6ed`）：help 与行为对齐 |
| HG-SEC-262 输入异常裸 traceback | **残余 1 条**：缺 `=` 的 `--pair a.html` 仍抛 `ValueError` traceback（rc=1）；`OSError` 分支已受控（rc=2 + 报错文案）。待修小项：`'=' not in spec` → 用法提示 + rc=2 |
| HG-SEC-256 AGENTS.md 计数 | 后续已走计数权威链持续同步（复盘时点为 523 tests，权威见 `AGENTS.md`「测试计数」） |

## 4. 经验

- 台账 2-6 件漏登记、末步件停 16 天：根因是「做完没当场 `hm loop step-done`」，事后只能靠 git/文档反推。闭环步骤件必须随动作落，不攒到收尾。
- 工作落地与否的判据应锚 commit + 测试可复跑，而非台账有无登记——本次即靠 `git log --grep=CL040` 与测试复跑确认后才敢 exempt。

## 5. 变更记录

| 版本 | 日期 | 变更 |
|:--|:--|:--|
| v1.1 | 2026-11-29 | 复跑命令的基线期望 50/50 → 49/49（2026-11-28 表格 demo 合并后 41 产物 / 49 钉子）；补登记 `hm loop exempt` 已执行 |
