"""scripts/repo-map.py 的单元测试：纯函数、init 元信息落盘、verify 门禁（不调用 node/git-cloner）。"""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'scripts' / 'repo-map.py'


def _load_script():
    spec = importlib.util.spec_from_file_location('htmlgen_repo_map', SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestRepoMap(unittest.TestCase):

    def setUp(self):
        self.mod = _load_script()

    def test_slugify(self):
        self.assertEqual('answer-me-with-html', self.mod.slugify('answer-me-with-html'))
        self.assertEqual('http-server-cli', self.mod.slugify('http-server.cli'))
        self.assertEqual('repo', self.mod.slugify('  '))

    def test_sanitize_url_strips_credentials(self):
        url = 'https://user:token@github.com/owner/repo.git'
        self.assertEqual('https://github.com/owner/repo.git', self.mod.sanitize_url(url))
        self.assertEqual('', self.mod.sanitize_url(''))

    def test_default_map_config_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'repo'
            cfg = self.mod.default_map_config(repo, 'title', 'sub')
            self.assertEqual(str(repo), cfg['repo'])
        self.assertEqual('function-map.html', cfg['out'])
        self.assertEqual('analysis.json', cfg['analysis'])
        self.assertEqual('features.json', cfg['features'])
        self.assertEqual('meta.json', cfg['meta'])

    def test_check_self_contained(self):
        check = self.mod.check_self_contained
        self.assertEqual([], check('<script>var a=1</script><a href="https://github.com/x/y">x</a>'))
        self.assertTrue(check('<script src="https://cdn.example.com/x.js"></script>'))
        self.assertTrue(check('<link rel="stylesheet" href="https://cdn.example.com/x.css">'))
        self.assertTrue(check('<img src="http://example.com/x.png">'))
        self.assertTrue(check('<style>@import url("https://example.com/a.css");</style>'))

    def test_init_writes_source_info_and_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            repo = tmp / 'repo'
            repo.mkdir()
            reports = tmp / 'reports'
            mod = self.mod
            orig_info, orig_head = mod.git_cloner_info, mod.git_head
            mod.git_cloner_info = lambda q, g='git-cloner': {
                'label': 'answer-me-with-html',
                'github': 'https://user:secret@github.com/QingYunA/answer-me-with-html',
                'path': str(repo),
                'clone_time': '2026-12-25T15:19:44',
                'stats': {'files': 443},
                'tags': ['html'],
                'linked': {'articles': []},
            }
            mod.git_head = lambda r: ('a' * 40, 'main')
            try:
                out_dir, source = mod.init_report('https://github.com/QingYunA/answer-me-with-html',
                                                  reports, subtitle='demo')
            finally:
                mod.git_cloner_info, mod.git_head = orig_info, orig_head

            self.assertEqual(reports / 'answer-me-with-html', out_dir)
            info = json.loads((out_dir / 'source-info.json').read_text(encoding='utf-8'))
            self.assertEqual('https://github.com/QingYunA/answer-me-with-html', info['github'])
            self.assertNotIn('secret', info['github'])
            self.assertEqual('a' * 40, info['revision'])
            self.assertEqual('main', info['branch'])
            cfg = json.loads((out_dir / 'map-config.json').read_text(encoding='utf-8'))
            self.assertEqual(str(repo.resolve()), cfg['repo'])
            self.assertEqual('answer-me-with-html', cfg['title'])
            self.assertEqual('demo', cfg['subtitle'])

    def test_verify_passes_and_detects_external(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'demo'
            out.mkdir()
            for name in ('map-config.json', 'analysis.json', 'features.json', 'topology.json'):
                (out / name).write_text('{}', encoding='utf-8')
            (out / 'topology.html').write_text('<html><body>ok</body></html>', encoding='utf-8')
            (out / 'function-map.html').write_text('<html><body>ok</body></html>', encoding='utf-8')
            (out / 'topology.finalize-summary.json').write_text(json.dumps({
                'ok': True, 'gates': {'validate': 'pass', 'deliver': 'pass',
                                      'check': 'pass', 'browser-check': 'pass'},
            }), encoding='utf-8')
            self.assertEqual([], self.mod.verify_report('demo', Path(tmp)))

            (out / 'function-map.html').write_text(
                '<script src="https://cdn.example.com/x.js"></script>', encoding='utf-8')
            errors = self.mod.verify_report('demo', Path(tmp))
            self.assertTrue(any('外部资源' in e for e in errors))

    def test_build_requires_understanding_layer(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'demo'
            out.mkdir()
            (out / 'map-config.json').write_text(json.dumps({'repo': str(Path(tmp))}), encoding='utf-8')
            with self.assertRaises(self.mod.PipelineError):
                self.mod.build_report('demo', Path(tmp), Path('/nonexistent/archify.mjs'),
                                      Path('/nonexistent/code-function'))


if __name__ == '__main__':
    unittest.main()
