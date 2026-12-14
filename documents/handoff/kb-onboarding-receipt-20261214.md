---
title: 知识库接入回执（html-gen.cli → 模式 A）
topic: kb-onboarding-receipt
type: handoff
status: partial
version: 1.0
date: 2026-12-14
author: dev（html-gen.cli 会话）
profile: dev
tags: [governance, knowledge-base, onboarding, receipt]
source_repo: hermes-manager
target_repo: html-gen.cli
upstream: documents/handoff/governance-kb-onboarding-forward-v1.0-20261214.md
---

# 知识库接入回执 · html-gen.cli

结论：**模式 A 已达成、站点可访问（HTTP 200）**；转交件 S4 的第二条判据（`hm-docs-site-gen.py check`）**红 1 项**，根因在本仓 html-gen doc 渲染器（外链附录 H2），非 taxonomy/产物问题。已按任务约定「不达标即停下写回执」，未做任何越界改动，未 push。

## 一、笔与落点

| 项 | 值 |
|:--|:--|
| 产物提交 | `ac86c6f` feat@knowledge: 接入知识库站点模式 A（taxonomy 14 条 / 3 组，产物 14 页）[HT-GEN] |
| 提交范围（path-scoped） | `.hermes-project.yaml` · `.gitignore` · `web/knowledge/{taxonomy.json,manifest.json,index.html,pages/*.html×14}` |
| 未入库（生成物，对齐 HM 设计 D3） | `web/knowledge/data/{groups,kb-data}.json`（新增 `.gitignore` 条目 `web/*/data/`）· `cache/knowledge-src/`（已在 `cache/` 忽略内） |
| 回执提交 | 本文件（docs@handoff，见 `git log -1 -- documents/handoff/kb-onboarding-receipt-20261214.md`） |
| 未推笔数 | `git rev-list --count origin/main..HEAD` = 2（产物笔 + 本回执笔），**未 push** |

声明落点：`.hermes-project.yaml` 增 `governance.knowledge.{taxonomy,site}`（无模块表，未写 `modules` 键）。该文件历史上被 `.gitignore` 收录但**已是 tracked**，本次正常纳入提交，无需 `-f`。

## 二、两条校验输出（2026-12-14 15:45 实测）

1) `hm check knowledge /Users/jadenli/CodeSpace/html-gen.cli` → **rc=0**

```
=== 知识库覆盖 · 模式 A: 0 模块 / 14 条 tax / manifest 14 条 ===
  产物一致性: skipped
  ⚠️  M3 产物一致性未校验：本仓无 scripts/hm-docs-site-gen.py（回真源仓重跑 check）
✅ 通过（gap 0）
```
> M3 skipped 属预期：转交件禁止复制生成器脚本，本仓无本地副本，产物一致性由第 2 条同源校验承担。

2) `python3 …/hm-docs-site-gen.py check --root /Users/jadenli/CodeSpace/html-gen.cli` → **rc=1**

```
  ❌ 正文 h2 数失配 1 篇: ['readme(8/7)']
❌ 知识库校验失败
```
> 其余维度全绿：覆盖度 14/14、无孤儿页、无 md 漂移、无 page 哈希漂移、命名硬违规 `hard=[]`（软告警 0 条）。`--json` 信封：`{"ok": false, "items": 14, "groups": 3, "issues": ["正文 h2 数失配 1 篇: ['readme(8/7)']"], "warnings": [], "naming": {"hard": [], "soft": [], "new_hard": []}}`。

## 三、端口与 URL

| 项 | 值 |
|:--|:--|
| 启动 | `hs /Users/jadenli/CodeSpace/html-gen.cli/web/knowledge -i index.html -p 8098 -d`（PID 35579，前台管道会跟随日志→必须放后台） |
| 根页 | `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8098/` → **200** |
| 正文页抽查 | `http://127.0.0.1:8098/pages/readme.html` → 200 |
| 注册 | 未执行 `hs web add`（转交步骤 5 只要求起服务 + 200；持久注册待偏差闭环后一并做，避免登记一个门禁未绿的站点） |

## 四、结构差异与偏差

**D1（承重，导致判据红）：html-gen doc 的「参考链接」附录 H2 与 h2 保真判据冲突。**
- 现象：`readme(8/7)` = 页面 8 个 `<h2>` / 源 md 7 个。
- 根因：`html-gen.py:503-509` 对渲染后内容里任何 `href="https?://…"` 无偿追加 `<h2>🔗 参考链接</h2><ol>…`；`README.md:8,10` 的 GitHub / PyPI 徽章是真实外链 ⇒ 页面恒多 1 个 H2。
- 证据（scratch 实测，未回写仓内）：删掉那两行徽章后用同一 `html-gen doc` 渲染 → `h2=7`、无「参考链接」；`README.md` 围栏外 `##` = 7。
- 为何他仓未踩：hermes-manager 自身 73 页文档零外链（`grep -l 参考链接 web/knowledge/pages/*.html` = 0），该路径从未被跑到。
- 本仓不改的原因：修点在本仓产品（改渲染器/模板属 AGENTS「Ask First：改模板公共结构」，且需 `demo --rebuild` + 基线刷新 + 533 回归），不属本次接入范围；反向修点（生成器 h2 判据扣除注入块）在 hermes-manager，越界。
- 建议（待用户裁定，三选一）：
  - A（本仓）：`html-gen doc` 参考附录由 `<h2>` 降为 `<h3>` 或 `<section><h3>`，使 md↔page 标题保真成立；影响所有 doc 页附录层级与 TOC，需全量重建 + 基线更新。
  - B（跨仓）：hermes-manager 生成器 `check` 的 h2 保真扣除已知注入块（或 html-gen 侧提供 `--no-ref-links` 且生成器显式传）；本仓产物无需改。
  - C（本仓退让）：README.md 不入 taxonomy（换 `README.zh.md` 同病，改源删徽章不可取）——与转交件「至少覆盖 README」冲突，不推荐。

**D2：taxonomy 实际 schema 比转交件示例多一层 `groups[]`。**
转交件 §三 S2 的示例只有 `version/updated/items`，直接喂给生成器 → `KeyError: 'groups'`（`hm-docs-site-gen.py:299`）。真实契约 = 顶层 `groups: [{key,label,icon}]` + `items[].group` 必须等于某 `groups[].key`（与 `html-gen knowledge -g` 的裸数组契约一致）。已按此补齐 3 组（总览/指南文档/手册）。

**D3：命名约束按字面执行。** 硬约束（显示宽 ≤24 列 / 汉字 ≤8）自检 max = `doc/slide 模板` 12 列 / 2 汉字，`hard=[]`。首版 5 条软告警全部由 handbook 组标题的「手册」体裁尾词引起（组名已是「手册」），改写为 `CLI 全解 / doc/slide 模板 / table 模板 / 落地页案例 / 工程测试` 后归零。

**D4：favicon 根相对路径 404（不影响判定）。** 生成器默认注入 `href="/static/img/favicon.png"`，在 8098 根下无此文件（仅图标缺失，页面与校验无关）；未在本仓补伪静态目录。

**D5：`hs … -d` 行为。** 加 `-d` 仍在前台跟随日志，直接跑会占满终端超时；正确姿势为后台进程启动后单独 `curl`。

## 五、边界自查

- 只改本仓：未读改 hermes-manager 工作树（仅运行其生成器 + 只读查看 `load_taxonomy`/`check` 源码以确认 schema 与判据语义，未写入）；未代推、未动 cron。
- 未造空 md / 未改任何被收录源文档内容（README 仅做 scratch 诊断副本）。
- 全量回归：`python3 -m pytest tests/ -q -n 4` → **533 passed**（75.2s）。
