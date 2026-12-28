#!/usr/bin/env bash
# Git 提交脚本：校验公司模板、验证回执及暂存受控文档，不接受仅凭环境变量自证。
# 用法:
#   sh git-commit.sh [-f <模板文件>] [--receipt <验证回执>] [--amend]
# 回执路径优先级: --receipt > AEGIS_VERIFY_RECEIPT > $(git rev-parse --git-dir)/aegis-verification-receipt.json
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
AEGIS_ROOT=$(cd "$SCRIPT_DIR/../../.." && pwd)

AMEND_FLAG=""
MSG_FILE=""
RECEIPT_PATH="${AEGIS_VERIFY_RECEIPT:-}"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --amend)
      AMEND_FLAG="--amend"
      shift
      ;;
    -f)
      if [ "$#" -lt 2 ] || [ -z "$2" ]; then
        echo "错误: 必须使用存在的模板文件提交" >&2
        exit 1
      fi
      MSG_FILE="$2"
      shift 2
      ;;
    --receipt)
      if [ "$#" -lt 2 ] || [ -z "$2" ]; then
        echo "错误: --receipt 需要指定文件路径" >&2
        exit 1
      fi
      RECEIPT_PATH="$2"
      shift 2
      ;;
    *)
      echo "错误: 未知参数 $1" >&2
      exit 1
      ;;
  esac
done

if [ -z "$MSG_FILE" ] || [ ! -f "$MSG_FILE" ]; then
  echo "错误: 必须使用存在的模板文件提交" >&2
  exit 1
fi

# 允许空行和最后一个字段的补充正文；字段只能出现一次且顺序固定。
if ! awk '
BEGIN {
  names[1]="[修改单编号]:"; names[2]="[缺陷编号]:";
  names[3]="[任务编号]:"; names[4]="[需求编号]:";
  names[5]="[修改补充说明]:";
}
{
  sub(/\r$/, "")
  if ($0 ~ /^[[:space:]]*$/) next
  for (i=1; i<=5; i++) {
    if (index($0,names[i]) == 1) {
      if (i != n+1) exit 1
      value=substr($0,length(names[i])+1)
      if ((i==1 || i==3 || i==5) && value ~ /^[[:space:]]*$/) exit 1
      n++
      next
    }
  }
  if (n != 5 || $0 ~ /^\[/) exit 1
}
END { if (n != 5) exit 1 }
' "$MSG_FILE"; then
  echo "错误: 提交模板字段缺失、重复、顺序错误或必填值为空" >&2
  exit 1
fi

git_dir=$(git rev-parse --git-dir) || exit 1
head=$(git rev-parse HEAD) || exit 1
tree=$(git write-tree) || exit 1
if [ -z "$RECEIPT_PATH" ]; then
  RECEIPT_PATH="$git_dir/aegis-verification-receipt.json"
fi

# 校验验证回执（禁止仅用 AEGIS_EXPECTED_HEAD / AEGIS_EXPECTED_TREE 绕过）。
python3 - "$RECEIPT_PATH" "$head" "$tree" "${AEGIS_EXPECTED_HEAD:-}" "${AEGIS_EXPECTED_TREE:-}" <<'PYEOF' || exit 1
import json
import re
import sys
from pathlib import Path

receipt_path = Path(sys.argv[1])
head, tree, exp_head, exp_tree = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]

if not receipt_path.is_file():
    print(f"错误: 缺少验证回执 {receipt_path}；请先用 record-verification.sh 执行实际验证再提交", file=sys.stderr)
    sys.exit(1)

try:
    rec = json.loads(receipt_path.read_text(encoding="utf-8"))
except (OSError, ValueError, UnicodeError) as exc:
    print(f"错误: 验证回执不可读或不是合法 JSON（{receipt_path}）：{exc}", file=sys.stderr)
    sys.exit(1)

if not isinstance(rec, dict):
    print("错误: 验证回执根节点必须为 JSON 对象", file=sys.stderr)
    sys.exit(1)

cmd = rec.get("command")
valid_cmd = (isinstance(cmd, str) and bool(cmd.strip())) or (
    isinstance(cmd, list) and len(cmd) > 0 and all(isinstance(x, str) and x for x in cmd)
)
exit_code = rec.get("exit_code")
output_sha = rec.get("output_sha256")
recorded_at = rec.get("recorded_at")

if not valid_cmd:
    print("错误: 验证回执缺少有效 command 字段", file=sys.stderr)
    sys.exit(1)
if type(exit_code) is not int or exit_code != 0:
    print(f"错误: 验证回执退出码非 0（exit_code={exit_code!r}），禁止提交", file=sys.stderr)
    sys.exit(1)
if not isinstance(output_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", output_sha):
    print("错误: 验证回执缺少合法的 output_sha256（须为 64 位小写十六进制）", file=sys.stderr)
    sys.exit(1)
if not isinstance(recorded_at, str) or not recorded_at.strip():
    print("错误: 验证回执缺少 recorded_at 时间戳", file=sys.stderr)
    sys.exit(1)

if rec.get("head") != head or rec.get("tree") != tree:
    print("错误: 当前基线或暂存树与验证回执不一致，请复验后再提交", file=sys.stderr)
    sys.exit(1)

if (exp_head and exp_head != head) or (exp_tree and exp_tree != tree):
    print("错误: 传入的 AEGIS_EXPECTED_HEAD/TREE 与当前基线或暂存树不一致", file=sys.stderr)
    sys.exit(1)
PYEOF

# 边界出口复查：统一复用 hooks/guard.py 校验暂存区受控文档（含 .aegis/work/ 与 docs/{design,requirements}/）。
repo_top=$(git rev-parse --show-toplevel) || exit 1
python3 "$AEGIS_ROOT/hooks/guard.py" --validate-staged "$repo_top" || exit 1

# 普通提交必须以已验证 HEAD 为父；amend 需保留原父链。
if [ -z "$AMEND_FLAG" ]; then
  parents="$head"
else
  parents=$(git show -s --format=%P "$head") || exit 1
fi
git commit $AMEND_FLAG -F "$MSG_FILE" || exit $?
actual=$(git rev-parse 'HEAD^{tree}') || exit 1
actual_parents=$(git show -s --format=%P HEAD) || exit 1
if [ "$actual" != "$tree" ] || [ "$actual_parents" != "$parents" ]; then
  echo "错误: 实际提交树或父链与已验证对象不一致；保留提交并调查" >&2
  exit 1
fi
git rev-parse HEAD
