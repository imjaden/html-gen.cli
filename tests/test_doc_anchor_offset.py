"""CL059/A7 守卫: doc 页 TOC 锚点跳转后，目标标题不得被 sticky `.doc-header` 压住。

背景（script-miner 2026-12-10 转交件 C1）: `.doc-header{position:sticky;top:0}`（templates/layout-doc.html）
无 `scroll-margin-top` / `scroll-padding-top` 补偿 —— 当 `.doc-main` 成为真实滚动容器时，
点 TOC 锚点后标题落在视口顶部，被 header 压住（修复前实测 coveredPx=58.4px；默认长页滚 window 时
header 随页滚走，故线下演示页看不出来，必须在「容器滚动」形态下才能复现）。

两条断言：
① 静态: 模板必须写 `.doc-main{scroll-padding-top}` 与标题 `scroll-margin-top`，且两值相等（双保险同源）
② 真机: 把 `.doc-main` 限高成滚动容器 → 点锚点 → `coveredPx = headerBottom - targetTop ≤ 2`
"""
import re
import unittest
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

from conftest import chromedriver_service

PROJECT = Path(__file__).resolve().parent.parent
TMPL = PROJECT / 'templates' / 'layout-doc.html'
DEMO = PROJECT / 'demos' / 'doc-features-demo.html'
OFFSET_MIN = 56   # 至少要让出 header 高度（实测 58.5px 含 meta 时更高）


class TestDocAnchorOffsetStatic(unittest.TestCase):
    def setUp(self):
        self.src = TMPL.read_text(encoding='utf-8')

    def _px(self, prop, scope):
        m = re.search(scope + r'\s*\{[^}]*' + prop + r':\s*(\d+)px', self.src, re.S)
        return int(m.group(1)) if m else None

    def test_01_scroll_padding_on_scroll_container(self):
        v = self._px('scroll-padding-top', r'\.doc-main')
        self.assertIsNotNone(v, '.doc-main 缺 scroll-padding-top ⇒ 容器滚动形态下锚点仍被 header 压住')
        self.assertGreaterEqual(v, OFFSET_MIN, f'.doc-main scroll-padding-top={v}px 小于 header 高度')

    def test_02_scroll_margin_on_headings(self):
        m = re.search(r'(\.doc-main\s+h1[^{]*)\{[^}]*scroll-margin-top:\s*(\d+)px', self.src, re.S)
        self.assertIsNotNone(m, '标题选择器缺 scroll-margin-top ⇒ window 滚动形态无补偿')
        self.assertGreaterEqual(int(m.group(2)), OFFSET_MIN,
                                f'标题 scroll-margin-top={m.group(2)}px 小于 header 高度')

    def test_03_both_offsets_agree(self):
        pad = self._px('scroll-padding-top', r'\.doc-main')
        m = re.search(r'scroll-margin-top:\s*(\d+)px', self.src)
        self.assertEqual(pad, int(m.group(1)),
                         'scroll-padding-top 与 scroll-margin-top 应同值（两处漂移等于只修了一半）')


class TestDocAnchorOffsetReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        opts = Options()
        opts.add_argument('--headless')
        opts.add_argument('--no-sandbox')
        opts.add_argument('--disable-dev-shm-usage')
        cls.driver = webdriver.Chrome(service=chromedriver_service(), options=opts)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def _open_container_scroll(self):
        d = self.driver
        d.set_window_size(1280, 800)
        d.get('file://' + str(DEMO))
        WebDriverWait(d, 5).until(EC.presence_of_element_located((By.CSS_SELECTOR, '.doc-body')))
        # 还原「容器内滚动」形态（离线长页默认滚 window，反而盖不住问题）
        d.execute_script("""
          const m = document.querySelector('.doc-main');
          m.style.maxHeight = '70vh'; m.style.overflowY = 'auto';
        """)

    def test_04_anchor_not_covered_by_sticky_header(self):
        d = self.driver
        self._open_container_scroll()
        href = d.execute_script("""
          const a = [...document.querySelectorAll('.doc-toc a')].find(x => x.getAttribute('href') === '#规则');
          if (!a) return null;
          a.click(); return a.getAttribute('href');
        """)
        self.assertIsNotNone(href, '示例页应含 #规则 锚点（doc-features-demo）')
        d.implicitly_wait(0.5)
        covered = d.execute_script("""
          const a = [...document.querySelectorAll('.doc-toc a')].find(x => x.getAttribute('href') === '#规则');
          const t = document.querySelector(a.getAttribute('href'));
          const hdr = document.querySelector('.doc-header').getBoundingClientRect();
          const r = t.getBoundingClientRect();
          return {covered: +(hdr.bottom - r.top).toFixed(1),
                  margin: getComputedStyle(t).scrollMarginTop,
                  pad: getComputedStyle(document.querySelector('.doc-main')).scrollPaddingTop};
        """)
        self.assertLessEqual(covered['covered'], 2,
                             f"锚点跳转后标题仍被 header 压住 coveredPx={covered['covered']} "
                             f"(margin={covered['margin']} pad={covered['pad']})")
        self.assertEqual(covered['margin'], '96px', '标题 scroll-margin-top 未生效')


if __name__ == '__main__':
    unittest.main()
