#!/usr/bin/env bash
# xml_edit.sh — Encoding-safe XML editor
# 工作原理：iconv 转 UTF-8 → 编辑 → iconv 转回原编码，XML 声明中的 encoding 始终保留。
# 依赖：iconv（系统自带）、perl（系统自带）、xmllint（libxml2，可选）
# 可选多编辑：jq（brew install jq）

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

FILE=""
OLD_STR=""
NEW_STR=""
EDITS_FILE=""
SEARCH_KW=""
LIST_PROCS=false
DRY_RUN=false
NO_VALIDATE=false
KEEP_BACKUP=false
COUNT_ONLY=false
BEFORE=2
AFTER=2

die()  { echo "[ERROR] $*" >&2; exit 1; }
info() { echo "[INFO] $*"; }
ok()   { echo "[OK]   $*"; }
done_msg() { echo "[DONE] $*"; }

usage() {
    cat >&2 <<'EOF'
用法（只读）:
  xml_edit.sh --file FILE --search KEYWORD [--before N] [--after N]
  xml_edit.sh --file FILE --list-procs

用法（单条修改）:
  xml_edit.sh --file FILE --old "旧文本" --new "新文本" [--count|--dry-run]

用法（多条修改，需要 jq）:
  xml_edit.sh --file FILE --edits /tmp/edits.json [--count|--dry-run]

选项:
  --count          仅统计锚点出现次数，不修改文件
  --dry-run        完整模拟（含 xmllint），不写文件
  --no-validate    跳过 xmllint
  --keep-backup    成功后保留 .bak
EOF
    exit 1
}

# ── 参数解析 ────────────────────────────────────────────────────────────────
while [[ $# -gt 0 ]]; do
    case "$1" in
        --file)         FILE="$2";       shift 2 ;;
        --old)          OLD_STR="$2";    shift 2 ;;
        --new)          NEW_STR="$2";    shift 2 ;;
        --edits)        EDITS_FILE="$2"; shift 2 ;;
        --search)       SEARCH_KW="$2";  shift 2 ;;
        --list-procs)   LIST_PROCS=true; shift   ;;
        --before)       BEFORE="$2";     shift 2 ;;
        --after)        AFTER="$2";      shift 2 ;;
        --count)        COUNT_ONLY=true; shift   ;;
        --dry-run)      DRY_RUN=true;    shift   ;;
        --no-validate)  NO_VALIDATE=true;shift   ;;
        --keep-backup)  KEEP_BACKUP=true;shift   ;;
        -h|--help)      usage ;;
        *) die "未知参数: $1" ;;
    esac
done

[[ -z "$FILE" ]]  && die "--file 必填"
[[ -f "$FILE" ]]  || die "文件不存在: $FILE"

# ── 检测编码 ────────────────────────────────────────────────────────────────
ENCODING=$(head -1 "$FILE" | grep -oE 'encoding="[^"]+"' | grep -oE '"[^"]*"' | tr -d '"')
[[ -z "$ENCODING" ]] && ENCODING="UTF-8"
ENC_UP=$(echo "$ENCODING" | tr '[:lower:]' '[:upper:]')
ENC_LO=$(echo "$ENCODING" | tr '[:upper:]' '[:lower:]')

info "file:     $FILE"
info "encoding: $ENC_LO"

# ── 转 UTF-8 临时文件 ────────────────────────────────────────────────────────
TMP_UTF8="/tmp/xml_sh_$$.xml"
trap 'rm -f "$TMP_UTF8" "${TMP_UTF8}.new" 2>/dev/null' EXIT

if [[ "$ENC_UP" == "UTF-8" || "$ENC_UP" == "UTF8" ]]; then
    cp "$FILE" "$TMP_UTF8"
else
    iconv -f "$ENC_UP" -t UTF-8 "$FILE" > "$TMP_UTF8" \
        || die "iconv 解码失败，请确认文件编码与 XML 声明一致"
fi

# ── 只读：列出所有 Proc ───────────────────────────────────────────────────────
if [[ "$LIST_PROCS" == true ]]; then
    grep -n 'Proc ID=' "$TMP_UTF8" | sed 's/.*Proc ID="\([^"]*\)".*/\1/' \
        | awk -F: '{printf "line %-6s %s\n", $1, $2}' || true
    exit 0
fi

# ── 只读：搜索关键字 ──────────────────────────────────────────────────────────
if [[ -n "$SEARCH_KW" ]]; then
    grep -n "$SEARCH_KW" "$TMP_UTF8" | while IFS=: read -r lineno rest; do
        START=$(( lineno - BEFORE ))
        END=$(( lineno + AFTER ))
        [[ $START -lt 1 ]] && START=1
        awk -v s="$START" -v e="$END" -v hit="$lineno" \
            'NR>=s && NR<=e { printf "%s%3d: %s\n", (NR==hit ? " > " : "   "), NR, $0 }' \
            "$TMP_UTF8"
        echo ""
    done
    exit 0
fi

# ── 工具函数 ─────────────────────────────────────────────────────────────────

# 统计字符串在文件中的精确出现次数（perl 全文匹配，避免跨行漏计）
count_str() {
    local str="$1"
    OLD_STR="$str" perl -0777 -ne 'print scalar(() = /\Q$ENV{OLD_STR}\E/gs)' "$TMP_UTF8"
}

# 就地替换（perl 全文，精确字符串，不解释正则）
replace_str() {
    local old="$1" new="$2"
    OLD_STR="$old" NEW_STR="$new" \
        perl -0777 -pe 's/\Q$ENV{OLD_STR}\E/$ENV{NEW_STR}/gs' \
        "$TMP_UTF8" > "${TMP_UTF8}.new" \
    && mv "${TMP_UTF8}.new" "$TMP_UTF8"
}

# 预检单条锚点，输出 [OK]/[MISS]/[DUP]，返回 0=OK 1=非法
check_anchor() {
    local str="$1" label="${2:-$1}"
    local cnt
    cnt=$(count_str "$str")
    if   [[ "$cnt" -eq 0 ]]; then echo "[MISS] count=0: '$label'";  return 1
    elif [[ "$cnt" -gt 1 ]]; then echo "[DUP]  count=$cnt: '$label'"; return 1
    else                          ok   "count=  1: '$label'";        return 0
    fi
}

# ── 多条修改模式（--edits）────────────────────────────────────────────────────
if [[ -n "$EDITS_FILE" ]]; then
    [[ -f "$EDITS_FILE" ]] || die "edits 文件不存在: $EDITS_FILE"
    command -v jq &>/dev/null || die "多条修改模式需要 jq（brew install jq）"

    N=$(jq 'length' "$EDITS_FILE")
    ALL_OK=true

    for i in $(seq 0 $((N-1))); do
        OLD=$(jq -r ".[$i].old" "$EDITS_FILE")
        check_anchor "$OLD" || ALL_OK=false
    done

    if [[ "$COUNT_ONLY" == true ]]; then
        [[ "$ALL_OK" == true ]] && echo "" && ok "All $N anchor(s) appear exactly once -- safe to edit."
        exit 0
    fi

    [[ "$ALL_OK" == true ]] || die "预检失败，请先修正锚点后重试"
    ok "preflight: $N anchor(s) each occur exactly once"

    for i in $(seq 0 $((N-1))); do
        OLD=$(jq -r ".[$i].old" "$EDITS_FILE")
        NEW=$(jq -r ".[$i].new" "$EDITS_FILE")
        OLD_BYTES=$(echo -n "$OLD" | wc -c | tr -d ' ')
        NEW_BYTES=$(echo -n "$NEW" | wc -c | tr -d ' ')
        replace_str "$OLD" "$NEW"
        ok "edit #$((i+1)): ${OLD_BYTES}B -> ${NEW_BYTES}B"
    done

# ── 单条修改模式（--old / --new）────────────────────────────────────────────
elif [[ -n "$OLD_STR" ]]; then
    [[ -z "$NEW_STR" && "$COUNT_ONLY" == false ]] && die "--new 必填（非 --count 模式）"

    if [[ "$COUNT_ONLY" == true ]]; then
        check_anchor "$OLD_STR" || true
        cnt=$(count_str "$OLD_STR")
        [[ "$cnt" -eq 1 ]] && echo "" && ok "All 1 anchor(s) appear exactly once -- safe to edit."
        exit 0
    fi

    check_anchor "$OLD_STR" || die "预检失败"
    ok "preflight: 1 anchor(s) each occur exactly once"

    OLD_BYTES=$(echo -n "$OLD_STR" | wc -c | tr -d ' ')
    NEW_BYTES=$(echo -n "$NEW_STR" | wc -c | tr -d ' ')
    replace_str "$OLD_STR" "$NEW_STR"
    ok "edit #1: ${OLD_BYTES}B -> ${NEW_BYTES}B"

else
    usage
fi

# ── xmllint 校验 ─────────────────────────────────────────────────────────────
# 临时文件已是 UTF-8 字节，但 XML 头仍声明原编码；需临时改声明让 xmllint 识别
if [[ "$NO_VALIDATE" != true ]]; then
    if command -v xmllint &>/dev/null; then
        VAL_FILE="${TMP_UTF8}.val"
        LC_ALL=C sed "s/encoding=\"[^\"]*\"/encoding=\"UTF-8\"/" "$TMP_UTF8" > "$VAL_FILE"
        xmllint --noout "$VAL_FILE" && ok "xmllint: XML OK" || { rm -f "$VAL_FILE"; die "xmllint 校验失败，已中止"; }
        rm -f "$VAL_FILE"
    else
        echo "[WARN] xmllint 未安装，跳过校验（brew install libxml2）"
    fi
fi

# ── dry-run 到此结束 ─────────────────────────────────────────────────────────
if [[ "$DRY_RUN" == true ]]; then
    ORIG_SIZE=$(wc -c < "$FILE" | tr -d ' ')
    NEW_SIZE=$(wc -c < "$TMP_UTF8" | tr -d ' ')
    info "mode:     DRY RUN (original file will NOT be modified)"
    info "would write: ${ORIG_SIZE}B -> ${NEW_SIZE}B"
    done_msg "dry run: edit(s) would apply successfully"
    exit 0
fi

# ── 转回原编码写入 ────────────────────────────────────────────────────────────
BAK="${FILE}.bak"
if [[ -f "$BAK" ]]; then
    BAK="${FILE}.bak.$(date +%Y%m%d-%H%M%S)"
fi
cp "$FILE" "$BAK"
info "backup:   $BAK"

ORIG_SIZE=$(wc -c < "$FILE" | tr -d ' ')

if [[ "$ENC_UP" == "UTF-8" || "$ENC_UP" == "UTF8" ]]; then
    cp "$TMP_UTF8" "$FILE"
else
    iconv -f UTF-8 -t "$ENC_UP" "$TMP_UTF8" > "$FILE" || {
        cp "$BAK" "$FILE"
        rm -f "$BAK"
        die "iconv 回转编码失败，原文件已恢复"
    }
fi

NEW_SIZE=$(wc -c < "$FILE" | tr -d ' ')
info "written:  ${ORIG_SIZE}B -> ${NEW_SIZE}B"

if [[ "$KEEP_BACKUP" != true ]]; then
    rm -f "$BAK"
    info "backup removed (success)"
fi

done_msg "1 edit(s) applied successfully"
