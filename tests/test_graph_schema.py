"""CL075/CL078: graph 模板 — IR 校验 / 构建期分层布局 / CLI 错误路径 / live 条件注入."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
GEN = PROJECT / 'html-gen.py'


def _load():
    spec = spec_from_file_location('html_gen_graph_schema', GEN)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HG = _load()


def _run(payload, extra=(), drop_output=False):
    """跑 html-gen graph，返回 (CompletedProcess, html 文本, 输出标题)。"""
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / 'ir.json'
        src.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        out = Path(td) / 'out.html'
        argv = [sys.executable, str(GEN), 'graph', '-d', str(src)]
        if not drop_output:
            argv += ['-o', str(out)]
        r = subprocess.run(argv + list(extra), capture_output=True, text=True, timeout=60)
        html = out.read_text(encoding='utf-8') if out.is_file() else ''
        return r, html


def _ir_of(html):
    m = re.search(r'<script type="application/json" id="graph-ir">(.*?)</script>', html, re.S)
    assert m, '产物缺 graph-ir JSON 块'
    return json.loads(m.group(1))


def _node(ir, nid):
    return next(c for c in ir['components'] if c['id'] == nid)


def _min():
    return {
        'components': [
            {'id': 'a', 'type': 'frontend', 'label': 'A'},
            {'id': 'b', 'type': 'backend', 'label': 'B'},
        ],
        'connections': [{'from': 'a', 'to': 'b'}],
    }


class TestGraphSchema(unittest.TestCase):

    # ── 基本出口 ────────────────────────────────────────────────
    def test_01_minimal_renders_with_ir_and_stamp(self):
        r, html = _run(_min())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('id="graph-ir"', html)
        self.assertIn('<meta name="generator" content="html-gen v', html)
        self.assertRegex(html, r'html-gen v\d+\.\d+\+tpl[0-9a-f]{8}')
        ir = _ir_of(html)
        self.assertEqual(len(ir['components']), 2)
        self.assertEqual(ir['components'][0]['col'], 0)
        self.assertEqual(ir['components'][1]['col'], 1)

    def test_02_auto_layer_kahn(self):
        # a→b→c 链 + a→d 分支: 层 0/1/2
        payload = {
            'components': [{'id': 'a', 'type': 'frontend', 'label': 'A'},
                           {'id': 'b', 'type': 'backend', 'label': 'B'},
                           {'id': 'd', 'type': 'backend', 'label': 'D'},
                           {'id': 'c', 'type': 'database', 'label': 'C'}],
            'connections': [{'from': 'a', 'to': 'b'}, {'from': 'b', 'to': 'c'}, {'from': 'a', 'to': 'd'}],
        }
        r, html = _run(payload)
        self.assertEqual(r.returncode, 0, r.stderr)
        ir = _ir_of(html)
        cols = {c['id']: c['col'] for c in ir['components']}
        self.assertEqual(cols, {'a': 0, 'b': 1, 'd': 1, 'c': 2})
        # 同列节点 y 递增（不重叠）
        ys = sorted(_node(ir, n)['pos'][1] for n in ('b', 'd'))
        self.assertLess(ys[0], ys[1])

    def test_03_explicit_col_and_pos_respected(self):
        payload = {
            'components': [
                {'id': 'a', 'type': 'frontend', 'label': 'A', 'col': 2},
                {'id': 'b', 'type': 'backend', 'label': 'B', 'pos': [300, 40]},
            ],
            'connections': [{'from': 'a', 'to': 'b'}],
        }
        r, html = _run(payload)
        self.assertEqual(r.returncode, 0, r.stderr)
        ir = _ir_of(html)
        self.assertEqual(_node(ir, 'a')['col'], 2)
        self.assertEqual(_node(ir, 'b')['pos'], [300, 40])

    def test_04_layout_is_deterministic(self):
        payload = _min()
        _, h1 = _run(payload)
        _, h2 = _run(payload)
        self.assertEqual(h1, h2, '同一输入两次产物必须逐字节一致')

    # ── 校验错误 (exit 2) ──────────────────────────────────────
    def test_05_cycle_without_col_errors(self):
        payload = {'components': [{'id': 'a', 'type': 'frontend', 'label': 'A'},
                                  {'id': 'b', 'type': 'backend', 'label': 'B'}],
                   'connections': [{'from': 'a', 'to': 'b'}, {'from': 'b', 'to': 'a'}]}
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 2)
        self.assertIn('回环', r.stderr)

    def test_06_cycle_with_explicit_col_allowed(self):
        payload = {'components': [{'id': 'a', 'type': 'frontend', 'label': 'A', 'col': 0},
                                  {'id': 'b', 'type': 'backend', 'label': 'B', 'col': 1}],
                   'connections': [{'from': 'a', 'to': 'b'}, {'from': 'b', 'to': 'a'}]}
        r, html = _run(payload)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('graph-ir', html)

    def test_07_bad_connection_ref_errors(self):
        payload = _min()
        payload['connections'].append({'from': 'a', 'to': 'ghost'})
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 2)
        self.assertIn('ghost', r.stderr)
        self.assertIn('不存在的节点', r.stderr)

    def test_08_boundary_bad_wraps_errors(self):
        payload = _min()
        payload['boundaries'] = [{'label': 'L', 'wraps': ['a', 'nope']}]
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 2)
        self.assertIn('nope', r.stderr)

    def test_09_duplicate_id_and_missing_label_error(self):
        payload = {'components': [{'id': 'a', 'type': 'frontend', 'label': 'A'},
                                  {'id': 'a', 'type': 'backend', 'label': 'A2'},
                                  {'id': 'c', 'type': 'database'}]}
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 2)
        self.assertIn('id 重复', r.stderr)
        self.assertIn('缺必填 label', r.stderr)

    def test_10_bad_pos_errors(self):
        payload = {'components': [{'id': 'a', 'type': 'frontend', 'label': 'A', 'pos': [1, 'x']}]}
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 2)
        self.assertIn('pos', r.stderr)

    def test_11_components_missing_errors(self):
        r, _ = _run({'connections': []})
        self.assertEqual(r.returncode, 2)
        self.assertIn('components', r.stderr)

    # ── 告警 / --strict ────────────────────────────────────────
    def test_12_unknown_key_warns_and_strict_fails(self):
        payload = _min()
        payload['components'][0]['bogusKey'] = 1
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('bogusKey', r.stderr)
        self.assertIn('未知键', r.stderr)
        r2, _ = _run(payload, ['--strict'])
        self.assertEqual(r2.returncode, 2)
        self.assertIn('--strict', r2.stderr)

    def test_13_unknown_type_warns(self):
        payload = _min()
        payload['components'][0]['type'] = 'weird'
        r, html = _run(payload)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('未知类型', r.stderr)
        self.assertIn('graph-ir', html)

    # ── detail 渲染 / 输出目标 ─────────────────────────────────
    def test_14_detail_markdown_rendered_at_build(self):
        payload = _min()
        payload['components'][0]['detail'] = '**要点** 与 `code` 与 <b>x</b>'
        r, html = _run(payload)
        self.assertEqual(r.returncode, 0, r.stderr)
        ir = _ir_of(html)
        dhtml = _node(ir, 'a')['detailHtml']
        self.assertIn('<strong>要点</strong>', dhtml)
        self.assertIn('<code>code</code>', dhtml)
        self.assertIn('&lt;b&gt;x&lt;/b&gt;', dhtml)

    def test_15_output_fallback_and_missing_output(self):
        payload = _min()
        payload['output'] = 'OUT_PATH_PLACEHOLDER'
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / 'ir.json'
            out = Path(td) / 'x.html'
            payload['output'] = str(out)
            src.write_text(json.dumps(payload), encoding='utf-8')
            r = subprocess.run([sys.executable, str(GEN), 'graph', '-d', str(src)],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(out.is_file())
        r3, _ = _run(_min(), drop_output=True)
        self.assertEqual(r3.returncode, 1)
        self.assertIn('未指定输出文件', r3.stderr)

    # ── live 条件注入 ──────────────────────────────────────────
    def test_16_static_page_has_no_live_engine(self):
        _, html = _run(_min())
        self.assertNotIn('If-None-Match', html, '静态页不得内联 live 引擎')
        self.assertNotIn('__graphRuntime.applyIr', html.replace(' ', ''))

    def test_17_live_url_injects_engine_and_interval(self):
        r, html = _run(_min(), ['--data-url', '/api/topo', '--interval', '60'])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('If-None-Match', html)
        ir = _ir_of(html)
        self.assertEqual(ir['live']['url'], '/api/topo')
        self.assertEqual(ir['live']['intervalMs'], 60000)

    def test_18_live_block_in_json_alone_injects_engine(self):
        payload = _min()
        payload['live'] = {'url': '/api/x', 'mode': 'merge'}
        r, html = _run(payload)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('If-None-Match', html)

    def test_19_live_missing_url_errors(self):
        payload = _min()
        payload['live'] = {'intervalMs': 1000}
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 2)
        self.assertIn('live.url', r.stderr)



    # ── CL081: layout.detail / layout.zoomLock ─────────────────
    def test_20_layout_detail_and_zoomlock_accepted(self):
        payload = _min()
        payload['layout'] = {'detail': False, 'zoomLock': True}
        r, html = _run(payload, ['--strict'])
        self.assertEqual(r.returncode, 0, r.stderr)
        ir = json.loads(html.split('id="graph-ir">', 1)[1].split('</script>', 1)[0])
        self.assertIs(ir['layout']['detail'], False)
        self.assertIs(ir['layout']['zoomLock'], True)

    def test_21_layout_bool_keys_warn_when_not_bool(self):
        payload = _min()
        payload['layout'] = {'detail': 'no', 'zoomLock': 1}
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 0)
        self.assertIn('layout.detail 应为布尔值', r.stderr)
        self.assertIn('layout.zoomLock 应为布尔值', r.stderr)

    # ── 渲染旋钮 (A1/A2/A3/A5/A6) 校验 ────────────────────────
    def test_22_render_knobs_accepted_strict(self):
        payload = _min()
        payload['meta'] = {
            'columns': [{'label': '源', 'count': 1}, {'label': '目标', 'count': False}],
            'stateKey': 'my-graph-state',
        }
        payload['layout'] = {
            'edgePorts': 'fan', 'edgeStyle': 'sourceType', 'edgeLabels': 'selected',
            'edgeDim': True, 'highlight': 'hop2', 'toggleSelect': False,
        }
        r, html = _run(payload, ['--strict'])
        self.assertEqual(r.returncode, 0, r.stderr)
        ir = _ir_of(html)
        self.assertEqual(ir['meta']['columns'][0]['label'], '源')
        self.assertEqual(ir['meta']['stateKey'], 'my-graph-state')
        self.assertIs(ir['layout']['edgeDim'], True)
        self.assertIs(ir['layout']['toggleSelect'], False)
        self.assertNotIn('未知键', r.stderr)

    def test_23_render_knobs_enum_and_bool_warn(self):
        payload = _min()
        payload['layout'] = {
            'edgePorts': 'spread', 'edgeStyle': 'rainbow', 'edgeLabels': 'hover',
            'highlight': 'drop', 'edgeDim': 'yes', 'toggleSelect': 1,
        }
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 0)
        for token in ('layout.edgePorts', 'layout.edgeStyle', 'layout.edgeLabels', 'layout.highlight'):
            self.assertIn(token, r.stderr)
        self.assertIn('layout.edgeDim 应为布尔值', r.stderr)
        self.assertIn('layout.toggleSelect 应为布尔值', r.stderr)
        # --strict 下转为错误
        r2, _ = _run(payload, ['--strict'])
        self.assertEqual(r2.returncode, 2)

    def test_24_meta_columns_validation(self):
        payload = _min()
        payload['meta'] = {'columns': [{'label': ''}], 'stateKey': ''}
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 2)
        self.assertIn('meta.columns[0] 缺 label', r.stderr)
        self.assertIn('meta.stateKey 应为非空字符串', r.stderr)
        payload['meta'] = {'columns': 'bad'}
        r2, _ = _run(payload)
        self.assertEqual(r2.returncode, 2)
        self.assertIn('meta.columns 必须是数组', r2.stderr)
        payload['meta'] = {'columns': [{'label': 'X', 'count': '3', 'bogus': 1}]}
        r3, _ = _run(payload)
        self.assertEqual(r3.returncode, 0, r3.stderr)
        self.assertIn('count 应为数字或布尔值', r3.stderr)
        self.assertIn('bogus', r3.stderr)

    def test_25_a4_node_presentation_knobs_accepted_strict(self):
        payload = _min()
        payload['meta'] = {'colors': {'frontend': '#93c5fd', 'backend': '#00e676'}}
        payload['layout'] = {'nodeVariant': 'soft', 'nodeTooltip': True, 'openBadge': False}
        payload['components'][0]['color'] = '#112233'
        r, html = _run(payload, ['--strict'])
        self.assertEqual(r.returncode, 0, r.stderr)
        ir = _ir_of(html)
        self.assertEqual(ir['meta']['colors']['frontend'], '#93c5fd')
        self.assertEqual(ir['components'][0]['color'], '#112233')
        self.assertEqual(ir['layout']['nodeVariant'], 'soft')
        self.assertIs(ir['layout']['nodeTooltip'], True)
        self.assertIs(ir['layout']['openBadge'], False)
        self.assertNotIn('未知键', r.stderr)

    def test_26_a4_node_presentation_knobs_warn(self):
        payload = _min()
        payload['meta'] = {'colors': {'frontend': '', 'unknownType': '#fff', 'backend': 1}}
        payload['layout'] = {'nodeVariant': 'glow', 'nodeTooltip': 'yes', 'openBadge': 0}
        payload['components'][0]['color'] = 123
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 0)
        self.assertIn('meta.colors.frontend 应为非空颜色字符串', r.stderr)
        self.assertIn('meta.colors.backend 应为非空颜色字符串', r.stderr)
        self.assertIn('meta.colors.unknownType 未知类型', r.stderr)
        self.assertIn('layout.nodeVariant', r.stderr)
        self.assertIn('layout.nodeTooltip 应为布尔值', r.stderr)
        self.assertIn('layout.openBadge 应为布尔值', r.stderr)
        self.assertIn('components[0].color 应为非空颜色字符串', r.stderr)
        payload['meta'] = {'colors': []}
        r2, _ = _run(payload)
        self.assertEqual(r2.returncode, 0)
        self.assertIn('meta.colors 应为对象', r2.stderr)
        r3, _ = _run(payload, ['--strict'])
        self.assertEqual(r3.returncode, 2)

    def test_27_classic_shell_keys_accepted_strict(self):
        payload = _min()
        payload['meta'] = {
            'versionTag': 'v1.4 · 20261217',
            'home': {'href': '/index.html', 'label': 'Shortcut', 'title': '返回 Daily Tracker 首页'},
            'chips': {'frontend': 'TPL', 'backend': 'OUT'},
            'empty': {'icon': '◧', 'title': '暂无预览', 'body': '第一行\n第二行', 'noFile': '暂无产出'},
        }
        payload['layout'] = {'shell': 'classic', 'splitRatio': 0.46}
        r, html = _run(payload, ['--strict'])
        self.assertEqual(r.returncode, 0, r.stderr)
        ir = _ir_of(html)
        self.assertEqual(ir['meta']['versionTag'], 'v1.4 · 20261217')
        self.assertEqual(ir['meta']['home']['label'], 'Shortcut')
        self.assertEqual(ir['meta']['chips']['backend'], 'OUT')
        self.assertEqual(ir['meta']['empty']['noFile'], '暂无产出')
        self.assertEqual(ir['layout']['shell'], 'classic')
        self.assertAlmostEqual(ir['layout']['splitRatio'], 0.46)
        self.assertNotIn('未知键', r.stderr)

    def test_28_classic_shell_keys_warn(self):
        payload = _min()
        payload['meta'] = {
            'versionTag': '',
            'home': {'label': 'x', 'bogus': 1},
            'chips': {'frontend': '', 'weird': 'X'},
            'empty': {'icon': 123, 'bogus': 'x'},
        }
        payload['layout'] = {'shell': 'retro', 'splitRatio': 0.9}
        r, _ = _run(payload)
        self.assertEqual(r.returncode, 0)
        for token in ('meta.versionTag 应为非空字符串', 'meta.home.href 应为非空字符串',
                      'meta.home.bogus', 'meta.chips.frontend 应为非空字符串', 'meta.chips.weird 未知类型',
                      'meta.empty.icon 应为字符串', 'meta.empty.bogus', 'layout.shell', 'layout.splitRatio'):
            self.assertIn(token, r.stderr)
        r2, _ = _run(payload, ['--strict'])
        self.assertEqual(r2.returncode, 2)


if __name__ == '__main__':
    unittest.main()