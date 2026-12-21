"""CL071: knowledge 模板 — 工具栏居中 / sub 单行统计优先 / ⚙️ 嵌入设置面板."""
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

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


class TestKnowledgeCfg(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        opts = Options()
        opts.add_argument('--headless')
        opts.add_argument('--no-sandbox')
        opts.add_argument('--disable-dev-shm-usage')
        cls.driver = webdriver.Chrome(service=chromedriver_service(), options=opts)
        cls.tmp = tempfile.mkdtemp(prefix='cl071-')
        cls.html = _build(cls.tmp)
        import json
        s = cls.html.read_text(encoding='utf-8')
        items = json.loads(re.search(r'const ITEMS\s*=\s*(\[.*?\]);', s, re.S).group(1))
        cls.first = next(i for i in items if i.get('url'))

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def setUp(self):
        self.driver.set_window_size(1440, 900)
        self.driver.get('file://' + str(self.html))
        self.driver.execute_script("try{localStorage.removeItem('html-gen:kw_embed');}catch(e){}")
        self.driver.get('file://' + str(self.html))
        WebDriverWait(self.driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '.kw-sidebar-header .sub')))
        time.sleep(0.3)

    def _js(self, s):
        return self.driver.execute_script(s)

    # ── CL071-1 工具栏与页签栏垂直居中 ──

    def test_01_toolbar_centered_with_tabbar(self):
        r = self._js(
            "var t=document.getElementById('kwToolbar').getBoundingClientRect(),"
            "b=document.getElementById('kwTabBar').getBoundingClientRect();"
            "return {tt:t.top, tc:t.top+t.height/2, bc:b.top+b.height/2};")
        self.assertAlmostEqual(r['tt'], 4, delta=1.0, msg='.kw-toolbar top 应为 4px')
        self.assertLess(abs(r['tc'] - r['bc']), 1.5,
                        f"工具栏应垂直居中于 #kwTabBar: {r}")

    # ── CL071-2 sub 单行 + 统计优先 ──

    def test_02_sub_order(self):
        txt = self._js("return document.querySelector('.kw-sidebar-header .sub').textContent.trim();")
        self.assertEqual(txt, '共 100 条目 · 100 篇 / 8 组 · documents + skills-governance')

    def test_03_sub_single_line_ellipsis(self):
        st = self._js(
            "var s=document.querySelector('.kw-sidebar-header .sub');var cs=getComputedStyle(s);"
            "return {ws:cs.whiteSpace, ov:cs.overflow, to:cs.textOverflow, title:s.title};")
        self.assertEqual(st['ws'], 'nowrap')
        self.assertEqual(st['ov'], 'hidden')
        self.assertEqual(st['to'], 'ellipsis')
        self.assertTrue(st['title'].startswith('共 100 条目'))

    # ── CL071-3 ⚙️ 设置面板 ──

    def test_04_cfg_button_opens_panel(self):
        self.assertIsNotNone(self._js("return document.getElementById('kwCfgBtn');"))
        self.driver.find_element(By.CSS_SELECTOR, '#kwCfgBtn').click()
        self.assertIn('open', self._js("return document.getElementById('kwCfgPanel').className;"))
        # 默认：侧栏/工具栏隐藏（0），宽度跟随条目
        st = self._js(
            "return {s:document.getElementById('kwCfgSidebar').checked,"
            "t:document.getElementById('kwCfgToolbar').checked,"
            "w:document.getElementById('kwCfgWidth').value};")
        self.assertEqual(st, {'s': False, 't': False, 'w': ''})

    def test_05_cfg_changes_frame_src_live(self):
        self._js("window.selectItem(%r, %r);" % (self.first['group'], self.first['title']))
        time.sleep(0.2)
        src0 = self._js("return document.getElementById('contentFrame').src;")
        self.assertIn('sidebar=0', src0)
        self.assertIn('toolbar=0', src0)
        # 勾上侧栏 → applyKwCfg → frame.src 实时更新
        self._js("document.getElementById('kwCfgSidebar').checked=true;window.applyKwCfg();")
        src1 = self._js("return document.getElementById('contentFrame').src;")
        self.assertIn('sidebar=1', src1)
        # 宽度模式 → wide
        self._js("var w=document.getElementById('kwCfgWidth');w.value='wide';window.applyKwCfg();")
        src2 = self._js("return document.getElementById('contentFrame').src;")
        self.assertIn('width=wide', src2)
        saved = self._js("return localStorage.getItem('html-gen:kw_embed');")
        self.assertIn('"sidebar":"1"', saved)
        self.assertIn('"width":"wide"', saved)

    def test_06_cfg_persists_across_reload(self):
        self._js("document.getElementById('kwCfgToolbar').checked=true;"
                 "document.getElementById('kwCfgSidebar').checked=true;window.applyKwCfg();")
        self.driver.get('file://' + str(self.html))
        WebDriverWait(self.driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '.kw-sidebar-header .sub')))
        time.sleep(0.2)
        self._js("window.selectItem(%r, %r);" % (self.first['group'], self.first['title']))
        time.sleep(0.2)
        src = self._js("return document.getElementById('contentFrame').src;")
        self.assertIn('sidebar=1', src)
        self.assertIn('toolbar=1', src)


if __name__ == '__main__':
    unittest.main()
