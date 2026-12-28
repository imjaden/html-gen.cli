"""CL092: knowledge 模板 —「打开该页面」按钮（新页签打开当前 iframe url，去 t= 缓存参）."""
import json
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urlunparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from conftest import chromedriver_service

PROJECT = Path(__file__).resolve().parent.parent
GEN = PROJECT / 'html-gen.py'
SUB = 'documents + skills-governance · 100 篇 / 8 组'


def _build(tmpdir):
    out = Path(tmpdir) / 'kb.html'
    r = subprocess.run([sys.executable, str(GEN), 'knowledge',
                        '-d', 'data/_demo-kb-data.json', '-g', 'data/_demo-groups.json',
                        '--title', 'KB', '--subtitle', SUB, '-o', str(out)],
                       cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return out


def _strip_cache_param(u):
    """独立实现的期望口径：去掉 t= 缓存参，其余参数保留。"""
    p = urlparse(u)
    q = {k: v for k, v in parse_qs(p.query).items() if k != 't'}
    flat = []
    for k, vs in q.items():
        flat.extend('%s=%s' % (k, v) for v in vs)
    return urlunparse((p.scheme, p.netloc, p.path, p.params,
                       '&'.join(sorted(flat)), p.fragment))


class TestKnowledgeOpenPage(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        opts = Options()
        opts.add_argument('--headless')
        opts.add_argument('--no-sandbox')
        opts.add_argument('--disable-dev-shm-usage')
        cls.driver = webdriver.Chrome(service=chromedriver_service(), options=opts)
        cls.tmp = tempfile.mkdtemp(prefix='cl092-')
        cls.html = _build(cls.tmp)
        s = cls.html.read_text(encoding='utf-8')
        items = json.loads(re.search(r'const ITEMS\s*=\s*(\[.*?\]);', s, re.S).group(1))
        cls.url_item = next(i for i in items if i.get('url'))
        cls.desc_item = next((i for i in items if not i.get('url')), None)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def setUp(self):
        self.driver.set_window_size(1440, 900)
        self.driver.get('file://' + str(self.html))
        self.driver.execute_script("try{localStorage.removeItem('html-gen:kw_item');}catch(e){}")
        self.driver.execute_script("try{localStorage.removeItem('html-gen:kw_embed');}catch(e){}")
        self.driver.get('file://' + str(self.html))
        WebDriverWait(self.driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '.kw-sidebar-header .sub')))
        time.sleep(0.3)

    def _btn(self):
        return self.driver.find_element(By.ID, 'kwOpenPageBtn')

    def _select(self, item):
        self.driver.execute_script(
            'selectItem(arguments[0], arguments[1]);', item['group'], item['title'])
        time.sleep(0.4)

    def test_a_root_state_hidden(self):
        """根页（未选条目）按钮隐藏。"""
        self.assertTrue(self._btn().get_attribute('hidden') is not None,
                        '根页 kwOpenPageBtn 不应显示')

    def test_b_url_item_visible_and_opens_new_tab(self):
        """选中带 url 条目：按钮显示，点击新页签打开（url = iframe src 去 t=）。"""
        self._select(self.url_item)
        btn = self._btn()
        self.assertIsNone(btn.get_attribute('hidden'), '带 url 条目应显示 kwOpenPageBtn')

        frame_src = self.driver.execute_script(
            "return document.getElementById('contentFrame').src;")
        self.assertIn('t=', frame_src, 'iframe src 应带 t= 缓存参（前置条件）')

        handles_before = set(self.driver.window_handles)
        btn.click()
        WebDriverWait(self.driver, 5).until(lambda d: len(d.window_handles) > len(handles_before))
        new_handle = (set(self.driver.window_handles) - handles_before).pop()
        self.driver.switch_to.window(new_handle)
        try:
            time.sleep(0.5)
            got = self.driver.current_url
        finally:
            self.driver.close()
            self.driver.switch_to.window(list(handles_before)[0])

        expect = _strip_cache_param(frame_src)
        self.assertEqual(got, expect,
                         '新页签 url 应为 iframe src 去 t=（%s != %s）' % (got, expect))
        self.assertNotIn('t=', urlparse(got).query or '', '新页签 url 不应残留 t= 缓存参')

    def test_c_desc_item_hidden(self):
        """纯 desc 条目（无 iframe）按钮隐藏。"""
        if not self.desc_item:
            self.skipTest('demo 数据无纯 desc 条目')
        self._select(self.desc_item)
        self.assertTrue(self._btn().get_attribute('hidden') is not None,
                        '纯 desc 条目 kwOpenPageBtn 应隐藏')

    def test_d_go_root_hides_again(self):
        """选中后回根页，按钮重新隐藏。"""
        self._select(self.url_item)
        self.assertIsNone(self._btn().get_attribute('hidden'))
        self.driver.execute_script('kwGoRoot();')
        time.sleep(0.3)
        self.assertTrue(self._btn().get_attribute('hidden') is not None,
                        '回根页后 kwOpenPageBtn 应隐藏')


if __name__ == '__main__':
    unittest.main()
