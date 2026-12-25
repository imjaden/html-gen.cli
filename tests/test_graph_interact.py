"""CL075/CL076: graph 模板 Selenium — 节点/边/详情/高亮/缩放/drilldown/split 预览."""
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

from conftest import chromedriver_service

PROJECT = Path(__file__).resolve().parent.parent
GEN = PROJECT / 'html-gen.py'


def _build(tmpdir, name):
    out = Path(tmpdir) / name
    data_rel = 'data/' + Path(name).with_suffix('.json').name
    r = subprocess.run([sys.executable, str(GEN), 'graph', '-d', data_rel, '-o', str(out)],
                       cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return out


class TestGraphInteract(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.driver = webdriver.Chrome(service=chromedriver_service(), options=cls._opts())
        cls.tmp = tempfile.mkdtemp(prefix='graph-interact-')
        cls.demo = _build(cls.tmp, 'graph-demo.html')
        cls.detail = _build(cls.tmp, 'graph-detail.html')
        cls.split = _build(cls.tmp, 'graph-split-demo.html')

    @staticmethod
    def _opts():
        o = Options()
        for a in ('--headless', '--no-sandbox', '--disable-dev-shm-usage'):
            o.add_argument(a)
        return o

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def setUp(self):
        self.driver.set_window_size(1440, 900)

    def _open(self, path, wait_sel='.g-node', fresh=True):
        self.driver.get('file://' + str(path))
        if fresh:
            # 同一 file:// 源共享 localStorage ⇒ 每个用例先清 state，避免上个用例的选中/缩放残留
            self.driver.execute_script("try { localStorage.clear(); } catch (e) {}")
            self.driver.get('file://' + str(path))
        deadline = time.time() + 5
        while time.time() < deadline:
            if self.driver.find_elements(By.CSS_SELECTOR, wait_sel):
                break
            time.sleep(0.1)
        time.sleep(0.25)

    def _build_payload(self, name, payload):
        import json
        src = Path(self.tmp) / (name + '.json')
        src.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        out = Path(self.tmp) / (name + '.html')
        r = subprocess.run([sys.executable, str(GEN), 'graph', '-d', str(src), '-o', str(out)],
                           cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return out

    @staticmethod
    def _knob_payload(**layout):
        """4 节点小图: a→b / a→c / c→d; b 的 hop2 = {a,b,c}, chain = {a,b}."""
        lay = {'edgePorts': 'fan', 'edgeStyle': 'sourceType', 'edgeLabels': 'selected',
               'edgeDim': True, 'highlight': 'hop2', 'toggleSelect': False}
        lay.update(layout)
        return {
            'meta': {'columns': [{'label': '源'}, {'label': '目标'}]},
            'layout': lay,
            'components': [
                {'id': 'a', 'type': 'frontend', 'label': 'A', 'col': 0},
                {'id': 'b', 'type': 'backend', 'label': 'B', 'col': 1},
                {'id': 'c', 'type': 'backend', 'label': 'C', 'col': 1},
                {'id': 'd', 'type': 'database', 'label': 'D', 'col': 1},
            ],
            'connections': [
                {'from': 'a', 'to': 'b', 'label': '加载'},
                {'from': 'a', 'to': 'c', 'label': '生成', 'variant': 'dashed'},
                {'from': 'c', 'to': 'd', 'label': '加载'},
            ],
        }

    # ── 基础渲染 ────────────────────────────────────────────────
    def test_01_render_counts(self):
        self._open(self.demo)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-node')), 18)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge')), 14)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-boundary')), 3)
        self.assertIn('节点 18', self.driver.find_element(By.ID, 'gFootCount').text)
        # 图例按 meta.legend 三项
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '#gLegend .g-chip')), 3)

    def test_02_dashed_edges_and_change_class(self):
        self._open(self.demo)
        dashed = self.driver.find_elements(By.CSS_SELECTOR, '.g-edge.dashed')
        self.assertGreaterEqual(len(dashed), 5, 'variant=dashed 的边应带 dashed 类')
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.ch-modified'))
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.emphasis'))

    def test_03_no_console_severe(self):
        self._open(self.demo)
        logs = [l for l in self.driver.get_log('browser') if l['level'] == 'SEVERE']
        # favicon 外链失败不算（过滤 net::ERR_ 外网）
        logs = [l for l in logs if 'favicon' not in l['message']]
        self.assertEqual(logs, [], f'页面 console 有 SEVERE: {logs[:2]}')

    # ── 交互 ───────────────────────────────────────────────────
    def test_04_click_opens_detail_and_highlights(self):
        self._open(self.demo)
        self.assertTrue(self.driver.find_element(By.ID, 'gDetail').get_attribute('hidden'))
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-daily-report"]').click()
        time.sleep(0.25)
        det = self.driver.find_element(By.ID, 'gDetail')
        self.assertFalse(det.get_attribute('hidden'))
        txt = det.text
        self.assertIn('Daily Report', txt)
        self.assertIn('日常健康报告入口', txt)         # detail markdown 构建期渲染
        self.assertGreater(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.dim')), 0)
        self.assertGreaterEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge.hot')), 1)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge.dim')), 0,
                         '默认 layout.edgeDim=false 时非热边不应淡出')
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel'))

    def test_05_esc_clears_selection(self):
        self._open(self.demo)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-daily-report"]').click()
        time.sleep(0.2)
        self.driver.find_element(By.TAG_NAME, 'body').send_keys('\ue00c')  # 无关键
        self.driver.execute_script(
            "document.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape'}))")
        time.sleep(0.2)
        self.assertTrue(self.driver.find_element(By.ID, 'gDetail').get_attribute('hidden'))
        self.assertFalse(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel'))

    def test_06_wheel_zoom_changes_transform(self):
        self._open(self.demo)
        before = self.driver.find_element(By.ID, 'gCanvas').value_of_css_property('transform')
        self.driver.execute_script("""
            var st = document.getElementById('gStage'), r = st.getBoundingClientRect();
            st.dispatchEvent(new WheelEvent('wheel', {deltaY: -120, clientX: r.left + 300,
                clientY: r.top + 200, bubbles: true, cancelable: true}));
        """)
        time.sleep(0.2)
        after = self.driver.find_element(By.ID, 'gCanvas').value_of_css_property('transform')
        self.assertNotEqual(before, after, '滚轮应改变视图 transform')

    def test_07_detail_has_drilldown_link(self):
        self._open(self.demo)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-gather"]').click()
        time.sleep(0.2)
        hrefs = [a.get_attribute('href') for a in
                 self.driver.find_elements(By.CSS_SELECTOR, '#gDetail a')]
        self.assertTrue(any(h and h.endswith('graph-detail.html') for h in hrefs), hrefs)

    def test_08_parent_href_back_link(self):
        self._open(self.detail)
        links = [a for a in self.driver.find_elements(By.CSS_SELECTOR, '.g-header a')
                 if '返回' in (a.get_attribute('aria-label') or '')]
        self.assertEqual(len(links), 1)
        self.assertTrue(links[0].get_attribute('href').endswith('graph-demo.html'))
        # 自动分层: 4 节点全带 pos
        cols = self.driver.execute_script(
            "return JSON.parse(document.getElementById('graph-ir').textContent).components.map(c=>c.col);")
        self.assertEqual(sorted(cols), [0, 0, 1, 2])

    # ── split 分栏预览 ─────────────────────────────────────────
    def test_09_split_preview_loads_file(self):
        self._open(self.split)
        self.assertIn('split', self.driver.find_element(By.ID, 'gMain').get_attribute('class'))
        # 造一个同目录目标页，验 iframe 加载
        target = Path(self.tmp) / 'graph-guide.html'
        target.write_text('<!doctype html><meta charset="utf-8"><h1>stub</h1>', encoding='utf-8')
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-gather"]').click()
        time.sleep(0.6)
        self.assertEqual(self.driver.find_element(By.ID, 'gPvPath').text, 'graph-guide.html')
        src = self.driver.find_element(By.ID, 'gPvFrame').get_attribute('src')
        self.assertTrue(src.endswith('graph-guide.html'), src)
        self.assertNotIn('on', (self.driver.find_element(By.ID, 'gPvErr').get_attribute('class') or ''))

    def test_10_split_preview_error_card(self):
        # http 下 HEAD 探针判 404 → 错误卡（file:// 下浏览器自身错误页, 探针返回 null 不误报）
        import functools
        import json
        import threading
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
        data = {'components': [{'id': 'n1', 'type': 'frontend', 'label': 'N1', 'file': 'no-such-page.html'}],
                'layout': {'split': True}}
        src = Path(self.tmp) / 'split-missing.json'
        src.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        out = Path(self.tmp) / 'split-missing.html'
        r = subprocess.run([sys.executable, str(GEN), 'graph', '-d', str(src), '-o', str(out)],
                           cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)

        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass

        srv = ThreadingHTTPServer(('127.0.0.1', 0),
                                  functools.partial(Quiet, directory=str(self.tmp)))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            port = srv.server_address[1]
            self.driver.get(f'http://127.0.0.1:{port}/split-missing.html')
            deadline = time.time() + 5
            while time.time() < deadline and not self.driver.find_elements(By.CSS_SELECTOR, '.g-node'):
                time.sleep(0.1)
            time.sleep(0.2)
            self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="n1"]').click()
            deadline = time.time() + 8
            seen = False
            while time.time() < deadline:
                cls = self.driver.find_element(By.ID, 'gPvErr').get_attribute('class') or ''
                if 'on' in cls:
                    seen = True
                    break
                time.sleep(0.3)
            self.assertTrue(seen, '404 目标应显示错误卡')
            self.driver.find_element(By.ID, 'gPvErrRetry').click()
            time.sleep(0.3)
        finally:
            srv.shutdown()


    # ── CL081: 链路高亮 / 详情可关 / 缩放控件 / 标题栏与图谱收起 ──
    def _chain(self, data_rel, nid):
        import json
        data = json.loads((PROJECT / data_rel).read_text(encoding='utf-8'))
        fwd, back = {}, {}
        for e in data.get('connections', []):
            fwd.setdefault(e['from'], []).append(e['to'])
            back.setdefault(e['to'], []).append(e['from'])
        seen = {nid}
        for graph in (fwd, back):
            q = [nid]
            while q:
                k = q.pop()
                for o in graph.get(k, []):
                    if o not in seen:
                        seen.add(o); q.append(o)
        edges = [i for i, e in enumerate(data.get('connections', []))
                 if e['from'] in seen and e['to'] in seen]
        return seen, edges

    def test_11_chain_highlight_from_root(self):
        self._open(self.demo)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-daily-report"]').click()
        time.sleep(0.25)
        chain, edges = self._chain('data/graph-demo.json', 'sc-daily-report')
        lit = [el.get_attribute('data-id') for el in
               self.driver.find_elements(By.CSS_SELECTOR, '.g-node:not(.dim)')]
        self.assertEqual(set(lit), chain, '非置灰节点应恰为整条链路（上游∪下游）')
        self.assertGreater(len(chain), 1, '链路应含下游节点')
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge.hot')), len(edges))

    def test_12_detail_switch_off(self):
        import json
        data = {'components': [{'id': 'a', 'type': 'frontend', 'label': 'A',
                                'detail': '**详情** 正文'},
                               {'id': 'b', 'type': 'backend', 'label': 'B'}],
                'connections': [{'from': 'a', 'to': 'b'}],
                'layout': {'detail': False}}
        src = Path(self.tmp) / 'detail-off.json'
        src.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        out = Path(self.tmp) / 'detail-off.html'
        r = subprocess.run([sys.executable, str(GEN), 'graph', '-d', str(src), '-o', str(out)],
                           cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self._open(out)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="a"]').click()
        time.sleep(0.25)
        self.assertTrue(self.driver.find_element(By.ID, 'gDetail').get_attribute('hidden'),
                        'layout.detail=false 时不应弹详情浮层')
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel'),
                        '仍应选中/高亮')

    def test_13_zoom_buttons_change_view_and_label(self):
        self._open(self.demo)
        before = self.driver.find_element(By.ID, 'gCanvas').value_of_css_property('transform')
        lab0 = self.driver.find_element(By.ID, 'gZoomVal').text
        self.driver.find_element(By.ID, 'gZoomInBtn').click()
        time.sleep(0.2)
        mid = self.driver.find_element(By.ID, 'gCanvas').value_of_css_property('transform')
        lab1 = self.driver.find_element(By.ID, 'gZoomVal').text
        self.assertNotEqual(before, mid, '「+」应改变视图')
        self.assertNotEqual(lab0, lab1, '百分比标签应更新')
        self.driver.find_element(By.ID, 'gZoomOutBtn').click()
        time.sleep(0.2)
        self.assertEqual(self.driver.find_element(By.ID, 'gZoomVal').text, lab0)

    def test_14_zoom_lock_blocks_wheel(self):
        self._open(self.demo)
        self.driver.find_element(By.ID, 'gZoomLockBtn').click()
        time.sleep(0.15)
        t0 = self.driver.find_element(By.ID, 'gCanvas').value_of_css_property('transform')
        self.driver.execute_script("""
            var st = document.getElementById('gStage'), r = st.getBoundingClientRect();
            st.dispatchEvent(new WheelEvent('wheel', {deltaY: -120, clientX: r.left + 300,
                clientY: r.top + 200, bubbles: true, cancelable: true}));
        """)
        time.sleep(0.2)
        t1 = self.driver.find_element(By.ID, 'gCanvas').value_of_css_property('transform')
        self.assertEqual(t0, t1, '锁定缩放时滚轮不应改变视图')
        self.driver.find_element(By.ID, 'gZoomLockBtn').click()
        time.sleep(0.15)
        self.driver.execute_script("""
            var st = document.getElementById('gStage'), r = st.getBoundingClientRect();
            st.dispatchEvent(new WheelEvent('wheel', {deltaY: -120, clientX: r.left + 300,
                clientY: r.top + 200, bubbles: true, cancelable: true}));
        """)
        time.sleep(0.2)
        self.assertNotEqual(t0, self.driver.find_element(By.ID, 'gCanvas').value_of_css_property('transform'))

    def test_15_header_and_stage_collapse(self):
        self._open(self.split)
        self.driver.find_element(By.ID, 'gHdrBtn').click()
        time.sleep(0.15)
        self.assertIn('min', self.driver.find_element(By.CSS_SELECTOR, '.g-header').get_attribute('class') or '')
        self.assertEqual(self.driver.find_element(By.ID, 'gHdrBtn').get_attribute('title'), '展开标题栏')
        self.driver.find_element(By.ID, 'gHdrBtn').click()
        time.sleep(0.15)
        self.assertNotIn('min', self.driver.find_element(By.CSS_SELECTOR, '.g-header').get_attribute('class') or '')
        # 收起图谱（仅 split 布局可见）
        btn = self.driver.find_element(By.ID, 'gStageBtn')
        self.assertFalse(btn.get_attribute('hidden') is not None and btn.get_attribute('hidden') != 'false',
                         'split 布局下「收起图谱」应可见')
        btn.click()
        time.sleep(0.15)
        self.assertIn('stage-hidden', self.driver.find_element(By.ID, 'gMain').get_attribute('class') or '')
        self.assertEqual(btn.get_attribute('title'), '展开图谱')

    def test_16_preview_copy_button_and_self_tab_hidden(self):
        self._open(self.split)
        self.assertTrue(self.driver.find_elements(By.ID, 'gPvCopyBtn'), '预览栏应有「复制路径」')
        self.assertEqual(self.driver.find_element(By.ID, 'gPvCopyBtn').get_attribute('aria-label'), '复制预览路径')
        # 非 iframe 场景「新页签(本页)」按钮应隐藏
        self.assertEqual(self.driver.find_element(By.ID, 'gSelfTabBtn').get_attribute('hidden'), 'true')


    # ── CL082: 对齐旧 shortcut 页 UX 约定 ───────────────────────
    def test_17_state_persisted_and_restored(self):
        self._open(self.split)
        target = Path(self.tmp) / 'graph-guide.html'
        target.write_text('<!doctype html><meta charset="utf-8"><h1>stub</h1>', encoding='utf-8')
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-gather"]').click()
        time.sleep(0.5)
        self.driver.find_element(By.ID, 'gZoomInBtn').click()
        time.sleep(0.45)   # touchView 去抖 250ms
        lab = self.driver.find_element(By.ID, 'gZoomVal').text
        self.driver.find_element(By.ID, 'gHdrBtn').click()
        time.sleep(0.25)
        # 重新打开（不清 state）：缩放/标题栏/选中/预览都应还原
        self._open(self.split, fresh=False)
        time.sleep(0.5)
        self.assertEqual(self.driver.find_element(By.ID, 'gZoomVal').text, lab)
        self.assertIn('min', self.driver.find_element(By.CSS_SELECTOR, '.g-header').get_attribute('class') or '')
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel[data-id="sc-gather"]'))
        self.assertTrue(self.driver.find_element(By.ID, 'gPvFrame').get_attribute('src').endswith('graph-guide.html'))

    def test_18_mobile_restores_selection_without_autoload(self):
        self.driver.set_window_size(430, 800)
        self._open(self.split)
        target = Path(self.tmp) / 'graph-guide.html'
        target.write_text('<!doctype html><meta charset="utf-8"><h1>stub</h1>', encoding='utf-8')
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-gather"]').click()
        time.sleep(0.5)
        self._open(self.split, fresh=False)
        time.sleep(0.4)
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel'), '移动端应恢复选中态')
        cls = self.driver.find_element(By.ID, 'gPvEmpty').get_attribute('class') or ''
        self.assertIn('on', cls, '移动端不自动拉预览，显示空态提示')
        src = self.driver.find_element(By.ID, 'gPvFrame').get_attribute('src') or ''
        self.assertFalse(src.endswith('graph-guide.html'), '移动端首屏不应自动加载预览')
        # 还原态下点「已选节点」应加载预览（不是取消选中）——一次点击到位
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-gather"]').click()
        time.sleep(0.6)
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel[data-id="sc-gather"]'),
                        '首次点击不应取消选中')
        self.assertTrue(self.driver.find_element(By.ID, 'gPvFrame').get_attribute('src').endswith('graph-guide.html'))

    def test_19_preview_loading_overlay_and_ready_fade(self):
        self._open(self.split)
        target = Path(self.tmp) / 'graph-guide.html'
        target.write_text('<!doctype html><meta charset="utf-8"><h1>stub</h1>', encoding='utf-8')
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-gather"]').click()
        time.sleep(0.7)
        cls = self.driver.find_element(By.ID, 'gPvFrame').get_attribute('class') or ''
        self.assertIn('ready', cls, 'iframe load 后应加 ready 淡入')
        self.assertNotIn('on', self.driver.find_element(By.ID, 'gPvLoading').get_attribute('class') or '')
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '#gPvLoading .g-spin'), '应有 spinner 过渡层')

    def test_20_narrow_screen_legend_dots_only_and_mobile_fit(self):
        # headless Chrome 最小窗宽 500 ⇒ 用 CDP 设备度量模拟 420 宽
        self.driver.execute_cdp_cmd('Emulation.setDeviceMetricsOverride',
                                    {'width': 420, 'height': 780, 'deviceScaleFactor': 1, 'mobile': True})
        try:
            self._open(self.demo)
            fs = self.driver.execute_script(
                "return getComputedStyle(document.querySelector('#gLegend .g-chip')).fontSize;")
            self.assertEqual(fs, '0px', '≤480px 图例只留色点')
            pct = int(self.driver.find_element(By.ID, 'gZoomVal').text.rstrip('%'))
            self.assertGreaterEqual(pct, 72, '移动端 fit 不应把节点缩到不可读')
        finally:
            self.driver.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def test_21_fileless_node_empty_tip(self):
        import json
        data = {'components': [{'id': 'a', 'type': 'frontend', 'label': 'A 无产出'}],
                'layout': {'split': True}}
        src = Path(self.tmp) / 'split-nofile.json'
        src.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        out = Path(self.tmp) / 'split-nofile.html'
        r = subprocess.run([sys.executable, str(GEN), 'graph', '-d', str(src), '-o', str(out)],
                           cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self._open(out)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="a"]').click()
        time.sleep(0.25)
        self.assertIn('没有可预览', self.driver.find_element(By.ID, 'gPvEmpty').text)
        self.assertEqual(self.driver.find_element(By.ID, 'gPvFrame').get_attribute('src'), 'about:blank',
                         '无 file 节点也应清掉上一张预览')


    def test_22_deselect_clears_persisted_state(self):
        self._open(self.split)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-gather"]').click()
        time.sleep(0.4)
        # 再点一次 = 去选 → 状态应清掉，刷新后不再恢复选中
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-gather"]').click()
        time.sleep(0.35)
        self.assertFalse(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel'))
        # 去选当刻右栏也应回到空态（不留旧预览）
        self.assertIn('on', self.driver.find_element(By.ID, 'gPvEmpty').get_attribute('class') or '')
        self.assertEqual(self.driver.find_element(By.ID, 'gPvFrame').get_attribute('src'), 'about:blank')
        self._open(self.split, fresh=False)
        time.sleep(0.3)
        self.assertFalse(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel'), '去选后刷新不应再恢复选中')


    # ── CL083: 所有按钮图标化 ──────────────────────────────────
    def test_23_all_buttons_are_icon_buttons(self):
        self._open(self.split)
        # 触发一次错误卡，让 err 卡片也在 DOM 里可查
        sel = ('.g-tools .g-btn, .g-zoom .g-btn, .g-pv-bar .g-btn, #gPvErr .g-btn')
        btns = self.driver.find_elements(By.CSS_SELECTOR, sel)
        self.assertGreaterEqual(len(btns), 12, '应至少 12 个工具/预览/错误卡按钮')
        for b in btns:
            bid = b.get_attribute('id')
            if bid == 'gSelfTabBtn' and b.get_attribute('hidden'):
                continue
            self.assertTrue(b.find_elements(By.CSS_SELECTOR, 'svg'), f'{bid} 应为内联 SVG 图标')
            self.assertEqual((b.text or '').strip(), '', f'{bid} 不应有可见文字（图标按钮）')
            self.assertTrue((b.get_attribute('aria-label') or '').strip(), f'{bid} 应有 aria-label')
            self.assertTrue((b.get_attribute('title') or '').strip(), f'{bid} 应有 title')
        # 缩放锁图标随状态切换（lock ↔ unlock）
        before = self.driver.find_element(By.ID, 'gZoomLockBtn').get_attribute('innerHTML')
        self.driver.find_element(By.ID, 'gZoomLockBtn').click()
        time.sleep(0.15)
        after = self.driver.find_element(By.ID, 'gZoomLockBtn').get_attribute('innerHTML')
        self.assertNotEqual(before, after, '缩放锁图标应随状态切换')
        self.assertTrue('7.5-2' in before or '7.5-2' in after, '应由 lock/unlock 两态图标构成')


    # ── 渲染旋钮 (A1/A2/A3/A5/A6) ──────────────────────────────
    def test_24_columns_heads_rendered_with_counts(self):
        page = self._build_payload('knob-columns', self._knob_payload())
        self._open(page)
        heads = self.driver.find_elements(By.CSS_SELECTOR, '.g-colhead')
        self.assertEqual(len(heads), 2)
        self.assertEqual(heads[0].find_element(By.TAG_NAME, 'b').text, '源')
        self.assertEqual(heads[0].find_element(By.TAG_NAME, 'span').text, '1')
        self.assertEqual(heads[1].find_element(By.TAG_NAME, 'b').text, '目标')
        self.assertEqual(heads[1].find_element(By.TAG_NAME, 'span').text, '3')
        # 列头在最上节点上方 28px（不遮节点）
        top = self.driver.execute_script(
            "return parseFloat(getComputedStyle(document.querySelector('.g-colhead')).top);")
        node_top = self.driver.execute_script(
            "return parseFloat(document.querySelector('.g-node[data-id=\"b\"]').style.top);")
        self.assertAlmostEqual(top, node_top - 28, places=1)

    def test_25_selected_labels_and_edge_dim(self):
        page = self._build_payload('knob-labels', self._knob_payload())
        self._open(page)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge-label')), 0,
                         'edgeLabels=selected 时未选中不渲染标签')
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="b"]').click()
        time.sleep(0.25)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge-label')), 2,
                         '命中链路的两条边应显标签')
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge.hot')), 2)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge.dim')), 1,
                         'edgeDim=true 时非热边应带 dim')

    def test_26_fan_ports_source_type_and_hop2(self):
        fan = self._build_payload('knob-fan', self._knob_payload())
        center = self._build_payload('knob-center',
                                     self._knob_payload(edgePorts='center', edgeStyle='mono'))
        chain = self._build_payload('knob-chain', self._knob_payload(highlight='chain'))

        self._open(fan)
        defs = self.driver.execute_script("return document.getElementById('gEdges').innerHTML;")
        self.assertIn('id="gArrow-frontend"', defs)
        self.assertIn('id="gArrow-backend"', defs)
        def start_y(sel):
            d = self.driver.find_element(By.CSS_SELECTOR, sel).get_attribute('d')
            return d.split('M', 1)[1].split(',', 1)[1].split(' ', 1)[0]
        self.assertNotEqual(start_y('.g-edge[data-e="0"]'), start_y('.g-edge[data-e="1"]'),
                            'fan 时同一源节点两条出边接点 y 应不同')
        self.assertEqual(self.driver.find_element(
            By.CSS_SELECTOR, '.g-edge[data-e="0"]').get_attribute('marker-end'), 'url(#gArrow-dim)',
            'sourceType 未选中时走弱化箭头')
        # hop2: b 的 2 跳 = {a,b,c}，d 置灰，热边 2（a→b / a→c）
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="b"]').click()
        time.sleep(0.25)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.dim')), 1)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge.hot')), 2)
        hot0 = self.driver.find_element(By.CSS_SELECTOR, '.g-edge.hot')
        self.assertIn('--edge-hot:', hot0.get_attribute('style') or '')
        self.assertIn('gArrow-frontend', hot0.get_attribute('marker-end'))

        self._open(center)
        self.assertEqual(start_y('.g-edge[data-e="0"]'), start_y('.g-edge[data-e="1"]'),
                         'center 时同一源节点两条出边接点 y 应一致')
        self.assertNotIn('id="gArrow-frontend"',
                         self.driver.execute_script("return document.getElementById('gEdges').innerHTML;"))
        self.assertEqual(self.driver.find_element(
            By.CSS_SELECTOR, '.g-edge[data-e="0"]').get_attribute('marker-end'), 'url(#gArrow)',
            'edgeStyle=mono 时统一单色箭头')

        self._open(chain)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="b"]').click()
        time.sleep(0.25)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.dim')), 2,
                         'chain: b 的有向链路 = {a,b}')
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-edge.hot')), 1)

    def test_27_toggle_select_false_keeps_selection(self):
        page = self._build_payload('knob-toggle', self._knob_payload())
        self._open(page)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="b"]').click()
        time.sleep(0.25)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="b"]').click()
        time.sleep(0.25)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel')), 1,
                         'toggleSelect=false 时再点已选节点应保持选中')

    def test_28_state_key_path_scoped_and_custom(self):
        # 默认: 按页面路径隔离
        self._open(self.demo)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-daily-report"]').click()
        time.sleep(0.35)
        keys = self.driver.execute_script("return Object.keys(localStorage);")
        self.assertTrue(any(k.startswith('html-gen:graph:state:') for k in keys), keys)
        # 自定义 meta.stateKey
        payload = self._knob_payload()
        payload['meta']['stateKey'] = 'my-graph-state'
        page = self._build_payload('knob-state', payload)
        self._open(page)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="a"]').click()
        time.sleep(0.35)
        keys = self.driver.execute_script("return Object.keys(localStorage);")
        self.assertIn('my-graph-state', keys)

    def test_29_esc_and_zero_persist_state(self):
        self._open(self.demo)
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-daily-report"]').click()
        time.sleep(0.35)
        self.driver.find_element(By.ID, 'gZoomInBtn').click()
        time.sleep(0.4)   # touchView 去抖 250ms
        self.driver.execute_script(
            "document.dispatchEvent(new KeyboardEvent('keydown', {key:'0'}))")
        time.sleep(0.2)
        self.driver.execute_script(
            "document.dispatchEvent(new KeyboardEvent('keydown', {key:'Escape'}))")
        time.sleep(0.2)
        raw = self.driver.execute_script("""
            var ks = Object.keys(localStorage).filter(function(k){ return k.indexOf('html-gen:graph:state:') === 0; });
            return ks.length ? localStorage.getItem(ks[0]) : null;
        """)
        self.assertIsNotNone(raw, '应写入路径隔离的 state 键')
        import json
        st = json.loads(raw)
        self.assertIsNone(st.get('sel'), 'Esc 取消选中应落盘')
        self.assertIsNone(st.get('view'), '0 键重置视图应落盘')
        self._open(self.demo, fresh=False)
        time.sleep(0.3)
        self.assertFalse(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel'),
                         '刷新后不应恢复已取消的选中')

    # ── A4 节点呈现旋钮：类型色/节点卡变体/tooltip/↗ 角标 ─────────
    @staticmethod
    def _a4_payload(**layout):
        lay = {'nodeVariant': 'soft', 'nodeTooltip': True, 'openBadge': False,
               'edgeStyle': 'sourceType'}
        lay.update(layout)
        return {
            'meta': {
                'colors': {'frontend': '#93c5fd', 'backend': '#00e676'},
                'legend': [{'type': 'frontend', 'label': '前端'},
                           {'type': 'backend', 'label': '后端'},
                           {'type': 'database', 'label': '数据'}],
            },
            'layout': lay,
            'components': [
                {'id': 'a', 'type': 'frontend', 'label': 'A', 'sublabel': '入口', 'col': 0, 'color': '#112233'},
                {'id': 'b', 'type': 'backend', 'label': 'B', 'file': 'render/b.html', 'col': 1},
                {'id': 'c', 'type': 'database', 'label': 'C', 'file': 'render/c.html', 'col': 2},
            ],
            'connections': [{'from': 'a', 'to': 'b', 'label': '加载'}],
        }

    def test_30_a4_soft_variant_palette_tooltip_badge(self):
        page = self._build_payload('a4-soft', self._a4_payload())
        self._open(page)
        st = self.driver.execute_script('''
          const a = document.querySelector('.g-node[data-id="a"]');
          const b = document.querySelector('.g-node[data-id="b"]');
          const c = document.querySelector('.g-node[data-id="c"]');
          const cs = getComputedStyle(a);
          return {
            soft: document.getElementById('gNodes').classList.contains('g-soft'),
            radius: cs.borderTopLeftRadius,
            bg: cs.backgroundImage,
            ncA: a.style.getPropertyValue('--nc'),
            ncB: b.style.getPropertyValue('--nc'),
            ncC: c.style.getPropertyValue('--nc'),
            titleA: a.title, titleB: b.title, titleC: c.title,
            badges: document.querySelectorAll('.g-node-open').length,
            chips: [...document.querySelectorAll('.g-chip i')].map(x => x.style.getPropertyValue('--c')),
          };
        ''')
        self.assertTrue(st['soft'])
        self.assertEqual(st['radius'], '11px')
        self.assertIn('linear-gradient', st['bg'])
        self.assertEqual(st['ncA'], '#112233')
        self.assertEqual(st['ncB'], '#00e676')
        self.assertEqual(st['ncC'], '#fbbf24')
        self.assertEqual(st['titleA'], 'A · 入口')
        self.assertEqual(st['titleB'], 'B · render/b.html')
        self.assertEqual(st['titleC'], 'C · render/c.html')
        self.assertEqual(st['badges'], 0, 'openBadge=false 不渲染 ↗ 角标')
        self.assertEqual(st['chips'], ['#93c5fd', '#00e676', '#fbbf24'])
        # 节点级 color 覆盖也传导到 sourceType 热边与箭头
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="b"]').click()
        time.sleep(0.25)
        hot = self.driver.find_element(By.CSS_SELECTOR, '.g-edge.hot')
        self.assertEqual(hot.get_attribute('marker-end'), 'url(#gArrow-c0)')
        self.assertEqual(self.driver.execute_script('return getComputedStyle(arguments[0]).stroke', hot),
                         'rgb(17, 34, 51)')

    def test_31_a4_defaults_keep_flat_tooltip_off_badge_on(self):
        page = self._build_payload('a4-flat', self._a4_payload(nodeVariant='flat', nodeTooltip=False, openBadge=True))
        self._open(page)
        st = self.driver.execute_script('''
          const nodes = [...document.querySelectorAll('.g-node')];
          return {
            soft: document.getElementById('gNodes').classList.contains('g-soft'),
            radius: getComputedStyle(nodes[0]).borderTopLeftRadius,
            bg: getComputedStyle(nodes[0]).backgroundImage,
            titles: nodes.filter(x => x.title).length,
            badges: document.querySelectorAll('.g-node-open').length,
          };
        ''')
        self.assertFalse(st['soft'])
        self.assertNotEqual(st['radius'], '11px')
        self.assertEqual(st['bg'], 'none')
        self.assertEqual(st['titles'], 0)
        self.assertEqual(st['badges'], 2)

    # ── classic 外壳（shell=classic）───────────────────────────
    def _classic_payload(self, **layout):
        (Path(self.tmp) / 'stub-out.html').write_text('<!doctype html><h1>out</h1>', encoding='utf-8')
        (Path(self.tmp) / 'stub-tpl.html').write_text('<!doctype html><h1>tpl</h1>', encoding='utf-8')
        lay = {'shell': 'classic', 'split': True, 'splitRatio': 0.46, 'detail': False, 'zoomLock': True}
        lay.update(layout)
        return {
            'meta': {
                'title': 'Shortcut',
                'stateKey': 'gather-view:v1.3',
                'versionTag': 'v1.4 · 20261217',
                'home': {'href': '/index.html', 'label': 'Shortcut', 'title': '返回 Daily Tracker 首页'},
                'chips': {'messagebus': 'SC', 'frontend': 'TPL', 'backend': 'OUT'},
                'colors': {'messagebus': '#fb923c', 'frontend': '#93c5fd', 'backend': '#34d399'},
                'legend': [{'type': 'messagebus', 'label': 'SHORTCUT 实例'},
                           {'type': 'frontend', 'label': 'HTML 模板'},
                           {'type': 'backend', 'label': 'HTML 产出'}],
                'empty': {'icon': '◧', 'title': '暂无预览',
                          'body': '第一行说明\n第二行说明', 'noFile': '该 Shortcut 实例暂无匹配的 HTML 产出。'},
            },
            'layout': lay,
            'components': [
                {'id': 'a', 'type': 'messagebus', 'label': '快捷入口', 'sublabel': '副标题A',
                 'file': 'stub-out.html', 'col': 0},
                {'id': 'b', 'type': 'frontend', 'label': '模板节点', 'sublabel': '副标题B',
                 'file': 'stub-tpl.html', 'col': 1},
                {'id': 'c', 'type': 'backend', 'label': '产出一', 'sublabel': '副标题C',
                 'file': 'stub-out.html', 'col': 1},
                {'id': 'd', 'type': 'messagebus', 'label': '无产出项', 'sublabel': '无产出副标题', 'col': 0},
            ],
            'connections': [{'from': 'a', 'to': 'b'}, {'from': 'b', 'to': 'c'}],
        }

    def test_32_classic_shell_layout_pv_and_state(self):
        page = self._build_payload('classic-a', self._classic_payload())
        self._open(page)
        st = self.driver.execute_script('''
          const lbar = document.getElementById('gLbar');
          const hdr = document.querySelector('.g-header');
          const empty = document.getElementById('gPvEmpty');
          return {
            cls: document.body.className,
            ver: document.getElementById('gVerTag').textContent,
            legendInLbar: !!lbar.querySelector('#gLegend'),
            zoomInLbar: !!lbar.querySelector('#gZoom'),
            lbarDisp: getComputedStyle(lbar).display,
            leftW: document.getElementById('gLeft').style.width,
            footerDisp: getComputedStyle(document.querySelector('.g-footer')).display,
            home: !!document.getElementById('gHomeBtn'),
            chip: document.getElementById('gPvChip').textContent,
            title: document.getElementById('gPvTitle').textContent,
            file: document.getElementById('gPvFile').textContent,
            emptyIco: empty.querySelector('.g-pv-empty-ico') ? empty.querySelector('.g-pv-empty-ico').textContent : '',
            emptyTitle: empty.querySelector('b') ? empty.querySelector('b').textContent : '',
            emptyBr: empty.querySelectorAll('p br').length,
            zoomOut: document.getElementById('gZoomOutBtn').textContent.trim(),
            locked: document.getElementById('gZoomLockBtn').classList.contains('on'),
            hint: document.querySelector('.g-hint').textContent,
          };
        ''')
        self.assertIn('shell-classic', st['cls'])
        self.assertEqual(st['ver'], 'v1.4 · 20261217')
        self.assertTrue(st['legendInLbar'] and st['zoomInLbar'])
        self.assertEqual(st['lbarDisp'], 'flex')
        self.assertEqual(st['leftW'], '46%')
        self.assertEqual(st['footerDisp'], 'none')
        self.assertFalse(st['home'], 'file:// 下首页按钮应隐藏')
        self.assertEqual(st['chip'], '—')
        self.assertEqual(st['title'], '未选择预览对象')
        self.assertEqual(st['file'], '点击左侧模板 / 产出节点加载 html')
        self.assertEqual(st['emptyIco'], '◧')
        self.assertEqual(st['emptyTitle'], '暂无预览')
        self.assertEqual(st['emptyBr'], 1, '两行空态正文应渲染一个 <br>')
        self.assertEqual(st['zoomOut'], '−')
        self.assertTrue(st['locked'])
        self.assertIn('已锁定', st['hint'])
        # 点击有 file 的快捷节点 → 预览对象解析为同 file 的目标节点
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="a"]').click()
        time.sleep(0.8)
        pv = self.driver.execute_script('''
          return {chip: document.getElementById('gPvChip').textContent,
                  title: document.getElementById('gPvTitle').textContent,
                  file: document.getElementById('gPvFile').textContent,
                  src: document.getElementById('gPvFrame').getAttribute('src')};
        ''')
        self.assertEqual(pv['chip'], 'SC')
        self.assertEqual(pv['title'], '快捷入口')
        self.assertEqual(pv['file'], './stub-out.html')
        self.assertTrue(pv['src'].split('?')[0].endswith('stub-out.html'))
        state = self.driver.execute_script("return JSON.parse(localStorage.getItem('gather-view:v1.3'));")
        self.assertEqual(state['sel'], 'a')
        self.assertIsInstance(state['split'], float)
        self.assertAlmostEqual(state['split'], 0.46, places=2)
        self.assertIs(state['collapsed'], False)
        self.assertIs(state['zoomLocked'], True)
        self.assertIn('view', state)
        # 点击无 file 的快捷节点 → 专属空态文案
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="d"]').click()
        time.sleep(0.4)
        nofile = self.driver.execute_script('''
          const e = document.getElementById('gPvEmpty');
          return {chip: document.getElementById('gPvChip').textContent,
                  title: document.getElementById('gPvTitle').textContent,
                  file: document.getElementById('gPvFile').textContent,
                  body: e.querySelector('p') ? e.querySelector('p').textContent : '',
                  on: e.className};
        ''')
        self.assertEqual(nofile['chip'], 'SC')
        self.assertEqual(nofile['title'], '无产出项')
        self.assertEqual(nofile['file'], '无产出副标题')
        self.assertEqual(nofile['body'], '该 Shortcut 实例暂无匹配的 HTML 产出。')
        self.assertIn('on', nofile['on'])

    def test_33_classic_toast_and_header_collapse(self):
        page = self._build_payload('classic-b', self._classic_payload())
        self._open(page)
        self.driver.find_element(By.ID, 'gZoomLockBtn').click()
        time.sleep(0.2)
        self.assertEqual(self.driver.find_element(By.ID, 'gToast').text, '已解锁缩放（启用滚轮/双指缩放）')
        self.assertIn('show', self.driver.find_element(By.ID, 'gToast').get_attribute('class') or '')
        self.assertIn('双指缩放', self.driver.find_element(By.CSS_SELECTOR, '.g-hint').text)
        self.driver.find_element(By.ID, 'gFitBtn').click()
        time.sleep(0.2)
        self.assertEqual(self.driver.find_element(By.ID, 'gToast').text, '已重置为自适应视图')
        # 标题栏整栏收起 + 预览栏展示按钮
        self.driver.find_element(By.ID, 'gHdrBtn').click()
        time.sleep(0.3)
        self.assertIn('g-hdr-hidden', self.driver.find_element(By.TAG_NAME, 'body').get_attribute('class') or '')
        self.assertEqual(self.driver.execute_script("return getComputedStyle(document.querySelector('.g-header')).display;"), 'none')
        self.assertFalse(self.driver.find_element(By.ID, 'gHdrShowBtn').get_attribute('hidden'))
        self.assertEqual(self.driver.find_element(By.ID, 'gToast').text, '已收起标题栏')
        self.driver.find_element(By.ID, 'gHdrShowBtn').click()
        time.sleep(0.3)
        self.assertNotIn('g-hdr-hidden', self.driver.find_element(By.TAG_NAME, 'body').get_attribute('class') or '')
        self.assertTrue(self.driver.find_element(By.ID, 'gHdrShowBtn').get_attribute('hidden'))
        self.assertEqual(self.driver.find_element(By.ID, 'gToast').text, '已展示标题栏')
        state = self.driver.execute_script("return JSON.parse(localStorage.getItem('gather-view:v1.3'));")
        self.assertIs(state['hdrHidden'], False)

    def test_34_classic_mobile_layout_and_touch_pan(self):
        self.driver.set_window_size(430, 800)
        page = self._build_payload('classic-c', self._classic_payload())
        self._open(page)
        mob = self.driver.execute_script('''
          const l = document.getElementById('gLeft').getBoundingClientRect();
          const p = document.getElementById('gPreview').getBoundingClientRect();
          const hh = document.querySelector('.g-header').offsetHeight;
          return {
            lh: l.height, ph: p.height, pgap: p.top - l.bottom, ih: innerHeight, hh: hh,
            gp: getComputedStyle(document.getElementById('gGoPreviewBtn')).display,
            gt: getComputedStyle(document.getElementById('gGoTopoBtn')).display,
            oy: getComputedStyle(document.body).overflowY,
            tf0: document.getElementById('gCanvas').style.transform,
          };
        ''')
        self.assertGreater(mob['lh'], 200)
        self.assertAlmostEqual(mob['lh'], mob['ih'] - mob['hh'], delta=1, msg='移动端拓扑区应撑满视口高度')
        self.assertAlmostEqual(mob['ph'], mob['ih'] - mob['hh'], delta=1, msg='移动端预览区应撑满视口高度')
        self.assertGreater(mob['pgap'], 0, '移动端上下分栏')
        self.assertNotEqual(mob['gp'], 'none')
        self.assertNotEqual(mob['gt'], 'none')
        self.assertEqual(mob['oy'], 'auto')
        icons = self.driver.execute_script(
            "return [document.getElementById('gGoPreviewBtn').innerHTML, document.getElementById('gGoTopoBtn').innerHTML];")
        self.assertIn('M12 5v14', icons[0])
        self.assertIn('M12 19V5', icons[1])
        self.assertIn('stroke-width="2"', icons[0])
        self.assertIn('stroke-width="2"', icons[1])
        # 看预览 → 预览顶对齐标题栏下沿；看拓扑 → 回到拓扑
        self.driver.find_element(By.ID, 'gGoPreviewBtn').click()
        time.sleep(0.8)
        down = self.driver.execute_script('''
          const p = document.getElementById('gPreview').getBoundingClientRect();
          return {y: scrollY, ptop: p.top, hh: document.querySelector('.g-header').offsetHeight};
        ''')
        self.assertGreater(down['y'], 0)
        self.assertAlmostEqual(down['ptop'], down['hh'], delta=1, msg='看预览应把预览栏顶对齐标题栏下沿')
        self.driver.find_element(By.ID, 'gGoTopoBtn').click()
        time.sleep(0.8)
        up = self.driver.execute_script('return scrollY;')
        self.assertLessEqual(up, 12, '看拓扑应回到拓扑顶部')
        # 单指触摸平移应改变画布变换
        self.driver.execute_script('''
          const s = document.getElementById('gStage');
          function ev(t, x, y) { s.dispatchEvent(new PointerEvent(t, {pointerId:1, pointerType:'touch', clientX:x, clientY:y, bubbles:true})); }
          ev('pointerdown', 200, 300);
          ev('pointermove', 200, 300);
          ev('pointermove', 230, 320);
          ev('pointermove', 260, 340);
          ev('pointerup', 260, 340);
        ''')
        time.sleep(0.2)
        tf1 = self.driver.execute_script("return document.getElementById('gCanvas').style.transform;")
        self.assertNotEqual(tf1, mob['tf0'], '触摸平移应更新画布变换')


if __name__ == '__main__':
    unittest.main()
