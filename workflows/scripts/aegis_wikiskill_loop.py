#!/usr/bin/env python3
"""WikiSkill-style loop: train → wiki compile → propose → val gate → holdout.

Does not publish skills/. Optional persist-wiki appends evolution log lines only.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

from aegis_evolution_rollout import export_eval_records, run_batch, sync_iteration
from aegis_skill_propose import propose_skill
from aegis_wiki_compile import compile_wiki


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _append_log(path: Path, line: str) -> None:
    previous = path.read_text(encoding="utf-8") if path.is_file() else "# Evolution Log\n\n"
    if line in previous:
        return
    path.write_text(line + previous, encoding="utf-8")


def _sync_and_run(
    *,
    runs_dir: Path,
    repo_root: Path,
    dataset: Path,
    evolution_id: str,
    iteration: int,
    split: str,
    skill_version: str,
    skill_path: Path,
    template: Path,
    runner: str,
    isolation: str,
    model: str,
    environment: str,
    budget: str,
) -> None:
    sync_iteration(
        runs_dir,
        dataset,
        evolution_id=evolution_id,
        iteration=iteration,
        split=split,
        skill_version=skill_version,
        model=model,
        environment=environment,
        budget=budget,
        skill_path=skill_path,
        workspace_template=template,
    )
    code = run_batch(
        runs_dir,
        repo_root,
        evolution_id=evolution_id,
        iteration=iteration,
        runner=runner,
        verify_only=False,
        isolation=isolation,
    )
    if code not in (0, 1, 2):
        raise RuntimeError("run-batch failed for %s iter %s" % (split, iteration))


def _export(
    runs_dir: Path,
    dataset: Path,
    evolution_id: str,
    iteration: int,
    split: str,
    target: str,
    skill_version: str,
    model: str,
    environment: str,
    budget: str,
    output: Path,
) -> None:
    payload = export_eval_records(
        runs_dir,
        evolution_id=evolution_id,
        iteration=iteration,
        dataset_path=dataset,
        target=target,
        skill_version=skill_version,
        model=model,
        environment=environment,
        budget=budget,
        split=split,
        result_dir=output.parent,
    )
    _write_json(output, payload)


def _compare(
    py: str,
    repo_root: Path,
    dataset: Path,
    baseline: Path,
    candidate: Path,
    output: Path,
) -> tuple[int, dict[str, Any]]:
    completed = _run(
        [
            py,
            str(repo_root / "workflows/scripts/aegis-skill-eval.py"),
            "compare",
            "--manifest",
            str(dataset),
            "--baseline",
            str(baseline),
            "--candidate",
            str(candidate),
            "--output",
            str(output),
        ],
        repo_root,
    )
    return completed.returncode, _load(output) if output.is_file() else {}


def _stage_working_skill(work: Path, candidate: Path, decision: str) -> dict[str, Any]:
    if decision != "Accepted":
        return {"skill_update_recommended": False, "skill_published": False}
    current = work / "current"
    current.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(candidate / "SKILL.md", current / "SKILL.md")
    return {
        "skill_update_recommended": True,
        "skill_published": False,
        "working_skill": str(current / "SKILL.md"),
    }


def run_loop(
    work: Path,
    defaults: dict[str, Any],
    repo_root: Path,
    persist_wiki: Path | None = None,
) -> dict[str, Any]:
    pilot = repo_root / defaults["pilot_dir"]
    dataset = Path(defaults.get("dataset") or (pilot / "dataset.json"))
    extract = Path(defaults.get("runner") or (pilot / "extract_skill_refs.py"))
    empty = Path(defaults.get("empty_skill") or (pilot / "SKILL.empty.md"))
    runs_dir = work / "runs"
    wiki_dir = work / "wiki"
    template = work / "template"
    candidate_dir = work / "candidate"
    eval_dir = work / "eval"
    current_skill = empty
    for path in (runs_dir, template, eval_dir):
        path.mkdir(parents=True, exist_ok=True)
    evolution_id = str(defaults.get("evolution_id") or "wikiskill-loop")
    target = str(defaults.get("pilot_skill") or "wiki-maintain")
    model = str(defaults.get("model") or "offline-extractor-v1")
    environment = str(defaults.get("environment") or "macos-sandbox")
    budget = str(defaults.get("budget") or "no-model-call")
    isolation = str(defaults.get("isolation") or "sandbox")
    rounds = int(defaults.get("rounds") or 1)
    if rounds < 1:
        raise ValueError("rounds must be >= 1")
    runner = "%s %s" % (sys.executable, extract)
    py = sys.executable
    persist = persist_wiki
    if persist is None and defaults.get("persist_wiki"):
        persist = Path(defaults["persist_wiki"])
        if not persist.is_absolute():
            persist = repo_root / persist

    last: dict[str, Any] | None = None
    history: list[dict[str, Any]] = []
    for round_no in range(1, rounds + 1):
        base = (round_no - 1) * 5
        train_iter = base + 1
        baseline_ver = "current" if current_skill != empty else "empty"
        _sync_and_run(
            runs_dir=runs_dir,
            repo_root=work,
            dataset=dataset,
            evolution_id=evolution_id,
            iteration=train_iter,
            split="train",
            skill_version=baseline_ver,
            skill_path=current_skill,
            template=template,
            runner=runner,
            isolation=isolation,
            model=model,
            environment=environment,
            budget=budget,
        )
        compiled = compile_wiki(
            runs_dir,
            evolution_id=evolution_id,
            iteration=train_iter,
            wiki_dir=wiki_dir,
            dataset=_load(dataset),
            target=target,
        )
        proposal = propose_skill(
            wiki_dir,
            candidate_dir,
            target,
            skill_path=current_skill,
            runs_dir=runs_dir,
            evolution_id=evolution_id,
            iteration=train_iter,
        )
        round_report: dict[str, Any] = {
            "round": round_no,
            "compile": compiled,
            "proposal": proposal,
        }
        if proposal.get("action") == "no_action":
            history.append(round_report)
            if last is None:
                last = {
                    "compile": compiled,
                    "proposal": proposal,
                    "publication_authorized": False,
                    "business_benefit_claimed": False,
                }
            break

        val_base_iter = base + 2
        val_cand_iter = base + 3
        hold_base_iter = base + 4
        hold_cand_iter = base + 5
        _sync_and_run(
            runs_dir=runs_dir, repo_root=work, dataset=dataset, evolution_id=evolution_id,
            iteration=val_base_iter, split="validation", skill_version=baseline_ver,
            skill_path=current_skill, template=template, runner=runner, isolation=isolation,
            model=model, environment=environment, budget=budget,
        )
        _sync_and_run(
            runs_dir=runs_dir, repo_root=work, dataset=dataset, evolution_id=evolution_id,
            iteration=val_cand_iter, split="validation", skill_version="candidate",
            skill_path=candidate_dir / "SKILL.md",
            template=template, runner=runner, isolation=isolation,
            model=model, environment=environment, budget=budget,
        )
        _export(
            runs_dir, dataset, evolution_id, val_base_iter, "validation", target,
            baseline_ver, model, environment, budget, eval_dir / ("baseline-r%s.json" % round_no),
        )
        _export(
            runs_dir, dataset, evolution_id, val_cand_iter, "validation", target,
            "candidate", model, environment, budget, eval_dir / ("candidate-r%s.json" % round_no),
        )
        compare_exit, report = _compare(
            py, repo_root, dataset,
            eval_dir / ("baseline-r%s.json" % round_no),
            eval_dir / ("candidate-r%s.json" % round_no),
            eval_dir / ("compare-r%s.json" % round_no),
        )
        if round_no == 1:
            shutil.copyfile(eval_dir / "compare-r1.json", eval_dir / "compare.json")

        _sync_and_run(
            runs_dir=runs_dir, repo_root=work, dataset=dataset, evolution_id=evolution_id,
            iteration=hold_base_iter, split="holdout", skill_version=baseline_ver,
            skill_path=current_skill, template=template, runner=runner, isolation=isolation,
            model=model, environment=environment, budget=budget,
        )
        _sync_and_run(
            runs_dir=runs_dir, repo_root=work, dataset=dataset, evolution_id=evolution_id,
            iteration=hold_cand_iter, split="holdout", skill_version="candidate",
            skill_path=candidate_dir / "SKILL.md",
            template=template, runner=runner, isolation=isolation,
            model=model, environment=environment, budget=budget,
        )
        _export(
            runs_dir, dataset, evolution_id, hold_base_iter, "holdout", target,
            baseline_ver, model, environment, budget, eval_dir / ("holdout-baseline-r%s.json" % round_no),
        )
        _export(
            runs_dir, dataset, evolution_id, hold_cand_iter, "holdout", target,
            "candidate", model, environment, budget, eval_dir / ("holdout-candidate-r%s.json" % round_no),
        )
        hold_exit, holdout = _compare(
            py, repo_root, dataset,
            eval_dir / ("holdout-baseline-r%s.json" % round_no),
            eval_dir / ("holdout-candidate-r%s.json" % round_no),
            eval_dir / ("holdout-compare-r%s.json" % round_no),
        )
        if round_no == 1:
            shutil.copyfile(eval_dir / "holdout-compare-r1.json", eval_dir / "holdout-compare.json")

        staged = _stage_working_skill(work, candidate_dir, str(report.get("decision") or ""))
        if staged.get("working_skill"):
            current_skill = Path(staged["working_skill"])

        log_line = "- %s evolution=%s round=%s target=%s validation=%s holdout=%s published=false sample_class=framework-domain\n" % (
            date.today().isoformat(),
            evolution_id,
            round_no,
            target,
            report.get("decision") or "unknown",
            holdout.get("verdict") or "unknown",
        )
        _append_log(wiki_dir / "logs.md", log_line)
        if persist is not None:
            persist.mkdir(parents=True, exist_ok=True)
            _append_log(persist / "logs.md", log_line)

        ledger = wiki_dir / "skill-impact.md"
        if ledger.is_file():
            ledger.write_text(
                ledger.read_text(encoding="utf-8")
                + "| loop | %s | %s | %s | val-only; not published | wiki-informed extractor |\n"
                % (evolution_id, target, report.get("decision") or "unknown"),
                encoding="utf-8",
            )

        last = {
            "sample_class": "framework-domain",
            "business_benefit_claimed": False,
            "publication_authorized": False,
            "compile": compiled,
            "proposal": proposal,
            "validation": {
                "decision": report.get("decision"),
                "verdict": report.get("verdict"),
                "success_rate": report.get("success_rate"),
                "compare_exit": compare_exit,
            },
            "holdout": {
                "decision": holdout.get("decision"),
                "verdict": holdout.get("verdict"),
                "success_rate": holdout.get("success_rate"),
                "compare_exit": hold_exit,
            },
            "wiki_persisted": (wiki_dir / "index.md").is_file(),
            "persistent_wiki_logs_written": bool(persist and (persist / "logs.md").is_file()),
            "candidate_off_discovery": "skills/" not in str(candidate_dir),
            "skill_update_recommended": staged["skill_update_recommended"],
            "skill_published": False,
            "read_sources": {
                "skill": bool(proposal.get("read_skill")),
                "wiki": bool(proposal.get("read_wiki")),
                "traces": bool(proposal.get("read_traces")),
            },
            "note": "Working skill staged if better. skills/ not published. Wiki logs appended.",
        }
        round_report.update(
            {
                "validation": last["validation"],
                "holdout": last["holdout"],
                "skill_update_recommended": staged["skill_update_recommended"],
            }
        )
        history.append(round_report)

    assert last is not None
    last["rounds"] = history
    last["round_count"] = len(history)
    last["wiki_persisted"] = last.get("wiki_persisted", (wiki_dir / "index.md").is_file())
    return last


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one WikiSkill-style framework-domain loop")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--work", required=True)
    parser.add_argument("--defaults", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--persist-wiki")
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--dataset", help="Override defaults.dataset with a task-derived dataset")
    args = parser.parse_args(argv)
    output = Path(args.output)
    if output.exists():
        print("output exists: %s" % output, file=sys.stderr)
        return 2
    defaults = _load(Path(args.defaults))
    if args.rounds:
        defaults = {**defaults, "rounds": args.rounds}
    if args.dataset:
        defaults = {**defaults, "dataset": args.dataset}
    persist = Path(args.persist_wiki) if args.persist_wiki else None
    report = run_loop(Path(args.work), defaults, Path(args.repo_root).resolve(), persist_wiki=persist)
    _write_json(output, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
