"""CL074: 软换行拼接 —— 段落 / 列表续行 / 引用折行并成完整单元。

源 md 硬折行（每 ~30 字断行）在旧实现下被渲染成多个 <p>、列表续行掉成 <p> 碎片、
引用块每行一个 bq-line。本组用例钉住拼接口径：
  · 段落：连续非块级起始行并一段；CJK 相邻不插空格、其余补一个空格
  · 列表：`- x` / `1. x` 后 ≥2 空格缩进续行并入同一 <li>
  · 引用：仅当上一行末无句末句读标点时并入上一 .bq-line；裸 `>` 强制分段
"""
import importlib.util
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
GEN = PROJECT / 'html-gen.py'


def _load():
    spec = importlib.util.spec_from_file_location('html_gen_cl074', GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestSoftWrap(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.mod = _load()

    def test_01_paragraph_cjk_joined_without_space(self):
        out = self.mod.md_to_html('第一行文字\n第二行文字\n')
        self.assertEqual(out.count('<p>'), 1, out)
        self.assertIn('<p>第一行文字第二行文字</p>', out)

    def test_02_paragraph_cjk_to_ascii_gets_space(self):
        out = self.mod.md_to_html('直接向\nagent 发送 prompt\n')
        self.assertEqual(out.count('<p>'), 1, out)
        self.assertIn('<p>直接向 agent 发送 prompt</p>', out)

    def test_03_block_start_stops_paragraph(self):
        out = self.mod.md_to_html('段首一行\n## 标题\n正文\n- 列表项\n')
        self.assertIn('<p>段首一行</p>', out)
        self.assertIn('<h2 id="标题">标题</h2>', out)
        self.assertIn('<p>正文</p>', out)
        self.assertIn('<li>列表项</li>', out)

    def test_04_blank_line_separates_paragraphs(self):
        out = self.mod.md_to_html('甲段\n\n乙段\n')
        self.assertEqual(out.count('<p>'), 2, out)

    def test_05_unordered_list_continuation_joins_li(self):
        out = self.mod.md_to_html('- 项一\n  续行内容\n- 项二\n')
        self.assertEqual(out.count('<li>'), 2, out)
        self.assertIn('<li>项一续行内容</li>', out)
        self.assertNotIn('<p>  续行内容</p>', out)
        self.assertNotIn('<p>续行内容</p>', out)

    def test_06_ordered_list_continuation_joins_li(self):
        out = self.mod.md_to_html('1. 第一步\n   说明文字\n2. 第二步\n')
        self.assertEqual(out.count('<li>'), 2, out)
        self.assertIn('<li>第一步说明文字</li>', out)

    def test_07_quote_wrapped_line_merges_into_prev_bq_line(self):
        out = self.mod.md_to_html('> 通过 hermes cli 直接向 Hermes agent\n> 问答完成。\n> 第二句。\n')
        self.assertEqual(out.count('class="bq-line"'), 2, out)
        self.assertIn('<div class="bq-line">通过 hermes cli 直接向 Hermes agent 问答完成。</div>', out)
        self.assertIn('<div class="bq-line">第二句。</div>', out)

    def test_08_quote_sentence_end_punct_keeps_lines_separate(self):
        out = self.mod.md_to_html('> 第一句。\n> 第二句。\n> 第三句。\n')
        self.assertEqual(out.count('class="bq-line"'), 3, out)

    def test_09_bare_gt_forces_break_in_quote(self):
        out = self.mod.md_to_html('> 第一段没有标点\n>\n> 第二段\n')
        self.assertEqual(out.count('class="bq-line"'), 2, out)

    def test_10_list_then_blank_stops_continuation(self):
        out = self.mod.md_to_html('- 项\n\n  段落文字\n')
        self.assertEqual(out.count('<li>'), 1, out)
        self.assertEqual(out.count('<p>'), 1, out)


if __name__ == '__main__':
    unittest.main()
