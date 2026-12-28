# html-gen graph 模板复刻 shortcut 实例（v1.4）

主交付：**`graph-demo.html`** —— 整页外壳与 `reports/shortcut/index.html`（shortcut v1.4 的 Archify IR 重实现）**100% 一致**，仅**拓扑层**改用 html-gen graph 模板（graph IR + `layout-graph.html` 引擎）。
访问：`http://127.0.0.1:18766/reports/html-gen-graph/graph-demo.html` 对照 `http://127.0.0.1:18766/reports/shortcut/`。

## 1. 目录内容

| 文件 | 说明 |
|:--|:--|
| `graph-demo.html` | **主交付**（59,425 B）：外壳复用 `reports/shortcut/index.html`，拓扑层换成 html-gen graph 模板 |
| `graph-demo.json` | 主交付页内嵌的 graph 模板 IR（20 节点 / 16 连线，`html-gen graph --strict` 通过） |
| `build_graph_demo.py` | 组装脚本：外壳 + `graph-demo.json` + 从 `layout-graph.html` 抽取的拓扑引擎函数与 CSS |
| `verify_graph_demo.py` | Selenium 对照验证（新页 vs `reports/shortcut/`，12 项 PASS） |
| `graph-demo.e-template.html` / `.json` | 上一轮拷贝的 E 型拓扑图演示页源码与数据（保留） |
| `shortcut.html` / `shortcut.json` / `shortcut.columns.*` | 上一轮纯 graph 模板整页产物（模板自带外壳），保留作对照 |
| `shortcut.source.json` / `build_shortcut.py` | shortcut v1.4 原页 `CFG/NODES/EDGES` 快照与 graph IR 转换脚本 |
| `verify_shortcut.py` | 上一轮 `shortcut.html` vs v1.4 原页的验证 |
| `render/` `templates/` `img/` | 从原页同目录拷贝的预览资源，保证 iframe 相对路径可用 |

## 2. graph-demo.html 的组成

**外壳（100% 复用 `reports/shortcut/index.html`，未改一行样式/逻辑）**

页头（标题 / `v1.4 · 20261217` 版本标签 / 收起标题栏 / 收起图谱 / 重置视图 / Shortcut 首页按钮）、左栏图例 + 缩放条（新页签 / 缩放锁 / − / 百分比 / ＋）+ 看预览、视口拖拽平移 / 滚轮缩放 / 双指缩放 / fit / 缩放锁、分栏拖拽（默认左 46%）、折叠、标题栏收起、右栏预览栏（chip / 标题 / 路径 / 预览页签 / 刷新 / 看拓扑）、居中空态卡片、8s 看门狗 + 错误卡（复制路径 / 重试 / 忽略并显示 / 新页签打开）、toast、`localStorage` 键 `gather-view:v1.3`、移动端整页滚动 + 看预览/看拓扑按钮、嵌入时新页签按钮。

**拓扑层（html-gen graph 模板）**

- 数据：`<script type="application/json" id="graph-ir">` ← `graph-demo.json`
  - 类型映射：shortcut→`messagebus`（#fb923c）、template→`frontend`（#60a5fa）、output→`backend`（#34d399）；语义列由 `col` 0/1/2 还原
  - `pos` 由 `build_shortcut.py` 按原页几何（`PAD=22 / HEAD_H=34 / NODE_W=176 / NODE_H=56 / GAP_Y=27 / COL_GAP=74` + 列内垂直居中）写入 IR
  - shortcut 节点 `file` = `outs` 匹配到的产出；无产出节点（`sc-body-record`）无 `file`
  - 连线 `label` 加载/生成，`variant=dashed` 对应生成
- 引擎：从 `~/CodeSpace/html-gen.cli/src/html_gen/templates/layout-graph.html` 抽取 `TYPE_META / TYPE_COLOR`、`buildModel`、`placeMissing`、`chainOf`、`renderEdges`、`renderBoundaries`、`renderNodes`、`openNodeTarget` 及辅助函数
- 样式：`layout-graph.html` 的 `.g-edge` / `.g-edge-label` / `.g-boundary` / `.g-node` 规则 + style-guide 深色变量映射
- 桥接：`selectNode()`（模板语义）→ `paintPreviewBar()` + 外壳 `loadPreview()` / `showEmpty()`；`current()` 读 graph model；`init()` 用 graph model 渲染并恢复上次选中/视图

## 3. 生成与复跑

```bash
cd ~/CodeSpace/archify-funmap/reports/html-gen-graph

# 1) 生成 graph IR（20 节点 / 16 连线，坐标与列内居中复刻）
python3 build_shortcut.py --out graph-demo.json

# 2) 校验 IR（--strict：未知键报错）
python3 ~/CodeSpace/html-gen.cli/html-gen.py graph -d graph-demo.json -o /tmp/gd-check.html --strict

# 3) 组装 graph-demo.html（外壳 + graph 模板拓扑引擎）
python3 build_graph_demo.py

# 4) 对照验证（新页 vs reports/shortcut/，12 项 PASS）
python3 verify_graph_demo.py
```

## 4. 已对齐（`verify_graph_demo.py` 12 项 PASS，无控制台错误）

| 项目 | 结果 |
|:--|:--|
| 外壳：标题 / 页头 / 版本标签 / 图例 | 与 `reports/shortcut/` 完全一致 |
| 外壳：默认分栏 46% / fit 87% / 缩放锁默认开启 | 一致 |
| 外壳：空态文案、预览栏 chip/标题/路径、iframe 加载 | 一致（`sc-daily-report` → `./render/daily-report.html`） |
| 外壳：看门狗、错误卡、toast、移动端滚动（`scrollHeight 1379`） | 由外壳原样提供 |
| 拓扑：20 节点 / 16 连线 | 与 `reports/shortcut/` 一致 |
| 拓扑：节点坐标 / label / sublabel | 与 `reports/shortcut/` 一致（同一布局公式写入 IR `pos`） |
| 桥接：点击 shortcut 加载匹配产出；chip=SC、标题、路径正确 | 一致 |
| 桥接：无产出节点空态「该 Shortcut 实例暂无匹配的 HTML 产出。」 | 一致 |
| 桥接：点击模板加载 `templates/…`，chip=TPL | 一致 |
| 存储：沿用 `gather-view:v1.3`，刷新后恢复选中与预览 | 一致 |

## 5. 拓扑层与 `reports/shortcut/` 的差异（graph 模板能力边界）

以下均为 **graph 模板原生行为**，页面外壳未做补丁（要 100% 视觉一致需模板侧增加开关）：

| # | 项目 | `reports/shortcut/`（Archify IR 重实现） | `graph-demo.html`（graph 模板拓扑） |
|:--|:--|:--|:--|
| 1 | 列头（名称 + 计数） | 3 个等宽彩色列头 `SHORTCUT 实例 8 / HTML 模板 6 / HTML 产出 6` | 无列头（模板无此渲染；可用 `boundaries` 近似为带框标签，见 `shortcut.columns.html`） |
| 2 | 节点卡样式 | 按类型渐变底 + 左色条 + hover 上浮 + 无角标 | 模板卡片：纯色底 `#11111b` + 左色条 + `↗` 角标；模板蓝 `#60a5fa`（原页 `#93c5fd`） |
| 3 | 节点 tooltip | `title="名称 · sub/file"` | 无 `title` |
| 4 | 边样式 | 按源类型着色箭头、默认 1.1px/22%、多出边扇出、标签默认隐藏仅选中链路显示 | 单色箭头 `#7f8db0`、1.6px、固定接右中/左中（左列多条出边束成一束）、16 个标签常显、非热边不 dim |
| 5 | 选中高亮语义 | 无向 2 跳：`on 1 / near 2 / off 17`，边 `on 2` | 整链（上游 ∪ 下游）：`sel 1 / dim 18`，边 `hot 1`（`sc-daily-report`；`tpl-multi` 两者一致） |
| 6 | 再次点击已选节点 | 保持选中并重载预览 | 取消选中（模板 `selectNode` toggle），预览栏/空态复位 |
| 7 | 键盘快捷键 | 无 | 模板节点 `Enter/Space` 选中可用；全局 `Esc`/`0` 未接入（保持外壳行为） |
| 8 | 节点打开行为 | 仅选中/预览 | 模板额外提供 `↗` 与双击新页签打开 `file` |
| 9 | 详情抽屉 / boundaries | 无 | `layout.detail=false` 关闭；本页未用 `boundaries` |

## 6. 上一轮产物 `shortcut.html`（纯 graph 模板整页）

`shortcut.html` 由 `html-gen graph` 直接生成（模板自带页头 / 预览 / 空态 / 错误卡 / 缩放条等），与 v1.4 原页的差异（保留记录）：

- 外壳：缺版本标签、首页按钮、预览栏 chip/标题、居中空态卡片、toast；图例在页头；默认分栏 54/46 相反；缩放控件在左下；标题栏收起行为不同；`localStorage` 键为 `html-gen:graph:state`
- 移动端：固定视口上下分栏、无触摸手势与「看预览/看拓扑」滚动按钮
- 拓扑：列头、节点渐变卡、边着色/扇出/标签显隐、2 跳高亮、节点 tooltip 等同上表
- 结论：`shortcut.html` 证明了 graph 模板独立成页的能力边界；`graph-demo.html` 则证明**复用原页外壳后，除拓扑渲染外可做到 100% 一致**，剩余差异全部收敛到模板的拓扑渲染/交互语义（§5）。

## 7. 结论

- 页面外壳与交互（页头、图例、缩放、分栏、折叠、预览、错误兜底、toast、存储、移动端）**100% 复用 `reports/shortcut/`**，实测 12 项 PASS。
- 拓扑由 graph 模板 IR + 引擎驱动：数据、坐标、预览桥接完全对齐；差异集中在模板固定视觉与选中语义（列头、节点卡、边样式、整链 vs 2 跳、toggle 取消等 9 项），已在 §5 列明。
- 若要让拓扑层也 100% 对齐，需要模板侧增加可选开关：列头、2 跳高亮、边扇出/分色、标签按选中显隐、节点样式与类型色自定义、节点 tooltip。
