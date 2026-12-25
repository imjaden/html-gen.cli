---
title: html-gen 数据格式（table / knowledge / groups / graph / doc / slide 输入）
topic: html-gen
type: reference
version: 1.0
date: 2026-11-09
author: ops
source: AGENTS.md 外移（HTML-GEN-CL023）
---

# html-gen 数据格式（各模板输入）

> 由 `AGENTS.md` 外移（HTML-GEN-CL023）：细则只在本文件维护，`AGENTS.md` 只留指针，两处不重复同一段文本。

## 数据格式

### table 输入

**简单格式**（JSON 数组，向后兼容）：
```json
[{"列名1": "值1", "列名2": "值2"}, ...]
```

**结构化格式**（v2.0 新增）：
```json
{
  "title": "项目速查表",          // 可选，页面标题（默认 "数据表格"，CLI --title 覆盖）
  "subtitle": "共 N 条记录\n按需换行", // 可选，h1 下方段落描述（CLI --subtitle 覆盖，显式传空串清空）
  "output": "demos/xxx.html",   // 可选，渲染目标（CLI -o 覆盖；均无 → 中断 exit 1）
  "columns": [
    {"key": "name", "label": "项目", "sortable": true, "locale": "zh"},
    {"key": "stars", "label": "Stars", "type": "number"},
    {"key": "actions", "label": "操作", "type": "actions", "actions": [
      {"label": "复制", "icon": "📋", "copyKey": "name"},
      {"label": "打开", "icon": "🔗", "hrefKey": "url"}
    ]}
  ],
  "data": [{"name": "hermes-agent", "stars": 50200, "url": "https://..."}],
  "tabs": [
    {"key": "all", "label": "全部"},
    {"key": "AI框架", "label": "🤖 AI框架", "field": "group"}
  ],
  "options": {"exportCSV": true, "rowSelect": true, "pageSize": 30}
}
```

> **键表不在本文档**：列类型（7）/ 列属性（23）/ Tab 属性（6）/ 选项（18）/ `options.feedback`（5）/
> `actions[]`（7）/ `videos`（6）的完整定义（取值、默认值、语义差异）见 `html-gen help table` 的键规范段
> （单一事实源：`TEMPLATE_CONTRACT['table']`）。以下仅保留渲染要点，键名以 help 为准：

- **Videos 视频列**：行字段为对象数组（地址必填 + 标题/时长/平台可选），每视频渲染 pill `[平台图标] 标题 (时长)`；
  超出条数折叠 "+N" 点击展开全部（不折叠回，re-render 重置）；平台图标映射（归一化 trim().toLowerCase()）：
  douyin/抖音→🎵、bilibili/B站/b站→📺、youtube→▶️、其他→📹；点击 pill 新标签页打开
  （window.open noopener,noreferrer，onclick 转义 JSON.stringify+&quot;）；默认搜索排除 videos 列；
  split 预览 / expand 展开对 videos 数组 Array.isArray 特判逐条渲染 + url 链接（勿 String(v) → [object Object]）
- **转义默认开启**（CL010）：列级关闭转义是唯一豁免口（键名见 help「列属性」段）
- **两种隐藏语义**不可混用：「永不可见」与「默认收起·可开启」—— help「列属性」段并列写明

### knowledge 输入（JSON 数组）

> item / groups 键与数据源三态见 `html-gen help knowledge` 的键规范段。

```json
[{
  "title": "条目名称",      // 必填
  "group": "所属类目",      // 必填，对应顶部 Tab
  "section": "子分类",      // 可选，侧栏分组
  "badge": "标记",          // 可选，如熟练度
  "desc": "<p>HTML内容</p>", // 与 url 二选一
  "url": "detail.html"      // 与 desc 二选一，iframe 加载
}]
```

输出目标：结构化 dict 顶层可带 `"output"`（渲染目标；仅 data 文件识别，groups 文件忽略；CLI `-o` 覆盖；均无 → 中断 exit 1）

### groups 输入（JSON 数组）

> 类目键见 `html-gen help knowledge` 的「groups 类目键」段。

```json
[{"key": "类目key", "label": "显示名", "icon": "🏢"}]
```

### graph 输入（JSON 对象）

> 顶层键 / meta / layout / components / connections / boundaries / live 的键名与默认值见 `html-gen help graph` 的键规范段。

```json
{
  "meta": {"title": "依赖拓扑", "subtitle": "…", "parentHref": "index.html"},
  "layout": {"mode": "auto", "gapX": 74, "gapY": 27, "nodeW": 176, "nodeH": 56, "split": false},
  "components": [
    {"id": "sc", "type": "frontend", "label": "Shortcut 实例", "sublabel": "入口", "tag": "SC",
     "detail": "**markdown**", "href": "detail.html", "col": 0},
    {"id": "out", "type": "database", "label": "身体健康报告", "file": "render/daily-report.html"}
  ],
  "connections": [{"from": "sc", "to": "out", "label": "加载", "variant": "dashed"}],
  "boundaries": [{"label": "Shortcut 层", "wraps": ["sc"]}],
  "live": {"url": "/api/topology", "intervalMs": 60000, "etag": true, "rowKey": "id", "mode": "merge"}
}
```

- 位置优先级：`pos`（`[x, y]` px）> `col`/`row`（整数）> 自动 **Kahn 分层**（入度 0 = 第 0 列）；环上节点须显式 `col`
- 校验（exit 2）：`from`/`to` 或 `boundaries.wraps` 指向不存在的 id、缺 `id`/`type`/`label`、id 重复、回环、`pos` 非两数字；未知键 → stderr 告警（`--strict` 转 exit 2）
- `layout` 交互开关：`split`（缺省 `false`；`true` 才显示右栏 iframe 预览 `file`，`false` 时点击节点只走详情浮层）/ `detail`（点击节点是否弹详情浮层，缺省 `true`；无 `detail`/`explanation` 正文也显示标题/副标题/链接；`false` 只选中/高亮/预览）/ `zoomLock`（默认锁滚轮缩放，缺省 `false`）/ `edgePorts`（`center`/`fan`）/ `edgeStyle`（`mono`/`sourceType`）/ `edgeLabels`（`always`/`selected`/`none`）/ `edgeDim`（true 时选中后非热边淡出）/ `highlight`（`chain`/`hop2`）/ `toggleSelect`（默认 `true`；`false` 再点已选节点保持选中：split 时重载预览、无分栏时重开详情浮层）/ `nodeVariant`（`flat`/`soft` 渐变卡）/ `nodeTooltip`（true 节点 title=`label · sublabel/file`）/ `openBadge`（false 隐藏 ↗ 并禁用双击/Alt 打开）/ `shell`（`standard` 缺省 / `classic` 旧 shortcut 外壳；`split:false` 时左栏全宽/移动端单栏满屏并隐藏看预览/看拓扑）/ `splitRatio`（0.30–0.72，缺省 standard 0.54 / classic 0.46，仅 `split:true` 生效）
- `meta.columns` 列头 `[{label,count}]`；`meta.stateKey` 覆盖状态 localStorage 键（缺省按页面路径隔离 `html-gen:graph:state:<pathname>`）；`meta.colors` 类型色覆盖 `{type: 颜色}`；`components[].color` 节点级颜色覆盖；`meta.versionTag` 版本徽标；`meta.home` 首页按钮 `{href,label,title}`；`meta.chips` 预览芯片 `{type: tag}`；`meta.empty` 空态卡 `{icon,title,body,noFile}`
- `live`（可选）：`url` 缺省 = 纯静态页（不注入刷新引擎）；`mode` = `merge`（按 `rowKey` 对账）| `replace`
- 输出目标三态：CLI `-o` > JSON 顶层 `output` > 中断 exit 1


### doc / slide 输入（Markdown 文本）

> 参数与行为见 `html-gen help doc` / `html-gen help slide`；Markdown → HTML 转换规则见 `documents/templates.md` §Markdown → HTML 转换规则。

- 输入是 `.md` 文件（`-i`），无 JSON 结构；顶部 YAML frontmatter 自动剥离（`title` 参与标题优先级）
- 标题优先级：`--title` > frontmatter `title` > 正文首个 `# h1` > 文件名
- **B 型 doc**：`##` 进侧栏 TOC、`###` 为子节（`####` 降级段落）；支持标题、段落/行内格式、围栏代码块、表格（`\|` 转义）、列表、引用块（callout）、`---` 分隔线
- **D 型 slide**：`# h1` = 封面页，每个 `## h2` = 一页（`###` 为页内小节，默认折叠）；`← →` / Space 翻页，`F` 全屏；无 URL 状态（阅读位置只由 localStorage 记忆）
- 输出目标：`-o`（缺省与输入同名的 `.html`）；`--github-url` / `--home-url` / `--favicon` 显式空串禁用
