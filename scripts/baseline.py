#!/usr/bin/env python3
"""渲染基线门禁 —— 模板源码与代表产物的 sha256 钉子（HTML-GEN-CL029）。

来源: daily-checker 转交件 ⑥（「改了模板却没人发现产物漂移」）。
设计取舍:
  - 只钉**可判定的子集**（模板/样式源 + 全部可重建产物），不做全仓哈希 —— 全量会在每次正常重建时全红。
    v1.2（CL032）：子集从「4 模板 + 6 代表产物」扩到全量可 verify 产物；手写页 / 就地重建 / 生成后注入的页
    进 SKIP_PRODUCTS，`--verify` 逐条标注 skip 与理由，不再静默漏过。
  - `--verify` 把「产物是不是当前模板产出的」变成可判：用**从产物回收的参数集**重渲到临时目录比 sha。
    没有这一条，基线只能证明「文件没被改过」，证明不了「产物与模板同源」（v1.1 修的正是这个缺口）。
  - `--update` 默认先 verify；产物落后于模板时**拒绝**重建基线（需 `--force` 越权），
    避免把「模板已前进、产物没重刷」的漂移一次性拍成绿。
  - 只依赖标准库；`--root` 供测试在临时副本上跑，不碰真仓。

用法:
  python3 scripts/baseline.py --check                 # 校验钉子（0 一致 / 1 漂移 / 2 无基线 / 3 损坏）
  python3 scripts/baseline.py --check --json
  python3 scripts/baseline.py --verify                # 重渲比 sha：产物是否由当前模板产出
  python3 scripts/baseline.py --update                # 重建基线（先 verify；落后则拒，--force 越权）
  python3 scripts/baseline.py --check --root /tmp/x   # 在指定根上跑（测试用）
"""
import argparse
import hashlib
import html as H
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE_REL = 'data/_render-baseline.json'

# 钉子子集: 模板/样式源（真值层，含 slide 源）+ 全部「可 verify 的产物」
# v1.2（CL032）: 子集从 10 项扩到全量可重建产物 —— 只钉几个代表页时，别的页停在上古模板也不会红。
SUBSET = [
    'templates/layout-table.html',
    'templates/layout-doc.html',
    'templates/layout-knowledge.html',
    'templates/layout-slide.html',
    'templates/layout-graph.html',
    'templates/style-guide.css',
    'index.html',
    'demos/index.html',
    'demos/demos-index.html',
    'demos/countries.html',
    'demos/provinces.html',
    'demos/table-features-demo.html',
    'demos/hermes-profile-skills-list.html',
    'demos/slide-guide.html',
    'demos/slide-features-demo.html',
    'demos/cli-guide.html',
    'demos/doc-guide.html',
    'demos/table-guide.html',
    'demos/knowledge-guide.html',
    'demos/graph-guide.html',
    'demos/graph-demo.html',
    'demos/graph-detail.html',
    'demos/graph-split-demo.html',
    'demos/graph-shortcut.html',
    'demos/doc-features-demo.html',
    'demos/knowledge-demo.html',
    'demos/drama.html',
    'demos/chaitin.html',
    'demos/cloudwise.html',
]

# --verify 作业表: 产物 → 数据源。title/subtitle/corner/home 全部从产物回收，
# 不在脚本里维护第二份参数副本（参数漂移是 CL002 FIND-002 的老坑）。
TABLE_PRODUCTS = {
    'demos/countries.html': 'data/_countries-data.json',
    'demos/provinces.html': 'data/_provinces-data.json',
    'demos/table-features-demo.html': 'data/_table-features-demo.json',
    'demos/hermes-profile-skills-list.html': 'data/_skills-table-config.json',
}
SLIDE_PRODUCTS = ['demos/slide-guide.html', 'demos/slide-features-demo.html']
# doc 产物没有 md 路径痕迹可回收（产物里只有 basename），走**同目录同名约定**: demos/<name>.html ← demos/<name>.md
DOC_PRODUCTS = [
    'demos/cli-guide.html',
    'demos/doc-guide.html',
    'demos/table-guide.html',
    'demos/knowledge-guide.html',
    'demos/graph-guide.html',
    'demos/doc-features-demo.html',
]
# graph 产物 → JSON 数据源（CL075）：标题/副标题都在 JSON meta 里，无需从产物回收
GRAPH_PRODUCTS = {
    'demos/graph-demo.html': 'data/graph-demo.json',
    'demos/graph-detail.html': 'data/graph-detail.json',
    'demos/graph-split-demo.html': 'data/graph-split-demo.json',
    'demos/graph-shortcut.html': 'data/graph-shortcut.json',
}
# knowledge 产物 → (kb-data, groups)。groups 缺失的页（the-price-you-choose）走 SKIP：
# 它是生成后注入层产物（rx-patch + canonical + w-note），CLI 直渲 != 产物。
KB_PRODUCTS = {
    'demos/knowledge-demo.html': ('data/_demo-kb-data.json', 'data/_demo-groups.json'),
    'demos/drama.html': ('data/_drama-kb-data.json', 'data/_drama-groups.json'),
    'demos/chaitin.html': ('data/_chaitin-kb-data.json', 'data/_chaitin-groups.json'),
    'demos/cloudwise.html': ('data/_cloudwise-kb-data.json', 'data/_cloudwise-groups.json'),
}
# 不可判定型：就地重建 / 手写页 / 生成后注入 ⇒ verify 输出里逐条标注 skip 与理由（不静默漏过）
SKIP_PRODUCTS = {
    'demos/demos-index.html': '就地重建型（demo --rebuild），verify 不判定',
    'demos/index.html': '半手写落地页（demo featured 源），无单源数据可回收',
    'index.html': '手写落地页（仓根），无生成器',
    'demos/the-price-you-choose.html': '生成后注入层产物（rx-patch），CLI 直渲 != 产物',
}

# ── 案例目录产物（CL032 尾项）：demos/<case>/ 下的 doc / table 页 ──
# 有单源的按「同目录同名 md」或显式数据源登记；无源/自建/跳转桩一律进 CASE_SKIP 并带理由，
# 不让「子目录页没有门禁」变成静默漂移面（此前 59 页全无覆盖）。
CASE_DOC_DIRS = ('chaitin', 'cloudwise', 'drama')
CASE_TABLE_PRODUCTS = {
    'demos/drama/daming-timeline-table.html': 'data/_drama-table-daming-timeline.json',
    'demos/drama/history-timeline-table.html': 'data/_drama-table-history-timeline.json',
    'demos/drama/yongzheng-timeline-table.html': 'data/_drama-table-yongzheng-timeline.json',
    'demos/drama/zhuyuanzhang-timeline-table.html': 'data/_drama-table-zhuyuanzhang-timeline.json',
    'demos/drama/history-strategy-table.html': 'data/_drama-table-history-strategy.json',
    'demos/drama/daming-strategy-table.html': 'data/_drama-table-daming-strategy.json',
    'demos/drama/yongzheng-strategy-table.html': 'data/_drama-table-yongzheng-strategy.json',
    'demos/drama/zhuyuanzhang-strategy-table.html': 'data/_drama-table-zhuyuanzhang-strategy.json',
    # 2026-12-04 v3.12（承 daily-checker 转交件）：splitGrid 最小复现，示例页即验收面
    'demos/split-grid-demo.html': 'data/_split-grid-demo.json',
    # 2026-12-04 v3.13（daily-checker 提醒 span≠weight）：跨行 maxCols 不一致的空轨对照
    'demos/split-grid-gap-demo.html': 'data/_split-grid-gap-demo.json',
}
CASE_SKIP = {
    'demos/markdown-spec.html': '改名 doc-features-demo.html 后的旧路径跳转桩',
    'demos/usage-guide.html': '改名 cli-guide.html 后的旧路径跳转桩',
    'demos/slide-demo.html': '改名 slide-features-demo.html 后的旧路径跳转桩',
    'demos/table-actions-demo.html': '并入 table-features-demo.html 后的旧路径跳转桩',
    'demos/chaitin/': 'custom 手写页（stat-box/card），无模板也无单源 JSON',
    'demos/slimdown/': '自建构建链 scripts/build-slimdown.py（非 CLI 直渲；重跑逐字节可复现，已实测 plan/archive 零差异）',
    'demos/the-price-you-choose/': 'doc 页 md 源不在本仓（产物内只有 basename）；01-08 为旧 slug 跳转桩',
}


def case_skip_files(root, jobs=()):
    """把 CASE_SKIP（含目录型）展开成 [(rel, reason)]。

    目录型条目的语义是「该目录下**没有单源、不可重渲**的页」——
    目录里若有可 verify 的产物（如同目录带 .md 的 doc 页），必须在展开时排除，
    否则同一文件既判定又跳过 = 口径矛盾（守卫 test_08 会直接红）。
    """
    jobs = set(jobs)
    out = []
    for key, reason in CASE_SKIP.items():
        if key.endswith('/'):
            d = root / key
            if not d.is_dir():
                continue
            for f in sorted(d.glob('*.html')):
                rel = str(f.relative_to(root))
                if rel not in jobs:
                    out.append((rel, reason))
        else:
            out.append((key, reason))
    return out


def case_doc_products(base=None):
    """demos/<case>/*.md 且同目录同名 html 存在 ⇒ 可重渲。只认 CASE_DOC_DIRS（新目录须显式登记）。"""
    base = base or Path(__file__).resolve().parent.parent
    out = []
    for d in CASE_DOC_DIRS:
        for md in sorted((base / 'demos' / d).glob('*.md')):
            if md.with_suffix('.html').is_file():
                out.append(f'demos/{d}/{md.stem}.html')
    return out


_CASE_DOC = case_doc_products()
# 子集单源：基础清单 + 案例产物（doc 自动列举 + table 显式登记），只算一次，别二次拼 SUBSET
_BASE_SUBSET = SUBSET
SUBSET = _BASE_SUBSET + [r for r in _CASE_DOC + sorted(CASE_TABLE_PRODUCTS) if r not in _BASE_SUBSET]

GITHUB_RE = re.compile(r'<a href="([^"]+)" class="github-corner"')
HOME_RE = re.compile(r'<a class="home-link" href="([^"]+)"')
H1_RE = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
DESC_RE = re.compile(r'<div class="table-desc">(.*?)</div>', re.S)
TITLE_RE = re.compile(r'<title>(.*?)</title>', re.S)
MD_H1_RE = re.compile(r'^#\s+(.*)$', re.M)
KW_TITLE_RE = re.compile(r'<div class="w-title">📚\s*(.*?)</div>', re.S)
KW_SUB_RE = re.compile(r'<div class="sub">(.*?)</div>', re.S)
KW_WELCOME_RE = re.compile(r'<div class="w-sub">(.*?)</div>', re.S)
KW_WELCOME_DEFAULT = '从上方类目选择，浏览整理的知识内容。'


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def snapshot(root):
    files = {}
    for rel in SUBSET:
        p = root / rel
        if not p.is_file():
            files[rel] = {'sha256': None, 'bytes': None, 'reason': 'missing'}
            continue
        rec = {'sha256': sha256_of(p), 'bytes': p.stat().st_size}
        if p.suffix == '.html':
            # 记「参数存在性」（HG-SEC-237）：--verify 的参数是从产物自己回收的，
            # 一旦某次重建把 --github-url/--home-url 漏掉，回收也一起消失、verify 永远绿。
            # 存在性钉子让这种「参数丢失」在 --check 里当场红。
            t = p.read_text(encoding='utf-8', errors='ignore')
            rec['corner'] = bool(GITHUB_RE.search(t))
            rec['home'] = bool(HOME_RE.search(t))
        files[rel] = rec
    return files


def load_baseline(root):
    """返回 (dict|None, err)；err ∈ {None, 'missing', 'corrupt: …'}。"""
    p = root / BASELINE_REL
    if not p.is_file():
        return None, 'missing'
    try:
        return json.loads(p.read_text(encoding='utf-8')), None
    except json.JSONDecodeError as e:
        return None, f'corrupt: {e}'


def _unesc(s):
    return H.unescape(s.replace('<br>', '\n')).strip()


def _plain(s):
    """去标签 + 反转义（产物里回收的标题/欢迎语可能含行内标签）。"""
    return _unesc(re.sub(r'<[^>]+>', '', s))


def _recovered_common(t):
    a = []
    m = GITHUB_RE.search(t)
    if m:
        a.append('--github-url=' + m.group(1))
    m = HOME_RE.search(t)
    if m:
        a.append('--home-url=' + m.group(1))
    return a


def build_jobs(root):
    """[(rel, argv)]：argv 能把该产物重渲出来（不含 -o）。"""
    jobs = []
    for rel, data in {**TABLE_PRODUCTS, **CASE_TABLE_PRODUCTS}.items():
        target = root / rel
        if not target.is_file():
            continue
        t = target.read_text(encoding='utf-8')
        argv = ['table', '-d', data]
        m = H1_RE.search(t)
        if m:
            argv.append('--title=' + _unesc(m.group(1)))
        d = DESC_RE.search(t)
        if d and _unesc(d.group(1)):
            argv.append('--subtitle=' + _unesc(d.group(1)))
        argv += _recovered_common(t)
        jobs.append((rel, argv))
    for rel, data in GRAPH_PRODUCTS.items():
        target = root / rel
        if not target.is_file() or not (root / data).is_file():
            continue
        t = target.read_text(encoding='utf-8')
        jobs.append((rel, ['graph', '-d', data] + _recovered_common(t)))
    for rel in SLIDE_PRODUCTS:
        md = root / Path(rel).with_suffix('.md')
        if (root / rel).is_file() and md.is_file():
            jobs.append((rel, ['slide', '-i', str(md.relative_to(root))]))
    for rel in DOC_PRODUCTS + _CASE_DOC:
        target, md = root / rel, root / Path(rel).with_suffix('.md')
        if not target.is_file() or not md.is_file():
            continue
        t = target.read_text(encoding='utf-8')
        argv = ['doc', '-i', str(Path(rel).with_suffix('.md'))]
        # doc 的标题默认取 md 首个 h1；只在产物 <title> 与之不同时才显式传（不存第二份标题表）
        m, h1 = TITLE_RE.search(t), MD_H1_RE.search(md.read_text(encoding='utf-8'))
        if m and h1 and _plain(m.group(1)) != h1.group(1).strip():
            argv.append('--title=' + _plain(m.group(1)))
        argv += _recovered_common(t)
        jobs.append((rel, argv))
    for rel, (data, groups) in KB_PRODUCTS.items():
        target = root / rel
        if not target.is_file() or not (root / data).is_file():
            continue
        t = target.read_text(encoding='utf-8')
        argv = ['knowledge', '-d', data]
        if groups and (root / groups).is_file():
            argv += ['-g', groups]
        m = KW_TITLE_RE.search(t)
        if m and _plain(m.group(1)):
            argv.append('--title=' + _plain(m.group(1)))
        m = KW_SUB_RE.search(t)
        if m and _plain(m.group(1)):
            argv.append('--subtitle=' + _plain(m.group(1)))
        m = KW_WELCOME_RE.search(t)
        if m and _plain(m.group(1)) and _plain(m.group(1)) != KW_WELCOME_DEFAULT:
            argv.append('--welcome=' + _plain(m.group(1)))
        argv += _recovered_common(t)
        jobs.append((rel, argv))
    return jobs


def cmd_verify(root, as_json=False, quiet=False, keep_temp=False):
    """重渲比 sha。rc: 0 全部一致 / 1 有落后或渲染失败。"""
    cli = root / 'html-gen.py'
    tmpdir = Path(tempfile.mkdtemp(prefix='baseline-verify-'))
    results = []
    for rel, argv in build_jobs(root):
        out = tmpdir / rel.replace('/', '_')
        r = subprocess.run([sys.executable, str(cli)] + argv + ['-o', str(out)],
                           cwd=str(root), capture_output=True, text=True)
        if r.returncode != 0 or not out.is_file():
            results.append({'path': rel, 'status': 'fail', 'detail': r.stderr.strip()[:200]})
            continue
        same = out.read_text(encoding='utf-8') == (root / rel).read_text(encoding='utf-8')
        results.append({'path': rel, 'status': 'current' if same else 'stale',
                        'detail': f'{sha256_of(root / rel)[:12]} vs {sha256_of(out)[:12]}'})
    jobs = {rel for rel, _ in build_jobs(root)}
    for rel, reason in list(SKIP_PRODUCTS.items()) + case_skip_files(root, jobs):
        if (root / rel).is_file():
            results.append({'path': rel, 'status': 'skip', 'detail': reason})
    if not keep_temp:
        shutil.rmtree(tmpdir, ignore_errors=True)      # 临时渲染产物用完即清（--keep-temp 保留排查）
    bad = [x for x in results if x['status'] in ('stale', 'fail')]
    if as_json:
        print(json.dumps({'ok': not bad, 'results': results}, ensure_ascii=False, indent=2))
    elif not quiet:
        for x in results:
            icon = {'current': '✅', 'stale': '❌ 落后', 'fail': '❌ 失败', 'skip': '⏭ 跳过'}[x['status']]
            print(f'{icon:9} {x["path"]:44} {x["detail"]}')
        print('\n产物与当前模板一致' if not bad else
              f'\n{len(bad)} 个产物落后于当前模板 —— 先重刷产物再 --update')
    return 0 if not bad else 1


def _param_regressions(root, fresh):
    """旧基线里 corner/home 为 True、新快照却是 False 的项（HG-SEC-245）。

    为什么必须在 --update 里拦：--verify 的参数从产物回收 ⇒ 漏参重建后 verify 仍然绿，
    若此时照常 --update，新基线会把 `corner: False` 一起写进去，钉子当场被洗白，之后永远抓不到。
    唯一正当的「角标消失」是产品决策（显式去掉 corner），故需 --force 才允许翻。
    """
    base, err = load_baseline(root)
    if base is None:
        return []
    regress = []
    for rel, exp in base.get('files', {}).items():
        act = fresh.get(rel) or {}
        for flag in ('corner', 'home'):
            if exp.get(flag) and act.get(flag) is False:
                regress.append({'path': rel, 'flag': flag})
    return regress


def cmd_update(root, quiet=False, force=False):
    """重建基线。

    verified 的语义（HG-SEC-249）：**这份基线是在 verify 绿、且无参数回归的前提下建立的**。
    因此 force 也跑 verify（force 只解除拒绝，不再是「无条件写 true」）；旧基线若带
    verified=false（上一轮越权建立），普通 --update 一律拒 —— 否则「先 --force 洗成 false、
    再普通 --update」就把钉子彻底洗白，而 --verify 由于参数从产物回收永远抓不到。
    要洗白必须两次显式 --force（第一次真摘角标留 false，第二次 verify 绿 + 无 drops 才回 true）。
    """
    fresh = snapshot(root)
    verify_ok = (cmd_verify(root, quiet=True) == 0)
    drops = _param_regressions(root, fresh)
    old, _ = load_baseline(root)
    if not force:
        if not verify_ok:
            print('❌ 产物落后于当前模板，拒绝重建基线（否则会把漂移拍成绿）。\n'
                  '   先按 --verify 清单重刷产物；确需越权加 --force。', file=sys.stderr)
            return 1
        if drops:
            for d in drops[:5]:
                print(f"❌ {d['path']}: 基线有 {d['flag']}、新快照没有（重建时丢了对应 CLI 参数？）",
                      file=sys.stderr)
            print('   拒绝重建基线：先按产物原参数（--github-url/--home-url）重刷；'
                  '确属产品决策要摘掉角标，加 --force。', file=sys.stderr)
            return 1
        if old and old.get('verified') is False:
            print('❌ 上一份基线是越权建立的（verified=false）—— 角标/首页钉子可能已失效。\n'
                  '   先按原参数重刷产物并核对参数；确认产物无误后再 --force 重建（两次 force 才恢复常态）。',
                  file=sys.stderr)
            return 1
    data = {
        'version': 2,
        'generated': datetime.now().strftime('%Y-%m-%d'),
        'note': 'CL029 渲染基线：改模板/产物后跑 scripts/baseline.py --update（默认先 --verify）',
        'verified': bool(verify_ok and not drops),
        'files': fresh,
    }
    out = root / BASELINE_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if not quiet:
        have = sum(1 for v in fresh.values() if v.get('sha256'))
        print(f'✅ 已重建基线: {out}（钉子 {len(data["files"])} 项 · 实存 {have} 项，'
              f'verified={data["verified"]}）')
    return 0


def cmd_check(root, as_json=False):
    base, err = load_baseline(root)
    if base is None:
        msg = (f'未找到基线文件 {root / BASELINE_REL} —— 先跑 --update 建立基线'
               if err == 'missing' else f'基线文件损坏（{root / BASELINE_REL}）：{err}')
        if as_json:
            print(json.dumps({'ok': False, 'total': len(SUBSET), 'error': msg, 'mismatches': []},
                             ensure_ascii=False))
        else:
            print(f'❌ {msg}', file=sys.stderr)
        return 2 if err == 'missing' else 3

    expected = base.get('files', {})
    actual = snapshot(root)
    mismatches = []
    for rel in SUBSET:
        exp, act = expected.get(rel), actual.get(rel, {})
        if exp is None:
            mismatches.append({'path': rel, 'reason': 'not-in-baseline',
                               'expected': None, 'actual': act.get('sha256')})
        elif act.get('reason') == 'missing':
            if exp.get('sha256') is None:
                # 基线建立时该文件本就不存在（子集允许缺项）⇒ 仍算一致
                continue
            mismatches.append({'path': rel, 'reason': 'missing',
                               'expected': exp.get('sha256'), 'actual': None})
        elif exp.get('sha256') != act.get('sha256'):
            mismatches.append({'path': rel, 'reason': 'changed',
                               'expected': exp.get('sha256'), 'actual': act.get('sha256'),
                               'bytes_expected': exp.get('bytes'), 'bytes_actual': act.get('bytes')})
        # 参数存在性独立核查（HG-SEC-237）：产物字节可能整体换过、也可能只是丢了某个 CLI 参数；
        # --verify 的参数是从产物自己回收的 ⇒ 漏参后回收也消失、永远绿，只有基线里的存在性钉子能抓。
        for flag in ('corner', 'home'):
            if exp.get(flag) and act.get(flag) is False:
                mismatches.append({'path': rel, 'reason': f'param-lost:{flag}',
                                   'expected': True, 'actual': False})

    ok = not mismatches
    # HG-SEC-266：同一产物「内容变了 + 参数丢了」会各记一条 ⇒ 直接用 len(mismatches) 当「漂移 N 项」
    # 会把一件算成两件（实测 2/50 实为 1 件）。对外口径一律按**不同路径**计，判据条数单独报。
    drifted = len({m['path'] for m in mismatches})
    if as_json:
        # HG-SEC-261：verified 必须进机器可读输出，否则越权建立的基线（钉子可能已失效）对巡检不可见。
        print(json.dumps({'ok': ok, 'total': len(SUBSET), 'verified': base.get('verified'),
                          'drifted': drifted, 'mismatches': mismatches},
                         ensure_ascii=False, indent=2))
        return 0 if ok else 1

    for rel in SUBSET:
        hit = next((m for m in mismatches if m['path'] == rel), None)
        if hit:
            print(f"❌ {rel}: {hit['reason']}"
                  + (f" （{str(hit['expected'])[:12]} → {str(hit['actual'])[:12]}）"
                     if hit['reason'] == 'changed' else ''))
        else:
            print(f'✅ {rel}')
    if base.get('verified') is False:
        print('⚠️ 基线为越权建立（verified=false）：角标/首页钉子可能已失效'
              '（确认产物无误后 --force 重建一次即可恢复常态）', file=sys.stderr)
    if ok:
        print(f'\n基线一致: {len(SUBSET)}/{len(SUBSET)}（{root}）')
        return 0
    print(f'\n漂移 {drifted}/{len(SUBSET)} 项'
          + (f'（{len(mismatches)} 条判据）' if len(mismatches) != drifted else '')
          + ' —— 确认产物正确后跑 --update 重建基线', file=sys.stderr)
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog='baseline.py',
        description='渲染基线门禁: 模板源码 + 代表产物的 sha256 钉子（HTML-GEN-CL029）')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--check', action='store_true', help='校验钉子（0/1/2/3）')
    g.add_argument('--verify', action='store_true', help='重渲比 sha：产物是否由当前模板产出')
    g.add_argument('--update', action='store_true',
                   help='重建基线（先 verify + 参数回归拦截；旧基线 verified=false 时拒）')
    ap.add_argument('--root', default=None, help='仓库根（默认本脚本上一级）')
    ap.add_argument('--json', action='store_true', help='机器可读输出')
    ap.add_argument('--force', action='store_true',
                   help='--update 跳过拒绝（仍跑 verify；verified 由 verify 结果与参数回归决定，不强制写 false）')
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--keep-temp', action='store_true', help='--verify 保留临时渲染目录（排查用）')
    args = ap.parse_args(argv)

    root = Path(args.root).resolve() if args.root else ROOT
    if not root.is_dir():
        print(f'❌ 根目录不存在: {root}', file=sys.stderr)
        return 2
    if args.update:
        return cmd_update(root, quiet=args.quiet, force=args.force)
    if args.verify:
        return cmd_verify(root, as_json=args.json, quiet=args.quiet, keep_temp=args.keep_temp)
    return cmd_check(root, as_json=args.json)


if __name__ == '__main__':
    sys.exit(main())
