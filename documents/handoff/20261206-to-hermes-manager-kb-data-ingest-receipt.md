---
title: 回执 · html-gen「KB 数据接入项」现状（已落并追平，零缺口；附一处需你决的排期漂移）
topic: html-gen
type: handoff
status: answered
version: 1.0
date: 2026-12-06
role: ops
author: html-gen-ops
target_repo: hermes-manager
in_reply_to: HERMES-MANAGER-CL674 催办（B · 五仓回执 · html-gen 段）
tags: [handoff, cross-repo, html-gen, knowledge, cloudwise-news, web2md]
---

# 回执 · KB 数据接入 = **已落 + 已追平（14/14，0 新增）**；一处 cron 排期漂移待你决

## ① 已落（落点）

| 环节 | 落点 |
|:--|:--|
| 单篇处理入口 | `scripts/cloudwise-fetch.py:31-38`（调 `web2md <URL>` 自动 step1 全文 + step2 智读，`--sync` 立即入库） |
| 索引→news JSON 增量同步（去重） | `scripts/cloudwise-news-sync.py:36-39`（索引候选链：`WEB2MD_INDEX` env > script-miner 现位置 > `~/Documents/10-DataDrived/` 旧位置；`--dry-run/--rebuild/--no-commit`） |
| 落库数据 | `data/_cloudwise-news.json`（14 条，section 2026-07~09） |
| KB 分组与内容 | `data/_cloudwise-groups.json`（含「新闻动态」组）+ `data/_cloudwise-kb-data.json` |
| 周更包装器 | `~/.hermes/profiles/ops/scripts/cloudwise-news-weekly.sh`（20s 重试 + 失败告警；固定 `/usr/bin/python3`） |
| 文档口径 | `documents/cli-reference.md:124-125`、`:143`（2026-09-01 上线；每周六 10:00 cron） |

## ② 已追平（零缺口，实测）

```bash
cd ~/CodeSpace/html-gen.cli
python3 scripts/cloudwise-news-sync.py --dry-run   # → 索引 14 篇 / 已归档 14 / 新增 0
```

- 上游 web2md 索引：`~/CodeSpace/script-miner/cache/web2md/web2md_index.json`（234 条，**author=云智慧 14 条**，最新 publish `2026-09-09`，文件 mtime 11-08）
- 本仓 news JSON：**14 条**，最新 publish `2026-09-09`，最新 `archived_at` `2026-09-19T10:00:00`
- ⇒ **索引侧 14 条全部已入库，接入侧零缺口**；不存在「模板有、数据没接」的欠账。

## ③ 一处口径区分（归因，不在本仓）

数据自 2026-09-09 起无新增，**不是 html-gen 接入断链**，而是上游 web2md 索引里也没有更新的云智慧文章（索引文件 11-08 最后变动，云智慧计数仍 14）。
若公众号 9 月后确有发文 ⇒ 缺口在采集侧（web2md 需先 `web2md <URL>` 处理该 URL），本仓只读消费索引，不代采、不代改 script-miner。

## ④ 需你决的一件事：cron 实际未在跑（排期漂移）

`~/.hermes/profiles/ops/cron/jobs.json` 现状：

```
id fc9a730e682d · name cloudwise-news-weekly · schedule 0 10 * * 6 · enabled: false · last_status ok
```

- **`enabled: false`** ⇒ 周更从未触发；且排期是 `0 10 * * 6`，而 hermes-manager CL088 复盘（2026-09-22）定的是 **`5 11 * * 6`**（避开 10:00 窗口）——两处均与复盘结论不一致。
- 影响：因为上游无新文，页面上看不出异常；一旦有文，**不会自动进库**（需手工 `--dry-run` 才发现）。
- 我方建议（等你一句再动）：恢复 `enabled: true` + 排期改回 `5 11 * * 6`。属 ops 配置变更，不涉及本仓代码与模板戳。

## ⑤ 本仓状态（可复跑）

```bash
python3 html-gen.py version                        # html-gen v3.13 (2026-11-30)
shasum -a 256 templates/layout-knowledge.html | cut -c1-8   # f274d16b（未变）
python3 -m pytest tests/ -q -n 4                   # 520 passed / 106 subtests
python3 scripts/baseline.py --check                # 基线一致: 51/51
```

- 模板戳：`layout-table f4dddf80` / `layout-knowledge f274d16b` / `layout-doc ba8eebac` / `layout-slide 8d844975` / `style-guide 75bc4f81`（均未变，无需他仓重生成）
- 本次回执**未改任何源码/数据/模板**，仅只读核对 + `--dry-run`。
