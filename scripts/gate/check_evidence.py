#!/usr/bin/env python3
"""Lint evidence labels and nonempty payloads; never prove truth.
--for-write requires at least one verified locator. With --evidence, lint the
payload separately and require verified labels in the independent evidence file.
Exit 0 = form valid, 2 = BLOCKED. Actual evidence must be read by the caller.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import blocked, finish  # noqa: E402

LABEL = re.compile(r'\[(已核实|推断|未知)\]')
LOCATOR = re.compile(r'(/[\w.\-]+/|[\w\-]+\.(md|json|txt|log)\b|回读|回执)')


def check(text, for_write=False, require_verified=None):
    if require_verified is None:
        require_verified = for_write
    errors = []
    fence = None
    visible = False
    verified = False
    for n, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        marker = re.match(r'^(`{3,}|~{3,})', stripped)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
                continue
            if token[0] == fence[0] and len(token) >= len(fence) and stripped == token:
                fence = None
                continue
        if fence is not None:
            continue
        visible = visible or bool(stripped)
        matches = list(LABEL.finditer(line))
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(line)
            label, rest = m.group(1), line[m.end():end].strip(' ：:，,。')
            if for_write and label in ('推断', '未知'):
                errors.append(f'UNVERIFIED_IN_WRITE@{n}')
            elif len(rest) < 4:
                errors.append(f'LABEL_WITHOUT_BASIS@{n}')
            elif for_write and label == '已核实':
                if not LOCATOR.search(rest):
                    errors.append(f'NO_EVIDENCE_LOCATOR@{n}')
                else:
                    verified = True
    if for_write and not visible:
        errors.append('EMPTY_WRITE_CONTENT')
    if for_write and fence is not None:
        errors.append('UNCLOSED_CODE_FENCE')
    if require_verified and not verified:
        errors.append('VERIFIED_EVIDENCE_MISSING')
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file', type=Path)
    ap.add_argument('--for-write', action='store_true')
    ap.add_argument('--evidence', type=Path, help='independent verified evidence record')
    ap.add_argument('--output', type=Path)
    a = ap.parse_args()
    if a.evidence and not a.for_write:
        return blocked('EVIDENCE_REQUIRES_FOR_WRITE', a.output)
    try:
        body = a.file.read_text(encoding='utf-8')
        errors = check(body, a.for_write, require_verified=a.for_write and not a.evidence)
        if a.evidence:
            if a.file.resolve() == a.evidence.resolve():
                return blocked('EVIDENCE_MUST_BE_SEPARATE', a.output)
            errors.extend(check(a.evidence.read_text(encoding='utf-8'), True))
    except (OSError, UnicodeError, RuntimeError):
        return blocked('UNREADABLE_FILE', a.output)
    return finish(errors, output=a.output)


if __name__ == '__main__':
    raise SystemExit(main())
