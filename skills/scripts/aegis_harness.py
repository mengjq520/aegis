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

REQUIRED_FM = ("name", "type", "description", "version", "status")
# core: full contract; optional/extension: light contract
CONTRACT_CORE = ("risk", "triggers", "inputs", "outputs", "boundaries", "failure_codes", "gates")
CONTRACT_LIGHT = ("risk", "triggers", "boundaries")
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
        if p.is_dir() and not p.name.startswith("_") and p.name != "scripts"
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
    if val in ("", "|", ">"):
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
            [meta["name"], meta["description"], meta["tier"], " ".join(meta["mcp"])]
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
        if d.name not in index:
            warnings.append(f"{d.name}: on disk but not in install-manifest.json")

        fm = extract_frontmatter(skill_md.read_text(encoding="utf-8"))
        if fm is None:
            errors.append(f"{d.name}: SKILL.md missing YAML frontmatter")
            continue

        for key in REQUIRED_FM:
            if not fm_has_key(fm, key):
                errors.append(f"{d.name}: missing required frontmatter `{key}`")

        name_val = fm_scalar(fm, "name")
        if name_val and name_val != d.name:
            warnings.append(f"{d.name}: frontmatter name `{name_val}` != directory")

        desc = fm_scalar(fm, "description") or ""
        if len(desc) < 20:
            warnings.append(f"{d.name}: description shorter than 20 chars")

        fm_tier = fm_scalar(fm, "tier")
        if d.name in index and fm_tier and fm_tier != index[d.name]:
            errors.append(
                f"{d.name}: frontmatter tier `{fm_tier}` != manifest tier `{index[d.name]}`"
            )

        tier = index.get(d.name, "extension")
        required = CONTRACT_CORE if tier == "core" else CONTRACT_LIGHT
        missing = []
        for key in required:
            if key in LIST_KEYS:
                ok = fm_list_nonempty(fm, key)
            else:
                ok = fm_has_key(fm, key) and bool(fm_scalar(fm, key))
            if not ok:
                missing.append(key)
        if missing:
            level = errors if tier == "core" else warnings
            level.append(
                f"{d.name}: missing {'core' if tier == 'core' else 'light'} "
                f"contract fields: {', '.join(missing)}"
            )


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
    index = root / ".aegis" / "memory" / "patterns-index.md"
    index_text = index.read_text(encoding="utf-8") if index.is_file() else ""
    if not index.is_file():
        warnings.append(".aegis/memory/patterns-index.md missing")
    for name in files:
        if name not in index_text:
            warnings.append(f"pattern `{name}` not listed in patterns-index.md")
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
        if capturing and line.startswith("## "):
            break
        if capturing:
            collected.append(line)
    return "\n".join(collected)


_TABLE_HEADER_CELLS = {"命令/方式", "结果", "说明", "等级", "问题", "处理状态", "---------", "----"}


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
    matching the same rules hooks/pre-commit-task.sh enforces at commit time."""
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
    check_workflow_skill_refs(root, errors, warnings)
    check_commands(root, errors, warnings)
    check_hooks(root, errors, warnings)
    check_patterns(root, errors, warnings)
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

    args = parser.parse_args()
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


if __name__ == "__main__":
    raise SystemExit(main())
