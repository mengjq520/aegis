#!/usr/bin/env python3
"""Read-only safety check for generated-output cleanup."""
from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path


def input_data() -> dict:
    data = json.load(sys.stdin)
    return data.get('tool_input') or data


def safe_cleanup(data: dict) -> None:
    cmd = str(data.get('command', ''))
    # Only permit a single literal command; never evaluate shell expansions.
    if any(c in cmd for c in (';', '&', '|', '<', '>', '\n', '$', '`', '*', '?', '[', '{', '~')):
        raise ValueError('RM-RECURSIVE-GUARD: 只允许明确生成目录的单一字面量 rm 命令。')
    argv = shlex.split(cmd)
    if not argv or argv[0] not in ('rm', '/bin/rm'):
        raise ValueError('RM-RECURSIVE-GUARD: 无法确定删除命令。')
    targets = []
    options = True
    recursive = False
    for arg in argv[1:]:
        if options and arg == '--':
            options = False
        elif options and arg.startswith('-'):
            if arg in ('--recursive', '--force'):
                recursive |= arg == '--recursive'
            elif re.fullmatch(r'-[rfR]+', arg):
                recursive |= 'r' in arg.lower()
            else:
                raise ValueError('RM-RECURSIVE-GUARD: 不支持的删除选项。')
        else:
            targets.append(arg)
    if not recursive or not targets:
        raise ValueError('RM-RECURSIVE-GUARD: 无明确递归删除目标。')
    cwd = Path(data.get('cwd') or Path.cwd()).resolve()
    proc = subprocess.run(['git', '-C', str(cwd), 'rev-parse', '--show-toplevel'], capture_output=True, text=True)
    if proc.returncode:
        raise ValueError('RM-RECURSIVE-GUARD: 目标不属于可验证的 Git 工作区。')
    root = Path(proc.stdout.strip()).resolve()
    for target in targets:
        raw = Path(target)
        if '..' in raw.parts:
            raise ValueError('RM-RECURSIVE-GUARD: 不允许含 .. 的删除路径。')
        raw = raw if raw.is_absolute() else cwd / raw
        if any(p.is_symlink() for p in (raw, *raw.parents)):
            raise ValueError('RM-RECURSIVE-GUARD: 不允许符号链接删除路径。')
        path = raw.resolve()
        try:
            relative = path.relative_to(root)
        except ValueError:
            raise ValueError('RM-RECURSIVE-GUARD: 删除范围超出当前工作区。')
        parts = relative.parts
        # Narrow allowlist: Java/Gradle outputs and Python caches only.
        if not parts or '.git' in parts or not any(p in ('build', 'target', '__pycache__', '.pytest_cache') for p in parts):
            raise ValueError('RM-RECURSIVE-GUARD: 只自动允许 build/target/Python 缓存目录。')
        if 'src' in parts or 'node_modules' in parts:
            raise ValueError('RM-RECURSIVE-GUARD: 不自动清理源码或依赖目录。')
        ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', '-q', '--', str(relative)], capture_output=True)
        if ignored.returncode != 0:
            raise ValueError('RM-RECURSIVE-GUARD: 目标须由项目 Git ignore 明确排除为生成产物。')
        # Pathspec magic must not turn a literal target into a broad query.
        tracked = subprocess.run(['git', '-C', str(root), 'ls-files', '--', ':(literal)' + str(relative)], capture_output=True, text=True)
        if tracked.returncode or tracked.stdout.strip():
            raise ValueError('RM-RECURSIVE-GUARD: 目标包含版本控制档案，请先检查修改归属。')
        # Nested repositories are source, even when their directory is ignored.
        if path.is_dir() and any(p.name == '.git' for p in path.rglob('.git')):
            raise ValueError('RM-RECURSIVE-GUARD: 目标包含嵌套仓库。')


def main() -> int:
    try:
        data = input_data()
        if sys.argv[1] == 'cleanup':
            safe_cleanup(data)
        else:
            raise ValueError('未知安全检查。')
        return 0
    except (ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
