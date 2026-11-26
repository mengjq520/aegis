#!/usr/bin/env python3
"""Aegis harness CLI: list | search | info | validate.

Manifest (install-manifest.json) only stores tier membership lists.
Skill metadata is read from each SKILL.md frontmatter.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_FM = (
    "name",
    "type",
    "description",
    "version",
    "status",
    "responsibility",
)
CONTRACT_ALL = (
    "risk",
    "triggers",
    "inputs",
    "outputs",
    "boundaries",
    "failure_codes",
    "gates",
)
LIST_KEYS = ("triggers", "inputs", "outputs", "boundaries", "failure_codes", "gates")


def find_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in [here.parent.parent, here.parent.parent.parent, Path.cwd()]:
        if (candidate / "skills" / "install-manifest.json").is_file() and (
            candidate / "workflows"
        ).is_dir():
            return candidate
        nested = candidate / ".claude"
        if (nested / "skills" / "install-manifest.json").is_file() and (
            nested / "workflows"
        ).is_dir():
            return nested
    raise SystemExit("ERROR: cannot locate Aegis root (skills/ + workflows/)")


def load_manifest(root: Path) -> dict:
    with (root / "skills" / "install-manifest.json").open(encoding="utf-8") as f:
        return json.load(f)


def skill_dirs(root: Path) -> list[Path]:
    return sorted(
        p
        for p in (root / "skills").iterdir()
        if p.is_dir() and not p.name.startswith("_") and p.name not in {"scripts", "tests"}
    )


def extract_frontmatter(text: str) -> str | None:
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end < 0:
        return None
    return text[3:end]


def fm_has_key(fm: str, key: str) -> bool:
    return re.search(rf"(?m)^{re.escape(key)}\s*:", fm) is not None


def fm_scalar(fm: str, key: str) -> str | None:
    m = re.search(rf"(?m)^{re.escape(key)}\s*:\s*(.*)$", fm)
    if not m:
        return None
    val = m.group(1).strip().strip("'\"")
    if val in ("", "|", ">", "|-", "|+", ">-", ">+"):
        lines = fm.splitlines()
        for i, line in enumerate(lines):
            if re.match(rf"^{re.escape(key)}\s*:", line):
                parts = []
                for nxt in lines[i + 1 :]:
                    if re.match(r"^[A-Za-z0-9_-]+\s*:", nxt):
                        break
                    if nxt.strip():
                        parts.append(nxt.strip())
                return " ".join(parts) if parts else ""
        return ""
    return val


def fm_list_nonempty(fm: str, key: str) -> bool:
    m = re.search(rf"(?m)^{re.escape(key)}\s*:\s*(.*)$", fm)
    if not m:
        return False
    inline = m.group(1).strip()
    if inline.startswith("[") and "]" in inline:
        return bool(inline.strip("[]").strip())
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        if re.match(rf"^{re.escape(key)}\s*:", line):
            for nxt in lines[i + 1 :]:
                if re.match(r"^[A-Za-z0-9_-]+\s*:", nxt):
                    break
                if re.match(r"^\s+-\s+\S", nxt):
                    return True
            return False
    return False


def fm_list_items(fm: str, key: str) -> list[str]:
    m = re.search(rf"(?m)^{re.escape(key)}\s*:\s*(.*)$", fm)
    if not m:
        return []
    inline = m.group(1).strip()
    if inline.startswith("[") and "]" in inline:
        inner = inline.strip()[1 : inline.rfind("]")].strip()
        return [x.strip().strip("'\"") for x in inner.split(",") if x.strip()] if inner else []
    items: list[str] = []
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        if re.match(rf"^{re.escape(key)}\s*:", line):
            for nxt in lines[i + 1 :]:
                if re.match(r"^[A-Za-z0-9_-]+\s*:", nxt):
                    break
                mm = re.match(r"^\s+-\s+(\S.*)$", nxt)
                if mm:
                    items.append(mm.group(1).strip().strip("'\""))
            break
    return items


def parse_mcp(fm: str) -> list[str]:
    # dependencies:\n  mcp:\n    - dev-hub
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^dependencies\s*:", line):
            items: list[str] = []
            in_mcp = False
            for nxt in lines[i + 1 :]:
                if re.match(r"^[A-Za-z0-9_-]+\s*:", nxt) and not nxt.startswith(" "):
                    break
                if re.match(r"^\s+mcp\s*:", nxt):
                    in_mcp = True
                    inline = nxt.split(":", 1)[1].strip()
                    if inline.startswith("["):
                        return [x.strip().strip("'\"") for x in inline.strip("[]").split(",") if x.strip()]
                    continue
                if in_mcp:
                    if re.match(r"^\s+[A-Za-z0-9_-]+\s*:", nxt) and not re.match(r"^\s+-\s+", nxt):
                        break
                    mm = re.match(r"^\s+-\s+(\S+)$", nxt)
                    if mm:
                        items.append(mm.group(1).strip())
                    elif re.match(r"^\s+[A-Za-z0-9_-]+\s*:", nxt):
                        break
            return items
    return []


def parse_dependency_scripts(fm: str) -> list[str]:
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        if not re.match(r"^dependencies\s*:", line):
            continue
        items: list[str] = []
        in_scripts = False
        for nxt in lines[i + 1 :]:
            if re.match(r"^[A-Za-z0-9_-]+\s*:", nxt) and not nxt.startswith(" "):
                break
            if re.match(r"^\s+scripts\s*:", nxt):
                in_scripts = True
                inline = nxt.split(":", 1)[1].strip()
                if inline.startswith("["):
                    return [
                        x.strip().strip("'\"")
                        for x in inline.strip("[]").split(",")
                        if x.strip()
                    ]
                continue
            if in_scripts:
                if re.match(r"^\s+[A-Za-z0-9_-]+\s*:", nxt) and not re.match(
                    r"^\s+-\s+", nxt
                ):
                    break
                match = re.match(r"^\s+-\s+(\S+)$", nxt)
                if match:
                    items.append(match.group(1).strip().strip("'\""))
        return items
    return []


def tier_index(manifest: dict) -> dict[str, str]:
    index: dict[str, str] = {}
    for tier in ("core", "optional", "extension"):
        for name in manifest.get(tier) or []:
            if name in index:
                raise SystemExit(f"ERROR: skill `{name}` listed in multiple tiers")
            index[name] = tier
    return index


def read_skill_meta(root: Path, name: str, tier: str) -> dict:
    path = root / "skills" / name / "SKILL.md"
    meta = {
        "name": name,
        "tier": tier,
        "path": f"skills/{name}",
        "risk": "unknown",
        "requires_user_gate": False,
        "mcp": [],
        "description": "",
        "responsibility": "",
        "skill_md_exists": path.is_file(),
        "gates": [],
    }
    if not path.is_file():
        return meta
    fm = extract_frontmatter(path.read_text(encoding="utf-8"))
    if not fm:
        return meta
    meta["risk"] = fm_scalar(fm, "risk") or "unknown"
    meta["description"] = fm_scalar(fm, "description") or ""
    meta["responsibility"] = fm_scalar(fm, "responsibility") or ""
    meta["mcp"] = parse_mcp(fm)
    gates = fm_list_items(fm, "gates")
    meta["gates"] = gates
    meta["requires_user_gate"] = any(
        g in ("user-confirm", "plan-confirm", "commit-confirm") for g in gates
    )
    fm_tier = fm_scalar(fm, "tier")
    if fm_tier:
        meta["fm_tier"] = fm_tier
    return meta


def iter_registered(root: Path, manifest: dict) -> list[dict]:
    rows = []
    for name, tier in sorted(tier_index(manifest).items()):
        rows.append(read_skill_meta(root, name, tier))
    return rows


def cmd_list(root: Path, manifest: dict, tier: str | None) -> int:
    print(f"{'NAME':<28} {'TIER':<10} {'RISK':<8} GATE  MCP  DESCRIPTION")
    for meta in iter_registered(root, manifest):
        if tier and meta["tier"] != tier:
            continue
        gate = "yes" if meta["requires_user_gate"] else "no"
        mcp = ",".join(meta["mcp"]) or "-"
        desc = meta["description"][:48]
        print(
            f"{meta['name']:<28} {meta['tier']:<10} {meta['risk']:<8} "
            f"{gate:<4} {mcp:<12} {desc}"
        )
    return 0


def cmd_search(root: Path, manifest: dict, query: str) -> int:
    q = query.lower()
    hits = []
    for meta in iter_registered(root, manifest):
        blob = " ".join(
            [
                meta["name"],
                meta["description"],
                meta["responsibility"],
                meta["tier"],
                " ".join(meta["mcp"]),
            ]
        ).lower()
        if q in blob:
            hits.append(meta)
    if not hits:
        print(f"No skills matching: {query}")
        return 1
    for meta in hits:
        print(f"{meta['name']}\t{meta['tier']}\t{meta['description'][:80]}")
    return 0


def cmd_info(root: Path, manifest: dict, name: str) -> int:
    index = tier_index(manifest)
    if name not in index:
        print(f"ERROR: unknown skill in manifest: {name}", file=sys.stderr)
        return 1
    meta = read_skill_meta(root, name, index[name])
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


def check_skills(root: Path, manifest: dict, errors: list[str], warnings: list[str]) -> None:
    index = tier_index(manifest)
    for name, tier in index.items():
        if not (root / "skills" / name / "SKILL.md").is_file():
            errors.append(f"manifest.{tier}: missing skills/{name}/SKILL.md")

    for d in skill_dirs(root):
        skill_md = d / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"skill dir without SKILL.md: {d.name}")
            continue
        fm = extract_frontmatter(skill_md.read_text(encoding="utf-8"))
        if fm is None:
            errors.append(f"{d.name}: SKILL.md missing YAML frontmatter")
            continue

        disabled = (fm_scalar(fm, "disable-model-invocation") or "").lower() == "true"
        if d.name not in index:
            if not disabled:
                errors.append(
                    f"{d.name}: not in install-manifest.json; "
                    "set disable-model-invocation: true or register the skill"
                )
            continue
        if d.name == "git-commit":
            if not disabled:
                errors.append("git-commit: manifest skill must keep disable-model-invocation: true")
        elif disabled:
            errors.append(
                f"{d.name}: install-manifest.json skill must stay auto-invocable; "
                "remove disable-model-invocation"
            )

        for key in REQUIRED_FM:
            if not fm_has_key(fm, key):
                errors.append(f"{d.name}: missing required frontmatter `{key}`")

        name_val = fm_scalar(fm, "name")
        if name_val and name_val != d.name:
            warnings.append(f"{d.name}: frontmatter name `{name_val}` != directory")

        desc = fm_scalar(fm, "description") or ""
        if len(desc) < 20:
            warnings.append(f"{d.name}: description shorter than 20 chars")

        responsibility_keys = re.findall(r"(?m)^responsibility\s*:", fm)
        if len(responsibility_keys) != 1:
            errors.append(
                f"{d.name}: must declare exactly one responsibility (got {len(responsibility_keys)})"
            )
        responsibility = fm_scalar(fm, "responsibility") or ""
        if len(responsibility) < 8:
            errors.append(
                f"{d.name}: responsibility must describe one non-empty problem class"
            )

        fm_tier = fm_scalar(fm, "tier")
        if d.name in index and fm_tier and fm_tier != index[d.name]:
            errors.append(
                f"{d.name}: frontmatter tier `{fm_tier}` != manifest tier `{index[d.name]}`"
            )

        tier = index.get(d.name, "extension")
        required = CONTRACT_ALL
        missing = []
        for key in required:
            if key in LIST_KEYS:
                ok = fm_list_nonempty(fm, key)
            else:
                ok = fm_has_key(fm, key) and bool(fm_scalar(fm, key))
            if not ok:
                missing.append(key)
        if missing:
            errors.append(f"{d.name}: missing problem-skill contract fields: {', '.join(missing)}")

        outputs = fm_list_items(fm, "outputs")
        if not outputs:
            errors.append(
                f"{d.name}: problem-oriented Skill must expose at least one related output"
            )

        for script in parse_dependency_scripts(fm):
            if not (d / script).is_file():
                errors.append(f"{d.name}: dependency script missing: {script}")


# Retired splits that must not come back. One problem class stays one Skill/entry.
FORBIDDEN_SKILLS = (
    "dev-inbox",
    "dev-clarify",
    "dev-backfill",
    "devhub-task-detail",
    "requirement-decomposition",
    "decompose-story",
    "differential-review",
    "task-dispatch",
    "task-dispatch-router",
    "learning-resource-curation",
    "slack-message-delivery",
    "dev-retro",
    "explore-codebase",
    "debug-issue",
    "review-changes",
    "refactor-safely",
    "graphify-query",
    "graphify-update",
    "graphify-export",
    "graphify-corpus-add",
    "graphify-watch",
    "graphify-hook-config",
    "graphify-merge",
    "graphify-artifact-publish",
    "graphify-publish",
    "git-template-commit",
    "git-commit-workflow",
)
FORBIDDEN_PATHS = (
    "agents/code-simplifier.md",
    "agents/design-agent.md",
    "agents/dev-agent.md",
    "agents/dev-hub-agent.md",
    "commands/decompose-story.md",
    "commands/decompose-task.md",
    "commands/fetch-tasks.md",
    "commands/task-dispatch.md",
    "commands/git-commit.md",
    "commands/submit-task.md",
    "commands/code-review.md",
    "commands/architecture-review.md",
    "commands/add-skill.md",
    "commands/add-agent.md",
    "commands/add-pattern.md",
    "commands/validate-harness.md",
    "commands/memory-search.md",
    "output-styles/verbose.md",
    "output-styles/terse.md",
    "output-styles/review.md",
    "skills/_templates/SKILL.contract.md",
    "workflows/add-agent.yml",
    "workflows/add-skill.yml",
    "workflows/aegis-add-pattern.js",
    "workflows/aegis-architecture-review.js",
    "workflows/aegis-code-review.js",
    "workflows/aegis-do-task.js",
    "workflows/aegis-review.js",
    "workflows/aegis-memory.js",
    "workflows/architecture-review.yml",
    "workflows/clarification-template.yml",
    "workflows/code-review.yml",
    "workflows/create-feature.yml",
    "workflows/decompose-story.yml",
    "workflows/decompose-task.yml",
    "workflows/developer-growth-review.yml",
    "workflows/do-today.yml",
    "workflows/dry-run-cases.yml",
    ".aegis/templates/clarification.yml",
    ".aegis/templates/dry-run-cases.yml",
    "templates/run-record.md",
    "workflows/run-record.md",
    "workflows/run-record.yml",
    "workflows/fetch-tasks.yml",
    "workflows/git-commit.yml",
    "workflows/graphify-publish.yml",
    "workflows/memory-search.yml",
    "workflows/review.yml",
    "workflows/references/design-proposal.md",
    "workflows/references/task-dispatch-rules.md",
    "workflows/risk-policy.yml",
    "workflows/submit-task.yml",
    "workflows/task-dispatch.yml",
    "workflows/validate-harness.yml",
    "workflows/verification-policy.yml",
    "workflows/skill-evaluation.yml",
    "workflows/skill-evaluation.md",
    "workflows/skill-evolution-train.yml",
    "workflows/skill-evolution-train.md",
    "workflows/scripts/aegis-memory.js",
    "workflows/scripts/aegis-review.js",
    "workflows/scripts/fixtures/evolution-dataset.template-20.json",
    "workflows/scripts/fixtures/evolution-dataset.example.json",
    "workflows/scripts/aegis-evolution-case.sh",
    "workflows/scripts/aegis_client_matrix.py",
    "workflows/scripts/aegis_evolution_stability.py",
    "workflows/scripts/aegis_wiki_compile.py",
    "workflows/scripts/aegis_wiki_lifecycle.py",
    "workflows/scripts/aegis_evolution_sandbox.py",
    "workflows/scripts/aegis-do-task.js",
    "workflows/scripts/aegis-skill-gate.sh",
)


def check_forbidden_assets(root: Path, errors: list[str]) -> None:
    for name in FORBIDDEN_SKILLS:
        if (root / "skills" / name / "SKILL.md").is_file():
            errors.append(f"retired skill resurrected: skills/{name}/")
    for rel in FORBIDDEN_PATHS:
        if (root / rel).exists():
            errors.append(f"retired entry resurrected: {rel}")


def check_workflow_skill_refs(root: Path, errors: list[str], warnings: list[str]) -> None:
    known = {p.name for p in skill_dirs(root)}
    pattern = re.compile(r"\.claude/skills/([a-z0-9-]+)/")
    for path in sorted((root / "workflows").glob("*.yml")):
        for name in set(pattern.findall(path.read_text(encoding="utf-8"))):
            if name not in known:
                errors.append(f"{path.name}: references missing skill `{name}`")


def check_commands(root: Path, errors: list[str], warnings: list[str]) -> None:
    cmd_dir = root / "commands"
    wf_dir = root / "workflows"
    if not cmd_dir.is_dir():
        warnings.append("commands/ directory missing")
        return
    pattern = re.compile(r"workflows/([a-z0-9-]+)\.yml")
    for path in sorted(cmd_dir.glob("*.md")):
        for name in pattern.findall(path.read_text(encoding="utf-8")):
            if not (wf_dir / f"{name}.yml").is_file():
                errors.append(f"commands/{path.name}: missing workflows/{name}.yml")


def check_hooks(root: Path, errors: list[str], warnings: list[str]) -> None:
    settings = root / "settings.json"
    if not settings.is_file() and root.name == ".claude":
        candidate = root.parent / "settings.json"
        if candidate.is_file():
            settings = candidate
    if not settings.is_file():
        warnings.append("settings.json not found; skip hook path checks")
        return
    text = settings.read_text(encoding="utf-8")
    for match in re.finditer(r"hooks/([a-z0-9_.-]+\.sh)", text):
        name = match.group(1)
        if (root / "hooks" / name).is_file():
            continue
        if (root / ".claude" / "hooks" / name).is_file():
            continue
        if Path("hooks").joinpath(name).is_file():
            continue
        errors.append(f"settings.json references missing hooks/{name}")


def check_patterns(root: Path, errors: list[str], warnings: list[str]) -> None:
    patterns_dir = root / "workflows" / "patterns"
    if not patterns_dir.is_dir():
        warnings.append("workflows/patterns/ missing")
        return
    files = sorted(
        p.name for p in patterns_dir.glob("*.yml") if not p.name.startswith("_")
    )
    if not files:
        warnings.append("no pattern yml files under workflows/patterns/")
        return
    index = root / "workflows" / "patterns" / "README.md"
    index_text = index.read_text(encoding="utf-8") if index.is_file() else ""
    if not index.is_file():
        warnings.append("workflows/patterns/README.md missing")
    for name in files:
        if name not in index_text:
            warnings.append(f"pattern `{name}` not listed in workflows/patterns/README.md")
    # require high-frequency set
    for required in ("add-db-field.yml", "add-api-endpoint.yml", "fix-bug.yml"):
        if required not in files:
            errors.append(f"missing required high-frequency pattern: {required}")


def parse_section(text: str, heading_prefix: str) -> str:
    lines = text.splitlines()
    capturing = False
    collected: list[str] = []
    for line in lines:
        if line.strip().startswith(heading_prefix):
            capturing = True
            continue
        if capturing and re.match(r"^## [^#]", line):
            break
        if capturing:
            collected.append(line)
    return "\n".join(collected)


_TABLE_HEADER_CELLS = {
    "命令/方式",
    "结果",
    "说明",
    "等级",
    "问题",
    "处理状态",
    "---------",
    "----",
    "AC",
    "ID",
    "验收标准",
    "验证方式",
    "步骤",
    "内容",
    "覆盖 AC",
    "状态",
    "字段",
    "结论",
}

_AC_ID_RE = re.compile(r"\bAC-\d+\b")
_AC_SKIP_RE = re.compile(r"AC 跳过原因：\s*\S")


def extract_ac_ids(section: str) -> list[str]:
    seen: list[str] = []
    for match in _AC_ID_RE.findall(section):
        if match not in seen:
            seen.append(match)
    return seen


def has_ac_skip_reason(text: str) -> bool:
    return bool(_AC_SKIP_RE.search(text))


_VAGUE_RE = re.compile(
    r"(正确|正常|合理|适当|合适|完善|优化|友好|稳定|尽快|尽量|"
    r"视情况|按需|更好|提升|改进|处理好|没问题|良好|"
    r"properly|correctly|appropriately|etc\.?)",
    re.I,
)
_OBSERVABLE_RE = re.compile(
    r"(复现|返回|等于|包含|存在|不存在|通过|失败|拒绝|阻断|"
    r"抛出|写入|删除|显示|隐藏|报错|状态码|deny|pass|fail|"
    r"不再|变为|恢复为|有且仅有|至少|至多|必须|不得|"
    r"\d+|grep|curl|mvn|diff|测试通过)",
    re.I,
)
_PLACEHOLDER_RE = re.compile(
    r"^(tbd|todo|xxx+|n/?a|待定|待补充|待填写|待确认|占位|\.{2,}|…|/|／|无|-)$",
    re.I,
)
_EXECUTABLE_METHOD_RE = re.compile(
    r"(mvn|gradle|gradlew|npm|pnpm|yarn|pytest|python\s+-m\s+pytest|"
    r"-Dtest=|#test|curl|dev-hub|用例|T\d{8,}|人工验证|manual|verify-exec|"
    r"integration|冒烟|单测|集成测试|mvn test|gradlew test|复现|回归|TDD)",
    re.I,
)
_REVIEW_CONCLUSION = {"覆盖", "偏离", "未验证", "未涉及", "结论"}


def parse_contract_ac_rows(text: str) -> list[tuple[str, str, str]]:
    """Parse `| AC-n | 验收标准 | 验证方式 |` rows from the change contract."""
    rows: list[tuple[str, str, str]] = []
    for line in parse_section(text, "## 变更契约").splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if not re.fullmatch(r"AC-\d+", cells[0]):
            continue
        if cells[1] in _REVIEW_CONCLUSION or cells[1] == "验收标准":
            continue
        rows.append((cells[0], cells[1], cells[2]))
    return rows


def _field_placeholder(value: str) -> bool:
    t = value.strip()
    return (not t) or bool(_PLACEHOLDER_RE.match(t)) or (
        t.startswith("[") and t.endswith("]")
    )


def _criterion_ambiguous(criterion: str) -> str | None:
    t = criterion.strip()
    if _field_placeholder(t):
        return "验收标准为空或占位符"
    if _OBSERVABLE_RE.search(t):
        return None
    if _VAGUE_RE.search(t) or len(t) < 6:
        return "验收标准缺少可观察结果（不能只写正确/正常/完善/待定等笼统词）"
    return None


def _verification_method_weak(method: str) -> str | None:
    t = method.strip()
    if _field_placeholder(t):
        return "验证方式为空或占位符"
    if t.lower() in {"人工", "审查", "manual", "review"}:
        return None
    if _EXECUTABLE_METHOD_RE.search(t):
        return None
    if len(t) >= 12 and re.search(r"(步骤|检查|访问|调用|执行|确认|页面|接口)", t):
        return None
    return (
        "验证方式须为可执行命令（mvn test、gradlew test、pytest、-Dtest=…、curl…）"
        "或写清人工验证步骤"
    )


def ac_ambiguity_errors(path_name: str, text: str) -> list[str]:
    """Deterministic AC quality lint. Skip when there is no contract or AC skip reason."""
    if not re.search(r"^## 变更契约", text, re.M):
        return []
    if has_ac_skip_reason(text) and not parse_contract_ac_rows(text):
        return []

    rows = parse_contract_ac_rows(text)
    if extract_ac_ids(parse_section(text, "## 变更契约")) and not rows:
        return []

    errors: list[str] = []
    seen_ids: dict[str, int] = {}
    seen_criteria: dict[str, str] = {}
    for ac_id, criterion, method in rows:
        seen_ids[ac_id] = seen_ids.get(ac_id, 0) + 1
        reason = _criterion_ambiguous(criterion)
        if reason:
            errors.append(f"{path_name}: {ac_id} {reason}")
        method_reason = _verification_method_weak(method)
        if method_reason:
            errors.append(f"{path_name}: {ac_id} {method_reason}")
        key = re.sub(r"\s+", "", criterion)
        if key:
            prev = seen_criteria.get(key)
            if prev:
                errors.append(f"{path_name}: {ac_id} 与 {prev} 验收标准重复")
            else:
                seen_criteria[key] = ac_id
    for ac_id, count in seen_ids.items():
        if count > 1:
            errors.append(f"{path_name}: {ac_id} 重复出现 {count} 次")
    return errors


def ac_coverage_errors(
    path_name: str,
    text: str,
    *,
    completed: bool,
    verify_skipped: bool,
) -> list[str]:
    """Structural AC checks for completed run records. Legacy records without 变更契约 are skipped."""
    errors: list[str] = []
    if not completed or not re.search(r"^## 变更契约", text, re.M):
        return errors

    ac_ids = extract_ac_ids(parse_section(text, "## 变更契约"))
    if not ac_ids:
        if not has_ac_skip_reason(text):
            errors.append(
                f"{path_name}: completed=yes 但变更契约无 AC-n，也无「AC 跳过原因」"
            )
    else:
        plan_ids = set(extract_ac_ids(parse_section(text, "## 计划步骤")))
        verify_ids = set(extract_ac_ids(parse_section(text, "## 验证记录")))
        review = parse_section(text, "## 审查记录")
        review_rows = _ac_review_rows(review)
        for ac in ac_ids:
            if ac not in plan_ids:
                errors.append(f"{path_name}: {ac} 未出现在「计划步骤」")
            if not verify_skipped and ac not in verify_ids:
                errors.append(f"{path_name}: {ac} 未出现在「验证记录」")
            conclusion, line = review_rows.get(ac, ("", ""))
            if not conclusion:
                errors.append(f"{path_name}: {ac} 未出现在「AC 覆盖审查」（覆盖/偏离/未验证/未涉及）")
            elif conclusion == "偏离" and not re.search(
                r"已修复|已放行|已确认", line
            ):
                errors.append(f"{path_name}: {ac} 审查为偏离但未记录已修复或已放行")
            elif conclusion == "未验证" and not verify_skipped:
                errors.append(f"{path_name}: {ac} 审查为未验证，且 verification_skipped 不是 yes")

        errors.extend(ac_ambiguity_errors(path_name, text))

        if _is_tdd_profile(text) and not verify_skipped:
            verify = parse_section(text, "## 验证记录")
            if not _has_tdd_red_green(verify):
                errors.append(
                    f"{path_name}: 验证 Profile 为 tdd，但「验证记录」缺少失败（红）与通过（绿）证据"
                )

    docs = parse_section(text, "## 长期文档回写")
    if not _docs_writeback_filled(docs):
        errors.append(
            f"{path_name}: completed=yes 但「长期文档回写」未填写影响长期事实，"
            "也未记录已更新文件或跳过原因"
        )
    errors.extend(feedback_writeback_errors(path_name, text))
    return errors


_AC_REVIEW_ROW = re.compile(r"\|\s*(AC-\d+)\s*\|\s*(覆盖|偏离|未验证|未涉及)\s*\|")


def _ac_review_rows(review: str) -> dict[str, tuple[str, str]]:
    found: dict[str, tuple[str, str]] = {}
    for line in review.splitlines():
        match = _AC_REVIEW_ROW.search(line)
        if match:
            found[match.group(1)] = (match.group(2), line)
    return found


def _is_tdd_profile(text: str) -> bool:
    contract = parse_section(text, "## 变更契约")
    for line in contract.splitlines():
        if re.search(r"standard\s*/\s*tdd", line, re.I):
            continue
        if re.search(r"验证 Profile[^|\n]*\|\s*tdd\b", line, re.I):
            return True
        if re.search(r"\|\s*AC-\d+\s*\|[^|\n]*\|\s*TDD\b", line, re.I):
            return True
    return False


def _has_tdd_red_green(verify: str) -> bool:
    has_red = re.search(r"红|失败|fail(?:ed)?\b", verify, re.I)
    has_green = re.search(r"绿|通过|pass(?:ed)?\b", verify, re.I)
    return bool(has_red and has_green)


def _docs_writeback_filled(docs: str) -> bool:
    impact_line = ""
    for line in docs.splitlines():
        if "影响长期事实" in line:
            impact_line = line
            break
    if not impact_line or re.search(r"是\s*/\s*否", impact_line):
        return False
    if re.search(r"[：:]\s*否\b", impact_line):
        return True
    if re.search(r"[：:]\s*是\b", impact_line):
        updated = re.search(r"已更新文件[：:]\s*(\S+)", docs)
        if updated and updated.group(1) not in ("无", "/", "否"):
            return True
        if re.search(r"(?<!AC )跳过原因[：:]\s*\S", docs):
            return True
        return False
    return False


_FEEDBACK_SOURCES = ("无", "故障", "验证失败", "审查发现", "用户变更", "生产指标")
_FEEDBACK_ACTIONS = ("无", "已纳入本次变更契约", "已更新长期文档", "已另开任务")


def _section_kv(section: str, key: str) -> str:
    for line in section.splitlines():
        match = re.search(rf"{re.escape(key)}[：:]\s*(.*)$", line.strip())
        if match:
            return match.group(1).strip()
    return ""


def feedback_writeback_errors(path_name: str, text: str) -> list[str]:
    """Incident/verification/review facts must flow back into this contract, docs, or a follow-up task."""
    section = parse_section(text, "## 反馈回写")
    source = _section_kv(section, "反馈来源")
    note = _section_kv(section, "来源说明")
    action = _section_kv(section, "回写动作")
    dest = _section_kv(section, "回写位置")
    hotfix = path_name.startswith("hotfix-")
    if not hotfix:
        for line in parse_section(text, "## 变更契约").splitlines():
            if re.search(r"standard\s*/\s*tdd", line, re.I):
                continue
            if re.search(r"验证 Profile[^|\n]*\|\s*hotfix\b", line, re.I):
                hotfix = True
                break
    errors: list[str] = []
    if not source or "/" in source or source not in _FEEDBACK_SOURCES:
        errors.append(f"{path_name}: 「反馈回写」未填写反馈来源")
        return errors
    if not action or "/" in action or action not in _FEEDBACK_ACTIONS:
        errors.append(f"{path_name}: 「反馈回写」未填写回写动作")
        return errors
    if hotfix and source == "无":
        errors.append(f"{path_name}: hotfix 反馈来源不能为无")
    if source != "无":
        if not note or note in ("无", "/", "-"):
            errors.append(f"{path_name}: 反馈来源不是无，但未填写来源说明")
        if action == "无":
            errors.append(
                f"{path_name}: 有反馈来源但回写动作为无（须纳入本次变更契约、更新长期文档或另开任务）"
            )
    if action == "已纳入本次变更契约" and not extract_ac_ids(
        parse_section(text, "## 变更契约")
    ):
        errors.append(f"{path_name}: 回写动作为已纳入本次变更契约，但没有 AC-n")
    if action == "已更新长期文档":
        docs = parse_section(text, "## 长期文档回写")
        if not (
            re.search(r"影响长期事实[：:]\s*是\b", docs)
            and re.search(r"已更新文件[：:]\s*[^[:space:]|/]", docs)
        ):
            errors.append(
                f"{path_name}: 回写动作为已更新长期文档，但长期文档回写未记录已更新文件"
            )
    if action == "已另开任务" and not re.search(
        r"(T\d+|#?\d{12}|hotfix-|需求)", dest, re.I
    ):
        errors.append(f"{path_name}: 回写动作为已另开任务，但回写位置没有任务编号")
    return errors


def has_table_evidence_row(section: str) -> bool:
    """True if `section` has at least one markdown table row with real (non-header,
    non-separator, non-empty) content — used to detect fake/empty evidence tables."""
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        if re.match(r"^\|[\s:|-]+\|?$", stripped):
            continue  # separator row, e.g. | --- | --- |
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if not cells or all(c in _TABLE_HEADER_CELLS or c == "" for c in cells):
            continue
        if any(cells):
            return True
    return False


def check_run_records(root: Path, errors: list[str], warnings: list[str]) -> None:
    """Regression guard for F12: `completed=yes` must be backed by real evidence,
    matching the same rules hooks/pre-tool.sh enforces at commit time."""
    for runs in runs_dirs(root):
        for path in sorted(runs.glob("*.md")):
            if path.name.startswith("."):
                continue
            text = path.read_text(encoding="utf-8")
            if "<!-- aegis:sample-fixture -->" in text:
                continue
            metrics = parse_metric_table(text)
            if not metrics:
                continue  # legacy records without a metrics table are out of scope

            completed = str(metrics.get("completed", "")).strip().lower()
            verify_skipped = str(metrics.get("verification_skipped", "")).strip().lower()
            gate_bypassed = str(metrics.get("gate_bypassed", "")).strip().lower()
            p0_raw = str(metrics.get("p0_count", "0")).split()
            try:
                p0_count = int(p0_raw[0]) if p0_raw else 0
            except ValueError:
                p0_count = 0

            if gate_bypassed == "yes":
                errors.append(f"{path.name}: gate_bypassed=yes — 门禁被绕过，需人工复核后手动清除")

            if completed == "yes":
                if verify_skipped == "yes":
                    if not re.search(r"验证跳过原因：\s*\S", text):
                        errors.append(
                            f"{path.name}: completed=yes 且 verification_skipped=yes，"
                            "但缺少「验证跳过原因」说明"
                        )
                elif not has_table_evidence_row(parse_section(text, "## 验证记录")):
                    errors.append(
                        f"{path.name}: completed=yes 但「验证记录」没有实操行，"
                        "且 verification_skipped 未标记 yes"
                    )

                if p0_count > 0 and not re.search(r"P0\s*已确认放行\s*\|\s*done", text):
                    errors.append(
                        f"{path.name}: p0_count={p0_count} 但未标记「P0已确认放行 | done」"
                    )

            errors.extend(
                ac_coverage_errors(
                    path.name,
                    text,
                    completed=(completed == "yes"),
                    verify_skipped=(verify_skipped == "yes"),
                )
            )


def parse_metric_table(text: str) -> dict[str, str]:
    metrics: dict[str, str] = {}
    in_section = False
    for line in text.splitlines():
        if line.strip().startswith("## 度量"):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if not in_section:
            continue
        m = re.match(r"^\|\s*([a-z0-9_]+)\s*\|\s*([^|]+?)\s*\|", line)
        if m and m.group(1) not in ("指标",):
            metrics[m.group(1).strip()] = m.group(2).strip()
    return metrics


def check_run_record_template(root: Path, errors: list[str]) -> None:
    path = root / ".aegis" / "templates" / "run-record.md"
    if not path.is_file():
        errors.append("missing .aegis/templates/run-record.md")
        return
    text = path.read_text(encoding="utf-8")
    for needle in (
        "## 基本信息",
        "## 度量",
        "## 变更契约",
        "## 用户确认记录",
        "## 验证记录",
        "## 审查记录",
    ):
        if needle not in text:
            errors.append(f".aegis/templates/run-record.md missing `{needle}`")


def runs_dirs(root: Path) -> list[Path]:
    candidates = [
        root / ".aegis" / "runs",
        root.parent / ".aegis" / "runs" if root.name == ".claude" else None,
    ]
    return [p for p in candidates if p and p.is_dir()]


def cmd_metrics(root: Path, as_json: bool) -> int:
    rows = []
    for runs in runs_dirs(root):
        for path in sorted(runs.glob("*.md")):
            if path.name.startswith("."):
                continue
            text = path.read_text(encoding="utf-8")
            m = parse_metric_table(text)
            if not m:
                # legacy runs without metrics section
                rows.append(
                    {
                        "task": path.stem,
                        "path": str(path),
                        "completed": "unknown",
                        "verification_skipped": "unknown",
                        "p0_count": "?",
                        "p1_count": "?",
                        "pattern": "unknown",
                        "gate_bypassed": "unknown",
                    }
                )
                continue
            rows.append({"task": path.stem, "path": str(path), **m})

    totals = {
        "runs": len(rows),
        "completed_yes": sum(1 for r in rows if str(r.get("completed", "")).lower() == "yes"),
        "verification_skipped_yes": sum(
            1 for r in rows if str(r.get("verification_skipped", "")).lower() == "yes"
        ),
        "gate_bypassed_yes": sum(
            1 for r in rows if str(r.get("gate_bypassed", "")).lower() == "yes"
        ),
        "p0_total": 0,
        "p1_total": 0,
        "with_pattern": sum(
            1
            for r in rows
            if r.get("pattern") not in (None, "", "none", "unknown", "none")
            and str(r.get("pattern", "")).lower() not in ("none", "unknown", "")
        ),
    }
    for r in rows:
        try:
            totals["p0_total"] += int(str(r.get("p0_count", "0")).split()[0])
        except ValueError:
            pass
        try:
            totals["p1_total"] += int(str(r.get("p1_count", "0")).split()[0])
        except ValueError:
            pass

    report = {"root": str(root), "totals": totals, "runs": rows}
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Aegis metrics @ {root}")
        print(
            f"runs={totals['runs']} completed={totals['completed_yes']} "
            f"verification_skipped={totals['verification_skipped_yes']} "
            f"with_pattern={totals['with_pattern']} "
            f"p0_total={totals['p0_total']} p1_total={totals['p1_total']} "
            f"gate_bypassed={totals['gate_bypassed_yes']}"
        )
        if not rows:
            print("No run records under .aegis/runs/ yet.")
        for r in rows:
            print(
                f"- {r.get('task')}: completed={r.get('completed')} "
                f"verify_skip={r.get('verification_skipped')} "
                f"p0={r.get('p0_count')} pattern={r.get('pattern')}"
            )
    return 0


def cmd_validate(root: Path, manifest: dict, as_json: bool) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    check_skills(root, manifest, errors, warnings)
    check_forbidden_assets(root, errors)
    check_workflow_skill_refs(root, errors, warnings)
    check_commands(root, errors, warnings)
    check_hooks(root, errors, warnings)
    check_patterns(root, errors, warnings)
    check_run_record_template(root, errors)
    check_run_records(root, errors, warnings)

    report = {
        "root": str(root),
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "error_count": len(errors),
        "warning_count": len(warnings),
    }
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Aegis harness validate @ {root}")
        for e in errors:
            print(f"ERROR: {e}")
        for w in warnings:
            print(f"WARN:  {w}")
        print(
            f"Summary: {len(errors)} error(s), {len(warnings)} warning(s) — "
            f"{'PASS' if not errors else 'FAIL'}"
        )
    return 0 if not errors else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis harness CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List skills from manifest + SKILL.md")
    p_list.add_argument("--tier", choices=["core", "optional", "extension"])

    p_search = sub.add_parser("search", help="Search skills")
    p_search.add_argument("query")

    p_info = sub.add_parser("info", help="Show one skill")
    p_info.add_argument("name")

    p_val = sub.add_parser("validate", help="Validate harness integrity")
    p_val.add_argument("--json", action="store_true")

    p_met = sub.add_parser("metrics", help="Summarize run-record metrics")
    p_met.add_argument("--json", action="store_true")

    p_lint = sub.add_parser("ac-lint", help="Lint AC rows in a run record")
    p_lint.add_argument("path")

    p_fb = sub.add_parser("feedback-lint", help="Lint 反馈回写 in a run record")
    p_fb.add_argument("path")

    args = parser.parse_args()
    if args.cmd == "ac-lint":
        return cmd_ac_lint(Path(args.path))
    if args.cmd == "feedback-lint":
        return cmd_feedback_lint(Path(args.path))

    root = find_root()
    manifest = load_manifest(root)

    if args.cmd == "list":
        return cmd_list(root, manifest, args.tier)
    if args.cmd == "search":
        return cmd_search(root, manifest, args.query)
    if args.cmd == "info":
        return cmd_info(root, manifest, args.name)
    if args.cmd == "validate":
        return cmd_validate(root, manifest, args.json)
    if args.cmd == "metrics":
        return cmd_metrics(root, args.json)
    return 2


def cmd_ac_lint(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    errors = ac_ambiguity_errors(path.name, text)
    for item in errors:
        print(item)
    return 1 if errors else 0


def cmd_feedback_lint(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    errors = feedback_writeback_errors(path.name, text)
    for item in errors:
        print(item)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
