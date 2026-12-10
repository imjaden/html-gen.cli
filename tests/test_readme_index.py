"""CL057/A3 守卫: `documents/README.md §三` 索引 ⇄ `documents/*.md` 实物双向闭合。

背景: `hm check readme ①` 的校验面就是 `## 三、` ~ `## 四、` 区间的首列文件名 ——
2026-12 之前该节不存在，检查器退化成全文比对，于是 10 个根级文档长期「缺索引」而无人察觉。
本用例把「事后被 hm 查出」提前成「提交即拦」：新增/删除根级 `documents/*.md` 必须同步 §三 一行。

失败信息必须指名「缺哪条 / 多哪条 / 修复动作」，不允许只说集合不等。
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / 'documents'
README = DOCS / 'README.md'

# 与 hm-check 同口径: 只取 §三 区间（`## 四、` 之前），只看首列反引号文件名
SEC_START = '## 三、'
SEC_END = '## 四、'
ROW_RE = re.compile(r'^\|\s*`([^`]+)`', re.M)


def _index_rows() -> list:
    """README §三 区间内每行的首列文件名（保持文件顺序）。"""
    text = README.read_text(encoding='utf-8')
    if SEC_START not in text:
        raise AssertionError(
            f'{README.relative_to(ROOT)} 缺「{SEC_START}」节 —— hm check readme ① 会退化成全文比对；'
            f'补一节根级文档索引表（首列 `文件名.md`）'
        )
    body = text.split(SEC_START, 1)[1]
    if SEC_END in body:
        body = body.split(SEC_END, 1)[0]
    return ROW_RE.findall(body)


class TestReadmeIndex(unittest.TestCase):
    def test_01_section_exists_with_rows(self):
        rows = _index_rows()
        self.assertGreater(len(rows), 0,
                           f'{README.relative_to(ROOT)} §三 表格为空 —— 至少列出根级文档全量')

    def test_02_index_matches_root_docs(self):
        """§三 首列集合 == documents/*.md（排除 README.md）集合。"""
        actual = {f.name for f in DOCS.glob('*.md') if f.name != 'README.md'}
        indexed = set(_index_rows())
        missing = sorted(actual - indexed)
        extra = sorted(indexed - actual)
        msg = []
        if missing:
            msg.append(f'缺索引 {len(missing)} 条: {missing} ⇒ 在 §三 表末补行 `| `{missing[0]}` | <type> | <说明> | <行数> |`')
        if extra:
            msg.append(f'多余索引 {len(extra)} 条: {extra} ⇒ 文档已删/改名，删对应行')
        self.assertFalse(msg, f'{README.relative_to(ROOT)} §三 与实物不一致 —— ' + '；'.join(msg))

    def test_03_titles_point_to_existing_type(self):
        """每行声明的 type 必须与实物 frontmatter 的 type 一致（防「表里写 reference、文件是 summary」）。"""
        bad = []
        for name in _index_rows():
            f = DOCS / name
            if not f.is_file():
                continue  # 由 test_02 报「多余索引」
            declared = None
            text = README.read_text(encoding='utf-8')
            for line in text.splitlines():
                m = re.match(r'^\|\s*`' + re.escape(name) + r'`\s*\|\s*([^|]+?)\s*\|', line)
                if m:
                    declared = m.group(1).strip()
                    break
            head = f.read_text(encoding='utf-8')[:600]
            m2 = re.search(r'^type:\s*(\S+)', head, re.M)
            real = m2.group(1) if m2 else None
            # docs-index.md 等生成物可能无 frontmatter ⇒ 只在双方都有时比对
            if declared and real and declared != real:
                bad.append(f'{name}: 表 type={declared} / 文件 type={real}')
        self.assertFalse(bad, '§三 类型列与文件 frontmatter 不一致 ⇒ 改表或改文件（勿只改一处）: ' + '；'.join(bad))


if __name__ == '__main__':
    unittest.main()
