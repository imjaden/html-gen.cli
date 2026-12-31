#!/usr/bin/env python3
"""仓库分析流水线 —— git-cloner 元信息 + code-function 功能地图 + Archify 拓扑图（固化为脚本）。

把 competitive/skills/archify-fun-map/SKILL.md 的手工编排固化为一组可复跑子命令：
  init     用 git-cloner info 取元信息/本地路径，建报告目录与 map-config.json
  analyze  跑 code-function analyze.mjs，产出 analysis.json + analysis-summary.json
  build    跑 archify finalize + code-function render，产出 topology.html + function-map.html
  verify   检查产物齐全、拓扑门禁通过、HTML 自包含（无外链脚本/样式/图片）
  all      init → analyze →（若已有 topology.json/features.json）build

理解层（topology.json / features.json / meta.json）由 Agent 按源码证据编写，
脚本只负责确定性步骤与验收；目标仓库全程只读。

用法:
  python3 scripts/repo-map.py init <query> [--slug SLUG] [--title T] [--subtitle S]
  python3 scripts/repo-map.py analyze <slug>
  python3 scripts/repo-map.py build <slug>
  python3 scripts/repo-map.py verify <slug>
  python3 scripts/repo-map.py all <query> [--slug SLUG] [--title T] [--subtitle S]

示例:
  python3 scripts/repo-map.py init https://github.com/QingYunA/answer-me-with-html
  python3 scripts/repo-map.py analyze answer-me-with-html
  # 编写 competitive/reports/answer-me-with-html/{topology,features,meta}.json
  python3 scripts/repo-map.py build answer-me-with-html
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPORTS_DIR = ROOT / 'competitive' / 'reports'
DEFAULT_ARCHIFY_CLI = Path.home() / 'CodeSpace/git-cloner/tt-a1i-archify/archify/bin/archify.mjs'
DEFAULT_CODE_FUNCTION_HOME = Path.home() / 'CodeSpace/git-cloner/lyp1278471473-code-function'

# 外部资源引用（自包含铁律）：只查脚本/样式/图片/iframe 等加载型引用，不限制 <a href> 超链接。
_EXTERNAL_RESOURCE_PATTERNS = [
    re.compile(r'<script\b[^>]*\bsrc\s*=\s*["\']https?://', re.I),
    re.compile(r'<link\b[^>]*\bhref\s*=\s*["\']https?://', re.I),
    re.compile(r'<img\b[^>]*\bsrc\s*=\s*["\']https?://', re.I),
    re.compile(r'<iframe\b[^>]*\bsrc\s*=\s*["\']https?://', re.I),
    re.compile(r'@import\s+(?:url\()?\s*["\']?https?://', re.I),
]


class PipelineError(Exception):
    """流水线可预期错误（打印消息后按退出码返回）。"""


def slugify(text):
    """报告目录名：小写、保留字母数字与连字符。"""
    slug = re.sub(r'[^a-z0-9]+', '-', (text or '').strip().lower()).strip('-')
    return slug or 'repo'


def sanitize_url(url):
    """去除 URL 中的 userinfo（凭证），保留协议/主机/路径。"""
    if not url:
        return ''
    parts = urlsplit(url)
    netloc = parts.hostname or ''
    if parts.port:
        netloc = f'{netloc}:{parts.port}'
    return urlunsplit((parts.scheme, netloc, parts.path, '', ''))


def run_cmd(cmd, cwd=None, env=None, capture=False):
    """执行外部命令；返回 CompletedProcess，失败时抛 PipelineError。"""
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=merged_env,
        text=True,
        capture_output=capture,
    )
    if proc.returncode != 0:
        detail = ''
        if capture:
            detail = ((proc.stdout or '') + (proc.stderr or '')).strip()
        raise PipelineError(f'命令失败 (rc={proc.returncode}): {" ".join(map(str, cmd))}'
                            + (f'\n{detail}' if detail else ''))
    return proc


def resolve_tool(explicit, env_key, default):
    """工具路径解析：显式参数 > 环境变量 > 默认值。"""
    value = explicit or os.environ.get(env_key) or str(default)
    return Path(value).expanduser()


def git_cloner_info(query, git_cloner='git-cloner'):
    """调用 git-cloner info --json，返回 data 字典。"""
    exe = git_cloner
    if not Path(exe).exists():
        exe = shutil.which('git-cloner') or str(Path.home() / '.local/bin/git-cloner')
    if not Path(exe).exists():
        raise PipelineError('找不到 git-cloner（可用 --git-cloner 指定路径）')
    proc = run_cmd([exe, 'info', query, '--json'], capture=True)
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise PipelineError(f'git-cloner info --json 输出无法解析: {exc}') from exc
    if not payload.get('success') or not payload.get('data'):
        raise PipelineError(f'git-cloner info 失败: {payload.get("error") or "无数据"}')
    return payload['data']


def git_head(repo):
    """目标仓库当前 HEAD（40 位 sha）与分支；非 git 目录返回空串。"""
    try:
        sha = run_cmd(['git', '-C', str(repo), 'rev-parse', 'HEAD'], capture=True).stdout.strip()
        branch = run_cmd(['git', '-C', str(repo), 'rev-parse', '--abbrev-ref', 'HEAD'],
                         capture=True).stdout.strip()
        return sha, branch
    except PipelineError:
        return '', ''


def default_map_config(repo, title, subtitle=''):
    """code-function 渲染配置（路径相对 config 所在目录，repo 用绝对路径）。"""
    return {
        'repo': str(repo),
        'title': title,
        'subtitle': subtitle,
        'out': 'function-map.html',
        'analysis': 'analysis.json',
        'features': 'features.json',
        'meta': 'meta.json',
    }


def init_report(query, reports_dir, slug=None, title=None, subtitle='',
                git_cloner='git-cloner'):
    """init 阶段：取元信息、建目录、写 source-info.json 与 map-config.json。"""
    info = git_cloner_info(query, git_cloner)
    repo = Path(info.get('path', '')).expanduser()
    if not repo.exists():
        raise PipelineError(f'本地仓库不存在: {repo}（先跑 git-cloner clone）')
    repo = repo.resolve()
    label = info.get('label') or repo.name
    slug = slug or slugify(label)
    out_dir = Path(reports_dir) / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    sha, branch = git_head(repo)
    github = sanitize_url(info.get('github', ''))
    source = {
        'slug': slug,
        'label': label,
        'github': github,
        'local_path': str(repo),
        'clone_time': info.get('clone_time', ''),
        'branch': branch or (info.get('branches') or {}).get('default', ''),
        'commit': sha,
        'revision': sha,
        'stats': info.get('stats') or {},
        'tags': info.get('tags') or [],
        'linked': info.get('linked') or {},
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'generator': 'scripts/repo-map.py',
    }
    (out_dir / 'source-info.json').write_text(
        json.dumps(source, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    cfg_path = out_dir / 'map-config.json'
    if not cfg_path.exists():
        cfg = default_map_config(repo, title or label, subtitle)
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        cfg_state = '已写入'
    else:
        cfg_state = '已存在（未覆盖）'

    print(f'✅ init: {slug} → {out_dir}')
    print(f'   repo: {repo} @ {sha[:12] or "?"} ({branch or "?"})')
    print(f'   map-config.json {cfg_state}')
    return out_dir, source


def _report_dir(slug, reports_dir):
    out_dir = Path(reports_dir) / slug
    if not (out_dir / 'map-config.json').exists():
        raise PipelineError(f'报告目录未初始化: {out_dir}（先跑 init）')
    return out_dir


def _load_map_config(out_dir):
    cfg = json.loads((out_dir / 'map-config.json').read_text(encoding='utf-8'))
    repo = Path(cfg.get('repo', ''))
    if not repo.exists():
        raise PipelineError(f'map-config.json 指向的 repo 不存在: {repo}')
    return cfg


def analyze_report(slug, reports_dir, code_function_home):
    """analyze 阶段：运行 code-function 静态扫描。"""
    out_dir = _report_dir(slug, reports_dir)
    cfg = _load_map_config(out_dir)
    analyze = Path(code_function_home) / 'scripts' / 'analyze.mjs'
    if not analyze.exists():
        raise PipelineError(f'找不到 code-function analyze.mjs: {analyze}')
    run_cmd(
        ['node', str(analyze), str(Path(cfg['repo']).resolve()),
         '--out', str(out_dir / (cfg.get('analysis') or 'analysis.json')),
         '--config', str(out_dir / 'map-config.json')],
        cwd=out_dir,
    )
    summary = out_dir / 'analysis-summary.json'
    if not summary.exists():
        raise PipelineError(f'扫描未产出 analysis-summary.json: {summary}')
    print(f'✅ analyze: {out_dir / "analysis-summary.json"}')
    return out_dir


def check_self_contained(html_text):
    """返回命中的外部资源引用模式列表（空列表 = 自包含）。"""
    hits = []
    for pattern in _EXTERNAL_RESOURCE_PATTERNS:
        if pattern.search(html_text):
            hits.append(pattern.pattern)
    return hits


def verify_report(slug, reports_dir):
    """verify 阶段：产物齐全 + 拓扑门禁 + HTML 自包含。"""
    out_dir = Path(reports_dir) / slug
    required = ['map-config.json', 'analysis.json', 'features.json',
                'topology.json', 'topology.html', 'function-map.html']
    errors = []
    for name in required:
        path = out_dir / name
        if not path.exists() or path.stat().st_size == 0:
            errors.append(f'缺少产物: {name}')

    summary_path = out_dir / 'topology.finalize-summary.json'
    if summary_path.exists():
        try:
            summary = json.loads(summary_path.read_text(encoding='utf-8'))
            if not summary.get('ok'):
                errors.append('topology.finalize-summary.json: ok != true')
            gates = summary.get('gates') or {}
            failed = [k for k, v in gates.items() if v != 'pass']
            if failed:
                errors.append(f'拓扑门禁未通过: {failed}')
        except json.JSONDecodeError as exc:
            errors.append(f'topology.finalize-summary.json 解析失败: {exc}')
    else:
        errors.append('缺少拓扑门禁回执: topology.finalize-summary.json')

    for name in ('topology.html', 'function-map.html'):
        path = out_dir / name
        if not path.exists():
            continue
        hits = check_self_contained(path.read_text(encoding='utf-8'))
        if hits:
            errors.append(f'{name} 含外部资源引用: {hits}')

    if errors:
        for err in errors:
            print(f'❌ {err}', file=sys.stderr)
        return errors

    for name in ('topology.html', 'function-map.html'):
        size = (out_dir / name).stat().st_size
        print(f'✅ verify: {name} ({size:,} B)')
    print(f'✅ verify: {slug} 通过（产物齐全 / 门禁通过 / 自包含）')
    return []


def build_report(slug, reports_dir, archify_cli, code_function_home):
    """build 阶段：archify finalize → code-function render → verify。"""
    out_dir = _report_dir(slug, reports_dir)
    cfg = _load_map_config(out_dir)
    repo = Path(cfg['repo']).resolve()
    for name in ('topology.json', 'features.json'):
        if not (out_dir / name).exists():
            raise PipelineError(f'缺少理解层文件 {name}（需按源码证据编写后再 build）')
    if not Path(archify_cli).exists():
        raise PipelineError(f'找不到 archify CLI: {archify_cli}')
    render = Path(code_function_home) / 'scripts' / 'render.mjs'
    if not render.exists():
        raise PipelineError(f'找不到 code-function render.mjs: {render}')

    run_cmd(
        ['node', str(archify_cli), 'finalize', 'architecture',
         'topology.json', 'topology.html',
         '--repo-root', str(repo), '--quality', 'showcase', '--json'],
        cwd=out_dir,
        env={'ARCHIFY_UPDATE_CHECK_DISABLED': '1'},
    )
    print('✅ finalize: topology.html')
    run_cmd(['node', str(render), 'map-config.json'], cwd=out_dir)
    print('✅ render: function-map.html')

    errors = verify_report(slug, reports_dir)
    if errors:
        raise PipelineError(f'verify 未通过（{len(errors)} 项）')
    return out_dir


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='仓库分析流水线：git-cloner 元信息 + code-function 功能地图 + Archify 拓扑图')
    parser.add_argument('--reports-dir', default=str(DEFAULT_REPORTS_DIR),
                        help='报告输出根目录（默认 competitive/reports）')
    parser.add_argument('--archify-cli', default=None,
                        help='archify.mjs 路径（默认 env ARCHIFY_CLI 或 git-cloner 克隆路径）')
    parser.add_argument('--code-function-home', default=None,
                        help='code-function 目录（默认 env CODEFUNCTION_HOME 或 git-cloner 克隆路径）')
    parser.add_argument('--git-cloner', default='git-cloner', help='git-cloner 可执行文件')

    sub = parser.add_subparsers(dest='command', required=True)

    p_init = sub.add_parser('init', help='取元信息并建报告目录')
    p_init.add_argument('query', help='git-cloner 查询（URL / owner/repo / 本地名）')
    p_init.add_argument('--slug', default=None)
    p_init.add_argument('--title', default=None)
    p_init.add_argument('--subtitle', default='')

    p_analyze = sub.add_parser('analyze', help='运行 code-function 静态扫描')
    p_analyze.add_argument('slug')

    p_build = sub.add_parser('build', help='finalize 拓扑 + render 功能地图 + verify')
    p_build.add_argument('slug')

    p_verify = sub.add_parser('verify', help='校验产物与自包含')
    p_verify.add_argument('slug')

    p_all = sub.add_parser('all', help='init → analyze →（有理解层文件时）build')
    p_all.add_argument('query')
    p_all.add_argument('--slug', default=None)
    p_all.add_argument('--title', default=None)
    p_all.add_argument('--subtitle', default='')

    args = parser.parse_args(argv)
    reports_dir = Path(args.reports_dir).expanduser()
    archify_cli = resolve_tool(args.archify_cli, 'ARCHIFY_CLI', DEFAULT_ARCHIFY_CLI)
    code_function_home = resolve_tool(args.code_function_home, 'CODEFUNCTION_HOME',
                                      DEFAULT_CODE_FUNCTION_HOME)

    try:
        if args.command == 'init':
            init_report(args.query, reports_dir, args.slug, args.title, args.subtitle,
                        args.git_cloner)
        elif args.command == 'analyze':
            analyze_report(args.slug, reports_dir, code_function_home)
        elif args.command == 'build':
            build_report(args.slug, reports_dir, archify_cli, code_function_home)
        elif args.command == 'verify':
            errors = verify_report(args.slug, reports_dir)
            return 1 if errors else 0
        elif args.command == 'all':
            out_dir, _ = init_report(args.query, reports_dir, args.slug, args.title,
                                     args.subtitle, args.git_cloner)
            slug = out_dir.name
            analyze_report(slug, reports_dir, code_function_home)
            if (out_dir / 'topology.json').exists() and (out_dir / 'features.json').exists():
                build_report(slug, reports_dir, archify_cli, code_function_home)
            else:
                print(f'ℹ️ 理解层文件未就绪：请编写 {out_dir}/topology.json、features.json、meta.json 后跑 build {slug}')
    except PipelineError as exc:
        print(f'❌ {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
