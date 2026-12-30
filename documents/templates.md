---
title: html-gen 模板三层与 Markdown 规则
topic: html-gen
type: reference
version: 1.0
date: 2026-11-09
author: ops
source: AGENTS.md 外移（HTML-GEN-CL023）
---

# html-gen 模板三层与 Markdown 规则

> 由 `AGENTS.md` 外移（HTML-GEN-CL023）：细则只在本文件维护，`AGENTS.md` 只留指针，两处不重复同一段文本。

## 模板注入机制

- 模板使用 `<!--KEY-->` 占位符，CLI 通过 `inject()` 函数替换
- 源目录：`templates/`（Layer 1 `style-guide.css` + Layer 2 `layout-*.html`，2026-11-30 从根目录归位）
- CSS 在生成时内联：替换 `<link rel="stylesheet" href="style-guide.css">` 为 `<style>...</style>`
- 输出为自包含单文件 HTML，无外部依赖

## 模板类型详解

### layout-doc.html（B 型文档）
- 左侧粘性侧边栏 + 右侧内容区
- 自动生成 TOC（h2/h3），实时高亮当前章节
- TOC 搜索（🔍 按钮，150ms debounce，≥2 字符触发过滤）
- **Bare 模式 / 正文宽度三级 / md 路径行**：URL 状态键与取值口径见 `html-gen help doc` 的「URL 状态」段（默认展示侧边栏/工具栏，URL 参数显式隐藏；宽度窄/中/宽默认 960px 不持久化；md 路径行默认 CSS 隐藏，basename 脱敏）
- 折叠/展开侧边栏（48px 收起态，`[` 快捷键）
- 侧边栏宽度拖拽（200-400px，localStorage 持久化）
- H3 子项开关，中/英双语，🌙/☀️ 主题切换
- 标题点击复制路径（textContent 获取 meta 路径，脱敏文件名）
- 代码复制（剪贴板 + fallback）、行号、Callout 提示框、阅读进度条、图片灯箱
- 顶部引用折叠（CL070）：正文首块引用组 >4 行只显前 3 行 + 第 4 行「…点击查看完整引用」可点开；顶部单行引用溢出则单行省略、点击切换展开/收起

### layout-table.html（A 型表格）
- **键规范**（列类型 6 / 列属性 22 / Tab 6 / 选项 16 / options.feedback 5 / actions 7 / videos 5 / URL 状态 3 / CLI 参数 9）见 `html-gen help table` 的键规范段（单一事实源：`TEMPLATE_CONTRACT['table']`，由 `tests/test_help_contract.py` 双向守卫）
- **页面级段落描述**：`--subtitle` / JSON 顶层 `subtitle`（优先级 CLI > JSON），h1 下方段落区，纯文本安全转义 + `\n` → `<br>`，显式传空串清空；无 subtitle 不渲染
- **锚点跳转补偿**（v3.14）：`.doc-header` 是 sticky（`layout-doc.html:72-77`），故 `.doc-main` 写 `scroll-padding-top:96px`、标题写 `scroll-margin-top:96px`（两处同值，容器滚动与 window 滚动各管一半）。改任一值时两处必须同步 —— `tests/test_doc_anchor_offset.py::test_03_both_offsets_agree` 守；真机断言 `coveredPx ≤ 2`。
- **Cinema 纪律化宽度模型**：`table-layout:fixed`，每列强制显式 width（默认 120px，actions 100px），无 colgroup，td `max-width:0` 强制截断
- 实时搜索（300ms debounce）+ Cmd+F Spotlight 弹窗搜索
- 多字段排序（Shift+点击二级排序），数字/中文 locale 排序
- 客户端分页（默认 30 条/页，可配置）
- **密度切换**：紧凑(28px) / 标准(34px) / 舒适(42px)，设置面板横向展示
- **五种点击模式**（由选项控制）：
  - 🔗 新标签页：`window.open(url, '_blank', 'noopener,noreferrer')`
  - 📋 弹出面板：居中 overlay，键值列表（textContent 安全渲染）；支持自定义渲染器（`options.modalRenderer: 'skills'`）
  - 📑 分栏预览：表格 + 预览并排，拖拽分栏线，比例预设 (▦)，▲▼ 导航；支持 SKILL.md 加载；**分栏态下标题行右侧控件（搜索 / 导出 / 全屏 / 分栏比例 / 设置）与 `.table-desc` 自动隐藏**，保留标题、统计 pill 与拖拽条，退出分栏即恢复（CL049）
  - 📂 行内展开：手风琴模式，点击展开详情网格
  - 🎯 单元格点击：`col.onCellClick: 'split'` 直接打开分栏
- **筛选标签样式**（CL049）：`options.tabs` 的 `.tab-btn` 与 `options.filterBar` 的 `.fb-chip` 共用一套 chip 语法——6px 圆角、选中态实心 `--cobalt-600` + 白字、padding `2px 8px`、高约 22px（对齐 1acl Task 列表 `button.chip`）
- **序号列**（CL049）：默认开启，第 1 列「序号」，编号为**页内** 1..本页条数（翻页重新从 1 起）；`options.showIndex: false` 关闭；行 `data-idx` 仍是全表下标
- **快速过滤**：点击单元格值 → 筛选该列该值的行，filter pill 可关闭；列属性启用（默认关，键名见 help）
- **列冻结**：sticky 列，动态计算 left 偏移（基于该列 width 配置）
- **右侧固定列**：水平滚动时保持在视口右侧
- **媒体列**（CL026）：`type: 'image'`（值为图片 URL 或 `{src|alt}`，单元格出缩略图、点击灯箱放大，分栏详情出大图；`src` 仅放行 http(s)/file/data:image(png|jpeg|gif|webp|svg+xml)，其余伪协议不渲染）与 `videos` 项可选 `cover`（有封面时单元格/分栏先出封面图，点击外链到该视频）。缩略图高度随密度走（紧凑 18 / 标准 22 / 舒适 30px），不撑行。
  - CL028 加固：外链**目标**另有过一道白名单 `linkSafe`（只放行 http(s)）—— `video.url` 非 http(s) 时 pill / 封面 / 分栏链接都降级为纯文本，不产生可点击面（`noopener` 已挡同源 XSS，这条是纵深）。
  - CL028 文本口径：搜索/排序/quickFilter/CSV 统一走 `cellTextFor`（媒体类型取 `mediaTextValue`）。**行为差异**：`0` / `false` 这类假值过去被 `String(row[k] || '')` 折成空串，现在按原值参与筛选与导出（更正确，但若旧页面依赖「0 视为空」需显式处理）。
  - CL030 加固：外链白名单同口径延伸到 `actions.hrefKey` 与 `clickMode: 'tab'` 的行级 `row.url`（非法目标渲染 `action-btn-disabled` 不可点按钮 / 行点击直接 no-op）；属性上下文一律用 `escapeHtmlAttr`（`title` 曾用 `escapeHtml`，双引号不转义 ⇒ 可注入事件属性）；`onclick` 的 JSON 注入走 `jsAttr`（单引号属性内 `'` 也转义）。
- **分栏详情跨列与空值**（CL025）：列属性 `splitSpan` = `"full"`（整行，旧 `splitFull` 等价）或正整数 N（`grid-column:span N`，上限 6；数字与数字字符串 `"2"` 等价）；选项 `hideEmptyCells: true` 时空值字段整格不渲染、剩余格自动重排（缺省 false 保持全列，向后兼容）。
- **分栏详情声明式行布局**（CL031）：选项 `options.splitGrid = { grid, hide, skipEmpty }`。`grid` 是「行数组的数组」，格元素三态：`"key"` / `{key, span: "full"|N}` / `"*"`（catch-all，只认最后一个，展开为「未显式引用 + 未 hide」的列，展开集为空则该行**零节点不留空轨**）。JS 逐格写 `grid-row` / `grid-column`（`display:contents` 不产生行边界，见 `documents/solutions/table-split-grid-design-v1.0-20261109.md` §3）；轨道数 = 各行 span 之和的最大值。`hide` 里的列保留数据但不渲染；`skipEmpty` 缺省继承 `hideEmptyCells`。**不写该键 ⇒ 走原扁平 auto-fill，行为不变**；`splitSpan`/`splitFull` 在 `splitGrid` 存在时让位，`preview`/`columnsSplit` 属表格侧、与它零交叉。
  - `span: "full"`（CL033 起）：该行**唯一格** ⇒ 占满整行（`1 / -1`）；行内**还有兄弟格** ⇒ 只吃「本行剩余轨」——先扣掉其后兄弟格所需轨，其余填满（不做隐式换行，`grid` 行数与视觉行数保持 1:1）。「剩余轨」的基准是 `maxCols`（= 各行 span 之和的最大值，写在容器 `--kv-cols` 上），不是本行 span 之和 ⇒ 短行里的 full 会一直填到整行宽度。CL031 时恒写 `1 / -1`，会让行中/行首的 full 盖住同行兄弟格且无任何提示。
  - **`span` ≠ weight**（v3.13，daily-checker 实战提醒）：`span:N` 是「占 N 条列」，轨道**等宽**、不按内容比例分；`--kv-cols` 由「各行 span 之和的最大值」决定。**跨行 maxCols 不一致时，短行右侧会留空轨**（这是显式坐标的必然，不是 bug）：要补位就把该行末格写 `span:"full"`（行内唯一格 ⇒ `1/-1`；有兄弟格 ⇒ 吃剩余轨）。对照示例：`demos/split-grid-gap-demo.html`（源 `data/_split-grid-gap-demo.json`）第 2 行留空 vs 第 3 行 full 吃满。
  - **行内权重用 `span` 表达**（v3.12）：轨道等宽（`--kv-cols` 轨数 = 各行 span 之和最大值），`span:2 + span:1` 视觉即 2fr:1fr；不提供 `field:weight` 第二套语法。
  - **`skipEmpty` 缺省 = 继承 `hideEmptyCells`（缺省 false）**（v3.12）：要用「空值不占格」必须显式 `splitGrid.skipEmpty: true`；空行零节点始终生效（与 skipEmpty 无关）。
  - **时间语义归数据方**（v3.12）：模板不取数、没有「采集动作」，不提供 `timeSource` 之类装饰键；「行情时间 / 采集时刻」由数据方给两列并列，模板原样渲染。
  - **最小复现示例**：`demos/split-grid-demo.html`（源 `data/_split-grid-demo.json`）覆盖 ①整行跨列 ②空值不占格 ③行内权重 ④显式行边界 ⑤通配+hide ⑨时间双列；`tests/test_split_grid.py::test_13` 守「示例页在、键在」。
  - 逐格 `grid-row` 属**意图显式**（抗未来 `grid-auto-flow` 变动）：当前行首恒落第 1 轨 + CSS 稀疏自动流的排布结果与仅写 `grid-column` 一致 ⇒ 删掉 `grid-row` 是**等价变异**（`test_01b` 只守「短行不吸收下一行」的结果，不构成它的判别力，评审已复核）。
- **分栏模式列过滤**：标记为「分栏可见」的列显示于分栏表格；可用选项显式指定分栏列集
- **列隐藏双语义**：「永不可见」vs「默认收起·可开启·分栏仍全列」—— 语义与键名对照见 `html-gen help table`
- **快捷键**：↑↓ 键盘导航行，Enter 点击，F 全屏
- **批量操作**：选中行出现工具栏（全选/取消/导出 CSV）
- **URL 状态分享**（CL004/CL005/CL036）：`?tab&q&split&density` 参数 replaceState 同步 + 加载恢复（tab 白名单 / split 越界忽略 / q 仅 input.value / density 白名单）；**分享/Home 按钮自 CL036 起落在 `.table-header` 内、紧跟统计 pill**（原为 tabs 行居右 `.tabs-actions`，单视图页会退化成「只有按钮的一行」）：🔗 拷贝含视图的分享链接（clipboard + execCommand fallback）+ 🏠 home 入口（`--home-url` 注入，同容器 36px 圆角深底）；`.tabs-row` 在无 tab 且 `.tabs-actions` 为空时挂 `no-tabs` 整行折叠（**只 CSS 隐藏，DOM 必须保留**：跨仓 `normalize_skeleton` 会往 `.tabs-actions` 搬 ▦/⚙ 控件）；排序/quickFilter 变化自动 closeSplit
- **密度三档 + 字号变量**（CL036）：字号收口到 `--table-fs`（`:root` 默认 0.82rem），三档只改变量与内边距 —— `default` 0.82rem / 8px 10px、`compact` 0.7rem / 2px 8px、`comfortable` 0.94rem / 12px 14px；`th` = `calc(var(--table-fs)*0.88)`、`.cell-pill`/`.video-pill` = `*0.86`、`.stat-pill` = `*0.8` 联动。来源优先级：`?density=` > localStorage（用户显式选过）> `options.density` > `default`；⚙ 面板的密度入口**始终渲染**（原先 `tabCount>1 || density!=='default'` 会把单视图页入口整段藏掉）
- **视图预设**：保存/加载/删除设置（密度/模式/排序/列可见性，最多 10 个，≤2KB）
- 列名从 JSON 首条 key 自动推导
- 支持单元格 HTML（`<a>`、`<code>` 等）
- 支持操作按钮列（复制字段值 / 打开链接 / 描述兜底 / 自定义 handler 四种模式）、多标签页、CSV 导出
- `handler` 模式：自定义 JS 函数名，由模板 `window.{handler}(event, row)` 调用
- 列可见性 / 列宽度 localStorage 持久化（`html-gen:table:col-visibility` / `html-gen:table:col-widths`），拖拽 resize 直接操作 DOM
- 列宽拖拽可禁用（选项关闭）
- 设置面板：⚙️ 下拉，密度/点击模式/列可见性/视图预设，内部点击不关闭，✕ 关闭按钮
- `printColWidths()` 控制台调试函数
- 安全：`copyAction()` 含 execCommand fallback（headless Chrome 兼容）
- **Videos 视频列**：行字段为对象数组 `[{url,title,duration,platform}]`，每视频一个 pill（图标+标题+时长）；`col.videos.maxShow` 折叠 "+N" 点击展开（不折叠回，re-render 重置）；平台图标映射 douyin/抖音🎵 bilibili/B站/b站📺 youtube▶️ 其他📹；pill 点击新标签页（noopener,noreferrer）；默认搜索排除 videos；split/expand 数组特判渲染

### layout-knowledge.html（C 型知识库）
- **键规范**（点击模式 3 / item 9 / groups 3 / 数据源与输出目标 / CLI 参数 10）见 `html-gen help knowledge` 的键规范段（单一事实源：`TEMPLATE_CONTRACT['knowledge']`）
- 顶部横向标签栏（按 group 分组），与侧边栏标题行对齐
- 左侧章节列表（按 section 分组，badge 标记显式）；条目文本单行 `ellipsis`（侧栏 260px，约容 24 列），全名走 `title` 属性悬停提示：取 `item.page_title` → 回退 `item.title`
- 搜索面板（`⌘/Ctrl+K`、`Ctrl+F` 或 🔍 按钮 → 浮层 Spotlight：默认输入框 + 输入即匹配清单，`↑↓←→` 选择、`Enter` 打开、
  `Esc`/外点关闭、`<mark>` 命中高亮、无匹配空态；匹配面 = 条目标题 `title` / 副标题 `section` / 描述 `desc` /
  全名 `page_title` / 分组，**不含 `url` 与正文**）。面板 DOM 与 script-miner `tool-nav-manager` 的 Spotlight 同构
- `Ctrl+F`（`e.ctrlKey && !e.metaKey`，不带 ⌘）幂等打开搜索面板并聚焦/全选 `#kwSpotInput`；`⌘F` **不拦截**：浏览器原生查找照旧可用（v3.6 起撤销 v3.5 的捕获阶段拦截，v3.15 把 Ctrl+F 接回面板）
- 根页（`#welcomePanel`）：标题 + 欢迎语（`--welcome`）+ 徽章图例 + **菜单地图表**（列 = 横向页签，每列该组条目自上而下平铺（v3.10 起无 `section` 行表头；v3.11 起单列 >12 条折叠进「＋N 更多」），条目名 + badge，点击直达该条目）；点侧栏标题 `.sidebar-title` 回根页，复制路径走标题右侧 ⧉ 按钮
- 页签切换只切类目并回根页（v3.6 起不再自动选中该组首条）
- **嵌入降级**：条目带 `url` 时以 iframe 加载详情页，并在该 URL 追加 `sidebar=0&toolbar=0` 使其进入 Bare 模式（知识库页自身无 sidebar/toolbar URL 状态；键口径见 `html-gen help doc` 的「URL 状态」段）
- 嵌入设置与外观（CL071）：右上 ⚙️ 设置面板可改嵌入参数 —— 标题侧边栏 / 工具栏显隐 + 宽度 narrow·medium·wide·xwide，实时重载 iframe 并记 localStorage（`html-gen:kw_embed`）；优先级：用户显式设置 > `item.width` 显式值 > url 含 overview 推导 wide > medium。`.kw-toolbar` `top:4px` 与 `#kwTabBar` 垂直居中；侧栏副标题单行 ellipsis 且「共 N 条目 · M 篇 / G 组 · 源」
- 「打开该页面」按钮（CL092）：右上工具栏 `↗`（`title`/`aria-label` 存原文字），点击新页签打开当前 iframe url（去 `t=` 缓存参，保留 `width/sidebar/toolbar` 嵌入参数）；无 iframe 条目（纯 `desc`/缺省）与根页自动隐藏（`hidden`）
- 工具栏位置（CL094）：⚙️ 面板「工具栏位置」右上 / 右下 / 左下三档（`kwCfg.pos`，`tr` 缺省，记 localStorage `html-gen:kw_embed`）——右下/左下把工具栏移出顶部带，避开分组页签与文档自带工具栏的叠放；右上时 `.kw-tab-bar` 右缘预留 280px 让页签横滚出遮挡区；左下偏移 `calc(--kw-sb-w + 12px)` 跟随侧栏宽（含拖宽/收起）
- 折叠/展开侧边栏（48px 收起态，`[` 快捷键）
- 双内容模式：条目带详情页地址 → iframe 加载；带正文 HTML → 内联渲染（键名见 `html-gen help knowledge`）
- section 标题可点击：单条目 section 点击标题直接加载 (K2)
- 根页（未选条目时的落点）：欢迎语 + 菜单地图表（列 = 页签 / 每列纵向平铺该组条目 / 长列折叠 / 点条目直达）
- 上次选择状态 localStorage 恢复（group + item）；`?view=root` 强制回根页

### layout-graph.html（E 型拓扑图）

- **键规范**（顶层键 9 / meta 12 / layout 20 / components 17 / connections 4 / boundaries 3 / live 5 / 节点类型 7 / 变更标记 4 / 交互行为 6 / CLI 参数 11）见 `html-gen help graph` 的键规范段（单一事实源：`TEMPLATE_CONTRACT['graph']`）
- 数据规范对齐 archify `architecture` schema 的兼容子集（`components` / `connections` / `boundaries` / `meta` / `layout`）+ 扩展块 `live`
- 构建期（Python）完成校验 + **Kahn 分层布局**并把 `col`/`pos` 写回 IR ⇒ 产物确定、可被 baseline 钉住；`detail` 的 markdown 构建期渲染成 `detailHtml`
- 按钮全图标化：工具栏 / 缩放控件 / 预览栏 / 错误卡 / 详情关闭 /「← 返回」链接 全部为内联 SVG 图标按钮（无可见文字，`title` + `aria-label` 写原文字标题，悬浮显示；缩放锁 lock↔unlock、收起标题栏 chevron 上下、复制成功换 ✓）
- 状态持久化：选中项 / 缩放平移 / 标题栏收起 / 收起图谱 / 分栏比例 / 缩放锁 写 `localStorage`（键 `html-gen:graph:state` 默认按页面路径隔离，`meta.stateKey` 可覆盖；Esc 取消选中 / `0` 重置视图均落盘），刷新还原；PC 还原即回填预览，移动端（≤900px）只还原选中态不自动拉预览；≤480px 图例只留色点
- 预览：加载过渡层 spinner + iframe `load` 后 `ready` 淡入；无 `file` 节点给空态提示；错误卡含「重试 / 新页签打开 / 复制路径 / 忽略并继续」
- 交互：选中**高亮整条链路**（上游 ∪ 下游的节点与全部连线，`layout.highlight: hop2` 切无向 2 跳）+ 其余置灰；再点取消（`layout.toggleSelect: false` 保持选中：split 时重载预览、无分栏时重开详情浮层）；详情浮层（`layout.detail` 缺省 `true`，有 `detail`/`explanation` 显正文，无正文也显示标题/副标题/链接；`layout.detail: false` 关闭）；`href` / `drilldowns`（「↗」或双击，新页签）；滚轮缩放 0.35–2.2（`layout.zoomLock: true` 默认锁）+ 缩放控件（锁定 / − / % / +）+ 拖拽平移 + `0` 重置视图；`Esc` 取消选中；头部「收起标题栏」/「收起图谱」(split) / 「新页签」(被 iframe 嵌入时)；预览栏「复制路径」
- 渲染旋钮（缺省保持基础渲染）：`meta.columns` 列头（`[{label,count}]`，count 缺省按列节点数自动、false 隐藏）；`layout.edgePorts`（`center`/`fan` 扇出接点）、`edgeStyle`（`mono`/`sourceType` 按源类型着色箭头与热边，并同步原页基础边样式）、`edgeLabels`（`always`/`selected`/`none`）、`edgeDim`（true 时选中后非热边淡出）
- 节点呈现旋钮（A4）：`meta.colors` 类型色覆盖；`components[].color` 节点级颜色覆盖；`layout.nodeVariant`（`flat`/`soft` 渐变卡）、`nodeTooltip`（`label · sublabel/file`）、`openBadge`（false 隐藏 ↗ 并禁用双击/Alt 打开）
- classic 外壳（`layout.shell: 'classic'`，缺省 `standard`，opt-in 不影响默认渲染）：对齐旧 shortcut 页外壳——版本徽标 `meta.versionTag`、首页按钮 `meta.home`（`href`/`label`/`title`，http 非 iframe 显示）、预览芯片 `meta.chips`（`{type: tag}`）、空态卡 `meta.empty`（`icon`/`title`/`body`/`noFile`，`body` 的 `\n` 渲染 `<br>`）、图例与缩放条并入左栏工具条 `g-lbar`、预览栏 chip+标题+路径（点击复制）、`toast` 提示、标题栏整栏收起/展示、`layout.splitRatio` 默认 0.46（仅 `split:true` 生效）、本地状态 schema `{sel,split,collapsed,hdrHidden,zoomLocked,view:{x,y,k}}`（配 `meta.stateKey` 可继承旧页键）；`split:true` 时移动端上下分栏 + 看预览/看拓扑滚动按钮 + 触控单指平移/双指缩放，`split:false` 时左栏全宽 / 移动端单栏满屏并隐藏滚动按钮
- `layout.split`（缺省 `false`）：`true` 时左拓扑 + 右栏 iframe 预览 `file` 节点（8s 看门狗 + http HEAD 探针 + 错误卡 + 重试/新页签/忽略 + 分栏拖拽 + localStorage 记忆 + 移动端上下布局）；`false` 时无预览栏，点击节点走详情浮层（classic 案例见 `graph-shortcut`，亦为 Prompt 门户「拓扑图演示」案例）
- `meta.parentHref` → 头部「← 返回」（跨图 drilldown 子页）
- **live**（CL078）：IR 有 `live.url` 才条件注入刷新引擎（手动刷新 + 定时 + `document.hidden` 暂停 + 指数退避 + `AbortController` + ETag 304）；`merge` 模式按 `rowKey` 对账（保留选中/视口，消失节点标 `removed` ghost）；页脚写「最近一次 fetch 时刻（N 分钟前）」（口径对齐 `single-table-page-structure-spec` §3.6 S1）
- 安全：文本一律 `textContent` / `escapeHtml`；`href` 允许 http(s) 或同目录 `filename.html`（可带 `?`/`#`）
- 设计方案见 `documents/graph-template-design-v1.0-20261224.md`

## 加载体验（首屏骨架 / 体积门禁）

> 规范真源：`~/CodeSpace/hermes-manager/skills-governance/first-paint-and-loading-spec.md`（v1；2026-12-22 落地时该文件尚未产出，本节按转交件 AC 先行登记，规范落地后对齐）。落地批次：B1–B5（2026-12-22）。

- **铁律不变**：CSS 内联进 `<style>`、JS 内联进尾部 `<script>`，产物仍自包含单文件；**不得**为「首屏更快」把 CSS/JS 拆外链，head 内不得新增同步 `<script src>`（A/B 型 = 尾部内联脚本首帧执行，故只做「静态壳 + 骨架」）。
- **首帧非空**：JS 填充的容器必须**静态写出骨架**并挂 `aria-busy="true"`；首帧渲染由 JS **整体替换** `innerHTML` 并翻 `aria-busy="false"`（同一帧内，无中间态）。
- **只列空容器**：`table` 的 `<tbody id="tbody">`（3 行 `<tr class="skel-row">`，`#statTotal` 初值 `…` 而非 `0`）、`knowledge` 的 `#kwSectionsContainer`（`.kw-skel is-loading` + `加载中…`）与 `#kwTabBar`（`.skel-pill`）。
- **骨架类单源在 Layer 1**：`templates/style-guide.css` 提供 `.skel`（占位条）/ `.skel-w-25|40|60|80`（宽度）/ `.skel-stack`（条间距）/ `.skel-pill`（页签位）/ `.skel-text`（加载文案）/ `.is-loading`（容器加载态），四模板复用；`prefers-reduced-motion` 下关动画。
- **体积门禁**：`tests/test_page_weight.py` 钉模板 5 件 + 抽样产物 3 件的 **gzip 预算**（阈值 = 落地实测 ×1.3）与「产物是否带骨架」（改模板忘重渲即红）。超预算先答「这 30% 被谁吃掉了」，再决定提预算或瘦身。
- **断言口径**：骨架/加载态一律用 **class token**（正则词边界）断言，不写精确串 —— 加动画类、改宽度类不应让用例失配。

**符合级别登记（L0–L3）**

- L0：裸静态壳，首帧空容器（无占位、无提示）
- L1：静态壳 + 尾部内联脚本（先壳后内容），无骨架
- L2：L1 + 首屏骨架（`.skel` + `aria-busy` + 加载文案），首帧非空
- L3：L2 + 体积门禁 + 产物同款守卫（真机/静态可复核）

| 模板 / 文件 | 级别 | 现状 | 守卫 |
|:---|:---:|:---|:---|
| `templates/layout-table.html` | **L3** | tbody 3 行静态骨架 + `aria-busy` + `#statTotal` 初值「…」，`render()` 首帧替换 | `test_page_weight` 03/05/06 |
| `templates/layout-knowledge.html` | **L3** | 侧栏骨架 + 「加载中…」、页签 `.skel-pill`，`renderSidebar()`/`renderTabs()` 首帧替换并清类 | `test_page_weight` 04/05/06 |
| `templates/layout-doc.html` | L1 | 正文由 CLI 直写 HTML（无 JS 填充 ⇒ 首帧即有内容，无需骨架） | `test_page_weight` 06 |
| `templates/layout-graph.html` | L1 | 同 doc：CLI 直写 IR + JS 首帧渲染（无骨架需求） | `test_page_weight` 01/02/06 |
| `templates/layout-slide.html` | L1 | 同上（CLI 直写） | `test_page_weight` 06 |
| `templates/style-guide.css` | — | 提供 `.skel` / `.is-loading` 骨架类（四模板共用） | `test_page_weight` 01/06 |

## 影响面矩阵（改模板能力必查）

> **单源权威**：本节是全仓唯一的「改了模板要连带改哪里」清单；`demos/*-guide.md` 只放本模板的 8 行摘要并指回本节。
> 触发条件：新增/改名模板键、改交互行为（快捷键、根页、搜索、状态恢复）、改公共 CSS 变量或结构、升版本号。
> 按模板维度的成套现状（五型 × 8 面 + 缺口登记）见下节「模板成套面现状」。

| 面 | 落点（本仓路径） | 判据命令 |
|:---|:---|:---|
| **指令面** | `html-gen.py` 的 `TEMPLATE_CONTRACT['<theme>']`（键名/默认值）+ `html-gen help <theme>` 渲染 | `python3 html-gen.py help <theme>`；`pytest tests/test_help_contract.py -q` |
| **Skills 面** | `skills/html-gen-<theme>/SKILL.md`（模板专篇）+ `skills/html-gen/SKILL.md`（总入口 C/B/A/D 段与变更记录） | `python3 html-gen.py prompt html-gen-<theme> \| grep -c '<新能力关键词>'` |
| **文档面** | `demos/<theme>-guide.md`（→ 同名 `.html`）+ `documents/templates.md`（本文件）+ `features.md` | `grep -c '<新能力关键词>' demos/<theme>-guide.md`；四份 guide 标题话术 `<名称>（模板X）` |
| **案例面** | `demos/<theme>-demo.html` + `data/_*data.json`（数据/条目）+ `data/_demos-data.json`（demos-index 卡片话术） | `python3 html-gen.py demo --rebuild`；卡片话术计数（`🗂/📄/📚`） |
| **测试面** | `tests/test_help_contract.py`（键名⇄契约）、`tests/test_templates.py`（静态守卫）、`tests/test_<theme>*.py`（Selenium） | `pytest tests/test_help_contract.py tests/test_templates.py tests/test_<theme>*.py -q` |
| **基线/门禁面** | `scripts/baseline.py`（`TABLE_PRODUCTS` / `DOC_PRODUCTS` / `SLIDE_PRODUCTS` / `KB_PRODUCTS`）+ `data/_render-baseline.json` + `documents/docs-index.md` | `python3 scripts/baseline.py --update` → `--check`（50/50）→ `--verify`；`hm-docs-index.py --root . --check` |
| **打包面** | `src/html_gen/{html-gen.py, templates/layout-<theme>.html, templates/style-guide.css, skills/*}`（pip 包源） | `python3 scripts/build-package.py`；`tests/test_baseline_gate.py` 的打包源 sha 守卫 |
| **跨仓/发布面** | script-miner `skills/html-templates/layout-<theme>.html`（+ `efficiency/tests/test_html_templates_vendor.py`、`projects-manager.py:VENDORED_FILES`）；hermes-manager 对应页；版本三件 `__version__` / `README.md` / `README.zh.md` / `AGENTS.md` 计数 | 各仓自家 `--check`；`grep -c "e.key !== 'f'"` 等旧标记归零 |

**标准流程（按依赖顺序，1→8）**

1. `TEMPLATE_CONTRACT` 与 `html-gen help <theme>`（先定键名/默认值）
2. `layout-<theme>.html` 行为与样式
3. `skills/html-gen-<theme>/SKILL.md` + `skills/html-gen/SKILL.md`
4. `demos/<theme>-guide.md` + 本文件 + `features.md`
5. `data/_*data.json` + `_demos-data.json` 话术 + 重渲 `<theme>-demo`
6. 测试三面：契约 / 静态守卫 / Selenium
7. 产物重渲 → `baseline --update` → `--check` 49/49 → `--verify` → `docs-index` 重生成
8. `build-package.py`（打包源）→ 跨仓 vendored/页面 → 版本三件与测试计数

> 反例（CL047，2026-11-23）：模板改完只走了 1/2/6/7，**漏了 3、5、8**（`skills/*` 未更新、`prompts/index.html` 仍 v3.4、`src/html_gen` 打包源仍 v3.5），靠事后全量扫描才发现。本节即为堵这个洞而设。

## 模板成套面现状（按模板 × 8 面）

> 面维度（改一个模板要连带改哪里）见上节「影响面矩阵」—— 那里是单源；本节是**模板维度台账**：逐模板标成套面是否已立，缺口进 `cache/draft` 台账。新增模板（如 E 型 graph）先填本表一行，再按影响面矩阵 1→8 步落地。

| 模板 | 指令契约 | 数据规范 | 文档面 | 技能面 | 案例面 | 测试面 | 基线/门禁面 | 打包/发布面 |
|:--|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| A 型 table | ✅ help table | ✅ data-formats §table | ✅ table-guide + table-template-handbook | ✅ skills/html-gen-table | ✅ table-features-demo + countries/provinces | ✅ test_table*.py / test_countries_table 等 | ✅ TABLE_PRODUCTS + 预算行 | ✅ |
| B 型 doc | ✅ help doc | ✅ data-formats §doc/slide | ✅ doc-guide + doc-slide-template-handbook | ✅ skills/html-gen-doc | ✅ doc-features-demo | ✅ test_doc_*.py / test_md_*.py | ✅ DOC_PRODUCTS | ✅ |
| C 型 knowledge | ✅ help knowledge | ✅ data-formats §knowledge | ✅ knowledge-guide + knowledge-template-handbook-v1.0-20261224 | ✅ skills/html-gen-knowledge | ✅ knowledge-demo + drama/chaitin/cloudwise | ✅ test_knowledge_*.py / test_drama_knowledge | ✅ KB_PRODUCTS | ✅ |
| D 型 slide | ✅ help slide | ✅ data-formats §doc/slide | ✅ slide-guide + doc-slide-template-handbook | ✅ skills/html-gen-slide | ✅ slide-features-demo（← slide-features-demo.md） | ✅ test_slide_h3_toggle / test_templates::TestSlide | ✅ SLIDE_PRODUCTS | ✅ |
| E 型 graph | ✅ help graph | ✅ data-formats §graph | ✅ graph-guide + graph-template-design-v1.0 | ✅ skills/html-gen-graph | ✅ graph-demo + graph-detail + graph-split-demo + graph-shortcut（classic 无分栏+点击详情，Prompt 案例） | ✅ test_graph_schema / _interact / _live | ✅ GRAPH_PRODUCTS + 预算行 | ✅ |

**缺口登记（2026-12-24，CL079 后已清零）**：

- D 型 slide：`demos/slide-features-demo.md` 已补源并进 `SLIDE_PRODUCTS`（原 1,458 行手写页 → 生成式，md 33 个 h2/h3 与旧页逐一对应）；SKIP 条已删。
- D 型 slide / B 型 doc：`documents/data-formats.md` 新增 `§doc / slide 输入`。
- C 型 knowledge：主题手册 2026-12-24 已补齐（`knowledge-template-handbook-v1.0-20261224.md`）。

## Markdown → HTML 转换规则

`md_to_html()` 在 `html-gen.py` 中实现，零依赖纯 Python：
- h1–h6 标题（自动加 id 锚点，h4-h6 不入 TOC）
- `**加粗**`、`*斜体*`、`==高亮==`（→ `<mark class="hl">`）、`` `代码` ``、`[链接](url)`
- 围栏代码块（支持变长 fence 嵌套）
- 表格（Markdown pipe table）；单元内写 `\|` 表字面竖线，反引号内 `|` 不作分隔，残行补齐 / 多列截断到表头宽度（CL073）
- 无序/有序列表（连续自动合并为 `<ul>`）
- Callout：`> **Note/Warning/Tip/Danger/注意/警告/提示/危险**：内容`
- 分隔线 `---`、引用 `> 文字`；连续 `>` 行（含裸 `>`）聚成一个 `<blockquote>`，每行一个 `.bq-line`；裸 `>` 只作分段、不产出文本（CL069，旧版会输出 `<p>&gt;</p>`）
- 软换行拼接（CL074）：段落 = 连续非块级起始行并成一段；`- x` / `1. x` 之后 ≥2 空格缩进续行并入同一 `<li>`；引用块内上一行末无句末句读标点时才并入上一 `.bq-line`（有标点仍独立成行）。拼接口径：两侧皆 CJK 字符不插空格，其余补一个空格
- 不解析图片（安全限制）
