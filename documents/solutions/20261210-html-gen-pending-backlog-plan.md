---
title: html-gen 待执行事项全景与执行顺序（2026-12-10 快照）
topic: html-gen
type: design
version: 1.0
date: 2026-12-10
author: ops
status: proposal
tags: [html-gen, backlog, plan, governance, cross-repo]
---

# 待执行事项全景 · 需求场景 / 方案（复杂度·必要性）/ 推荐顺序

> 口径：只列**当前真实未闭环**的事项（本仓 6 项 + 跨仓/跨会话 6 项）。已闭环的 CL050–CL056 不再列。
> 复杂度：XS ≤5min / S ≤30min / M ≤90min / L >90min 或需跨仓协同。

## 一、本仓待执行（按推荐顺序）

### A4 他仓来件处置（XS · 必要性低 · 卫生）

- **场景**：`documents/handoff/20261206-from-hm-registry-declined.md`（hm 回执）落在工作树里长期 `??`，
  每次 `git status` 都要人工判断「该不该提交」；按跨仓只读口径它**不应入库**。
- **方案**：移到 `cache/handoff-inbox/`（`cache/` 已 gitignore），工作树恢复干净；回执件里已有 `in_reply_to` 指针，原文可随时从 hm 仓取。
- **必要性**：低（不阻塞任何东西），但它污染每次收工的「工作树是否干净」判断，成本极低故先做。

### A3 README §三 索引守卫（S · 必要性高）

- **场景**：`documents/README.md §三` 是 `hm check readme ①` 的唯一校验面。本次它欠了 10 条索引才被查出（此前长期 ❌）。
  其成因是机械性的：**新增根级 `documents/*.md` 时没人记得补表**。
- **方案**：新增一条静态守卫用例（`tests/test_readme_index.py`）：读取 `documents/README.md §三~§四` 区间的首列文件名集合，
  与 `documents/*.md`（排除 `README.md`）做集合相等断言；红时提示「补 §三 一行 + 跑 hm check readme」。
- **必要性**：高 —— 把「靠 hm check 事后发现」变成「提交即拦」，一次投入永久免复现；且与既有 `test_help_contract` 的守卫风格一致。

### A2 `hm check quality` 6 项存量红清零（S · 必要性中高）

- **场景**：`hm check quality .` 报 6 项（非 54 件无 frontmatter —— 那档仅计数不判错）：
  1. `documents/handoff/20261128-to-hm-width-xwide-receipt.md`：缺 `author`
  2. `documents/handoff/handoff-html-gen-ops.md`：缺 `topic, type, version, author`
  3. `documents/handoff/handoff-html-gen-review.md`：缺同上
  4. `documents/solutions/knowledge-root-map-and-spotlight-design-v1.0-20261123.md`：缺 `topic, type`
  5. `documents/solutions/table-split-grid-design-v1.0-20261109.md`：缺 `topic, type`
  6. `documents/handoff/handoff-html-gen-demo.md`：**yaml parse error** —— 根因 `risk: *下一步建议**` 以 `*` 开头被解析成 YAML 别名
- **方案**：逐件补 frontmatter（值取文件自身标题/角色）；第 6 项把 `risk:` 值加引号即可。改完跑 `hm check quality .` 复验 6→0，并顺带 `hm-docs-index --html`。
- **必要性**：中高 —— 闸门红会让「新告警」淹没在存量里；但**不动正文**，只补元数据，风险为零。

### A1 PyPI 打包态收口（M · 必要性中 · 只在发版前必须）

- **场景**：`src/html_gen/` 被 `.gitignore` 忽略（由 `scripts/build-package.py` 生成）。干净克隆里 `TestPackageSourceSync` 会 skip
  而非红，所以「打包产物与仓库源一致」这件事**在 CI 上无证据**。
- **方案**（二选一，倾向 ①）：
  1. 干净克隆验证脚本（`scripts/verify-clean-clone.sh`）：`git clone` 到临时目录 → `build-package.py` → `pip install -e .` → `pytest -q`，
     断言 skip 数为 0 且全绿；把该脚本挂进发版前 checklist（不挂 CI，避免每推都跑）。
  2. 让 `TestPackageSourceSync` 在 `src/` 缺失时**先自动构建**再比（改动小，但会让测试带副作用）。
- **必要性**：中 —— 现在不生事，但发 PyPI 时必须；你 11-29 已裁定「留到发版本时再收」，此处仅登记方案与代价。

### A5 `modalRenderer` 通用注册表（L · 必要性低 · 不排期）

- **场景**：hm 侧 2026-12-06 已**明确不要**（`20261206-from-hm-registry-declined.md`），我方同意三条理由（不必要 / 做法不对 / 戳变更外溢）。
- **方案**：不排期。真要做时按独立 CL 做 `OPTIONS.renderers` 注册表并把 `'skills'` 收编为内置项；须先发戳变更转交件（`layout-table` `f4dddf80` → 新戳）+ 43 产物重基线 + 通知两条下游。
- **必要性**：低 —— 无已知消费者，做了即纯技术债清理。

### A6 `__release_date__` 口径（XS · 无需行动）

- 现 `2026-11-30`，实际版本 v3.13 内容跨到 12-10。你早前裁定「保持不动」（改日期会让 43 产物各漂一字节，收益仅显示口径）。
- 此处仅列出以保完整；**不排期**。若将来发版，随 A1 一起把日期一次性对齐。

### A7 doc 锚点被 sticky header 遮挡（S-M · 必要性中 · 跨仓来件 C1）

- **场景**（script-miner 2026-12-10 转交件 C1）：B 型文档页点 TOC 锚点后标题被 `.doc-header`（sticky）压住。
- **实测复现条件**（本仓 2026-12-10）：**只有当 `.doc-main` 成为真实滚动容器时**才复现 —— 实测把 `.doc-main` 限高 70vh 后点 `#规则`：
  `headerBottom 58.5 / headingTop 0 / coveredPx 58.4`，即标题被完全遮在 header 下；`scroll-margin-top` 与 `scroll-padding-top` 现均为 `0/auto`。
  默认演示页（`content 8067px > viewport 413px`，`doc-main` clientH=scrollH）里**滚动落在 window**，header 随页面滚走 ⇒ 反而不遮挡、但也失去「常驻」效果。
- **方案**：`templates/layout-doc.html` 内补两条 CSS —— `.doc-main{scroll-padding-top:96px}`（容器滚动）+ `h1,h2,h3,h4,h5,h6{scroll-margin-top:96px}`（window 滚动兜底）。
  96px = header 实测 58.5px + meta 行高余量；两处都写是为了不依赖「谁在滚」。
- **代价/风险**：动 `layout-doc.html` ⇒ 戳 `ba8eebac` → 新戳，43 产物中 doc 类全量重生成 + 基线重刷，并按冻结承诺主动向 hm 发戳变更转交件。
- **必要性**：中 —— 对方现网在用（他们页面即容器滚动形态），但属「体验瑕疵、不影响功能」；需你放行改模板。

## 二、跨仓 / 跨会话事项（我方不代改，只登记 + 转交）

| 编号 | 对象 | 事项 | 我方动作 |
|:--|:--|:--|:--|
| B1 | daily-checker | CL300 阶段 2 段 A（删 flex 兼容层）→ 段 B（重 golden） | 已给三样（戳 `f4dddf80` / `test_12`+`test_14` / 两条示例页）；只等他们回件 |
| B2 | script-miner | hm CL674 催办：A1–A7 实施状态回执 | 转交 prompt（见 §三-1） |
| B3 | http-server.cli | wave4 §1 两笔（CL010 先 → CL011 后，有顺序） | 转交 prompt（见 §三-2） |
| B4 | www.jaden.tech | 12-05 20:29 镜像复验结论（一行 + 时间） | 转交 prompt（见 §三-3） |
| B5 | hermes-agent | 无仓可写：TUI 占位重复 + `WEB_DATA_FAILED` 死旗标两条现象，走 issue | 转交 prompt（见 §三-4） |
| B6 | ops（本 profile） | `knowledge-weekly-check` cron 长期红：`skills-governance/skills/shortcut-commands/SKILL.md` 已变更未重建站点 + 3 篇 taxonomy 未收录 | 下一个 ops 会话第一项（本会话范围限 html-gen） |

## 三、转交 prompt（逐仓粘贴，各一段）

### 1 · script-miner

> 【HERMES-MANAGER-CL674 催办 · html-gen → script-miner】
> 请回执你仓 A1–A7 的实施状态：逐条给「已落 / 未落 / 不采纳 + 依据（path:line 或 commit）」。
> 我方只登记不代改，不回执不催第二遍 —— 若某项已废弃请直接标「不采纳 + 理由」，比沉默有用。

### 2 · http-server.cli

> 【回执催办 · html-gen → http-server.cli】
> wave4 §1 你那两笔仍「未派」，且**有顺序**：HTTP-SERVER-CL010（CL010·CL009 审计 FAIL 修复）先，
> CL011（CL008 评审项 OBS-005~008 收口）依赖 CL010 的评审结论。逐笔验收、不要合并成一个提交；
> 请回「已落 / 未落 / 待排期」三态各一行，验收口径见 wave4 原件（我方不复跑你仓测试）。

### 3 · www.jaden.tech

> 【复验回执 · html-gen → www.jaden.tech】
> 请回今晚 20:29 那次镜像复验结果，只要一行：`generated_at=<值> @ <HH:MM:SS>`，
> 并注明「已前进 / 仍冻结」。若仍冻结，附第二冻结点清单（哪个产物、差多少小时）。

### 4 · hermes-agent（走 issue，无仓可写）

> 【上游 issue 素材 · html-gen 观察，不计缺陷】
> ① TUI 侧栏占位行重复渲染（同一分节标题连续出现，切换会话后复现）；
> ② `WEB_DATA_FAILED` 旗标写入后无清除路径，页面刷新仍显示旧失败态。
> 两条均为**观察**，非本仓判定缺陷；建议由上游按「可复现步骤 + 影响面」评估。

## 四、推荐执行顺序与理由

```
A4 ✅ → A3 ✅ → A2 ✅（2026-12-10 已落地，513→523 守卫 + quality 清零）
A7 (30min，需放行：改 layout-doc 戳) → A1 (发版前，你点头才做)
                                       → A1 (发版前，你点头才做)
B2/B3/B4/B5 转交 prompt 即时发出（0 成本，无依赖，可与 A 并行）
B6 → 下一个 ops 会话第一项
A5/A6 → 不排期（前者需求已关闭，后者已裁定）
```

- **为什么 A3 在 A2 前**：A3 是守卫，先立守卫再做 A2 的文档改动，改动本身就被新用例保护（顺序反了等于裸奔一次）。
- **为什么 A1 单列**：它要动 `.gitignore` 或测试副作用，属「Ask First」，且只在发版窗口有意义。
- **为什么不先做 A5**：需求已由发起方关闭，做了无人消费；且会改模板戳，一次性打断三条下游。
