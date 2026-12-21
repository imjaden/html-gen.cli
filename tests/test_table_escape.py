"""CL073: 表格切格认 `\\|` 转义（且反引号内 `|` 不当分隔）+ 列数对齐表头。"""
import importlib.util
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
GEN = PROJECT / 'html-gen.py'


def _load():
    spec = importlib.util.spec_from_file_location('html_gen_cl073', GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestTableEscape(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.mod = _load()

    def test_01_escaped_pipe_in_code_span_keeps_three_cols(self):
        md = ('| 要素 | 参数 | 作用 |\n'
              '|:--|:--|:--|\n'
              '| session title | `-r <id\\|title>` | 指定目标会话 |\n')
        out = self.mod.md_to_html(md)
        self.assertEqual(out.count('<th>'), 3)
        rows = [r for r in out.split('<tr>') if '<td>' in r]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].count('<td>'), 3, out)
        self.assertIn('<code>-r <id|title></code>', out)
        self.assertIn('<td>指定目标会话</td>', out)

    def test_02_unescaped_pipe_inside_backticks_not_split(self):
        md = ('| a | b | c |\n'
              '|:--|:--|:--|\n'
              '| 1 | `x|y` | 3 |\n')
        out = self.mod.md_to_html(md)
        self.assertIn('<code>x|y</code>', out)
        row = [r for r in out.split('<tr>') if '<td>' in r][0]
        self.assertEqual(row.count('<td>'), 3, out)

    def test_03_escaped_pipe_outside_code(self):
        md = ('| a | b |\n'
              '|:--|:--|\n'
              '| A\\|B | c |\n')
        out = self.mod.md_to_html(md)
        self.assertIn('<td>A|B</td>', out)
        row = [r for r in out.split('<tr>') if '<td>' in r][0]
        self.assertEqual(row.count('<td>'), 2, out)

    def test_04_extra_cells_truncated_to_header_width(self):
        md = ('| a | b | c |\n'
              '|:--|:--|:--|\n'
              '| 1 | 2 | 3 | 4 | 5 |\n')
        out = self.mod.md_to_html(md)
        row = [r for r in out.split('<tr>') if '<td>' in r][0]
        self.assertEqual(row.count('<td>'), 3, out)
        self.assertNotIn('<td>4</td>', out)

    def test_05_short_row_padded_to_header_width(self):
        md = ('| a | b | c |\n'
              '|:--|:--|:--|\n'
              '| 1 |\n')
        out = self.mod.md_to_html(md)
        row = [r for r in out.split('<tr>') if '<td>' in r][0]
        self.assertEqual(row.count('<td>'), 3, out)

    def test_06_normal_table_unchanged(self):
        md = ('| 名 | 值 |\n'
              '|:--|:--|\n'
              '| x | 1 |\n'
              '| y | 2 |\n')
        out = self.mod.md_to_html(md)
        self.assertEqual(out.count('<th>'), 2)
        self.assertEqual(out.count('<tr>'), 3)   # thead 1 + 2 数据行
        self.assertIn('<td>x</td>', out)

    def test_07_header_with_escaped_pipe(self):
        md = ('| a\\|b | c |\n'
              '|:--|:--|\n'
              '| 1 | 2 |\n')
        out = self.mod.md_to_html(md)
        self.assertIn('<th>a|b</th>', out)
        self.assertEqual(out.count('<th>'), 2)


if __name__ == '__main__':
    unittest.main()
