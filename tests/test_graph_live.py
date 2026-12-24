"""CL078: graph live — 运行时取数（假 API）: 首帧种子 + 刷新 + merge 对账 + 错误态 + 时间戳."""
import functools
import hashlib
import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

from conftest import chromedriver_service

PROJECT = Path(__file__).resolve().parent.parent
GEN = PROJECT / 'html-gen.py'

STATE = {'nodes': [], 'edges': [], 'fail': False, 'hits': 0}


def _ir(nodes, edges):
    return {
        'schema_version': '1',
        'diagram_type': 'architecture',
        'live': {'url': '/api/topo', 'intervalMs': 100000, 'mode': 'merge', 'rowKey': 'id'},
        'components': nodes,
        'connections': edges,
    }


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):        # 静音
        pass

    def _send(self, code, body=b'', ctype='application/json', extra=None):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith('/api/topo'):
            STATE['hits'] += 1
            if STATE['fail']:
                return self._send(500, b'{"error":"boom"}')
            # ETag 按 body 内容算：数据没变才 304（写死 "v1" 会让恢复用例假红 —— 变了也回 304）
            body = json.dumps(_ir(STATE['nodes'], STATE['edges']), ensure_ascii=False).encode('utf-8')
            etag = '"' + hashlib.sha1(body).hexdigest()[:10] + '"'
            if self.headers.get('If-None-Match') == etag:
                return self._send(304, b'', extra={'ETag': etag})
            return self._send(200, body, extra={'ETag': etag})
        if self.path.startswith('/page.html'):
            html = (Path(STATE['dir']) / 'page.html').read_bytes()
            return self._send(200, html, 'text/html; charset=utf-8')
        if self.path.startswith('/favicon'):
            return self._send(204)
        return self._send(404, b'not found')

    def do_HEAD(self):
        self.do_GET()


class TestGraphLive(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='graph-live-'))
        STATE['dir'] = str(cls.tmp)
        seed = _ir([{'id': 'a', 'type': 'frontend', 'label': 'A 原'},
                    {'id': 'b', 'type': 'backend', 'label': 'B'}],
                   [{'from': 'a', 'to': 'b'}])
        src = cls.tmp / 'seed.json'
        src.write_text(json.dumps(seed, ensure_ascii=False), encoding='utf-8')
        out = cls.tmp / 'page.html'
        r = subprocess.run([sys.executable, str(GEN), 'graph', '-d', str(src), '-o', str(out)],
                           cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        cls.handler = functools.partial(_Handler)
        cls.srv = ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.driver = webdriver.Chrome(service=chromedriver_service(), options=cls._opts())
        cls.url = f'http://127.0.0.1:{cls.port}/page.html'

    @staticmethod
    def _opts():
        o = Options()
        for a in ('--headless', '--no-sandbox', '--disable-dev-shm-usage'):
            o.add_argument(a)
        return o

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
        cls.srv.shutdown()

    def setUp(self):
        STATE.update({'nodes': [], 'edges': [], 'fail': False, 'hits': 0})
        self.driver.set_window_size(1400, 900)
        self.driver.get(self.url)
        time.sleep(0.8)

    def _wait(self, fn, timeout=6, step=0.15):
        end = time.time() + timeout
        while time.time() < end:
            v = fn()
            if v:
                return v
            time.sleep(step)
        return None

    def _ids(self):
        # 用 JS 一次取回：逐元素 get_attribute 会在重绘瞬间撞 StaleElementReference
        return self.driver.execute_script(
            "return Array.prototype.map.call(document.querySelectorAll('.g-node'), "
            "function (n) { return n.getAttribute('data-id'); });")

    # ── 用例 ───────────────────────────────────────────────────
    def test_01_first_paint_seed_then_fetch_replaces(self):
        # 种子 2 节点先画出来（首帧）
        self.assertEqual(sorted(self._ids())[:2], ['a', 'b'])
        # 服务端返回 3 节点（新增 c）
        STATE['nodes'] = [{'id': 'a', 'type': 'frontend', 'label': 'A 原'},
                          {'id': 'b', 'type': 'backend', 'label': 'B'},
                          {'id': 'c', 'type': 'database', 'label': 'C 新增'}]
        STATE['edges'] = [{'from': 'a', 'to': 'b'}, {'from': 'b', 'to': 'c'}]
        self.driver.find_element(By.ID, 'gRefreshBtn').click()
        self.assertTrue(self._wait(lambda: 'c' in self._ids()), '刷新后应出现服务端新节点 c')
        self.assertTrue(self._wait(lambda: '最近一次 fetch' in
                                   self.driver.find_element(By.ID, 'gFootLive').text), '页脚应写最近一次 fetch 时刻')

    def test_02_merge_keeps_selection_and_updates_label(self):
        STATE['nodes'] = [{'id': 'a', 'type': 'frontend', 'label': 'A 原'},
                          {'id': 'b', 'type': 'backend', 'label': 'B'}]
        STATE['edges'] = [{'from': 'a', 'to': 'b'}]
        self.driver.find_element(By.ID, 'gRefreshBtn').click()
        time.sleep(0.4)
        # 选中 a（有 detail 时也开抽屉；此处 seed 无 detail，只验 .sel）
        self.driver.find_element(By.CSS_SELECTOR, '.g-node[data-id="a"]').click()
        time.sleep(0.2)
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel'))
        # 服务端改 a 的 label 并去掉 b → merge: a 仍选中 + 标签更新 + b 变 ghost
        STATE['nodes'] = [{'id': 'a', 'type': 'frontend', 'label': 'A 改名'},
                          {'id': 'd', 'type': 'cloud', 'label': 'D'}]
        STATE['edges'] = [{'from': 'a', 'to': 'd'}]
        self.driver.find_element(By.ID, 'gRefreshBtn').click()
        self.assertTrue(self._wait(lambda: 'd' in self._ids()))
        sel = self.driver.find_elements(By.CSS_SELECTOR, '.g-node.sel')
        self.assertEqual(len(sel), 1, '刷新后选中态应保持')
        self.assertEqual(sel[0].get_attribute('data-id'), 'a')
        self.assertIn('A 改名', sel[0].text)
        ghosts = self.driver.find_elements(By.CSS_SELECTOR, '.g-node.ghost')
        self.assertEqual([g.get_attribute('data-id') for g in ghosts], ['b'], '服务端消失的节点应标 removed ghost')

    def test_03_error_state_then_recover(self):
        STATE['fail'] = True
        self.driver.find_element(By.ID, 'gRefreshBtn').click()
        st = self._wait(lambda: self.driver.find_element(By.ID, 'gStatus').text
                        if '数据源失败' in self.driver.find_element(By.ID, 'gStatus').text else None)
        self.assertTrue(st, '失败应显示错误状态')
        self.assertIn('err', self.driver.find_element(By.ID, 'gStatus').get_attribute('class') or '')
        # 快照仍在（种子 2 节点）
        self.assertEqual(len(self._ids()), 2)
        STATE['fail'] = False
        STATE['nodes'] = [{'id': 'a', 'type': 'frontend', 'label': 'A 原'},
                          {'id': 'b', 'type': 'backend', 'label': 'B'},
                          {'id': 'z', 'type': 'external', 'label': 'Z'}]
        self.driver.find_element(By.ID, 'gRefreshBtn').click()
        self.assertTrue(self._wait(lambda: 'z' in self._ids()), '恢复后应成功取数')
        self.assertTrue(self._wait(lambda: self.driver.find_element(By.ID, 'gStatus').text == ''), '恢复后错误状态应清除')

    def test_04_refresh_button_only_when_live(self):
        # 静态页（种子无 live.url）不应显示刷新按钮
        static = self.tmp / 'static.html'
        seed_src = self.tmp / 'static.json'
        seed_src.write_text(json.dumps({'components': [{'id': 'x', 'type': 'frontend', 'label': 'X'}],
                                        'connections': []}), encoding='utf-8')
        r = subprocess.run([sys.executable, str(GEN), 'graph', '-d', str(seed_src), '-o', str(static)],
                           cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.driver.get('file://' + str(static))
        time.sleep(0.4)
        self.assertTrue(self.driver.find_element(By.ID, 'gRefreshBtn').get_attribute('hidden') is not None)


if __name__ == '__main__':
    unittest.main()
