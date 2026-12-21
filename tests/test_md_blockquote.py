"""CL069: markdown 引用块解析 — 连续 `>` 行聚成一块、裸 `>` 只作分段。

回归背景: 旧实现只认 `line.startswith('> ')`，裸 `>`（引用块内空行的合法 markdown 写法）
掉进 else 被 escape 成 `<p>&gt;</p>` 噪声；连续引用行也被逐行拆成多个 `<blockquote>`。
"""
import importlib.util
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
GEN = PROJECT / 'html-gen.py'


def _load():
    spec = importlib.util.spec_from_file_location('html_gen_cl069', GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestMdBlockquote(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.mod = _load()

    def test_01_bare_gt_not_rendered_as_paragraph(self):
        """裸 `>` 行不再输出 <p>&gt;</p>。"""
        out = self.mod.md_to_html("> 第一句。\n>\n> 第二句。\n")
        self.assertNotIn('&gt;</p>', out)
        self.assertNotIn('<p>&gt;</p>', out)

    def test_02_consecutive_lines_merge_one_blockquote(self):
        """连续 `>` 行合为一个 <blockquote>，每行一个 .bq-line。"""
        out = self.mod.md_to_html("> 第一句。\n>\n> 第二句。\n> 第三句。\n")
        self.assertEqual(out.count('<blockquote>'), 1)
        self.assertEqual(out.count('class="bq-line"'), 3)
        self.assertIn('<div class="bq-line">第一句。</div>', out)
        self.assertIn('<div class="bq-line">第三句。</div>', out)

    def test_03_only_bare_gt_emits_nothing(self):
        """整块都是裸 `>` ⇒ 不产出任何引用/段落噪声。"""
        out = self.mod.md_to_html(">\n>\n\n正文\n")
        self.assertNotIn('<blockquote>', out)
        self.assertNotIn('&gt;', out)
        self.assertIn('<p>正文</p>', out)

    def test_04_single_line_quote_uses_bq_line(self):
        """单行引用统一走 .bq-line（doc 模板折叠逻辑据此计数）。"""
        out = self.mod.md_to_html("> 仅一句。\n")
        self.assertIn('<blockquote><div class="bq-line">仅一句。</div></blockquote>', out)

    def test_05_callout_single_line_kept(self):
        """原有单行 Callout（> **Note:** …）行为不变。"""
        out = self.mod.md_to_html("> **Note:** 提示信息\n")
        self.assertIn('<blockquote class="callout note">', out)
        self.assertIn('<strong>Note:</strong>', out)
        self.assertIn('提示信息', out)

    def test_06_blank_line_breaks_blockquote(self):
        """空行隔开的两组 `>` 各自成块（不合并）。"""
        out = self.mod.md_to_html("> 甲。\n\n> 乙。\n")
        self.assertEqual(out.count('<blockquote>'), 2)


if __name__ == '__main__':
    unittest.main()
