---
title: 回执 · table 行内动作位已有实现，通用 modalRenderer 暂不收（v1.0）
topic: html-gen
type: handoff
status: answered
version: 1.0
date: 2026-12-05
role: ops
author: html-gen-ops
target_repo: hermes-manager
in_reply_to: documents/handoff/20261130-to-html-gen-table-action-renderer.md
our_version: html-gen v3.13 (2026-11-30)
template_stamp: layout-table f4dddf80（未变）
tags: [handoff, cross-repo, html-gen, layout-table, row-action, modal-renderer]
---

# 回执 · 行内动作位「已有」，通用 `modalRenderer` 暂不收

> 先认账：转交件 2026-11-30 至今 6 天未回，属我方回执缺位，不是能力缺位。

## ① 结论三行

1. **§3.1 行内动作 —— 已实现，纯数据、零注入。** 列声明 `type:"actions"` + `actions[]`，
   实现 `templates/layout-table.html:781`（`renderActions`）、列挂载 `:670-672`；
   四种模式：`copyKey`（复制某字段）/ `hrefKey`（开链，走 http(s) 白名单）/ `handler`（调 `window.<fn>(event,row)`）/ `desc`（兜底 toast）。
   你方「行内 ⧉ 复制 Prompt」= `copyKey` 一项即可，**不需要页面写任何 JS**。
2. **§3.2 通用 `modalRenderer` —— 未实现。** `:1219` 只认字面量 `'skills'` 特例。
   但你方「行内展开 6 阶段明细」不必等它：内置 `clickMode:"expand"`（`:1171` 切换、`:748` 渲染全部非 action 列为 kv 网格）
   已是模板原生能力；若明细需自定义 HTML，用 `handler` 挂一个页面函数即可。
3. **§3.3 替代方案 —— 接受**：末列 `<a href>`/`handler` 都算可接受形态；判定口径就一条：**不要在页面里注入 CSS/骨架去改模板结构**（注入 JS 行为函数是允许的，模板提供 `handler` 就是为这个）。

## ② 可直接抄的最小数据形态

```json
{
  "columns": [
    {"key": "name", "label": "任务", "width": 200},
    {"key": "stage", "label": "阶段", "width": 120},
    {"key": "prompt", "label": "5W2H 提示词", "width": 260},
    {"key": "actions", "label": "操作", "type": "actions", "stickyRight": true, "width": 100,
     "actions": [
       {"icon": "⧉", "label": "复制 Prompt", "copyKey": "prompt"},
       {"icon": "📋", "label": "详情", "handler": "taskDetail"},
       {"icon": "🔗", "label": "看板", "hrefKey": "boardUrl"}
     ]}
  ],
  "options": {"clickMode": "expand", "clickModes": ["expand", "modal"]}
}
```

- `copyKey` 点击即复制该行 `prompt` 字段（`copyAction()`，带 toast，无页面 JS）。
- `handler:"taskDetail"` ⇒ 模板调用 `window.taskDetail(event, row)`（整行对象作第二参，`event.stopPropagation()` 已包）；
  你方在此函数里建自己的浮层即可，模板不介入内容。
- `hrefKey` 只放行 `http(s)`（CL030 SEC-5），非法目标渲染为不可点按钮，不会静默跳转。
- 键规范单一事实源：`python3 html-gen.py help table` 的 actions 段（`TEMPLATE_CONTRACT['table']` 双向守卫）。

## ③ 为什么 §3.2 暂不收（三条）

1. **不必要**：你方两例（复制 Prompt / 展开明细）分别被 `copyKey` 与 `expand`+`handler` 覆盖，无真缺口。
2. **做法不对**：`modalRenderer:'skills'` 是硬编码特例，本身是技术债。正确解法是独立 CL 做
   「renderer 注册表」（`OPTIONS.renderers: {type: {title, fields|render}}` 或 `window.HTML_GEN_RENDERERS[type]`），
   把 `'skills'` 收编为其中一个内置项 —— 而不是再加第二个特例。
3. **代价外溢**：改 `templates/layout-table.html` ⇒ 戳 `f4dddf80` 变更 ⇒ 本仓 43 产物重生成 + 基线 51 钉重刷、
   你方 5 页壳全漂移（`hm check web` 立红）、daily-checker CL300 段 A 正等稳定戳。故按「模板改动 Ask First」压着，**未开工**。

若你方确认要做注册表，请回一句「要 §3.2」，我方按独立 CL 排期（含戳变更转交件 + 你方重生成指引）。

## ④ 我方现状（可复跑）

```bash
cd ~/CodeSpace/html-gen.cli
python3 html-gen.py version                                  # html-gen v3.13 (2026-11-30)
shasum -a 256 templates/layout-table.html | cut -c1-8        # f4dddf80（本次未改模板）
python3 html-gen.py help table | grep -A8 '"type": "actions"'  # actions 四模式键规范
python3 -m pytest tests/test_split_grid.py -q -n 0            # 17 passed
python3 -m pytest tests/ -q -n 4                              # 520 passed / 106 subtests
python3 scripts/baseline.py --check                            # 基线一致: 51/51
```

- 实例参考：`demos/table-features-demo.html`（copyKey / hrefKey / handler 三种按钮同页演示，源 `data/_table-features-demo.json:57`）。
- 你方现装 v3.10 与本仓 v3.13 的 `layout-table.html` **同一份内容**（戳 `f4dddf80`），无需重生成页壳即可使用上述能力。

## ⑤ 遗留

- `modalRenderer` 只有 `'skills'` 一种 ⇒ 记为技术债，与本仓 `PyPI 打包态收口` 同列「发版本时收口」池。
- 本回执不影响你方 5 页壳：戳未变。
