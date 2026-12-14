#!/usr/bin/env bash
# Git 提交脚本：校验公司模板及已验证的暂存树。
# 调用方传入真实验证对应的 AEGIS_EXPECTED_HEAD / AEGIS_EXPECTED_TREE。
AMEND_FLAG=""
if [ "$1" = "--amend" ]; then
  AMEND_FLAG="--amend"
  shift
fi
if [ "$1" != "-f" ] || [ -z "$2" ] || [ ! -f "$2" ]; then
  echo "错误: 必须使用存在的模板文件提交" >&2
  exit 1
fi
if [ "$3" = "--amend" ]; then
  AMEND_FLAG="--amend"
elif [ -n "$3" ]; then
  exit 1
fi
if [ "$#" -gt 3 ]; then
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
' "$2"; then
  echo "错误: 提交模板字段缺失、重复、顺序错误或必填值为空" >&2
  exit 1
fi
head=$(git rev-parse HEAD) || exit 1
tree=$(git write-tree) || exit 1
if [ -z "$AEGIS_EXPECTED_HEAD" ] || [ -z "$AEGIS_EXPECTED_TREE" ] ||
   [ "$head" != "$AEGIS_EXPECTED_HEAD" ] || [ "$tree" != "$AEGIS_EXPECTED_TREE" ]; then
  echo "错误: 当前基线或暂存树与已验证对象不一致" >&2
  exit 1
fi
# 普通提交必须以已验证 HEAD 为父；amend 需保留原父链。
if [ -z "$AMEND_FLAG" ]; then
  parents="$head"
else
  parents=$(git show -s --format=%P "$head") || exit 1
fi
git commit $AMEND_FLAG -F "$2" || exit $?
actual=$(git rev-parse 'HEAD^{tree}') || exit 1
actual_parents=$(git show -s --format=%P HEAD) || exit 1
if [ "$actual" != "$tree" ] || [ "$actual_parents" != "$parents" ]; then
  echo "错误: 实际提交树或父链与已验证对象不一致；保留提交并调查" >&2
  exit 1
fi
git rev-parse HEAD
