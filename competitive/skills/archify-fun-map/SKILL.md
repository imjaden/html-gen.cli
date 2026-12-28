---
name: archify-fun-map
description: "为一个真实代码库同时生成源码证据驱动的交互拓扑图与功能到代码地图。Use when the user asks for 项目拓扑图、架构图、功能地图、代码地图、feature map、architecture map、拓扑与功能联动分析，或要求把 Archify 与 code-function 组合成可复建的分析产物。目标仓库只读，输出包含可复建 JSON、精确 file:line 和自包含 HTML。"
metadata:
  version: 1.0.0
  release_date: 2026-12-24
  license: Apache-2.0
---

# Archify + Fun Map

把两个互补视角合并为一次仓库分析：

- **Topology / 拓扑图**：用 Archify 表达组件职责、调用方向、边界、主链路和失败路径。
- **Function Map / 功能地图**：用 code-function 表达用户可命名的功能点，以及它们跨前端、后端、数据库、worker、CLI、测试的实现位置。

本 Skill 是编排层，不复制两个上游项目的实现。目标仓库始终保持只读，所有分析数据和产物写入独立输出目录。

## 前置条件

- Node.js 18+。
- 可用的 Archify Skill/CLI，以下记为 `$ARCHIFY_CLI`，指向 `bin/archify.mjs`。
- 可用的 code-function Skill 目录，以下记为 `$CODEFUNCTION_HOME`，其中包含 `scripts/analyze.mjs`、`scripts/render.mjs` 和 `assets/viewer.html`。
- 一个本地目标仓库 `$REPO`，以及独立可写输出目录 `$OUT`。

先验证工具，不为生成地图安装或更新目标项目依赖：

```bash
node "$ARCHIFY_CLI" doctor
test -f "$CODEFUNCTION_HOME/scripts/analyze.mjs"
test -f "$CODEFUNCTION_HOME/scripts/render.mjs"
test -f "$CODEFUNCTION_HOME/assets/viewer.html"
git -C "$REPO" rev-parse HEAD
git -C "$REPO" remote get-url origin
git -C "$REPO" status --short
```

记录 40 位 commit、去除凭证后的 origin 和工作区状态。若引用的文件存在未提交改动，不得把当前工作区字节冒充为该 commit 的证据；应改用干净 checkout，或明确降级为不带 commit 证据的分析。

## 输出契约

每个项目一个目录，至少包含：

```text
$OUT/
  topology.json          # Archify 可复建 Architecture IR
  topology.html          # 经 finalize 交付的交互拓扑图
  map-config.json        # code-function 渲染配置，repo 使用绝对路径
  analysis.json          # 全量静态扫描，供工具定向读取
  analysis-summary.json  # 供 Agent 阅读的紧凑摘要
  features.json          # 功能点 → file:line 的理解层
  meta.json              # 可选：模块职责和 keyAreas
  function-map.html      # 自包含离线功能地图
```

不要把临时脚本、浏览器截图、调试日志或缓存写入目标仓库。`function-map.html` 的编辑器跳转依赖生成时的绝对仓库路径；移动仓库后需重新渲染。

## 工作流

### 1. 建立仓库画像

创建 `$OUT/map-config.json`，至少写入：

```json
{
  "repo": "/absolute/path/to/repo",
  "title": "owner/repository",
  "subtitle": "一句话说明实际产品职责",
  "out": "function-map.html",
  "analysis": "analysis.json",
  "features": "features.json",
  "meta": "meta.json"
}
```

大仓或 monorepo 应在 `modules` 中显式声明有语义且互不重叠的目录边界。自动模块依赖只是静态线索；如果相对 import 无法被扫描器识别，可在阅读真实 import 后用 `edges` 补充粗粒度关系，不能把推測写成事实。

从 `$OUT` 执行首次扫描：

```bash
node "$CODEFUNCTION_HOME/scripts/analyze.mjs" "$REPO" \
  --out "$OUT/analysis.json" --config "$OUT/map-config.json"
```

只完整读取 `analysis-summary.json`。`analysis.json` 可能很大，只用 jq、Grep 或定向脚本查询。重点读取：语言与 LOC、模块、入口点、purposeCounts、文件用途和后续 coverage。

### 2. 调查真实实现

先读项目指引、manifest、README 和实际入口，再沿 import/call site 跟踪到真实输入、输出、副作用和失败分支。

- 拓扑节点以职责划分，不以文件数量凑图；常见概览为 8–14 个核心组件。
- 功能点以用户能命名的页面、命令、API 工作流或任务划分，通常 10–40 个；不要一个函数一张卡。
- 每个主要结论记录 repo-relative path 和 1-based inclusive line range。
- 区分静态依赖、可能调用、已验证运行路径和运行时未知；import 关系不等于运行时影响。
- 文档只能提供词汇和线索，组件行为与调用方向必须由实现代码支撑。
- 任何不确定的行号应扩大范围或省略，禁止编造。

需要 Archify 辅助取证时，可使用：

```bash
node "$ARCHIFY_CLI" draft architecture --repo-root "$REPO" \
  --brief "说明核心组件、主链路、外部依赖、边界与失败路径" \
  --out-dir "$OUT/.investigation"
```

将 `.investigation` 视为私有中间材料，不作为最终交付；也可直接阅读固定 commit 的源码并编写原生 `topology.json`。

### 3. 编写拓扑 IR

运行 `node "$ARCHIFY_CLI" guide --draft architecture`，按其当前 schema 和示例编写 `$OUT/topology.json`。

最低要求：

- `diagram_type: "architecture"`、`meta.output: "topology.html"`、`meta.locale` 与 `meta.quality_profile`。
- `layout: {"mode":"auto"}`，主链路使用 `variant: "emphasis"`。
- 有源码证据时填写 `meta.repository.url` 和 40 位 `revision`；每个主要组件填写 1–3 个 `sources`，关系填写 `citations`。
- 箭头表达“谁发起、谁接收、传递什么”；把关键 guard、失败路径和结果放在画布上。
- 把次要解释放入 `detail` 或 1–3 张 `cards`，不要用密集节点替代信息架构。

### 4. 编写功能归因与模块说明

创建 `$OUT/features.json`：

```json
{
  "features": [
    {
      "name": "项目自己的功能名称",
      "domain": "业务域",
      "desc": "基于代码阅读得到的一至两句功能链路。",
      "tags": ["search-keyword"],
      "paths": [
        {
          "layer": "frontend",
          "file": "src/pages/Example.tsx",
          "lines": "10-80",
          "note": "页面与交互"
        },
        {
          "layer": "backend",
          "file": "server/routes/example.ts",
          "lines": "20-70",
          "note": "API 与服务调用"
        }
      ]
    }
  ]
}
```

逐功能跨栈追踪；某层没有实现就省略，不为“看起来完整”补不存在的路径。入口点必须归入功能或有意识地分类为基础设施。可为 `meta.json` 的每个模块写 `purpose` 和 `keyAreas`，让 Architecture 侧栏可解释。

从 `$OUT` 重跑扫描以获得覆盖结果：

```bash
cd "$OUT"
node "$CODEFUNCTION_HOME/scripts/analyze.mjs" "$REPO" \
  --out analysis.json --config map-config.json
```

读取 `analysis-summary.json` 的 `coverage.uncovered`。将仍有功能职责的文件补入功能卡；测试、生成物、文档、纯共享基础设施可有意识地不归入业务功能，但要在交付摘要说明地图是“核心功能策展”还是“全量覆盖”。

### 5. 渲染两类地图

先交付拓扑，再渲染功能地图。对同一物理 HTML 输出目录的多个 Archify `finalize` 调用必须串行：

```bash
ARCHIFY_UPDATE_CHECK_DISABLED=1 node "$ARCHIFY_CLI" finalize architecture \
  "$OUT/topology.json" "$OUT/topology.html" \
  --repo-root "$REPO" --quality showcase --json

cd "$OUT"
node "$CODEFUNCTION_HOME/scripts/render.mjs" map-config.json
```

非零退出不是成功。拓扑失败时读取 summary/diagnostics，只修复指出的候选问题并完整重跑 finalize；功能图失败时修正配置或 JSON 后重跑 render。失败时保留已有 last-good 产物，不声称新产物已交付。

### 6. 验证与阅读者检查

拓扑以 finalize 回执为准：validate、deliver、check、browser-check 必须通过；自动通过不等于人工视觉审阅。

功能地图必须通过本地 HTTP 和 headless 浏览器检查：

1. 默认打开 Features（有功能数据时），卡片默认折叠。
2. 搜索、展开全部、折叠全部、Architecture、Explorer 和已有 Facet 可用。
3. 页面无 console/page error，无 CDN 或运行时网络依赖。
4. 抽查每种 layer 的文件路径与行号；确认目标文件存在且范围有效。
5. 检查编辑器 URI 的仓库绝对路径和起始行；不要在没有用户请求时真的打开外部编辑器。
6. 用原问题做一次阅读者检查：只看拓扑能否说清主链路和失败路径；只看功能卡能否定位跨栈实现。

### 7. 交付与刷新

交付时分别链接 `topology.html` 和 `function-map.html`，并给出一至两条真正帮助理解项目的结论。说明抽象层级、未覆盖范围、静态分析限制和是否进行了人工视觉审阅。

代码变化后：

1. 重新记录 commit/status，并复核受影响的功能行号。
2. 删除或替换 `$OUT/analysis.json` 后重新扫描，避免复用旧快照。
3. 更新 `topology.json`、`features.json` 与 `meta.json`。
4. 串行重跑 finalize 和 render，再次执行阅读者与浏览器检查。

## 不可破坏的规则

- 目标仓库只读；不安装、不更新、不提交、不运行目标项目脚本，除非用户另行明确授权。
- 不复用其他项目的功能名或示例数据；所有功能必须来自当前代码。
- 不用 README 代替源码证据，不把静态信号写成运行时故障或影响证明。
- 不把测试/fixture 当作终端用户功能；示例应单独标记为示例。
- 不交付未经校验的新拓扑，不交付含虚构路径或行号的功能卡。
- 不在源码或产物中写入凭证；Git URL 必须去除 userinfo/token。
