#!/usr/bin/env python3
"""Propose one atomic Skill patch from wiki patterns, current skill, and train outcomes.

Writes PURPOSE.md only in the candidate dir. Never publishes onto skills/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

from aegis_trace import case_trace_dir, iteration_dir, normalize_iteration
from aegis_wiki import LifecycleError, evaluate_entry, load_entry


class ProposeError(ValueError):
    pass


PURPOSE = """# PURPOSE

Origin: evolution wiki compile ({wiki_dir})

Current Skill:
{skill}

Patterns Addressed:
{patterns}

Train Outcomes:
{outcomes}

Evolution History: proposed from wiki + skill + traces; not published to skills/.
"""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _usable_pattern_pages(wiki_dir: Path, target: str) -> list[Path]:
    pages = sorted((wiki_dir / "patterns").glob("*.md")) if (wiki_dir / "patterns").is_dir() else []
    usable: list[Path] = []
    today = date.today()
    for page in pages:
        if page.name == "_template.md":
            continue
        try:
            entry = load_entry(page)
            verdict = evaluate_entry(entry, today)
        except LifecycleError:
            continue
        if not verdict["usable"]:
            continue
        if entry.get("related_capability") != target:
            continue
        usable.append(page)
    return usable


def _patterns_in_skill(skill_text: str) -> set[str]:
    match = re.search(r"wiki_patterns:\s*\[([^\]]*)\]", skill_text)
    if not match:
        return set()
    return {item.strip().strip("'\"") for item in match.group(1).split(",") if item.strip().strip("'\"")}


def _verified_practices(text: str) -> list[str]:
    items: list[str] = []
    collecting = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("已验证做法"):
            collecting = True
            continue
        if collecting:
            if stripped.startswith("已拒绝") or stripped.startswith("证据") or stripped.startswith("#"):
                break
            if stripped.startswith("- "):
                items.append(stripped)
    return items


def _ensure_wiki_patterns(text: str, target: str, patterns: list[str]) -> str:
    listed = ", ".join(patterns)
    if re.search(r"^wiki_patterns:\s*\[", text, re.M):
        return re.sub(
            r"^wiki_patterns:\s*\[[^\]]*\]",
            "wiki_patterns: [%s]" % listed,
            text,
            count=1,
            flags=re.M,
        )
    if text.startswith("---"):
        parts = text.split("---", 2)
        front = parts[1]
        if "name:" not in front:
            front = "\nname: %s%s" % (target, front)
        front = front.rstrip() + "\nwiki_patterns: [%s]\n" % listed
        return "---%s---%s" % (front, parts[2] if len(parts) > 2 else "")
    return "---\nname: %s\nwiki_patterns: [%s]\n---\n\n%s" % (target, listed, text)


def _read_skill(skill_path: Path | None) -> dict[str, str]:
    if skill_path is None:
        return {"path": "", "sha256": "", "text": ""}
    path = skill_path
    if path.is_dir():
        path = path / "SKILL.md"
    if not path.is_file():
        return {"path": str(skill_path), "sha256": "", "text": ""}
    text = path.read_text(encoding="utf-8")
    return {"path": str(path), "sha256": _sha256(text), "text": text}


def _collect_outcomes(
    runs_dir: Path | None,
    evolution_id: str | None,
    iteration: str | int | None,
) -> list[dict[str, Any]]:
    if runs_dir is None or not evolution_id or iteration is None:
        return []
    cases_root = iteration_dir(runs_dir, evolution_id, normalize_iteration(iteration)) / "cases"
    if not cases_root.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    for case_dir in sorted(path for path in cases_root.iterdir() if path.is_dir()):
        outcome_file = case_dir / "outcome.json"
        if not outcome_file.is_file():
            continue
        try:
            outcome = json.loads(outcome_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(outcome, dict):
            continue
        case_id = str(outcome.get("case_id") or case_dir.name)
        trace = case_trace_dir(runs_dir, evolution_id, iteration, case_id) / "trace.jsonl"
        rows.append(
            {
                "case_id": case_id,
                "success": outcome.get("success"),
                "outcome_sha256": _sha256(outcome_file.read_text(encoding="utf-8")),
                "has_trace": trace.is_file(),
            }
        )
    return rows


def propose_skill(
    wiki_dir: Path,
    output_dir: Path,
    target: str = "wiki-maintain",
    skill_path: Path | None = None,
    runs_dir: Path | None = None,
    evolution_id: str | None = None,
    iteration: str | int | None = None,
) -> dict[str, Any]:
    if not (wiki_dir / "index.md").is_file():
        raise ProposeError("wiki index missing")
    pages = _usable_pattern_pages(wiki_dir, target)
    if not pages:
        return {"action": "no_action", "reason": "no usable patterns for %s" % target}
    pattern_ids = [page.stem for page in pages]
    practices: list[str] = []
    for page in pages:
        practices.extend(_verified_practices(page.read_text(encoding="utf-8")))
    skill = _read_skill(skill_path)
    body = skill["text"]
    already = _patterns_in_skill(body) >= set(pattern_ids)
    missing = [item for item in practices if item.lstrip("- ").strip() not in body]
    if already and not missing:
        return {
            "action": "no_action",
            "reason": "current skill already addresses failure patterns",
            "patterns": ", ".join(pattern_ids),
            "read_skill": bool(skill["sha256"]),
            "read_wiki": True,
        }
    outcomes = _collect_outcomes(runs_dir, evolution_id, iteration)
    output_dir.mkdir(parents=True, exist_ok=True)
    patched = _ensure_wiki_patterns(body or "# %s\n" % target, target, pattern_ids)
    if missing:
        patched = patched.rstrip() + "\n\n## Wiki-informed\n\n" + "\n".join(missing) + "\n"
    (output_dir / "SKILL.md").write_text(patched, encoding="utf-8")
    listed = ", ".join(pattern_ids)
    sources = [
        "- wiki: %s" % listed,
        "- skill: %s sha256:%s" % (skill["path"] or "empty", skill["sha256"] or "-"),
    ]
    for row in outcomes:
        sources.append(
            "- trace %s success=%s outcome=sha256:%s trace=%s"
            % (row["case_id"], row["success"], row["outcome_sha256"], row["has_trace"])
        )
    skill_line = "- %s sha256:%s" % (skill["path"] or "empty", skill["sha256"] or "-")
    outcome_lines = "\n".join(
        "- %s success=%s sha256:%s" % (row["case_id"], row["success"], row["outcome_sha256"]) for row in outcomes
    ) or "- none"
    (output_dir / "PURPOSE.md").write_text(
        PURPOSE.format(
            wiki_dir=wiki_dir,
            skill=skill_line,
            patterns="\n".join("- %s" % item for item in pattern_ids),
            outcomes=outcome_lines,
        ),
        encoding="utf-8",
    )
    if "skills/" in str(output_dir.resolve()):
        raise ProposeError("candidate must not be written onto the skills/ discovery path")
    return {
        "action": "create",
        "target": target,
        "skill": str(output_dir / "SKILL.md"),
        "purpose": str(output_dir / "PURPOSE.md"),
        "patterns": listed,
        "read_skill": True,
        "read_wiki": True,
        "read_traces": bool(outcomes),
        "skill_sha256": skill["sha256"],
        "outcome_count": len(outcomes),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Propose one skill from evolution wiki, skill, and traces")
    parser.add_argument("--wiki-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--target", default="wiki-maintain")
    parser.add_argument("--skill-path")
    parser.add_argument("--runs-dir")
    parser.add_argument("--evolution-id")
    parser.add_argument("--iteration")
    args = parser.parse_args(argv)
    try:
        report = propose_skill(
            Path(args.wiki_dir),
            Path(args.output_dir),
            args.target,
            skill_path=Path(args.skill_path) if args.skill_path else None,
            runs_dir=Path(args.runs_dir) if args.runs_dir else None,
            evolution_id=args.evolution_id,
            iteration=args.iteration,
        )
    except ProposeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0 if report.get("action") != "no_action" else 1


if __name__ == "__main__":
    raise SystemExit(main())
