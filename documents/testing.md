---
title: html-gen 测试治理细则
topic: html-gen
type: reference
version: 1.0
date: 2026-11-09
author: ops
source: AGENTS.md 外移（HTML-GEN-CL023）
---

# html-gen 测试治理细则

> 由 `AGENTS.md` 外移（HTML-GEN-CL023）：细则只在本文件维护，`AGENTS.md` 只留指针，两处不重复同一段文本。

## 测试治理

- Selenium 测试：headless Chrome，`localStorage.clear()` setUp，`window.__testErrors` 跟踪
- Chromedriver: `tests/conftest.py` 的 `CHROMEDRIVER`（env 覆盖；缺省 = `os.path.expanduser('~')` + `CodeSpace/script-miner/cache/chromedriver/chromedriver`，
  **不写死用户名**）。二进制不存在时 `chromedriver_service()` 抛 `SkipTest`（带路径 + env 提示）；
  **CI 必须置 `CHROMEDRIVER_REQUIRED=1`** —— 此时缺驱动抛 `RuntimeError`（门禁不许静默放水）。
  所有 `tests/test_*.py` 一律 `from conftest import chromedriver_service`，不得再写用户绝对路径
  （判据不在文档里手写 grep —— 直接跑 `pytest tests/test_selenium_infra.py -n 0`：`test_01_*` 递归扫 `tests/`，
  只豁免 `#` 注释行与带 `noqa: user-path-guard` 标注的判据自身；手写 grep 会命中判据自身的两个字面量）
- **table 模板回归判据（CL036）**：① 分享按钮必须在 `.table-header` 内且位于 `.flex-1` 之前；② 无 tab 页 `#tabsRow` 带 `no-tabs` 且 `display:none`；③ 密度入口恒在（`input[name=density]` 恒 3 个）；④ 切档改 `--table-fs` 且写 `?density=`、`buildShareUrl()` 带上；⑤ `help table --json` 的 `template_stamps.table` == 产物 `<meta name="generator">`；⑥ `--strict` 未知键 exit 2、宽松模式 stderr 带 `WARN_UNKNOWN_KEY` 且不污染 stdout。（`tests/test_cl036_table_density_actions.py` 六例守这些）
- 测试文件命名：`tests/test_{feature}.py`，继承 `unittest.TestCase`
- 每个测试方法独立加载页面，`_errors()` 检查 JS 错误
- **夹具输出一律 `tempfile.mkdtemp()`，禁写固定 `/tmp/<name>`**（CL034）：固定共享名会被并发会话 /
  `-n 4` 并行 worker 覆盖掉，页面被顶掉后整片用例红。反证配方：起一个循环覆盖该路径的第三者进程，
  用例应仍绿（探针：`bash scripts/probe-tmp-pollution.sh`，第三者循环覆盖该路径、期望 `TOTAL_FAILS=0`；
  探针自带 `CHROMEDRIVER_REQUIRED=1` + 「必须真跑满 2 passed」两条防假绿，自身故意写 `/tmp` 属例外）。
  Selenium 等待用 `WebDriverWait` 等「元素就位 + `document.readyState === 'complete'`」，勿用固定 `time.sleep`。
  **存量已清零（CL035）**：落地时 `tests/` 有 25 处固定 `/tmp` 路径，现全部改为
  `conftest.TmpDirMixin`（`setUpClass` 建 `mkdtemp`、`addClassCleanup` 清）或类内 `mkdtemp` + `addCleanup`；
  守卫 `tests/test_selenium_infra.py::test_05_no_fixed_temp_paths_in_tests` 扫 `tests/**/*.py`，
  命中「带引号的 tmp 绝对路径」任一形态（`…/tmp/名`、纯 tmp 目录、tmp 目录常量后接拼接）即红，
  除非同行 `noqa: tmp-path-guard`（现存两处是 `test_02` 的 `CHROMEDRIVER` **env 取值字符串**，不落盘）。
  变异实证：`tmp 目录常量/'名'` 拼接形态曾被只查尾斜杠的旧判据漏掉（HG-SEC-238），现两种形态各注入一次均红；
  `TmpDirMixin` 用 `addClassCleanup` 注册清理（`setUpClass` 中途抛错也会清；清理**不**放 `tearDownClass`，那种情况它根本不执行）。
  为什么用测试而非探针守这条：它不是形状断言，退化实现（新夹具写死固定名）会真的让用例在并发下互顶。

> 用例计数与全量命令以 `AGENTS.md` 的「测试计数」子节为唯一权威（本节只写细则，不重复计数）。

- 组成：62 文件，共 208 subtests（+CL082/083 7 例 graph 交互 + 3.20 渲染旋钮 9 例 + 3.21 A4 节点呈现 4 例 + 3.22 classic 外壳 5 例 + CL092 knowledge 打开该页面 4 例）（下表为旧快照，缺 `test_page_weight 6`（B3 体积门禁 + 首屏骨架，2026-12-22）/ `test_table_default_state 10` / `test_split_span_empty 10` / `test_media_columns 14` / `test_link_safety 5` / `test_split_grid 13` / `test_baseline_gate 10` / `test_backfill_tool 4` / `test_selenium_infra 4`（3 例为 CL029 返工新增）；总计以 AGENTS.md「测试计数」为准）；test_issue_feedback 37 / test_help_contract 22 / test_sync_videos 21 / test_templates 23 / test_index_landing 18 / test_aliases 17 / test_drama_knowledge 16 / test_hermes_skills 15 / test_table_features 14 / test_json_output 14 / test_provinces_table 13 / test_prompt_site 13 / test_countries_table 13 / test_clipboard_fallback 12 / test_table_default_state 10 / test_demo_cmd 10 / test_the_price_you_choose_demo 8 / test_videos 8 / test_knowledge_sidebar 15 / test_doc_width 8 / test_word_count 7 / test_render_summary 7 / test_rebuild_refs 7 / test_history_tables 7 / test_doc_sidebar 7 / test_xss_escape 6 / test_url_state 6 / test_sticky_width 6 / test_prompt_cmd 6 / test_md_highlight 6 / test_heading_levels 6 / test_doc_bare 6 / test_demos_index 6 / test_corner_privacy 6 / test_initial_hidden_split 5 / test_knowledge_width 5 / test_split_detail 5 / test_slimdown_plan 17 / test_slimdown_frozen 2 / test_cli_version 5 / test_slide_h3_toggle 4 / test_datetime_clickmode 3）
- **全量命令**（pytest-xdist 并行，见 pytest.ini `addopts = -n 4`）：
  ```bash
  python3 -m pytest tests/ -q -n 4     # 并行全量 (~55s)
  python3 -m pytest tests/ -q -n 0     # 单线程调试
  ```
- **等待机制约定**：
  - setUp 页面加载 wait 用 `WebDriverWait`（主元素：table `.data-table` / knowledge `.kw-tab` / doc `.doc-body` / slide `.slide-sidebar`）
  - 交互 wait 用调低后的固定 sleep（0.3/0.4/0.5/0.6/0.8/0.9 → 减半；0.08/0.1/0.15/0.2/0.25 不动）
  - sleep 调低用 `skills/test-speed-optimization/scripts/speedup_sleeps.py`（--dry-run/--apply/--restore）
- 依赖：`pytest-xdist>=3.8.0`（见 requirements-dev.txt）

## 渲染基线门禁（CL029 → v1.2 CL032 → v1.3 CL032 尾项）

`scripts/baseline.py`：对**可判定子集**（6 个模板/样式源含 `layout-slide.html`、`layout-graph.html` + 2 个手写落地页 + `demos-index` 就地重建 + **49 个可 verify 产物** = **58 项**）钉 sha256+字节数，
基线文件 `data/_render-baseline.json` 随仓入库（`version: 2`，带 `verified` 标记）。

```bash
python3 scripts/baseline.py --check          # 0 一致 / 1 漂移 / 2 无基线 / 3 基线损坏
python3 scripts/baseline.py --check --json   # {"ok","total","mismatches"}（错误分支也带 total+error）
python3 scripts/baseline.py --verify         # 重渲比 sha：产物是否由当前模板产出
python3 scripts/baseline.py --update         # 重建基线（默认先 --verify；落后则拒，--force 越权并标 verified=false）
```

- **两道门 + 参数存在性钉子（HG-SEC-237）**：`--check` 证「文件没被改过」；`--verify` 证「产物是当前模板产出的」。
  `--verify` 的参数是**从产物自己回收**的 ⇒ 某次重建漏了 `--github-url`/`--home-url` 时，回收也一起消失、
  verify 永远绿（实测：CL032 首次重刷 5 个产物丢 corner 而全绿）。故 `--update` 在基线里额外记
  `corner`/`home` 存在性，`--check` 见「基线有、产物没有」即报 `param-lost:corner|home`。
  变异实证：漏 `--github-url` 重生成 ⇒ `--check --json` 出现 1 条 `param-lost`；补回 ⇒ 49/49 一致。
  **`--update` 同批也拦（HG-SEC-245）**：漏参重建后立刻 `--update` 会被拒（rc=1，基线不动，提示按原参数重刷），
  否则新基线会把 `corner:false` 写进去、钉子当场洗白；确属产品决策要摘角标时才 `--force`（并标 `verified=false`）。
  后者用**从产物回收的参数集**（title/subtitle/welcome/corner/home 全从产物解析）重渲到临时目录比 sha，
  脚本里不维护第二份参数副本 —— 参数漂移是 CL002 FIND-002 的老坑。
- **覆盖清单（v1.3）**：table 5（countries / provinces / table-features / table-actions / hermes-skills）+ slide 2（slide-guide / slide-features-demo）
  + doc 5（cli-guide / doc-guide / table-guide / knowledge-guide / doc-features-demo，md 源走**同目录同名约定**
  `demos/<name>.html` ← `demos/<name>.md`）+ knowledge 4（knowledge-demo / drama / chaitin / cloudwise，
  台账逐页登记 `产物 → (kb-data, groups)`）= 基础 **15 件判定**；
  **+ 案例目录产物（v1.3 新增）**：`demos/{chaitin,cloudwise,drama}/*.md` 有同名 html 的 19 件 doc 页自动列举
  （`case_doc_products()`，新目录须显式加进 `CASE_DOC_DIRS`）+ `CASE_TABLE_PRODUCTS` 8 件 table 页
  （4 个 drama timeline + 4 个 strategy）= **42 件判定**。
- **SKIP 逐条带理由（禁静默漏过），含目录型**：`demos/demos-index.html`（就地重建型）/ `demos/index.html`（半手写落地页）/
  `index.html`（仓根手写）/ `demos/the-price-you-choose.html`
  （生成后注入层 rx-patch，CLI 直渲 ≠ 产物）；`CASE_SKIP` 里 `demos/chaitin/`（无 md 源的自建页，**展开时排除已判定的
  `menu-design.html`**）/ `demos/slimdown/`（自建构建链 `scripts/build-slimdown.py`，重跑逐字节可复现）/
  `demos/the-price-you-choose/`（md 源不在本仓；01-08 为旧 slug 跳转桩）。
  3 个 drama strategy 表**已由 CL038 回填后纳入判定**（产物 10 列 / 源 JSON 原为 7 列，见下条）。
  新增页面若不进 `build_jobs` 也不进 skip（单条或目录型），`test_08` 直接红；扫描面自 v1.3 起是 `demos/**/*.html`（含子目录）。
- **产物 → 数据源回填（CL038）**：页面被改过（列扩/收）而 `data/_<x>.json` 落后时，任何「按数据源重刷」都会
  把页面改回去。回收工具 `scripts/backfill-table-json.py --pair <html>=<json> [--dry-run|--apply]`：
  从产物取 `const COLUMNS/DATA` 写回源，并给**字段级**差异（不看 unified diff —— DATA 是压缩单行）。
  旧行里产物已不渲染的字段（如 schema 迁移后拆成多列的 `idiom`）默认存顶层 `legacy: {字段: {行名: 值}}`
  （模板只序列化 columns/data ⇒ 顶层额外键不进产物，既保数据又不改页面字节）；`--drop-orphans` 才丢。
  回填后判据 = 用新源重刷、`COLUMNS`/`DATA`/`title`/`corner` 四项与回填前逐字相等，方可纳入基线。
- **为什么不许 `--force` 常态化**：产物落后于模板时重建基线，等于把「模板已前进、产物没重刷」的漂移一次性拍成绿
  （复审实测就是这种状态：countries/provinces/table-features/table-actions/hermes-skills/slide-guide 六个产物都落后）。
- **`verified` 的语义（CL040）**：= 「本份基线是在 verify 绿、且无参数回归的前提下建立的」。
  `--force` 也跑 verify（force 只解除拒绝，不再无条件写 true）；旧基线若带 `verified=false`，
  普通 `--update` 一律拒 —— 否则「先 force 洗成 false、再普通 update」当场把钉子洗白，
  而 `--verify` 因参数从产物回收永远抓不到（HG-SEC-249）。洗白要两次显式 `--force` 才回到 true。
  `--check` 见 `verified=false` 时在 stderr 打 ⚠️（rc 不变，避免破坏既有 rc=0 断言）；
  `--check --json` 带 `verified` 与 `drifted`（HG-SEC-261），其中 `drifted` 按**不同产物**计数——
  同一产物既「内容变了」又「参数丢了」只算 1 项，判据条数另报（HG-SEC-266，旧口径 2/50 实为 1 件）。
- 回填工具 `scripts/backfill-table-json.py` 的输入拒绝面（CL040）：源/产物行数不等或行标识重复 ⇒
  **rc=2 且不写盘**（`--drop-orphans` 才放行并清掉既有 `legacy` 段）；字段差异按 `+新增带新值 /
  -摘除带旧值 / ~变更带双值` 输出；`legacy` 里按行名 join 不到的键会报「悬空」。
- 测试：`tests/test_baseline_gate.py` 13 例，全部在 `--root` 临时副本上跑（真仓零写入）：
  未改绿 / 改一字节红且只报该项（含 stderr 漂移提示断言）/ JSON 形状 / 缺文件 / 无基线 exit 2 /
  基线损坏 exit 3 / 产物落后时 `--update` 拒绝且 `--force` 标 `verified=false` / `--update` 复原 /
  **无页面漏网（jobs ∪ SKIP 覆盖 `demos/*.html`，子集 ⊇ 全部 jobs）/ doc·kb 作业带单源与回收标题 /
  参数回归拒写 + 越权基线拒普通 --update + 二次 force 才恢复（test_10）**。
  子集项数由测试 import `baseline.SUBSET` 现取，不再写死常数；文档里的「N 个可 verify 产物 / N 项」
  也在 test_08 里与 `len(build_jobs)` / `len(SUBSET)` 绑死（改口径忘改文档即红）。
- 测试：`tests/test_backfill_tool.py` 5 例（CL040）：行数不等拒写 / 行标识重复拒写 / 字段差异方向与真值 /
  legacy 悬空键报告（含真数据三表零悬空）/ 改名当轮即报悬空（HG-SEC-260）；
  坏路径给「输入不存在」+ rc=2 而非裸 traceback（HG-SEC-262）。夹具用 `mkdtemp` 子目录，脚本走 subprocess。
