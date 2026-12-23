#!/usr/bin/env python3
"""校验需求理解稿的可裁决性，不证明业务真实性。

用法: python3 check_understanding.py <understanding.md> [--root <项目根目录>]
退出码:
  0 通过：每条业务期望有来源或挂到疑点，每个疑点有候选、区分输入、反证、证据与结论
  1 未通过（按输出逐条补调查后重跑）
  2 文件不可读

理解稿只要求三个二级标题：`## 目标`、`## 业务期望`、`## 疑点`，其余内容格式自由。
- 业务期望：每个列表项带 `[源:<定位>]`；没有来源的写 `[推断]` 并注明 `见 Q-n`，把它变成疑点。
- 疑点：每个疑点以 `### Q-n <问题>` 开头，下列字段各占一行：
  `- 候选：`（至少两行）、`- 区分输入：`、`- 反证（子代理）：` 或 `- 反证（自检）：`、
  `- 证据：`、`- 结论：已确认｜默认采用｜阻塞 …`。
  没有疑点时，`## 疑点` 下写一行 `无疑点：<依据>`。
- 证据必须是可解析的定位，至少一种：
  `<路径>:<行>@<提交>`（其他仓库的目标版本代码）、`git show|grep|log|blame … <提交>`、
  `svn … r<修订>`、`get_xxx … <任务/需求编号>`（接口回读）、`回执:<编号或路径>`、
  http(s) 链接，或本仓库中存在的文件（`路径[:行[-行]]`，行号须在文件范围内）。
  本仓库路径按 --root（缺省为理解稿所在项目根）解析，不存在或行号越界不通过。
- 反证（子代理）须写 `回执:<子代理任务号或转录路径>`；写路径时文件须存在。
- 反证（自检）须另写一行 `- 自检原因：无实质歧义 <依据>`、`委派失败 回执:<…>`
  或 `宿主不支持 <依据>`；声明“无实质歧义”的疑点结论不能是“阻塞”。
任何字段写“待补”“TBD”“TODO”等占位内容不通过。
业务期望按列表顺序编号为 期望-1、期望-2……，供 requirements.md 引用。
"""
import re
import subprocess
import sys
from pathlib import Path

REQUIRED = ("目标", "业务期望", "疑点")
ITEM = re.compile(r"^\s*(?:[-*]|\d+[.、])\s+(.*)$")
SOURCE = re.compile(r"\[源[:：]\s*[^\]\s][^\]]*\]")
INFERRED_REF = re.compile(r"\[推断\].*?见\s*(Q-\d+)")
DOUBT = re.compile(r"^###\s+(Q-\d+)\s+\S")
FIELD = re.compile(r"^\s*-\s*(候选|区分输入|反证（(?:子代理|自检)）|自检原因|证据|结论)\s*[:：]\s*(.*)$")
RULING = re.compile(r"^(已确认|默认采用|阻塞)")
PLACEHOLDER = re.compile(r"(?<!等)待(?:补|填|更新)|稍后补|(?<![A-Za-z])(?:TBD|TODO|FIXME)(?![A-Za-z])|【填写", re.I)
SELF_CHECK_REASON = re.compile(r"^(无实质歧义|委派失败|宿主不支持)\s*\S")

# Evidence locators. Remote forms carry a revision or id that a reader can
# fetch; local forms must exist under the project root.
REV = r"[0-9a-f]{7,40}"
CODE_AT_REV = re.compile(rf"[\w.\-/]+\.[A-Za-z]\w{{0,7}}(?:[:#]L?\d+(?:-L?\d+)?)?@{REV}\b", re.A)
GIT_CMD = re.compile(rf"\bgit\b(?:\s+-C\s+\S+)?\s+(?:show|grep|log|blame)\b[^\n]*?\b{REV}\b")
SVN = re.compile(r"\bsvn\b[^\n]*?(?:\br\d+\b|-r\s*\d+|@\d+)")
READBACK = re.compile(r"\b(?:get|list|query)_\w+\b[^\n]*?(?:\bT\d{12}-\w+|\b[A-Z]{1,4}\d{3,}\b|\b\d{4,}\b)")
URL = re.compile(r"https?://\S+")
RECEIPT = re.compile(r"(?:回执|转录)\s*[:：]\s*([^\s，,；;。）)\]]+)")
LOCAL = re.compile(
    r"(?<![\w@./\-])((?:\.{1,2}/|/)?[\w.\-]+(?:/[\w.\-]+)*\.([A-Za-z]\w{0,7}))"
    r"(?::(\d+)(?:-(\d+))?|#L(\d+)(?:-L?(\d+))?)?",
    re.A,
)
KNOWN_EXT = {
    "java", "py", "ts", "tsx", "js", "jsx", "go", "rs", "c", "h", "cpp", "hpp", "cs", "kt", "scala",
    "sql", "xml", "yml", "yaml", "json", "jsonl", "md", "txt", "log", "properties", "sh", "vue",
    "html", "css", "groovy", "gradle", "toml", "ini", "cfg", "conf", "csv", "proto", "ftl", "jsp",
}


def sections(text):
    found, name = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(\S.*?)\s*$", line)
        if m and not line.startswith("###"):
            name = m.group(1)
            found[name] = []
        elif name:
            found[name].append(line)
    return found


def check_expectations(lines, doubt_ids):
    errors, items = [], 0
    for line in lines:
        m = ITEM.match(line)
        if not m:
            continue
        items += 1
        body = m.group(1)
        if PLACEHOLDER.search(body):
            errors.append(f"业务期望仍是占位内容：{body[:40]}")
            continue
        if SOURCE.search(body):
            continue
        ref = INFERRED_REF.search(body)
        if not ref:
            errors.append(f"业务期望缺来源：{body[:40]}（加 [源:<定位>]，或写 [推断] 并注明 见 Q-n）")
        elif ref.group(1) not in doubt_ids:
            errors.append(f"业务期望引用了不存在的疑点 {ref.group(1)}：{body[:40]}")
    if not items:
        errors.append("## 业务期望 下没有列表项")
    return errors


def parse_doubts(lines):
    doubts, current = {}, None
    for line in lines:
        m = DOUBT.match(line)
        if m:
            current = doubts.setdefault(m.group(1), {"候选": []})
            continue
        f = FIELD.match(line)
        if current is not None and f and f.group(2).strip():
            key = "反证" if f.group(1).startswith("反证") else f.group(1)
            if key == "候选":
                current["候选"].append(f.group(2).strip())
            else:
                current[key] = f.group(2).strip()
                if key == "反证":
                    current["反证方式"] = "子代理" if "子代理" in f.group(1) else "自检"
    return doubts


def default_root(path):
    """Project root for an understanding draft: <root>/.aegis/dev-hub-evidence/<id>/understanding.md."""
    path = Path(path).resolve()
    if len(path.parents) > 3 and path.parents[1].name == "dev-hub-evidence" and path.parents[2].name == ".aegis":
        return path.parents[3]
    try:
        top = subprocess.run(["git", "-C", str(path.parent), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=5)
        if top.returncode == 0 and top.stdout.strip():
            return Path(top.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return path.parent


def _resolve(raw, roots):
    p = Path(raw)
    candidates = [p] if p.is_absolute() else [Path(r) / p for r in roots]
    return next((c for c in candidates if c.is_file()), None)


def _line_count(path):
    try:
        with open(path, "rb") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0


def receipt_problem(value, roots):
    """None when value carries a receipt id or an existing receipt path."""
    m = RECEIPT.search(value)
    if not m:
        return "缺少回执（写 回执:<子代理任务号或转录路径>）"
    ref = m.group(1)
    if "/" in ref or "\\" in ref or re.search(r"\.[A-Za-z]\w{0,7}$", ref):
        return None if _resolve(ref, roots) else f"回执路径 {ref} 不存在"
    return None if re.fullmatch(r"[\w\-:.#]{6,}", ref) else f"回执编号 {ref} 过短或含非法字符"


def locator_problems(value, roots):
    """Return (has_locator, problems) for one evidence value."""
    problems, found = [], False
    rest = value
    for pattern in (CODE_AT_REV, GIT_CMD, SVN, READBACK, URL):
        if pattern.search(rest):
            found = True
            rest = pattern.sub(" ", rest)
    if RECEIPT.search(rest):
        problem = receipt_problem(rest, roots)
        if problem:
            problems.append(problem)
        else:
            found = True
        rest = RECEIPT.sub(" ", rest)
    for m in LOCAL.finditer(rest):
        raw, ext = m.group(1), m.group(2).lower()
        if "/" not in raw and ext not in KNOWN_EXT:
            continue
        target = _resolve(raw, roots)
        if target is None:
            problems.append(f"证据文件 {raw} 在项目中不存在（其他仓库写成 <路径>:<行>@<提交>）")
            continue
        lines = [int(x) for x in m.groups()[2:] if x]
        total = _line_count(target)
        if any(n < 1 or n > total for n in lines):
            problems.append(f"证据 {m.group(0)} 行号超出文件范围（共 {total} 行）")
            continue
        found = True
    return found, problems


def check_doubts(lines, doubts, roots=()):
    if not doubts:
        if any(re.match(r"^\s*无疑点[:：]\s*\S", l) for l in lines):
            return []
        return ["## 疑点 下既无 ### Q-n 疑点，也无“无疑点：<依据>”"]
    errors = []
    for qid, d in doubts.items():
        if len(d["候选"]) < 2:
            errors.append(f"{qid} 候选解释少于两条")
        for key in ("区分输入", "反证", "证据", "结论"):
            if key not in d:
                errors.append(f"{qid} 缺少 {key}" + ("（写明 反证（子代理） 或 反证（自检））" if key == "反证" else ""))
        for key, value in [("候选", c) for c in d["候选"]] + [(k, v) for k, v in d.items() if k not in ("候选", "反证方式")]:
            if PLACEHOLDER.search(value):
                errors.append(f"{qid} {key} 仍是占位内容（{PLACEHOLDER.search(value).group(0)}）；反证未返回前不能成文")
        if "证据" in d:
            found, problems = locator_problems(d["证据"], roots)
            errors += [f"{qid} {p}" for p in problems]
            if not found and not problems:
                errors.append(f"{qid} 证据没有可回读的定位（<路径>:<行>@<提交>、git/svn 修订、get_xxx <编号> 回读、回执:<编号> 或本仓库存在的文件）")
        if d.get("反证方式") == "子代理":
            problem = receipt_problem(d["反证"], roots)
            if problem:
                errors.append(f"{qid} 反证（子代理）{problem}")
        elif d.get("反证方式") == "自检":
            reason = d.get("自检原因", "")
            m = SELF_CHECK_REASON.match(reason)
            if not m:
                errors.append(f"{qid} 反证（自检）须写 - 自检原因：无实质歧义 <依据>｜委派失败 回执:<…>｜宿主不支持 <依据>")
            elif m.group(1) == "委派失败" and receipt_problem(reason, roots):
                errors.append(f"{qid} 自检原因为委派失败时须附 {receipt_problem(reason, roots)}")
            elif m.group(1) == "无实质歧义" and d.get("结论", "").startswith("阻塞"):
                errors.append(f"{qid} 声明无实质歧义却结论为阻塞，二者矛盾；实质歧义须委派反证")
        if "结论" in d and not RULING.match(d["结论"]):
            errors.append(f"{qid} 结论须以 已确认、默认采用 或 阻塞 开头")
    return errors


def check(text, root=None, base=None):
    """root: project root for local evidence paths; base: the draft's directory."""
    roots = [Path(r) for r in (root, base) if r] or [Path.cwd()]
    found = sections(text)
    errors = [f"缺少二级标题 ## {name}" for name in REQUIRED if name not in found]
    if errors:
        return errors, {}
    if not any(l.strip() for l in found["目标"]):
        errors.append("## 目标 为空")
    doubts = parse_doubts(found["疑点"])
    errors += check_expectations(found["业务期望"], set(doubts))
    errors += check_doubts(found["疑点"], doubts, roots)
    return errors, doubts


def parse_args(argv):
    args, root = [], None
    it = iter(argv[1:])
    for a in it:
        if a == "--root":
            root = next(it, None)
            if root is None:
                return None, None
        elif a.startswith("--root="):
            root = a.split("=", 1)[1]
        else:
            args.append(a)
    return (args[0] if len(args) == 1 else None), root


def main(argv):
    path, root = parse_args(argv)
    if path is None:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"ERROR  无法读取理解稿（须为 UTF-8 文本）：{exc}", file=sys.stderr)
        return 2
    errors, doubts = check(text, root or default_root(path), Path(path).resolve().parent)
    if errors:
        for e in errors:
            print(f"FAIL  {e}")
        return 1
    blocking = sum(d.get("结论", "").startswith("阻塞") for d in doubts.values())
    print(f"OK  理解稿可裁决性校验通过：疑点 {len(doubts)} 个，阻塞 {blocking} 个")
    print("NOTE  本校验只核对证据定位可解析、本仓库路径存在，不证明业务事实或证据内容真实")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
