"""B3 体积门禁 + B1/B2 首屏骨架守卫（首屏加载体验，2026-12-22）。

三件事：
1. gzip 预算：模板（6 件）与抽样产物（4 件）各一条上限，阈值 = 落地当时实测 +30%
   —— 防「悄悄长胖」；超限时先问「这 30% 是被谁吃掉的」，再决定提预算还是瘦身。
2. 骨架静态存在：table 模板 3 行 `<tr class="skel-row">` + `aria-busy` + `statTotal` 初值「…」，
   knowledge 模板侧栏/页签骨架 + 「加载中」文案；断言用 class token（正则按词匹配），
   不写精确串 —— 加个动画类或改个宽度类不该让用例失配。
3. 产物同款存在：模板改了忘重渲时，「产物里没有骨架」这条先红（模板/产物双源守卫）。

预算口径：`len(gzip.compress(data, 9))`（与 `gzip -c9 | wc -c` 同量级，实测误差 ≤ 20B）。
"""
import gzip
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / 'templates'

# 模板 gzip 预算（B 落地时实测 × 1.3，向上取整到 K）
TEMPLATE_BUDGET = {
    'layout-table.html': 43_000,      # 实测 32,962
    'layout-knowledge.html': 18_000,  # 实测 14,071
    'layout-doc.html': 12_300,        # 实测 9,407
    'layout-slide.html': 11_600,      # 实测 8,905
    'style-guide.css': 4_100,         # 实测 3,086
    'layout-graph.html': 29_000,      # 实测 22,059（CL090 classic 外壳后重钉；此前 16,114）
}

# 抽样产物 gzip 预算（同上口径；覆盖 A 型表 / C 型知识库 / 大表）
PRODUCT_BUDGET = {
    'demos/countries.html': 88_000,                 # 实测 66,906（195 行 × 18 列）
    'demos/hermes-profile-skills-list.html': 59_000,  # 实测 45,238
    'demos/knowledge-demo.html': 36_000,            # 实测 26,928
    'demos/graph-demo.html': 34_000,                # 实测 25,804（CL090 classic 外壳后重钉；此前 20,000）
    'demos/graph-shortcut.html': 34_000,            # 实测 25,830（CL090 classic 外壳后重钉；此前 19,869）
}


def _gz_bytes(path: Path) -> int:
    return len(gzip.compress(path.read_bytes(), 9))


def _has_class_token(html: str, token: str) -> bool:
    """按 class token 词边界匹配（`skel-row` 不得命中 `skel-row-x`）。"""
    return re.search(r'class="[^"]*\b' + re.escape(token) + r'\b[^"]*"', html) is not None


class TestPageWeight(unittest.TestCase):
    def test_01_template_gz_budget(self):
        for name, budget in TEMPLATE_BUDGET.items():
            path = TPL / name
            self.assertTrue(path.exists(), f'模板缺失: templates/{name}')
            got = _gz_bytes(path)
            self.assertLessEqual(
                got, budget,
                f'templates/{name} gz {got}B 超预算 {budget}B '
                f'（预算 = 落地实测 +30%；先查是谁长胖的，再决定提预算或瘦身）')

    def test_02_product_gz_budget(self):
        for rel, budget in PRODUCT_BUDGET.items():
            path = ROOT / rel
            self.assertTrue(path.exists(), f'抽样产物缺失: {rel}')
            got = _gz_bytes(path)
            self.assertLessEqual(
                got, budget,
                f'{rel} gz {got}B 超预算 {budget}B（预算 = 落地实测 +30%）')


class TestFirstPaintSkeleton(unittest.TestCase):
    def test_03_table_template_static_skeleton(self):
        html = (TPL / 'layout-table.html').read_text(encoding='utf-8')
        # 3 行静态骨架 tr（class token 断言）
        self.assertGreaterEqual(
            len(re.findall(r'<tr class="[^"]*\bskel-row\b', html)), 3,
            'layout-table.html 缺 3 行静态骨架 <tr class="skel-row">')
        self.assertTrue(_has_class_token(html, 'skel'),
                        'layout-table.html 骨架行缺 .skel 占位条')
        # tbody 首绘带 aria-busy，render() 里翻 false
        self.assertRegex(html, r'<tbody[^>]*aria-busy="true"',
                         'layout-table.html 的 tbody 缺 aria-busy="true"')
        self.assertIn("setAttribute('aria-busy', 'false')", html,
                      'render() 未把 aria-busy 翻回 false')
        # statTotal 初值不是 0
        m = re.search(r'id="statTotal">([^<]*)<', html)
        self.assertIsNotNone(m, 'layout-table.html 找不到 #statTotal 节点')
        self.assertNotEqual(m.group(1).strip(), '0',
                            '#statTotal 首绘初值仍是 0（应显示「…」，由 render() 回填）')

    def test_04_knowledge_template_static_skeleton(self):
        html = (TPL / 'layout-knowledge.html').read_text(encoding='utf-8')
        self.assertTrue(_has_class_token(html, 'is-loading'),
                        'layout-knowledge.html 缺 .is-loading 加载态类')
        self.assertTrue(_has_class_token(html, 'skel'),
                        'layout-knowledge.html 缺 .skel 占位条')
        self.assertIn('加载中', html, 'layout-knowledge.html 缺「加载中」文案')
        self.assertRegex(html, r'id="kwSectionsContainer"[^>]*aria-busy="true"',
                         'layout-knowledge.html 的 #kwSectionsContainer 缺 aria-busy="true"')
        self.assertIn("remove('kw-skel', 'is-loading')", html,
                      'renderSidebar() 未清掉首屏骨架类')

    def test_05_products_carry_skeleton(self):
        """模板改了忘重渲时先红（模板/产物双源守卫）。"""
        cases = [
            'demos/countries.html',
            'demos/table-features-demo.html',
            'demos/knowledge-demo.html',
            'demos/drama.html',
        ]
        for rel in cases:
            path = ROOT / rel
            self.assertTrue(path.exists(), f'产物缺失: {rel}')
            html = path.read_text(encoding='utf-8')
            self.assertTrue(_has_class_token(html, 'skel'),
                            f'{rel} 未带首屏骨架（.skel）—— 改模板后需重渲产物')
            self.assertIn('aria-busy', html,
                          f'{rel} 未带 aria-busy —— 改模板后需重渲产物')

    def test_06_no_blocking_external_assets(self):
        """自包含单文件红线：模板 head 内零同步 <script src>，CSS 只有可内联的 style-guide.css。"""
        for name in ('layout-table.html', 'layout-knowledge.html',
                     'layout-doc.html', 'layout-slide.html', 'layout-graph.html'):
            html = (TPL / name).read_text(encoding='utf-8')
            head = html.split('</head>', 1)[0]
            self.assertNotIn('<script src', head, f'{name} head 内新增了同步外链脚本')
            self.assertNotRegex(head, r'<link[^>]+href="https?://',
                                f'{name} head 内引用了外部样式资源')
        css = (TPL / 'style-guide.css').read_text(encoding='utf-8')
        self.assertNotRegex(css, r'@import\s', 'style-guide.css 不得 @import 外部样式')
        self.assertNotRegex(css, r'url\(\s*["\']?https?://', 'style-guide.css 不得引外部 url()')


if __name__ == '__main__':
    unittest.main()
