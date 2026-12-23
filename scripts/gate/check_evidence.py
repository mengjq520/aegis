#!/usr/bin/env python3
"""Lint evidence labels and parseable locators; verify local files and line ranges exist.
--for-write requires at least one verified locator. With --evidence, lint the
payload separately and require verified labels in the independent evidence file.
Exit 0 = form & locator valid, 2 = BLOCKED. Actual truth must still be judged by the caller.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import blocked, finish  # noqa: E402

LABEL = re.compile(r'\[(已核实|推断|未知)\]')
REV = r'[0-9a-f]{7,40}'
CODE_AT_REV = re.compile(rf'[\w.\-/]+\.[A-Za-z]\w{{0,7}}(?:[:#]L?\d+(?:-L?\d+)?)?@{REV}\b', re.A)
GIT_CMD = re.compile(rf'\bgit\b(?:\s+-C\s+\S+)?\s+(?:show|grep|log|blame)\b[^\n]*?\b{REV}\b')
SVN = re.compile(r'\bsvn\b[^\n]*?(?:\br\d+\b|-r\s*\d+|@\d+)')
READBACK = re.compile(r'\b(?:get|list|query)_\w+\b[^\n]*?(?:\bT\d{12}-\w+|\b[A-Z]{1,4}\d{3,}\b|\b\d{4,}\b)')
URL = re.compile(r'https?://\S+')
RECEIPT = re.compile(r'(?:回执|转录)\s*[:：]\s*([^\s，,；;。）)\]]+)')
LOCAL = re.compile(
    r'(?<![\w@./\-])((?:\.{1,2}/|/)?[\w.\-]+(?:/[\w.\-]+)*\.([A-Za-z]\w{0,7}))'
    r'(?::(\d+)(?:-(\d+))?|#L(\d+)(?:-L?(\d+))?)?',
    re.A,
)
KNOWN_EXT = {
    'java', 'py', 'ts', 'tsx', 'js', 'jsx', 'go', 'rs', 'c', 'h', 'cpp', 'hpp', 'cs', 'kt', 'scala',
    'sql', 'xml', 'yml', 'yaml', 'json', 'jsonl', 'md', 'txt', 'log', 'properties', 'sh', 'vue',
    'html', 'css', 'groovy', 'gradle', 'toml', 'ini', 'cfg', 'conf', 'csv', 'proto', 'ftl', 'jsp',
}


def _default_roots(file_path, root=None):
    roots = []
    if root:
        roots.append(Path(root))
    base = Path(file_path).resolve().parent
    roots.append(base)
    try:
        top = subprocess.run(['git', '-C', str(base), 'rev-parse', '--show-toplevel'],
                             capture_output=True, text=True, timeout=5)
        if top.returncode == 0 and top.stdout.strip():
            roots.append(Path(top.stdout.strip()))
    except (OSError, subprocess.SubprocessError):
        pass
    roots.append(Path.cwd())
    return list(dict.fromkeys(roots))


def _resolve(raw, roots):
    p = Path(raw)
    candidates = [p] if p.is_absolute() else [Path(r) / p for r in roots]
    return next((c for c in candidates if c.is_file()), None)


def _line_count(path):
    try:
        with open(path, 'rb') as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0


def _check_locators(rest, line_no, roots):
    """Return (has_valid_locator, errors) for one [已核实] segment."""
    errors, found = [], False
    remaining = rest
    for pattern in (CODE_AT_REV, GIT_CMD, SVN, READBACK, URL):
        if pattern.search(remaining):
            found = True
            remaining = pattern.sub(' ', remaining)
    for m in RECEIPT.finditer(remaining):
        ref = m.group(1)
        if '/' in ref or '\\' in ref or re.search(r'\.[A-Za-z]\w{0,7}$', ref):
            if _resolve(ref, roots):
                found = True
            else:
                errors.append(f'EVIDENCE_FILE_NOT_FOUND@{line_no}:{ref}')
        elif re.fullmatch(r'[\w\-:.#]{6,}', ref):
            found = True
        else:
            errors.append(f'INVALID_RECEIPT_ID@{line_no}:{ref}')
    remaining = RECEIPT.sub(' ', remaining)
    for m in LOCAL.finditer(remaining):
        raw, ext = m.group(1), m.group(2).lower()
        if '/' not in raw and ext not in KNOWN_EXT:
            continue
        target = _resolve(raw, roots)
        if target is None:
            errors.append(f'EVIDENCE_FILE_NOT_FOUND@{line_no}:{raw}')
            continue
        lines = [int(x) for x in m.groups()[2:] if x]
        total = _line_count(target)
        if any(num < 1 or num > total for num in lines):
            errors.append(f'EVIDENCE_LINE_OUT_OF_RANGE@{line_no}:{m.group(0)}')
            continue
        found = True
    return found, errors


def check(text, for_write=False, require_verified=None, roots=None):
    if require_verified is None:
        require_verified = for_write
    search_roots = [Path(r) for r in roots] if roots else [Path.cwd()]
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
                found, loc_errors = _check_locators(rest, n, search_roots)
                errors.extend(loc_errors)
                if found:
                    verified = True
                elif not loc_errors:
                    errors.append(f'NO_EVIDENCE_LOCATOR@{n}')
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
    ap.add_argument('--root', type=Path, help='project root for resolving relative evidence paths')
    ap.add_argument('--output', type=Path)
    a = ap.parse_args()
    if a.evidence and not a.for_write:
        return blocked('EVIDENCE_REQUIRES_FOR_WRITE', a.output)
    try:
        body = a.file.read_text(encoding='utf-8')
        body_roots = _default_roots(a.file, a.root)
        errors = check(body, a.for_write, require_verified=a.for_write and not a.evidence, roots=body_roots)
        if a.evidence:
            if a.file.resolve() == a.evidence.resolve():
                return blocked('EVIDENCE_MUST_BE_SEPARATE', a.output)
            ev_roots = _default_roots(a.evidence, a.root)
            errors.extend(check(a.evidence.read_text(encoding='utf-8'), True, roots=ev_roots))
    except (OSError, UnicodeError, RuntimeError):
        return blocked('UNREADABLE_FILE', a.output)
    return finish(errors, output=a.output)


if __name__ == '__main__':
    raise SystemExit(main())
