"""Shared helpers for the Dev Hub gate scripts. No network, no platform writes."""
import hashlib
import json
import os
import sys
from pathlib import Path

READY, BLOCKED = 'READY', 'BLOCKED'


def load_json(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def sha256_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def finish(errors, warnings=None, output=None, extra=None):
    result = {'outcome': BLOCKED if errors else READY,
              'errors': list(dict.fromkeys(errors)),
              'warnings': warnings or []}
    if extra:
        result.update(extra)
    if output:
        out = Path(output)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.name + f'.{os.getpid()}.tmp')
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        tmp.replace(out)
    print(json.dumps(result, ensure_ascii=False))
    return 2 if errors else 0


def blocked(code, output=None):
    return finish([code], output=output)
