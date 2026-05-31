#!/usr/bin/env bash
# 维护者首次/换机 setup
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
echo "==> aegis maintainer setup @ $ROOT"
chmod +x bin/aegis 2>/dev/null || true
chmod +x hooks/*.sh 2>/dev/null || true
bin/aegis sync
bin/aegis validate
bin/aegis build --force
echo "==> done. Open this repo root in Claude Code."
