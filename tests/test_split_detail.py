"""回归测试: 表格分栏（demo 索引）—— 单列左表 / 详情链接可点 / 行高亮按 data-idx（CL018）。"""
import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from conftest import chromedriver_service

PROJECT = Path(__file__).resolve().parent.parent
GEN = PROJECT / 'html-gen.py'
INDEX = PROJECT / 'demos' / 'demos-index.html'


class TestSplitDetail(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        opts = Options()
        opts.add_argument('--headless=new')
        opts.add_argument('--no-sandbox')
        opts.add_argument('--disable-dev-shm-usage')
        cls.driver = webdriver.Chrome(service=chromedriver_service(), options=opts)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def setUp(self):
        self.driver.set_window_size(1440, 900)

    def _load(self, path):
        self.driver.get('file://' + str(path))
        WebDriverWait(self.driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '.data-table')))
        time.sleep(0.3)
        self.driver.execute_script('localStorage.clear();')
        self.driver.get('file://' + str(path))
        WebDriverWait(self.driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '#tbody tr')))

    # ── demo 索引页 ──

    def test_01_row_click_opens_split(self):
        self._load(INDEX)
        rows = self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')
        self.assertGreater(len(rows), 0)
        self.assertIn('clickable', rows[0].get_attribute('class'))
        rows[0].click()
        time.sleep(0.4)
        self.assertTrue(self.driver.execute_script('return !!window.splitActive'))

    def test_02_split_table_only_title_column(self):
        self._load(INDEX)
        self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')[0].click()
        time.sleep(0.4)
        ths = [t.text.strip() for t in self.driver.find_elements(By.CSS_SELECTOR, '#thead th')]
        # 序号是行号工具列（showIndex），数据列只保留标题
        self.assertEqual([t for t in ths if t != '序号'], ['标题'])

    def test_03_detail_link_clickable(self):
        self._load(INDEX)
        # 点「人选天选论」那行（标题含 renxuan 案例）
        for tr in self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr'):
            if '人选天选论' in tr.text:
                tr.click()
                break
        time.sleep(0.4)
        body = self.driver.find_element(By.ID, 'splitPreviewBody')
        links = body.find_elements(By.CSS_SELECTOR, 'a')
        self.assertTrue(links, '详情面板应有可点击链接')
        self.assertTrue(any(l.get_attribute('href').endswith('the-price-you-choose.html') for l in links))
        # 不应出现被转义的字面 <a
        self.assertNotIn('<a ', body.text)
        # 标签仍成对渲染（标题/模板/文档链接 全字段）
        self.assertIn('文档链接', body.text)

    def test_04_active_row_highlight(self):
        self._load(INDEX)
        target = None
        for tr in self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr'):
            if '人选天选论' in tr.text:
                target = tr
                break
        self.assertIsNotNone(target)
        expected_idx = target.get_attribute('data-idx')
        target.click()
        time.sleep(0.4)
        active = self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr.split-active')
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0].get_attribute('data-idx'), expected_idx)
        self.assertIn('人选天选论', active[0].text)

    # ── 跨页高亮（分页 ≥2 页）──

    def test_05_highlight_on_second_page(self):
        tmp = Path(tempfile.mkdtemp(prefix='_tmp_split_'))
        data = {
            'columns': [
                {'key': 'name', 'label': '名称', 'preview': True, 'width': '200px'},
                {'key': 'n', 'label': '值', 'type': 'number'},
            ],
            'data': [{'name': f'行{i:02d}', 'n': i} for i in range(31)],
            'options': {'pageSize': 10, 'clickMode': 'split'},
        }
        dfile = tmp / 'd.json'
        dfile.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        out = tmp / 'out.html'
        r = subprocess.run(['python3', str(GEN), 'table', '-d', str(dfile), '-o', str(out), '--quiet'],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)

        self._load(out)
        self.driver.execute_script('goPage(2);')
        time.sleep(0.4)
        rows = self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')
        self.assertEqual(rows[0].get_attribute('data-idx'), '10')
        rows[0].click()
        time.sleep(0.4)
        active = self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr.split-active')
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0].get_attribute('data-idx'), '10')
        self.assertIn('行10', active[0].text)

    # ── escape:false（HTML）列的「取文本」口径（CL048 守卫）──

    def test_06_html_column_split_header_is_plain_text(self):
        """标题列存 HTML 时，分栏标题必须是纯文本，不能露出 `<a href=...>` 原文。"""
        tmp = Path(tempfile.mkdtemp(prefix='_tmp_split_'))
        data = {
            'columns': [
                {'key': 'name', 'label': '名称', 'escape': False, 'preview': True, 'width': '220px'},
                {'key': 'note', 'label': '备注', 'escape': False},
            ],
            'data': [
                {'name': '<a href="a1.html" target="_blank" rel="noopener">★ 甲 案例</a>',
                 'note': '<b>粗</b>'},
                {'name': '<a href="a2.html" target="_blank" rel="noopener">乙 案例</a>',
                 'note': 'plain'},
            ],
            'options': {'clickMode': 'split'},
        }
        dfile = tmp / 'd.json'
        dfile.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        out = tmp / 'out.html'
        r = subprocess.run(['python3', str(GEN), 'table', '-d', str(dfile), '-o', str(out), '--quiet'],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)

        self._load(out)
        self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')[0].click()
        time.sleep(0.4)
        head = self.driver.find_element(By.CSS_SELECTOR, '#splitPreviewHeader').text
        self.assertIn('★ 甲 案例', head)
        self.assertNotIn('<', head, f'分栏标题露出标签: {head!r}')
        self.assertNotIn('href', head, f'分栏标题露出属性: {head!r}')

    def test_07_html_column_not_searchable_by_markup(self):
        """搜 `href` 不得命中任何行（HTML 列按纯文本参与搜索）。"""
        tmp = Path(tempfile.mkdtemp(prefix='_tmp_split_'))
        data = {
            'columns': [
                {'key': 'name', 'label': '名称', 'escape': False, 'preview': True, 'width': '220px'},
                {'key': 'note', 'label': '备注'},
            ],
            'data': [
                {'name': '<a href="a1.html">甲</a>', 'note': 'x'},
                {'name': '<a href="a2.html">乙</a>', 'note': 'y'},
            ],
            'options': {'clickMode': 'split'},
        }
        dfile = tmp / 'd.json'
        dfile.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        out = tmp / 'out.html'
        r = subprocess.run(['python3', str(GEN), 'table', '-d', str(dfile), '-o', str(out), '--quiet'],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)

        self._load(out)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')), 2)
        self.driver.execute_script(
            "var i=document.getElementById('searchInput'); i.value='href';"
            "i.dispatchEvent(new Event('input',{bubbles:true}));")
        time.sleep(0.6)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')), 0,
                         '搜 href 命中说明 HTML 列被当纯串匹配')
        self.driver.execute_script(
            "var i=document.getElementById('searchInput'); i.value='甲';"
            "i.dispatchEvent(new Event('input',{bubbles:true}));")
        time.sleep(0.6)
        self.assertEqual(len(self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')), 1,
                         'HTML 列的可见文本仍应可搜')


class TestHtmlColumnTextContract(unittest.TestCase):
    """CL048 静态守卫：escape:false 列存 HTML，所有取文本路径必须走 plainCellText/cellTextFor。"""

    def setUp(self):
        self.tpl = (PROJECT / 'templates' / 'layout-table.html').read_text(encoding='utf-8')

    def test_helper_exists(self):
        self.assertIn('function plainCellText(col, v)', self.tpl)

    def test_split_header_uses_plain_text(self):
        self.assertIn('escapeHtml(plainCellText(titleCol', self.tpl)

    def test_search_uses_cell_text_for(self):
        self.assertIn('cellTextFor(colByKey[k], row[k])', self.tpl)
        self.assertNotIn("String(row[k] || '').toLowerCase().indexOf(q)", self.tpl,
                         '搜索退回了裸 String()，HTML 列会被标记串命中')

    def test_csv_uses_cell_text_for(self):
        self.assertIn('var v = cellTextFor(c, row[c.key]);', self.tpl)

class TestChipAndIndexContract(unittest.TestCase):
    """CL049: 筛选标签统一 chip 语法 + 序号列默认开且页内编号。"""

    def setUp(self):
        self.tpl = (PROJECT / 'templates' / 'layout-table.html').read_text(encoding='utf-8')

    def test_tab_btn_is_chip(self):
        """`.tab-btn` 对齐 1acl Task 列表 chip：6px 圆角、选中实心 cobalt-600。"""
        self.assertNotIn('border-radius:6px 6px 0 0', self.tpl, '仍是「仅上圆角 tab」形态')
        self.assertIn('.tab-btn.active { background:var(--cobalt-600); color:#fff;', self.tpl)

    def test_fb_chip_shares_chip_grammar(self):
        """`.fb-chip` 与 `.tab-btn` 同一语法：6px 圆角 + 实心选中（不再是 9999px 胶囊）。"""
        seg = self.tpl[self.tpl.index('.fb-chip {'):self.tpl.index('.fb-count {')]
        self.assertIn('border-radius:6px', seg)
        self.assertNotIn('9999px', seg)
        self.assertIn('.fb-chip.active { background:var(--cobalt-600);', self.tpl)

    def test_show_index_default_on(self):
        """序号列默认开（`showIndex: false` 才关）。"""
        self.assertIn('const showIndex = !(OPTIONS && OPTIONS.showIndex === false);', self.tpl)

    def test_index_is_per_page(self):
        """序号按页内 1..N 计数，不是全表连续。"""
        self.assertIn("(pi + 1) + '</td>'", self.tpl)
        self.assertNotIn("(rowIdx + 1) + '</td>'", self.tpl)


    def test_col_index_num_style_pinned(self):
        """序号列样式钉子（2026-11-30 与 /demos/drama/history-strategy-table.html 对拍一致）：
        `.col-index-num { text-align:center; color:#6b7280; font-size:0.72rem; }`
        + th `width:42px`。/demos/drama/ 案例与 countries 等页共用同一实现，改主题变量时这条会先红。
        """
        self.assertIn('.col-index-num { text-align:center; color:#6b7280; font-size:0.72rem; }', self.tpl,
                      '序号列样式块漂移（drama 案例与全局必须同源）')
        self.assertIn("'<th class=" + '"col-index-num" style="width:42px">序号</th>' + "'", self.tpl,
                      '序号表头宽度 42px 应固定')


class TestIndexAndSplitChromeLive(unittest.TestCase):
    """CL049 真机：页内序号 + 分栏时标题行控件隐藏/恢复。"""

    @classmethod
    def setUpClass(cls):
        opts = Options()
        opts.add_argument('--headless=new')
        opts.add_argument('--no-sandbox')
        opts.add_argument('--disable-dev-shm-usage')
        cls.driver = webdriver.Chrome(service=chromedriver_service(), options=opts)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def setUp(self):
        self.driver.set_window_size(1440, 900)

    def _wait_rows(self):
        WebDriverWait(self.driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '#tbody tr')))

    def test_01_index_column_first_and_per_page(self):
        tmp = Path(tempfile.mkdtemp(prefix='_tmp_idx_'))
        data = {
            'columns': [{'key': 'name', 'label': '名称', 'preview': True}],
            'data': [{'name': f'行{i:02d}'} for i in range(25)],
            'options': {'pageSize': 10, 'clickMode': 'split'},
        }
        dfile = tmp / 'd.json'
        dfile.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        out = tmp / 'out.html'
        r = subprocess.run(['python3', str(GEN), 'table', '-d', str(dfile), '-o', str(out), '--quiet'],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)

        self.driver.get('file://' + str(out))
        self._wait_rows()
        # 未声明 showIndex 也应出现序号列，且是第 1 列
        heads = [th.text.strip() for th in self.driver.find_elements(By.CSS_SELECTOR, '#thead th')]
        self.assertEqual(heads[0], '序号', f'首列应为序号, got {heads}')
        first = self.driver.find_element(By.CSS_SELECTOR, '#tbody tr td')
        self.assertEqual(first.text.strip(), '1')

        self.driver.execute_script('goPage(2);')
        time.sleep(0.4)
        rows = self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')
        self.assertEqual(rows[0].get_attribute('data-idx'), '10', 'data-idx 仍是全表下标')
        self.assertEqual(rows[0].find_elements(By.CSS_SELECTOR, 'td')[0].text.strip(), '1',
                         '第 2 页序号应从 1 开始（页内编号）')

    def test_02_split_hides_header_controls(self):
        self.driver.get('file://' + str(INDEX))
        self._wait_rows()
        time.sleep(0.3)
        self.driver.execute_script('localStorage.clear();')
        self.driver.get('file://' + str(INDEX))
        self._wait_rows()
        # 注意：Selenium execute_script 不会隐式返回表达式值，必须显式 return
        visible = "return (() => {const ids=['searchInput','exportBtn','fsBtn','ratioBtn','colToggleBtn'];const o={};" \
                  "ids.forEach(id=>{const e=document.getElementById(id);o[id]=e?getComputedStyle(e).display:'missing'});" \
                  "const d=document.querySelector('.table-desc');o['table-desc']=d?getComputedStyle(d).display:'missing';" \
                  "return JSON.stringify(o);})()"
        before = json.loads(self.driver.execute_script(visible))
        self.assertNotEqual(before['searchInput'], 'none', '分栏前搜索框应可见')

        self.driver.find_elements(By.CSS_SELECTOR, '#tbody tr')[0].click()
        time.sleep(0.5)
        self.assertTrue(self.driver.execute_script('return !!window.splitActive'))
        after = json.loads(self.driver.execute_script(visible))
        for key in ('searchInput', 'exportBtn', 'fsBtn', 'ratioBtn', 'colToggleBtn', 'table-desc'):
            self.assertEqual(after[key], 'none', f'分栏时应隐藏 {key}, got {after[key]}')
        # 左侧拖拽条与统计 pill 保留
        self.assertNotEqual(
            self.driver.execute_script("return getComputedStyle(document.querySelector('.split-drag')).display"),
            'none', '拖拽分隔条应保留')
        self.assertNotEqual(
            self.driver.execute_script("return getComputedStyle(document.getElementById('statTotal')).display"),
            'none', '统计 pill 应保留')

        self.driver.execute_script('closeSplit();')
        time.sleep(0.4)
        restored = json.loads(self.driver.execute_script(visible))
        self.assertNotEqual(restored['searchInput'], 'none', '关闭分栏后搜索框应恢复')


if __name__ == '__main__':
    unittest.main()
