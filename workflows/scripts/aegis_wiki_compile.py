#!/usr/bin/env python3
"""Compile an evolution-local wiki from train outcomes. Never copies raw traces."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from aegis_trace import case_trace_dir, iteration_dir, normalize_iteration


class CompileError(ValueError):
    pass


LEDGER_HEADER = """# Skill Impact Ledger

| date | proposal | target | outcome | reason | diff_summary |
| ---- | -------- | ------ | ------- | ------ | ------------ |
"""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CompileError("cannot read %s: %s" % (path, exc)) from exc
    if not isinstance(value, dict):
        raise CompileError("%s must be an object" % path)
    return value


def _case_meta(dataset: dict[str, Any] | None, case_id: str) -> dict[str, str]:
    if not dataset:
        return {"family": "unknown", "split": "unknown"}
    for case in dataset.get("cases") or []:
        if str(case.get("id")) == case_id:
            return {
                "family": str(case.get("family") or "unknown"),
                "split": str(case.get("split") or "unknown"),
            }
    return {"family": "unknown", "split": "unknown"}


def _pattern_id(success: bool, family: str) -> str:
    prefix = "success" if success else "fail"
    return "%s-%s" % (prefix, family)


def _trace_sample(trace: Path) -> dict[str, Any]:
    types: dict[str, int] = {}
    events = 0
    if not trace.is_file():
        return {"events": 0, "types": {}}
    for line in trace.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        events += 1
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            types["invalid"] = types.get("invalid", 0) + 1
            continue
        if not isinstance(obj, dict):
            types["unknown"] = types.get("unknown", 0) + 1
            continue
        ev = str(obj.get("event") or obj.get("type") or "unknown")
        types[ev] = types.get(ev, 0) + 1
    return {"events": events, "types": types}


def _rca_line(case_id: str, outcome: dict[str, Any], digest: str, sample: dict[str, Any]) -> str:
    crit = outcome.get("critical_errors")
    type_keys = ",".join(sorted(sample.get("types") or {})) or "-"
    return "- %s success=%s critical_errors=%s events=%s types=%s outcome=sha256:%s\n" % (
        case_id,
        str(bool(outcome.get("success"))).lower(),
        crit if crit is not None else "null",
        sample.get("events") or 0,
        type_keys,
        digest,
    )


def _page_body(
    pattern_id: str,
    *,
    success: bool,
    family: str,
    source: str,
    evidence: str,
    expiry: str,
    target: str,
) -> str:
    kind = "成功策略" if success else "失败模式"
    return "\n".join(
        [
            "---",
            "id: %s" % pattern_id,
            "source: %s" % source,
            "applicability: family=%s offline skill_refs extraction" % family,
            "related_capability: %s" % target,
            "evidence: sha256:%s" % evidence,
            "status: active",
            "expiry: %s" % expiry,
            "---",
            "",
            "# %s：%s 族" % (kind, family),
            "",
            "适用条件：框架域 skill_refs 离线抽取，family=%s。" % family,
            "",
            "已验证做法：" if success else "已拒绝做法：",
            "",
            "- 只按公开 prompt 中的 Skill 名抽取；推理阶段不读 Wiki。",
            "",
            "证据：",
            "",
            "根因摘要：",
            "",
        ]
    ) + "\n"


def _append_case_notes(page: Path, case_id: str, digest: str, rca: str) -> None:
    text = page.read_text(encoding="utf-8")
    extra = ""
    if case_id + " sha256:" not in text:
        extra += "- %s sha256:%s\n" % (case_id, digest)
    if rca not in text:
        extra += rca
    if not extra:
        return
    if not text.endswith("\n"):
        text += "\n"
    page.write_text(text + extra, encoding="utf-8")


def _write_index(wiki_dir: Path, pattern_ids: list[str]) -> None:
    lines = ["# Evolution Wiki Index", "", "进化局部 Wiki，不是业务仓 `.aegis/wiki/`。", ""]
    for pattern_id in pattern_ids:
        page = "patterns/%s.md" % pattern_id
        kind = "成功" if pattern_id.startswith("success-") else "失败"
        family = pattern_id.split("-", 1)[-1]
        lines.append("- [%s](%s): %s族 skill_refs %s，只按公开名称抽取。" % (pattern_id, page, family, kind))
    (wiki_dir / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def compile_wiki(
    runs_dir: Path,
    *,
    evolution_id: str,
    iteration: str | int,
    wiki_dir: Path,
    dataset: dict[str, Any] | None = None,
    target: str = "wiki-maintain",
    today: date | None = None,
    expiry: str = "2027-01-01",
) -> dict[str, Any]:
    normalized = normalize_iteration(iteration)
    cases_root = iteration_dir(runs_dir, evolution_id, normalized) / "cases"
    if not cases_root.is_dir():
        raise CompileError("missing iteration cases: %s" % cases_root)
    wiki_dir.mkdir(parents=True, exist_ok=True)
    patterns_dir = wiki_dir / "patterns"
    patterns_dir.mkdir(exist_ok=True)
    ledger = wiki_dir / "skill-impact.md"
    if not ledger.is_file():
        ledger.write_text(LEDGER_HEADER, encoding="utf-8")

    created: list[str] = []
    updated: list[str] = []
    used: set[str] = set()
    empty = True
    for case_dir in sorted(path for path in cases_root.iterdir() if path.is_dir()):
        outcome_file = case_dir / "outcome.json"
        if not outcome_file.is_file():
            continue
        empty = False
        outcome = _load_json(outcome_file)
        if type(outcome.get("success")) is not bool:
            raise CompileError("outcome.success missing in %s" % outcome_file)
        case_id = str(outcome.get("case_id") or case_dir.name)
        meta = _case_meta(dataset, case_id)
        pattern_id = _pattern_id(bool(outcome["success"]), meta["family"])
        used.add(pattern_id)
        digest = _sha256(outcome_file.read_text(encoding="utf-8"))
        page = patterns_dir / ("%s.md" % pattern_id)
        source = "%s/iter-%s" % (evolution_id, normalized)
        trace = case_trace_dir(runs_dir, evolution_id, normalized, case_id) / "trace.jsonl"
        rca = _rca_line(case_id, outcome, digest, _trace_sample(trace))
        if page.is_file():
            _append_case_notes(page, case_id, digest, rca)
            updated.append(pattern_id)
        else:
            page.write_text(
                _page_body(
                    pattern_id,
                    success=bool(outcome["success"]),
                    family=meta["family"],
                    source=source,
                    evidence=digest,
                    expiry=expiry,
                    target=target,
                )
                + "- %s sha256:%s\n" % (case_id, digest)
                + rca,
                encoding="utf-8",
            )
            created.append(pattern_id)
        if page.is_file() and trace.is_file():
            raw = trace.read_text(encoding="utf-8")
            body = page.read_text(encoding="utf-8")
            if raw in body:
                raise CompileError("wiki page copied raw trace")
            for line in raw.splitlines():
                if line.strip() and line.strip() in body:
                    raise CompileError("wiki page copied raw trace")

    if empty:
        raise CompileError("EMPTY_TRACE")

    existing = [path.stem for path in sorted(patterns_dir.glob("*.md")) if path.name != "_template.md"]
    _write_index(wiki_dir, existing)
    day = (today or date.today()).isoformat()
    log_line = "- %s evolution=%s iter=%s created=%s updated=%s target=%s\n" % (
        day,
        evolution_id,
        normalized,
        ",".join(sorted(set(created))) or "-",
        ",".join(sorted(set(updated))) or "-",
        target,
    )
    logs = wiki_dir / "logs.md"
    previous = logs.read_text(encoding="utf-8") if logs.is_file() else "# Evolution Log\n\n"
    logs.write_text(log_line + previous, encoding="utf-8")
    return {
        "wiki_dir": str(wiki_dir),
        "created": sorted(set(created)),
        "updated": sorted(set(updated)),
        "patterns": sorted(used),
        "suggest_add_capability": bool(any(item.startswith("fail-") for item in used)),
        "target": target,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile evolution-local wiki from train outcomes")
    parser.add_argument("--runs-dir", required=True)
    parser.add_argument("--evolution-id", required=True)
    parser.add_argument("--iteration", required=True)
    parser.add_argument("--wiki-dir", required=True)
    parser.add_argument("--dataset")
    parser.add_argument("--target", default="wiki-maintain")
    parser.add_argument("--expiry", default="2027-01-01")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    dataset = None
    if args.dataset:
        dataset = _load_json(Path(args.dataset))
    try:
        report = compile_wiki(
            Path(args.runs_dir),
            evolution_id=args.evolution_id,
            iteration=args.iteration,
            wiki_dir=Path(args.wiki_dir),
            dataset=dataset,
            target=args.target,
            expiry=args.expiry,
        )
    except CompileError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
