"""CL070: doc 模板顶部引用折叠 + CL069 产物无 <p>&gt;</p>.

- 顶部引用块 >4 行：只显前 3 行 + 第 4 行「…点击查看完整引用」可点开（去掉 doc-quote-collapsed）
- 顶部单行引用溢出：单行省略（doc-quote-one clampable），点击 toggle expanded
"""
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

LONG = '这是一句很长的引用文字，用来验证单行省略加点点点的效果，' * 8


def _build(md_text, tmpdir, name):
    md = Path(tmpdir) / (name + '.md')
    out = Path(tmpdir) / (name + '.html')
    md.write_text(md_text, encoding='utf-8')
    r = subprocess.run([sys.executable, str(GEN), 'doc', '-i', str(md), '-o', str(out), '--title', 'Q'],
                       cwd=str(PROJECT), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return out


class TestDocTopQuote(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        opts = Options()
        opts.add_argument('--headless')
        opts.add_argument('--no-sandbox')
        opts.add_argument('--disable-dev-shm-usage')
        cls.driver = webdriver.Chrome(service=chromedriver_service(), options=opts)
        cls.tmp = tempfile.mkdtemp(prefix='cl070-')
        cls.html6 = _build('> 第一句。\n>\n> 第二句。\n> 第三句。\n> 第四句。\n> 第五句。\n> 第六句。\n\n## 正文\n\n段落\n', cls.tmp, 'q6')
        cls.html4 = _build('> 甲。\n> 乙。\n> 丙。\n> 丁。\n\n## 正文\n\n段落\n', cls.tmp, 'q4')
        cls.html1 = _build('> ' + LONG + '\n\n## 正文\n\n段落\n', cls.tmp, 'q1')

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def setUp(self):
        self.driver.set_window_size(1280, 800)

    def _load(self, path):
        self.driver.get('file://' + str(path))
        WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.CSS_SELECTOR, '.doc-body')))
        time.sleep(0.15)

    def _q(self):
        return self.driver.execute_script(
            "var b=document.getElementById('docBody');return b?b.firstElementChild:null;")

    # ── CL069: 无 <p>&gt;</p>，引用合成一块 ──

    def test_01_no_empty_gt_paragraph(self):
        raw = self.html6.read_text(encoding='utf-8')
        self.assertNotIn('<p>&gt;</p>', raw)
        self.assertEqual(raw.count('<blockquote>'), 1)  # 顶部 6 行合成一个 blockquote

    def test_02_six_lines_single_blockquote(self):
        self._load(self.html6)
        n = self.driver.execute_script(
            "return document.querySelectorAll('#docBody blockquote')[0].querySelectorAll('.bq-line').length;")
        self.assertEqual(n, 6)

    # ── CL070: >4 行折叠 ──

    def test_03_gt4_collapsed(self):
        self._load(self.html6)
        cls = self.driver.execute_script(
            "return document.querySelector('#docBody blockquote').className;")
        self.assertIn('doc-quote-collapsed', cls)
        vis = self.driver.execute_script(
            "var ls=[...document.querySelectorAll('#docBody blockquote .bq-line')];"
            "return ls.filter(function(e){return getComputedStyle(e).display!=='none';}).length;")
        self.assertEqual(vis, 3, '折叠态只应显示前 3 行')
        more = self.driver.execute_script(
            "var m=document.querySelector('#docBody blockquote .bq-more');"
            "return m?{t:m.textContent,d:getComputedStyle(m).display}:null;")
        self.assertIsNotNone(more)
        self.assertEqual(more['d'], 'block')
        self.assertIn('点击查看完整引用', more['t'])

    def test_04_click_more_expands(self):
        self._load(self.html6)
        self.driver.find_element(By.CSS_SELECTOR, '#docBody blockquote .bq-more').click()
        vis = self.driver.execute_script(
            "var ls=[...document.querySelectorAll('#docBody blockquote .bq-line')];"
            "return ls.filter(function(e){return getComputedStyle(e).display!=='none';}).length;")
        self.assertEqual(vis, 6)
        cls = self.driver.execute_script(
            "return document.querySelector('#docBody blockquote').className;")
        self.assertNotIn('doc-quote-collapsed', cls)

    def test_05_four_lines_not_collapsed(self):
        self._load(self.html4)
        cls = self.driver.execute_script(
            "return document.querySelector('#docBody blockquote').className;")
        self.assertNotIn('doc-quote-collapsed', cls)
        self.assertIsNone(self.driver.execute_script(
            "return document.querySelector('#docBody blockquote .bq-more');"))

    # ── CL070: 单行溢出 ──

    def test_06_single_long_line_clamped_and_toggles(self):
        self._load(self.html1)
        st = self.driver.execute_script(
            "var q=document.querySelector('#docBody blockquote');var ln=q.querySelector('.bq-line');"
            "return {cls:q.className, sw:ln.scrollWidth, cw:ln.clientWidth};")
        self.assertIn('doc-quote-one', st['cls'])
        self.assertIn('clampable', st['cls'])
        self.assertGreater(st['sw'], st['cw'] + 1, '单行应溢出触发省略')
        self.driver.find_element(By.CSS_SELECTOR, '#docBody blockquote .bq-line').click()
        cls = self.driver.execute_script(
            "return document.querySelector('#docBody blockquote').className;")
        self.assertIn('expanded', cls)
        self.driver.find_element(By.CSS_SELECTOR, '#docBody blockquote .bq-line').click()
        cls = self.driver.execute_script(
            "return document.querySelector('#docBody blockquote').className;")
        self.assertNotIn('expanded', cls)


if __name__ == '__main__':
    unittest.main()
