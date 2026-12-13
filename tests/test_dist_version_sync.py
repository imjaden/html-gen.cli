"""CL061/A2 守卫: `dist/` 交付产物版本必须等于 `html-gen.py` 的 `__version__`。

背景（http-server.cli 2026-12-13 转交件）：源码早到 3.14，`dist/` 里躺着 2026-08-28 构建的
`html_gen_cli-3.3`（差 11 个小版本），任何人都不知道「装到手上的是哪一版」。
根因不是构建失败，而是**没有守卫** —— 构建一次，之后源码随便涨，dist 无人对账。

判据（三条，任一破即红）:
  ① dist/ 非空：至少一个 .whl 或 .tar.gz
  ② dist/ 内**全部**产物版本 == 源码版本（残留旧版本也算红 ⇒ 钉住「先删旧再构建」）
  ③ 守卫自身有鉴别力：拿 3.3 假文件名喂同一个解析器，必须判不等（反例自证，防守卫写成恒真）
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'html-gen.py'
DIST = ROOT / 'dist'

RE_SRC_VER = re.compile(r'^__version__\s*=\s*["\']([\d.]+)["\']', re.M)
RE_ARTIFACT = re.compile(r'^html_gen_cli-([\d.]+?)(?:-[a-z0-9]+)*\.(?:whl|tar\.gz)$')


def source_version(path: Path = SOURCE) -> str:
    m = RE_SRC_VER.search(path.read_text(encoding='utf-8'))
    if not m:
        raise AssertionError(f'{path.name} 里找不到 __version__（版本号唯一来源被改动？）')
    return m.group(1)


def artifact_version(name: str):
    """产物文件名 → 版本；不是本包产物 → None（`.whl` 带 -py3-none-any 段，`.tar.gz` 不带）。"""
    m = RE_ARTIFACT.match(name)
    return m.group(1) if m else None


def dist_versions(dist: Path = DIST) -> dict:
    out = {}
    if not dist.is_dir():
        return out
    for f in sorted(dist.iterdir()):
        v = artifact_version(f.name)
        if v is not None:
            out[f.name] = v
    return out


class TestDistVersionSync(unittest.TestCase):
    def test_01_dist_has_artifacts(self):
        # 干净克隆常态: dist/ 被 .gitignore 忽略 ⇒ 目录不存在。此时「未构建」不等于「版本漂移」，
        # 应 skip 而不是红（否则任何人在新克隆上跑套件都先红一次，CL049 的判据被这条误伤）。
        if not DIST.exists():
            self.skipTest('dist/ 未构建（gitignore，干净克隆常态）—— 发布前跑 `python3 scripts/build-dist.py`')
        arts = dist_versions()
        self.assertTrue(arts,
                        'dist/ 存在但无 .whl/.tar.gz —— 交付面为空；先跑 `python3 scripts/build-dist.py`')

    def test_02_all_artifacts_match_source(self):
        src = source_version()
        arts = dist_versions()
        bad = {n: v for n, v in arts.items() if v != src}
        self.assertFalse(bad, (
            f'源码 __version__={src}，但 dist/ 有 {len(bad)} 个产物版本对不上: '
            + '；'.join(f'{n} → {v}' for n, v in bad.items())
            + ' ⇒ 跑 `python3 scripts/build-dist.py`（会先删旧产物再构建）'
        ))

    def test_03_parser_has_discrimination(self):
        """反例自证: 旧版本文件名必须被判为「不等」，否则本守卫是恒真的摆设。"""
        cases = {
            'html_gen_cli-3.3-py3-none-any.whl': '3.3',
            'html_gen_cli-3.3.tar.gz': '3.3',
            'html_gen_cli-3.14-py3-none-any.whl': '3.14',
        }
        for name, expect in cases.items():
            self.assertEqual(artifact_version(name), expect, f'解析失败: {name}')
            if expect != source_version():
                self.assertNotEqual(artifact_version(name), source_version(),
                                    f'判别失效: {name} 应被判为与源码版本不等')
        self.assertIsNone(artifact_version('unrelated-1.0.tar.gz'), '非本包产物应返回 None')


class TestGeneratorStamp(unittest.TestCase):
    """产物内 `<meta name="generator">` 三处一致的第三处：版本段与戳段都不能漂。

    口径来源 `html-gen.py::_template_stamp`：`html-gen v<__version__>+tpl<sha8(模板文件)>`。
    · 版本段 ≠ `__version__` ⇒ 产物没随版本重建（发版漏刷）
    · 戳段 ∉ 当前五个模板的 sha8 集合 ⇒ 模板改了但产物没重生成（下游页壳据此判「要不要重刷」）
    """

    TPL_DIR = ROOT / 'templates'
    RE_GEN = re.compile(r'<meta name="generator" content="html-gen v([\d.]+)\+tpl([0-9a-f]{8}|unknown)">')

    @classmethod
    def setUpClass(cls):
        cls.products = {}
        for p in sorted(list((ROOT / 'demos').glob('*.html')) + list((ROOT / 'demos').glob('*/*.html'))):
            # 冻结副本排除: demos/slimdown 自 SCRIPT-MINER-CL389 起真源在 script-miner，
            # 本仓不得重建（.githooks/pre-commit 拦截）；其页面停在 v3.8 是**预期**，不是漂移。
            if p.relative_to(ROOT).as_posix().startswith('demos/slimdown/'):
                continue
            m = cls.RE_GEN.search(p.read_text(encoding='utf-8', errors='ignore'))
            if m:
                cls.products[p.relative_to(ROOT).as_posix()] = m.groups()
        cls.stamps = {f'{f.stem}': __import__('hashlib').sha256(f.read_bytes()).hexdigest()[:8]
                      for f in cls.TPL_DIR.glob('*') if f.suffix in ('.html', '.css')}

    def test_01_products_carry_stamp(self):
        self.assertGreater(len(self.products), 20,
                           f'只找到 {len(self.products)} 个带 generator 戳的产物 —— 重建链是否断？')

    def test_02_version_segment_matches_source(self):
        src = source_version()
        bad = {k: v[0] for k, v in self.products.items() if v[0] != src}
        self.assertFalse(bad, (
            f'源码 __version__={src}，但 {len(bad)} 个产物戳段版本对不上（发版漏刷产物）: '
            + '；'.join(f'{k} → v{v}' for k, v in list(bad.items())[:6])
            + ' ⇒ 重跑 `demo --rebuild` + `scripts/build-dist.py`'))

    def test_03_tpl_segment_matches_current_templates(self):
        cur = set(self.stamps.values())
        bad = {k: v[1] for k, v in self.products.items() if v[1] not in cur}
        self.assertFalse(bad, (
            f'{len(bad)} 个产物的模板戳不在当前模板 sha8 集合内（模板改了但产物没重生成）: '
            + '；'.join(f'{k} → tpl{v}' for k, v in list(bad.items())[:6])
            + f' ⇒ 当前模板戳 {sorted(cur)}'))


if __name__ == '__main__':
    unittest.main()
