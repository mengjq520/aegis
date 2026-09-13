#!/usr/bin/env bash
# Cross-platform resolver tests for aegis_graphify_bin.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
# shellcheck source=/dev/null
source "$ROOT/hooks/_lib.sh"

fail=0

assert_eq() {
  local want="$1" got="$2" label="$3"
  if [[ "$want" == "$got" ]]; then
    echo "PASS: $label"
  else
    echo "FAIL: $label (want='$want' got='$got')"
    fail=1
  fi
}

assert_fail() {
  local label="$1"
  if aegis_graphify_bin >/dev/null 2>&1; then
    echo "FAIL: $label (expected failure)"
    fail=1
  else
    echo "PASS: $label"
  fi
}

WORKDIR="$(mktemp -d "${TMPDIR:-/tmp}/aegis-graphify-bin-XXXXXX")"
trap 'rm -rf "$WORKDIR"' EXIT

FAKE="$WORKDIR/graphify"
printf '#!/usr/bin/env bash\necho graphify\n' >"$FAKE"
chmod +x "$FAKE"

OLD_GRAPHIFY_BIN="${GRAPHIFY_BIN:-}"
OLD_PATH="${PATH:-}"

restore_env() {
  if [[ -n "$OLD_GRAPHIFY_BIN" ]]; then
    export GRAPHIFY_BIN="$OLD_GRAPHIFY_BIN"
  else
    unset GRAPHIFY_BIN
  fi
  export PATH="$OLD_PATH"
}

# 1) explicit GRAPHIFY_BIN
export GRAPHIFY_BIN="$FAKE"
assert_eq "$FAKE" "$(aegis_graphify_bin)" "GRAPHIFY_BIN override"

# 2) PATH discovery
unset GRAPHIFY_BIN
export PATH="$WORKDIR:$OLD_PATH"
assert_eq "$FAKE" "$(aegis_graphify_bin)" "PATH discovery"

# 3) ~/.local/bin fallback (PATH 不含 graphify，强制走 fallback)
unset GRAPHIFY_BIN
export PATH="/usr/bin:/bin"
LOCAL_BIN="${HOME}/.local/bin"
mkdir -p "$LOCAL_BIN"
LOCAL_FAKE="$LOCAL_BIN/graphify-test-$$"
cp "$FAKE" "$LOCAL_FAKE"
chmod +x "$LOCAL_FAKE"
# Temporarily shadow only via GRAPHIFY_BIN path shape: use resolver on local bin name
mv "$LOCAL_FAKE" "$LOCAL_BIN/graphify"
assert_eq "$LOCAL_BIN/graphify" "$(aegis_graphify_bin)" "HOME/.local/bin fallback"
rm -f "$LOCAL_BIN/graphify"

# 4) Windows .exe suffix (Git Bash/MSYS)
EXE_FAKE="$WORKDIR/graphify-win"
printf '#!/usr/bin/env bash\necho graphify\n' >"${EXE_FAKE}.exe"
chmod +x "${EXE_FAKE}.exe"
export GRAPHIFY_BIN="${EXE_FAKE}"
assert_eq "${EXE_FAKE}.exe" "$(aegis_graphify_bin)" "GRAPHIFY_BIN resolves .exe suffix"

# 5) invalid GRAPHIFY_BIN falls back to PATH
export GRAPHIFY_BIN="$WORKDIR/does-not-exist"
export PATH="$WORKDIR:/usr/bin:/bin"
assert_eq "$FAKE" "$(aegis_graphify_bin)" "invalid GRAPHIFY_BIN falls back to PATH"

# 6) fully missing (skip when系统路径已安装 graphify)
unset GRAPHIFY_BIN
export HOME="$WORKDIR/isolated-home"
export PATH="/usr/bin:/bin"
mkdir -p "$HOME/.local/bin"
if [[ -x /opt/homebrew/bin/graphify || -x /usr/local/bin/graphify || -x /usr/bin/graphify ]]; then
  echo "SKIP: system graphify installed; missing-binary case not isolated"
else
  assert_fail "returns non-zero when graphify is missing"
fi

restore_env
exit "$fail"
