#!/usr/bin/env python3
"""Check evidence labels in a text file. Heuristic: it checks form, not truth.

Default: every [已核实]/[推断]/[未知] label must be followed by text.
--for-write: the file is a payload bound for the platform. [推断] and [未知] must not
appear, and each [已核实] line must carry an evidence locator (a path, 回读 or 回执).
Exit 0 = READY, 2 = BLOCKED.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import blocked, finish  # noqa: E402

LABEL = re.compile(r'\[(已核实|推断|未知)\]')
LOCATOR = re.compile(r'(/[\w.\-]+/|[\w\-]+\.(md|json|txt|log)\b|回读|回执)')


def check(text, for_write=False):
    errors = []
    in_fence = False
    for n, line in enumerate(text.split('\n'), 1):
        if line.strip().startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in LABEL.finditer(line):
            label, rest = m.group(1), line[m.end():].strip(' ：:，,。')
            if for_write and label in ('推断', '未知'):
                errors.append(f'UNVERIFIED_IN_WRITE@{n}')
            elif len(rest) < 4:
                errors.append(f'LABEL_WITHOUT_BASIS@{n}')
            elif for_write and label == '已核实' and not LOCATOR.search(line):
                errors.append(f'NO_EVIDENCE_LOCATOR@{n}')
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file', type=Path)
    ap.add_argument('--for-write', action='store_true')
    ap.add_argument('--output', type=Path)
    a = ap.parse_args()
    try:
        text = a.file.read_text(encoding='utf-8')
    except OSError:
        return blocked('UNREADABLE_FILE', a.output)
    return finish(check(text, a.for_write), output=a.output)


if __name__ == '__main__':
    raise SystemExit(main())
