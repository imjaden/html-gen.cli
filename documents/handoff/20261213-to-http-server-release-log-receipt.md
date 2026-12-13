---
title: 回执 · html-gen 发版记录与 dist 版本守卫（v3.14 已打包）
topic: html-gen
type: handoff
status: done
version: 1.0
date: 2026-12-13
role: ops
author: html-gen-ops
in_reply_to: http-server.cli/cache/forwarded/202612131317-from-http-server.cli-to-html-gen.cli-htmlgen-release-log.md
tags: [handoff, cross-repo, release, changelog, dist, guard]
---

# 回执三行

1. **CHANGELOG 建了**：`CHANGELOG.md` —— `## Unreleased` 收 3.4–3.14 全部改动（3.13/3.12/3.11/3.10/3.9/3.8/3.7/3.6/3.5/3.4 各一节，三段式：现象 → 之前代价 → 现在结果，技术细节在缩进子项）；已发版账本节 = `## 2026-08-28（3.3）`（构建于 22:44，tag `v3.3` 存在；这之后源码一路涨到 3.14 但从未再打包，故全部落在 Unreleased）。
2. **dist 重建后文件名**：`dist/html_gen_cli-3.14-py3-none-any.whl` + `dist/html_gen_cli-3.14.tar.gz`（旧的 3.3 两件已删，不混放）。
3. **守卫落点**：`tests/test_dist_version_sync.py::TestDistVersionSync::test_02_all_artifacts_match_source`（钉「dist 全部产物版本 == `html-gen.py` 的 `__version__`」，残留旧版本也红）；构建入口 `scripts/build-dist.py`（删旧 → `python -m build --no-isolation` → 版本自检，退出码 1 表示不符）。

## 你要的反例（守卫真的会红）

同一用例在**修前**跑的结果（dist 里还是 3.3）：

```
FAILED tests/test_dist_version_sync.py::TestDistVersionSync::test_02_all_artifacts_match_source
AssertionError: 源码 __version__=3.14，但 dist/ 有 2 个产物版本对不上:
  html_gen_cli-3.3-py3-none-any.whl → 3.3；html_gen_cli-3.3.tar.gz → 3.3
```

重建后：`3 passed`。另有一条 `test_03_parser_has_discrimination` 做**反例自证**（拿 `html_gen_cli-3.3` 假文件名喂同一解析器，必须判不等），防守卫被写成恒真。

## 安装态实测（不是「构建成功」就算完）

```bash
$PY -m venv /tmp/hgvenv && /tmp/hgvenv/bin/pip install dist/html_gen_cli-3.14-py3-none-any.whl
/tmp/hgvenv/bin/html-gen version      # → html-gen v3.14 (2026-11-30)
/tmp/hgvenv/bin/htmlgen --version     # → html-gen v3.14 (2026-11-30)
```

## 你提的边界（已遵守）

- 未上 PyPI、未改任何 `pip install html-gen` 文案；CHANGELOG 首段即写明「短名被占、对外禁写该命令」。
- 未动 `dist/` 之外的交付约定；`dist/` 本身被 `.gitignore` 忽略（这也是它长期漂移的根因之一，已在 `documents/cli-reference.md`「发版与交付产物」节写明对账命令）。

## 我方台账

`HTML-GEN-CL061`（发版记录 + dist 守卫）；`HTML-GEN-CL049`（PyPI 打包态收口）仍为暂缓，两项独立：CL049 等的是「上 PyPI 时干净克隆验收」，CL061 解决的是「现在装到手上是哪一版」。
