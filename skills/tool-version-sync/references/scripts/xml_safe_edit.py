#!/usr/bin/env python3
"""
xml_safe_edit.py — Encoding-safe XML editor (Python, self-contained)

Core functionality extracted from xml-encoding-safe-edit skill.
Reads XML in its declared encoding, performs anchored string replacement,
validates structure, and writes back in the original encoding.

Usage:
  # Count anchor occurrences (pre-flight check)
  python xml_safe_edit.py --file input.xml --old "text to replace" --count

  # Single replacement
  python xml_safe_edit.py --file input.xml --old "text to replace" --new "new text"

  # Dry run (validate + show what would change, but don't write)
  python xml_safe_edit.py --file input.xml --old "text to replace" --new "new text" --dry-run

  # Batch replacement via JSON file
  python xml_safe_edit.py --file input.xml --edits edits.json

  # Batch with count-only (pre-flight)
  python xml_safe_edit.py --file input.xml --edits edits.json --count

  # Search keyword in file
  python xml_safe_edit.py --file input.xml --search "keyword"

  # List all Proc IDs
  python xml_safe_edit.py --file input.xml --list-procs

Options:
  --file FILE        Target XML file (required)
  --old TEXT         Text to replace (single mode)
  --new TEXT         Replacement text (single mode)
  --edits FILE       JSON array of {old, new, scope?} objects (batch mode)
  --search TEXT      Search and display matching lines with context
  --list-procs       List all Proc IDs with line numbers
  --count            Only count anchor occurrences, don't modify
  --dry-run          Validate but don't write the file
  --no-validate      Skip XML well-formedness check
  --keep-backup      Keep .bak file after successful edit

edits.json format:
[
  {"old": "text to replace", "new": "replacement text"},
  {"old": "...", "new": "...", "scope": {"procId": "Add_Something"}},
  {"old": "...", "new": "...", "scope": {"procId": "...", "contentHeader": "insert into"}}
]

Encoding fallback chain: declaration → gb18030 → gbk → gb2312 → UTF-8
"""

import argparse
import json
import os
import re
import sys
import codecs

# ---------------------------------------------------------------------------
# encoding detection
# ---------------------------------------------------------------------------

def detect_encoding(filepath):
    """Read XML declaration encoding, with fallback chain for legacy CN files."""
    with open(filepath, 'rb') as f:
        head = f.read(200)
    if not head:
        return 'utf-8', 'utf-8'

    # Try ASCII-decodable preamble for the declaration
    preamble = head[:200]
    # Some files may have BOM
    if preamble[:3] == b'\xef\xbb\xbf':
        preamble = preamble[3:]

    m = re.search(rb'encoding\s*=\s*["\']([^"\']+)["\']', preamble, re.IGNORECASE)
    if m:
        enc = m.group(1).decode('ascii').lower()
        # Normalize aliases
        aliases = {
            'gb2312': 'gb18030',  # gb18030 is superset, prefer it
            'gbk': 'gb18030',
            'utf8': 'utf-8',
        }
        return aliases.get(enc, enc), enc

    # No declaration — try common CN encodings, then UTF-8
    for enc in ['gb18030', 'gbk', 'utf-8']:
        try:
            head.decode(enc)
            return enc, 'utf-8'
        except (UnicodeDecodeError, LookupError):
            continue
    return 'utf-8', 'utf-8'


def safe_decode(data, declared_enc):
    """Decode bytes with fallback chain."""
    for enc in [declared_enc, 'gb18030', 'gbk', 'gb2312', 'utf-8', 'latin-1']:
        if enc == declared_enc:
            continue
        try:
            return data.decode(enc), enc
        except (UnicodeDecodeError, LookupError):
            continue
    # Last resort
    return data.decode('utf-8', errors='replace'), 'utf-8'


# ---------------------------------------------------------------------------
# scope resolution
# ---------------------------------------------------------------------------

def resolve_scope(text, scope):
    """Resolve scope block within XML text.

    Returns (start_idx, end_idx, scoped_text) or (0, len(text), text) when no scope.
    """
    if not scope:
        return 0, len(text), text

    proc_id = scope.get('procId') if isinstance(scope, dict) else str(scope)
    content_header = scope.get('contentHeader') if isinstance(scope, dict) else None

    block_start, block_end = 0, len(text)

    if proc_id:
        pat = re.compile(r'<Proc\s+ID="' + re.escape(proc_id) + r'"[\s\S]*?>')
        m = pat.search(text)
        if not m:
            raise ValueError(f"Scope Proc not found: {proc_id}")
        block_start = m.start()
        end_tag = text.index('</Proc>', block_start)
        block_end = end_tag + len('</Proc>')
        scoped = text[block_start:block_end]
    else:
        scoped = text

    if content_header:
        idx = scoped.find(content_header)
        if idx < 0:
            raise ValueError(f"Scope Content not found: {content_header}")
        content_start = block_start + idx
        content_end = text.index('</Content>', content_start)
        content_end += len('</Content>')
        return content_start, content_end, text[content_start:content_end]

    return block_start, block_end, scoped


def scoped_replace(text, old, new, scope=None):
    """Replace old→new within scope block only."""
    if not scope:
        return text.replace(old, new)

    start, end, scoped_text = resolve_scope(text, scope)
    new_scoped = scoped_text.replace(old, new)
    return text[:start] + new_scoped + text[end:]


# ---------------------------------------------------------------------------
# anchor validation
# ---------------------------------------------------------------------------

def count_str(needle, haystack):
    """Count exact string occurrences."""
    if not needle:
        return 0
    return haystack.count(needle)


def check_anchor(needle, text, scope=None):
    """Check anchor uniqueness. Returns (ok: bool, count: int)."""
    if scope:
        _, _, scoped = resolve_scope(text, scope)
        haystack = scoped
    else:
        haystack = text

    cnt = count_str(needle, haystack)
    if cnt == 0:
        print(f"[MISS] count=0: '{needle[:80]}{'...' if len(needle) > 80 else ''}'")
        return False, cnt
    if cnt > 1:
        print(f"[DUP]  count={cnt}: '{needle[:80]}{'...' if len(needle) > 80 else ''}'")
        return False, cnt
    print(f"[OK]   count=1: '{needle[:80]}{'...' if len(needle) > 80 else ''}'")
    return True, cnt


# ---------------------------------------------------------------------------
# XML validation
# ---------------------------------------------------------------------------

def validate_xml(text, filepath):
    """Check XML well-formedness and common structural issues."""
    errors = []

    # CDATA pairing
    open_cdata = text.count('<![CDATA[')
    close_cdata = text.count(']]>')
    if open_cdata != close_cdata:
        errors.append(f"CDATA mismatch: {open_cdata} open vs {close_cdata} close")

    # Tag pairing for Proc/Content/Trans
    for tag in ['Proc', 'Content', 'Trans']:
        opens = len(re.findall(rf'<\b{tag}\b', text))
        closes = len(re.findall(rf'</{tag}>', text))
        if opens != closes:
            errors.append(f"{tag} tag mismatch: {opens} open vs {closes} close")

    # Outer SELECT prefix detection (UNION ALL pattern)
    for cdata in re.findall(r'<!\[CDATA\[(.*?)\]\]>', text, re.S):
        fp = cdata.lower().find('from (')
        if fp > 0:
            outer = cdata[:fp]
            for pfx in ['tb.', 'a.', 'tbm.']:
                if pfx in outer:
                    errors.append(f"WARNING: outer SELECT has '{pfx}' prefix → potential ORA-00904")

    # Corruption patterns
    patterns = {
        b',,': 'double comma (corruption)',
        b'tb.tb.': 'double prefix (corruption)',
    }
    raw = text.encode('utf-8', errors='replace')
    for pat, desc in patterns.items():
        cnt = raw.count(pat)
        if cnt > 0:
            errors.append(f"WARNING: {desc} — found {cnt} time(s)")

    # XML well-formedness check
    try:
        # Replace encoding in declaration to UTF-8 for parser
        val_text = re.sub(r'encoding="[^"]*"', 'encoding="UTF-8"', text, count=1, flags=re.IGNORECASE)
        from xml.etree import ElementTree
        ElementTree.fromstring(val_text)
    except Exception as e:
        errors.append(f"XML parse error: {e}")

    if errors:
        print("[WARN] Validation issues:")
        for e in errors:
            print(f"  - {e}")
        return False
    else:
        print("[OK]   XML validation passed")
        return True


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description='Encoding-safe XML editor')
    parser.add_argument('--file', required=True, help='Target XML file')
    parser.add_argument('--old', help='Text to replace (single mode)')
    parser.add_argument('--new', help='Replacement text (single mode)')
    parser.add_argument('--edits', help='JSON file with batch edits')
    parser.add_argument('--search', help='Search keyword and show context')
    parser.add_argument('--list-procs', action='store_true', help='List all Proc IDs')
    parser.add_argument('--count', action='store_true', help='Only count anchor occurrences')
    parser.add_argument('--dry-run', action='store_true', help='Validate but do not write')
    parser.add_argument('--no-validate', action='store_true', help='Skip XML validation')
    parser.add_argument('--keep-backup', action='store_true', help='Keep .bak file')
    parser.add_argument('--context', type=int, default=2, help='Context lines for --search')
    args = parser.parse_args()

    if not os.path.isfile(args.file):
        print(f"[ERROR] File not found: {args.file}", file=sys.stderr)
        sys.exit(1)

    filepath = os.path.abspath(args.file)

    # Detect encoding
    use_enc, declared_enc = detect_encoding(filepath)
    print(f"[INFO] file:     {filepath}")
    print(f"[INFO] encoding: {declared_enc} (using {use_enc})")

    # Read raw bytes
    with open(filepath, 'rb') as f:
        raw_bytes = f.read()

    # Decode
    text, actual_enc = safe_decode(raw_bytes, use_enc)

    # --list-procs
    if args.list_procs:
        for i, line in enumerate(text.split('\n'), 1):
            m = re.search(r'Proc\s+ID="([^"]+)"', line)
            if m:
                print(f"line {i:<6} {m.group(1)}")
        return

    # --search
    if args.search:
        lines = text.split('\n')
        for i, line in enumerate(lines):
            if args.search in line:
                start = max(0, i - args.context)
                end = min(len(lines), i + args.context + 1)
                for j in range(start, end):
                    marker = " > " if j == i else "   "
                    print(f"{marker}{j + 1:3d}: {lines[j]}")
                print()
        return

    # Build edit list
    edits = []
    if args.edits:
        if not os.path.isfile(args.edits):
            print(f"[ERROR] Edits file not found: {args.edits}", file=sys.stderr)
            sys.exit(1)
        with open(args.edits, 'r', encoding='utf-8') as f:
            edits = json.load(f)
    elif args.old:
        if not args.new and not args.count:
            print("[ERROR] --new is required (unless --count)", file=sys.stderr)
            sys.exit(1)
        edits = [{'old': args.old, 'new': args.new or ''}]
    else:
        parser.print_help()
        sys.exit(1)

    # Pre-flight: check all anchors
    all_ok = True
    for edit in edits:
        scope = edit.get('scope') if isinstance(edit, dict) else None
        ok, _ = check_anchor(edit['old'], text, scope)
        if not ok:
            all_ok = False

    if args.count:
        if all_ok:
            print()
            print(f"[OK]   All {len(edits)} anchor(s) appear exactly once -- safe to edit.")
        else:
            print()
            print("[FAIL] Pre-flight failed: missing or duplicate anchors.")
        sys.exit(0 if all_ok else 1)

    if not all_ok:
        print("[ERROR] Pre-flight failed: missing or duplicate anchors", file=sys.stderr)
        sys.exit(1)

    print(f"[OK]   preflight: {len(edits)} anchor(s) each occur exactly once")

    # Apply edits
    for i, edit in enumerate(edits):
        old_text = edit['old']
        new_text = edit.get('new', '')
        scope = edit.get('scope') if isinstance(edit, dict) else None

        old_b = len(old_text.encode(actual_enc))
        new_b = len(new_text.encode(actual_enc))
        text = scoped_replace(text, old_text, new_text, scope)
        print(f"[OK]   edit #{i + 1}: {old_b}B -> {new_b}B")

    # Validate
    if not args.no_validate:
        validate_xml(text, filepath)

    # Dry run
    if args.dry_run:
        new_b = len(text.encode(actual_enc))
        print(f"[INFO] mode:     DRY RUN (original file will NOT be modified)")
        print(f"[INFO] would write: {len(raw_bytes)}B -> {new_b}B")
        print(f"[DONE] dry run: edit(s) would apply successfully")
        return

    # Write back
    bak = filepath + '.bak'
    if os.path.exists(bak):
        from datetime import datetime
        bak = f"{filepath}.bak.{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    # Backup
    import shutil
    shutil.copy2(filepath, bak)
    print(f"[INFO] backup:   {bak}")

    # Write in detected encoding
    try:
        out_bytes = text.encode(actual_enc)
        with open(filepath, 'wb') as f:
            f.write(out_bytes)
        print(f"[INFO] written:  {len(raw_bytes)}B -> {len(out_bytes)}B")
    except Exception as e:
        # Rollback
        shutil.copy2(bak, filepath)
        os.remove(bak)
        print(f"[ERROR] Write failed, rolled back: {e}", file=sys.stderr)
        sys.exit(1)

    # Cleanup backup
    if not args.keep_backup:
        os.remove(bak)
        print("[INFO] backup removed (success)")

    print(f"[DONE] {len(edits)} edit(s) applied successfully")


if __name__ == '__main__':
    main()
