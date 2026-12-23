#!/usr/bin/env bash
# 执行验证命令并签发与当前 HEAD + 暂存树绑定的验证回执，供 git-commit.sh 核验。
# 用法:
#   sh record-verification.sh [--receipt <路径>] -- <验证命令...>
# 回执默认写入 $(git rev-parse --git-dir)/aegis-verification-receipt.json，
# 也可通过 --receipt 或环境变量 AEGIS_VERIFY_RECEIPT 指定路径。
set -u

RECEIPT_PATH="${AEGIS_VERIFY_RECEIPT:-}"
while [ "$#" -gt 0 ]; do
  case "$1" in
    --receipt)
      if [ "$#" -lt 2 ] || [ -z "$2" ]; then
        echo "错误: --receipt 需要指定文件路径" >&2
        exit 2
      fi
      RECEIPT_PATH="$2"
      shift 2
      ;;
    --)
      shift
      break
      ;;
    *)
      break
      ;;
  esac
done

if [ "$#" -eq 0 ]; then
  echo "错误: 请在 -- 后提供实际要执行的验证命令" >&2
  exit 2
fi

git_dir=$(git rev-parse --git-dir 2>/dev/null) || {
  echo "错误: 当前目录不是 Git 仓库" >&2
  exit 2
}
if [ -z "$RECEIPT_PATH" ]; then
  RECEIPT_PATH="$git_dir/aegis-verification-receipt.json"
fi

head_before=$(git rev-parse HEAD) || {
  echo "错误: 无法获取 HEAD" >&2
  exit 2
}
tree_before=$(git write-tree) || {
  echo "错误: 无法获取暂存树摘要" >&2
  exit 2
}

out_file=$(mktemp "${TMPDIR:-/tmp}/aegis-verify-out-XXXXXX")
trap 'rm -f "$out_file"' EXIT

"$@" >"$out_file" 2>&1
cmd_status=$?
cat "$out_file"

head_after=$(git rev-parse HEAD) || exit 2
tree_after=$(git write-tree) || exit 2
if [ "$head_before" != "$head_after" ] || [ "$tree_before" != "$tree_after" ]; then
  echo "错误: 验证期间 HEAD 或暂存树发生变化，未签发有效回执" >&2
  exit 1
fi

python3 - "$RECEIPT_PATH" "$head_after" "$tree_after" "$cmd_status" "$out_file" "$@" <<'PYEOF'
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

receipt_path = Path(sys.argv[1])
head, tree, exit_code, out_path = sys.argv[2], sys.argv[3], int(sys.argv[4]), Path(sys.argv[5])
argv = sys.argv[6:]

output_sha256 = hashlib.sha256(out_path.read_bytes()).hexdigest()
receipt = {
    "version": 1,
    "head": head,
    "tree": tree,
    "command": argv,
    "exit_code": exit_code,
    "output_sha256": output_sha256,
    "recorded_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
receipt_path.parent.mkdir(parents=True, exist_ok=True)
tmp = receipt_path.with_name(f"{receipt_path.name}.{os.getpid()}.tmp")
tmp.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
tmp.replace(receipt_path)
PYEOF
write_status=$?
if [ "$write_status" -ne 0 ]; then
  echo "错误: 写入验证回执失败" >&2
  exit 2
fi

exit "$cmd_status"
