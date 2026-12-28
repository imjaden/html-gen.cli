#!/usr/bin/env python3
"""组装 graph-demo.html：外壳 100% 复用 reports/shortcut/index.html，拓扑层换成 html-gen graph 模板。

- 外壳：reports/shortcut/index.html（页头 / 图例 / 缩放条 / 分栏 / 折叠 / localStorage /
        iframe 预览 / 看门狗 / 错误卡 / toast / 移动端）原样保留。
- 拓扑：内嵌 graph-demo.json（graph 模板 IR，20 节点 / 16 连线），
        从 html-gen.cli 的 layout-graph.html 抽取拓扑引擎函数（buildModel /
        placeMissing / chainOf / renderEdges / renderNodes / renderBoundaries /
        openNodeTarget）与拓扑 CSS；选中桥接回本页预览面板。

用法:
    python3 build_graph_demo.py
"""

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
SHELL = HERE.parent / 'shortcut' / 'index.html'
TEMPLATE = Path.home() / 'CodeSpace/html-gen.cli/src/html_gen/templates/layout-graph.html'
IR_JSON = HERE / 'graph-demo.json'
OUT = HERE / 'graph-demo.html'


def extract_js_function(src: str, name: str) -> str:
    """从模板脚本中按函数名抽取完整函数体（处理字符串与注释中的大括号）。"""
    m = re.search(r'function\s+' + re.escape(name) + r'\s*\([^)]*\)\s*\{', src)
    if not m:
        raise SystemExit(f'模板中找不到函数: {name}')
    start = m.start()
    i = src.index('{', m.start())
    depth, j, n = 0, i, len(src)
    while j < n:
        ch = src[j]
        if ch in '\'"`':
            quote = ch
            j += 1
            while j < n and src[j] != quote:
                j += 2 if src[j] == '\\' else 1
        elif src.startswith('//', j):
            j = src.find('\n', j)
        elif src.startswith('/*', j):
            j = src.find('*/', j) + 1
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return src[start:j + 1]
        j += 1
    raise SystemExit(f'函数大括号未闭合: {name}')


def extract_template_parts(tpl: str):
    css_start = tpl.index('.g-edge {')
    css_end_marker = '.g-node.ch-modified { box-shadow: 0 0 0 1px #fbbf24; }'
    css_end = tpl.index(css_end_marker) + len(css_end_marker)
    css = tpl[css_start:css_end]

    m = re.search(r'var TYPE_META = \{[\s\S]*?TYPE_COLOR\[k\] = TYPE_META\[k\]\[1\];\s*\}\);', tpl)
    if not m:
        raise SystemExit('模板中找不到 TYPE_META / TYPE_COLOR')
    type_block = m.group(0)

    names = ['esc', 'layoutCfg', 'nodeW', 'nodeH', 'gapX', 'gapY',
             'buildModel', 'placeMissing', 'chainOf', 'renderEdges', 'renderBoundaries',
             'renderNodes', 'openNodeTarget']
    funcs = '\n'.join(extract_js_function(tpl, n) for n in names)
    # escapeXml 含正则字面量（/"/g），括号扫描器不便处理，直接内联同款实现
    funcs += '''
  function escapeXml(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }'''
    return css, type_block, funcs


HEADER_COMMENT = '''<!--
  ============================================================
  Shortcut 视图导航 · html-gen graph 模板拓扑版 · 20261225
  ------------------------------------------------------------
  外壳层：与 reports/shortcut/index.html 完全一致（页头 / 图例 /
          缩放条 / 分栏拖拽 / 折叠 / localStorage / iframe 预览 /
          加载看门狗与错误兜底 / toast / 移动端），本页不做改动。
  拓扑层：数据与渲染改用 html-gen graph 模板（E 型拓扑图）：
          - 数据：#graph-ir（graph 模板 IR，20 节点 / 16 连线，
                  经 html-gen graph --strict 校验）；
          - 渲染：layout-graph.html 的 buildModel / renderEdges /
                  renderNodes / chainOf 等引擎片段；
          - 选中节点经 selectNode() 桥接回本页预览面板。
  ------------------------------------------------------------
  目录：render/ 预览产出；templates/ 模板；img/ 体型图资源。
  ============================================================
-->'''

# graph 模板拓扑 CSS（从 layout-graph.html 抽取）+ 变量映射（style-guide 深色值）
CSS_VARS = '''
  /* ===== html-gen graph 模板拓扑（layout-graph.html 片段） ===== */
  :root {
    --surface-950: #0a0a14; --surface-900: #11111b; --surface-850: #181825;
    --border-strong: #2a2a3e; --border-soft: #1a1a2e;
    --text-primary: #f0f0f0; --text-body: #e0e0e0; --text-secondary: #9ca3af; --text-muted: #6b7280;
    --radius-md: 6px; --radius-lg: 8px;
    --accent-400: #facc15; --cobalt-400: #818cf8; --cobalt-500: #6366f1;
  }
'''


def main():
    shell = SHELL.read_text(encoding='utf-8')
    tpl = TEMPLATE.read_text(encoding='utf-8')
    ir = json.loads(IR_JSON.read_text(encoding='utf-8'))
    css, type_block, funcs = extract_template_parts(tpl)

    # 1) 头部注释
    shell, n = re.subn(
        r'<!--\n  =+\n  Shortcut 视图导航 · Archify IR 驱动重实现[\s\S]*?=+\n-->',
        HEADER_COMMENT, shell, count=1)
    assert n == 1, 'header comment not replaced'

    # 2) 内嵌 IR：archify-ir → graph-ir
    ir_json = json.dumps(ir, ensure_ascii=False, indent=2)
    shell, n = re.subn(
        r'<script type="application/json" id="archify-ir">[\s\S]*?</script>',
        '<script type="application/json" id="graph-ir">' + ir_json + '</script>',
        shell, count=1)
    assert n == 1, 'ir block not replaced'
    assert '  var IR = JSON.parse(document.getElementById("archify-ir").textContent);' in shell
    shell = shell.replace(
        '  var IR = JSON.parse(document.getElementById("archify-ir").textContent);',
        '  var IR = JSON.parse(document.getElementById("graph-ir").textContent);')

    # 3) 拓扑数据层：Archify IR 映射 → graph 模板引擎
    start = shell.index('  /* Archify component.type → 页面三列语义 */')
    end = shell.index('  var L = CFG.LAYOUT;')
    engine_block = (
        '  /* ===== html-gen graph 模板拓扑引擎（layout-graph.html 片段） ===== */\n'
        + type_block + '\n\n' + funcs + '\n\n'
        + '  var model = null;\n\n'
    )
    shell = shell[:start] + engine_block + shell[end:]

    # 4) 几何 + 选中桥接：替换原 buildEdges / buildNodes / linkSet / select
    start = shell.index('  /* ===== 几何：三列均分，列内垂直居中 ===== */')
    end = shell.index('  /* ===== 预览加载 ===== */')
    bridge = '''  /* ===== 几何：画布尺寸（节点坐标来自 graph IR 的 pos） ===== */
  var cols = {}, maxCol = 0;
  (IR.components || []).forEach(function (c) {
    var k = (c.col == null) ? 0 : c.col;
    cols[k] = (cols[k] || 0) + 1;
    if (k > maxCol) maxCol = k;
  });
  var COL_H = Object.keys(cols).map(function (k) { return cols[k] * PITCH - L.GAP_Y; });
  var MAX_H = Math.max.apply(null, COL_H.concat([0]));

  var CV_W = L.PAD * 2 + (maxCol + 1) * L.NODE_W + maxCol * L.COL_GAP;
  var CV_H = L.HEAD_H + MAX_H + L.PAD;

  var sel = null;
  var SEMANTIC = ["shortcut", "template", "output"];
  function semanticOf(c) { return SEMANTIC[c && c.col != null ? c.col : 0] || "shortcut"; }

  function renderAll() {
    if (!model) return;
    placeMissing();
    renderBoundaries();
    var hot = sel ? chainOf(sel).edges : null;
    renderEdges(hot, !!sel);
    renderNodes();
  }

  function paintPreviewBar(c) {
    var sem = semanticOf(c);
    pvChip.className = "chip c-" + sem;
    pvChip.textContent = CFG.TYPE_TAG[sem];
    pvTitle.textContent = c.label || c.id;
    pvPath.textContent = c.file ? CFG.BASE + c.file : (c.sublabel || "Shortcut 实例，暂无匹配的 HTML 产出");
    $("btnOpen").disabled = !c.file;
    $("btnReload").disabled = !c.file;
  }

  /* 选中：沿用 graph 模板 selectNode 语义（再次点击取消选中 + chainOf 整链高亮），预览走本页外壳 */
  function selectNode(id) {
    if (!model || !model.byId[id]) return;
    sel = (sel === id) ? null : id;
    state.sel = sel;
    renderAll();
    if (sel) {
      var c = model.byId[sel];
      paintPreviewBar(c);
      if (c.file) loadPreview(c);
      else showEmpty(semanticOf(c) === "shortcut" ? "该 Shortcut 实例暂无匹配的 HTML 产出。" : "该节点暂无匹配的 HTML 产出。");
    } else {
      $("btnOpen").disabled = true;
      $("btnReload").disabled = true;
      pvChip.className = "chip";
      pvChip.textContent = "—";
      pvTitle.textContent = "未选择预览对象";
      pvPath.textContent = "点击左侧模板 / 产出节点加载 html";
      showEmpty("从左侧拓扑点击 Shortcut 实例 / HTML 模板 / 产出节点，右侧加载对应 HTML。");
    }
    saveState();
  }

'''
    shell = shell[:start] + bridge + shell[end:]

    # 5) 错误卡标题兼容 graph IR（label 而非 name）
    old = '    errTitle.textContent = "未能加载 " + n.name;'
    assert old in shell
    shell = shell.replace(old, '    errTitle.textContent = "未能加载 " + (n.label || n.name || "");')

    # 6) current() 改为直接读 graph model
    old_current = '''  function current() {
    var n = state.sel ? NODE_MAP[state.sel] : null;
    return n ? (matchOut(n) || n) : null;
  }'''
    assert old_current in shell
    shell = shell.replace(old_current, '''  function current() {
    return (state.sel && model && model.byId[state.sel]) ? model.byId[state.sel] : null;
  }''')

    # 7) init() 改为 graph 模板引擎初始化
    start = shell.index('  /* ===== 初始化 ===== */')
    end = shell.index('  var rsTimer = 0;')
    init_block = '''  /* ===== 初始化 ===== */
  function init() {
    $("verTag").textContent = CFG.VERSION + " · " + CFG.BUILD;

    loadState();
    if (isMobile && typeof state.collapsed !== "boolean") state.collapsed = CFG.COLLAPSE_MOBILE;

    model = buildModel(IR);
    placeMissing();
    canvas.style.width = CV_W + "px";
    canvas.style.height = CV_H + "px";
    svg.setAttribute("width", CV_W);
    svg.setAttribute("height", CV_H);
    svg.setAttribute("viewBox", "0 0 " + CV_W + " " + CV_H);

    sel = (state.sel && model.byId[state.sel]) ? state.sel : null;
    renderAll();

    applyCollapse();
    applySplit();
    applyHdr();
    applyZoomLock();

    if (state.view) {
      view = state.view;
      userView = true;
      applyView();
    } else {
      fitView();
    }

    if (sel) {
      var c = model.byId[sel];
      paintPreviewBar(c);
      if (isMobile) {
        showEmpty("点击拓扑节点加载对应 HTML 预览。");
      } else if (c.file) {
        loadPreview(c);
      } else {
        showEmpty(semanticOf(c) === "shortcut" ? "该 Shortcut 实例暂无匹配的 HTML 产出。" : "");
      }
    } else {
      showEmpty("从左侧拓扑点击 Shortcut 实例 / HTML 模板 / 产出节点，右侧加载对应 HTML。");
    }
  }

'''
    shell = shell[:start] + init_block + shell[end:]

    # 8) 注入 graph 模板拓扑 CSS
    assert shell.count('</style>') == 1
    shell = shell.replace('</style>', CSS_VARS + '\n' + css + '\n</style>')

    OUT.write_text(shell, encoding='utf-8')
    print(f'已生成 {OUT.name}: {len(shell):,} B')


if __name__ == '__main__':
    main()
