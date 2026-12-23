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

# 边界出口复查：若暂存区包含受控文档，重新执行校验器防止旁路写入被提交。
python3 - "$AEGIS_ROOT" <<'PYEOF' || exit 1
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

aegis_root = Path(sys.argv[1])
spec_scripts = aegis_root / "skills" / "requirements-spec" / "scripts"
design_scripts = aegis_root / "skills" / "design-spec" / "scripts"
handoff_scripts = aegis_root / "skills" / "dev-hub-task-handoff" / "scripts"

SCOPE_DIRS = {".dev-cli", ".aegis"}
RUN_DIR = re.compile(r"^T\d{12}-\w+$")
STORY = re.compile(r"^-\s*需求编号[:：]\s*([0-9A-Za-z\-]+)\s*$", re.M)
DEV_HUB_HEADER = re.compile(r"^#\s*需求(?:澄清|规格说明书)|^-\s*需求编号[:：]", re.M)
DESIGN_HEADER = re.compile(r"^#\s*(?:概要|详细|架构)设计说明书", re.M)

staged = subprocess.check_output(
    ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
    text=True, encoding="utf-8", errors="replace",
).splitlines()
repo_top = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())


def path_in_scope(rel):
    return any(p in SCOPE_DIRS or RUN_DIR.match(p) for p in Path(rel).parts)


def staged_bytes(rel):
    return subprocess.check_output(["git", "show", f":{rel}"])


def run_validator(script, args):
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
    )


errors = []
for rel in staged:
    name = Path(rel).name
    if name not in ("requirements.md", "technical-design.md", "task-handoff.json"):
        continue
    raw = staged_bytes(rel)
    try:
        text = raw.decode("utf-8")
    except UnicodeError:
        if path_in_scope(rel):
            errors.append(f"{rel} 不是合法的 UTF-8 编码")
        continue
    if name == "requirements.md" and (path_in_scope(rel) or DEV_HUB_HEADER.search(text)):
        if not spec_scripts.is_dir():
            continue
        m = STORY.search(text)
        if not m:
            errors.append(f"{rel} 缺少“- 需求编号：<编号>”")
            continue
        u_path = repo_top / ".aegis" / "dev-hub-evidence" / m.group(1) / "understanding.md"
        if not u_path.is_file():
            errors.append(f"{rel} 找不到需求理解稿 {u_path}")
            continue
        r_u = run_validator(spec_scripts / "check_understanding.py", [str(u_path), "--root", str(repo_top)])
        if r_u.returncode != 0:
            errors.append(f"{rel} 关联理解稿未通过 check_understanding.py:\n{r_u.stdout.strip()}")
            continue
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / "requirements.md"
            tmp.write_text(text, encoding="utf-8")
            r_req = run_validator(spec_scripts / "check_requirements.py", [str(tmp)])
            if r_req.returncode not in (0, 3):
                errors.append(f"{rel} 未通过 check_requirements.py:\n{r_req.stdout.strip()}")
            r_tr = run_validator(spec_scripts / "check_trace.py", [str(tmp), str(u_path)])
            if r_tr.returncode != 0:
                errors.append(f"{rel} 未通过 check_trace.py:\n{r_tr.stdout.strip()}")
    elif name == "technical-design.md" and (path_in_scope(rel) or DESIGN_HEADER.search(text)):
        if not design_scripts.is_dir():
            continue
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / "technical-design.md"
            tmp.write_text(text, encoding="utf-8")
            r_d = run_validator(design_scripts / "check_design.py", [str(tmp)])
            if r_d.returncode not in (0, 3):
                errors.append(f"{rel} 未通过 check_design.py:\n{r_d.stdout.strip()}")
    elif name == "task-handoff.json" and (path_in_scope(rel) or ('"source"' in text and '"target"' in text)):
        if not handoff_scripts.is_dir():
            continue
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d) / "task-handoff.json"
            tmp.write_text(text, encoding="utf-8")
            r_h = run_validator(handoff_scripts / "check_handoff.py", [str(tmp)])
            if r_h.returncode != 0:
                errors.append(f"{rel} 未通过 check_handoff.py:\n{r_h.stdout.strip()}")

if errors:
    print("错误: 暂存区包含未通过门禁校验的受控文档：", file=sys.stderr)
    for e in errors:
        print(f"  - {e}", file=sys.stderr)
    sys.exit(1)
PYEOF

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
