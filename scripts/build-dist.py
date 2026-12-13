#!/usr/bin/env python3
"""重建 dist/ 交付产物：**先删旧产物再构建**，构建后自检文件名版本 == `__version__`。

为什么要有这个脚本：`dist/` 不是 git 跟踪面（`.gitignore:20`），没人对账时它会静默停留在
很久以前的版本（2026-12-13 实测：源码 3.14，dist 仍是 2026-08-28 的 3.3）。删旧 + 自检
两件事写进同一入口，才能防「新旧产物混放」和「构完不看」。

用法:
  python3 scripts/build-dist.py            # 删旧 + 构建 + 自检
  python3 scripts/build-dist.py --dry-run  # 只打印将删除的文件与构建命令
退出码: 0 成功 / 1 构建失败或版本自检不符 / 2 缺 `build` 模块
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
PY = sys.executable
PATTERNS = ('*.whl', '*.tar.gz')


def source_version() -> str:
    m = re.search(r'^__version__\s*=\s*["\']([\d.]+)["\']',
                  (ROOT / 'html-gen.py').read_text(encoding='utf-8'), re.M)
    if not m:
        sys.exit('❌ html-gen.py 找不到 __version__')
    return m.group(1)


def stale_files():
    out = []
    for pat in PATTERNS:
        out.extend(sorted(DIST.glob(pat)))
    return out


def main() -> int:
    dry = '--dry-run' in sys.argv
    ver = source_version()
    old = stale_files()
    print(f'源码版本 {ver} · dist/ 现有产物 {len(old)} 个')
    for f in old:
        print(('  [dry] 将删除 ' if dry else '  删除 ') + f.name)
    if dry:
        print(f'  [dry] 构建: {PY} -m build --no-isolation --outdir {DIST.relative_to(ROOT)}')
        return 0
    for f in old:
        f.unlink()
    try:
        import build  # noqa: F401
    except ImportError:
        print('❌ 缺 build 模块: python3 -m pip install build（仅构建期需要，非运行时依赖）', file=sys.stderr)
        return 2
    DIST.mkdir(exist_ok=True)
    r = subprocess.run([PY, '-m', 'build', '--no-isolation', '--outdir', str(DIST)], cwd=str(ROOT))
    if r.returncode != 0:
        print('❌ 构建失败', file=sys.stderr)
        return 1
    made = stale_files()
    bad = [f.name for f in made if ver not in f.name]
    print(f'构建完成: {len(made)} 个产物')
    for f in made:
        print('  ' + f.name)
    if bad:
        print(f'❌ 以下产物版本不含 {ver}: {bad}', file=sys.stderr)
        return 1
    print(f'✅ 产物版本自检通过: dist/ 全部 = {ver}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
