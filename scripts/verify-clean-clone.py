#!/usr/bin/env python3
"""verify-clean-clone.py — 干净克隆端到端验收（CL049 判据的可复跑固化）

背景: `src/` 被 .gitignore，干净克隆没有包目录 ⇒ 直接 `pip install .` 必失败（设计使然）。
本脚本把「克隆 → build-package.py → venv 可编辑安装 → 版本自检 → 全量测试」一次跑完，
让 CL049 的验收判据不再依赖人肉记忆；回归时一眼看出断在哪一步。

用法:
    python3 scripts/verify-clean-clone.py            # 全流程（约 2–3 分钟）
    python3 scripts/verify-clean-clone.py --no-tests  # 只验安装链（快）
    python3 scripts/verify-clean-clone.py --keep      # 保留临时目录便于排查

退出码: 0 全通过 · 1 有步骤失败 · 2 环境缺失（git / python）
"""
import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

# 解释器选择: 套件依赖 py3.12 环境（系统 python3 3.9 建的 venv 缺 PEP660 支持，`pip install -e` 会失败）
_PREFER = ['/opt/homebrew/Caskroom/miniconda/base/envs/py3.12/bin/python3', sys.executable]

ROOT = pathlib.Path(__file__).resolve().parent.parent


def step(title, ok, detail=""):
    mark = '✅' if ok else '❌'
    print(f'{mark} {title}' + (f' — {detail}' if detail else ''))
    return ok


def run(cmd, cwd, timeout=900):
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)


def main():
    ap = argparse.ArgumentParser(description='干净克隆端到端验收')
    ap.add_argument('--python', default=os.environ.get('HG_PY') or _PREFER[0]
                    if pathlib.Path(_PREFER[0]).exists() else sys.executable,
                    help='用于建 venv 的解释器（默认 py3.12，可用 $HG_PY 覆盖）')
    ap.add_argument('--no-tests', action='store_true', help='跳过全量测试')
    ap.add_argument('--keep', action='store_true', help='保留临时目录')
    a = ap.parse_args()

    if shutil.which('git') is None:
        print('❌ 未找到 git', file=sys.stderr)
        return 2

    tmp = pathlib.Path(tempfile.mkdtemp(prefix='hg-clean-clone-'))
    clone = tmp / 'clone'
    print(f'工作目录: {tmp}')
    print(f'解释器: {a.python}（venv 与测试都用它）')

    results = []
    try:
        # 1) 干净克隆
        r = run(['git', 'clone', '--quiet', str(ROOT), str(clone)], ROOT)
        results.append(step('git clone 干净副本', r.returncode == 0, r.stderr.strip()[:120]))

        # 2) 设计不变量: 克隆里没有 src/（gitignore 产物）
        results.append(step('克隆内 src/ 缺失（设计不变量）', not (clone / 'src').exists(),
                            'src/ 存在 = 它被提交了，双源漂移风险' if (clone / 'src').exists() else ''))

        # 3) 生成包目录
        r = run([a.python, 'scripts/build-package.py'], clone)
        has_src = (clone / 'src' / 'html_gen').exists()
        results.append(step('build-package.py 生成 src/html_gen', r.returncode == 0 and has_src,
                            (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else ''))

        # 4) 可编辑安装 + 版本自检
        venv = tmp / 'venv'
        r = run([a.python, '-m', 'venv', str(venv)], clone)
        pip = venv / 'bin' / 'pip'
        r2 = run([str(pip), 'install', '-q', '-e', '.'], clone) if r.returncode == 0 else r
        ver = run([str(venv / 'bin' / 'html-gen'), 'version'], clone) if r2.returncode == 0 else None
        ver_out = (ver.stdout or '').strip().splitlines()[0] if ver and ver.stdout else ''
        m_src = re.search(r'__version__\s*=\s*"([^"]+)"', (ROOT / 'html-gen.py').read_text(encoding='utf-8'))
        src_ver = m_src.group(1) if m_src else ''
        results.append(step('pip install -e .', r2.returncode == 0,
                            (r2.stderr or '').strip().splitlines()[-1][:120] if r2.returncode else ''))
        results.append(step(f'安装态版本 == __version__ ({src_ver})',
                            bool(ver_out) and src_ver in ver_out, ver_out or '无输出'))

        # 5) 全量测试
        if not a.no_tests:
            r = run([a.python, '-m', 'pytest', 'tests/', '-q', '-n', '4'], clone)
            tail = (r.stdout or '').strip().splitlines()[-1] if r.stdout else ''
            ok = r.returncode == 0 and ' failed' not in (r.stdout or '')
            results.append(step('克隆内全量测试', ok, tail))
    finally:
        if a.keep:
            print(f'临时目录保留: {tmp}')
        else:
            shutil.rmtree(tmp, ignore_errors=True)

    print(f'\n结论: {sum(results)}/{len(results)} 通过')
    if not all(results):
        print('⚠️ 有步骤失败 —— CL049 判据不成立，先看上面哪一步断了')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
